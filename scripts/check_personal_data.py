"""Garde-fou : refuse tout fichier versionné qui contient une donnée personnelle.

gitleaks repère les secrets (clés, jetons), pas un nom, une adresse ou un numéro de téléphone.
Ce script lit les données sensibles de l'utilisateur dans config/profile.yaml, ignoré par Git,
et échoue si l'un des fichiers donnés en argument les contient, dans son texte ou dans son nom.
Il sert de hook pre-commit (fichiers indexés) et commit-msg (message de commit, avec
--commit-msg : les commentaires de Git et le diff de « git commit -v » sont ignorés).

Il ne cite jamais la donnée trouvée, seulement le fichier, la ligne et le champ du profil
concerné, pour ne pas la recopier dans un journal. Sans profil (en CI par exemple), il n'y a
rien à protéger et le contrôle est ignoré. Un profil illisible bloque le commit.

Usage : python scripts/check_personal_data.py [--profile CHEMIN] [--commit-msg] FICHIER...
"""

import argparse
import re
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PROFILE = Path("config/profile.yaml")
# Champs d'identité recherchés tels quels ; le téléphone a son propre motif.
TERM_FIELDS = ("first_name", "last_name", "email", "linkedin_url", "school", "program")
NAME_FIELDS = frozenset({"first_name", "last_name"})
MIN_TERM_LENGTH = 3
PHONE_DIGITS = 9
BINARY_SNIFF_BYTES = 8192
WORD_SEPARATOR = r"[\W_]+"
# Ni lettre ni chiffre juste avant ou juste après : « Martin » ne vise pas « Martineau ».
BEFORE = r"(?<![^\W_])"
AFTER = r"(?![^\W_])"
PHONE_SEPARATOR = r"[\s.\-]?"
PHONE_PREFIX = r"(?:(?:\+|00)\s?\d{1,3}[\s.\-]?(?:\(0\)[\s.\-]?)?|0)?"
# Au-delà de cette ligne, « git commit -v » affiche le diff, que Git retire du message.
SCISSORS = "# ------------------------ >8 ------------------------"


class ProfileError(Exception):
    """Profil présent mais inexploitable : mieux vaut bloquer que laisser passer une fuite."""


@dataclass(frozen=True)
class Rule:
    """Une donnée à ne jamais versionner, décrite sans être recopiée."""

    label: str
    pattern: re.Pattern[str]
    allowed_in: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Finding:
    """Une occurrence : fichier, ligne (0 pour le nom du fichier) et champ du profil."""

    path: str
    line: int
    label: str


def normalize(text: str) -> str:
    """Minuscules sans accents : « Élodie », « ELODIE » et « elodie » deviennent identiques."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def term_pattern(term: str) -> re.Pattern[str] | None:
    """Motif insensible à la casse, aux accents et aux séparateurs (espace, tiret, point...)."""
    words = [word for word in re.split(WORD_SEPARATOR, normalize(term)) if word]
    if len("".join(words)) < MIN_TERM_LENGTH:
        return None
    body = WORD_SEPARATOR.join(re.escape(word) for word in words)
    return re.compile(BEFORE + body + AFTER)


def phone_pattern(phone: str) -> re.Pattern[str] | None:
    """Motif qui reconnaît un numéro quels que soient son indicatif et ses séparateurs."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) < PHONE_DIGITS:
        return None
    body = PHONE_SEPARATOR.join(digits[-PHONE_DIGITS:])
    return re.compile(r"(?<!\d)" + PHONE_PREFIX + body + r"(?!\d)")


def load_profile(path: Path) -> dict[str, Any] | None:
    """Lit le profil : ``None`` s'il n'existe pas, ``ProfileError`` s'il est inexploitable."""
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ProfileError(f"{path.as_posix()} est illisible") from exc
    if not isinstance(data, dict):
        raise ProfileError(f"{path.as_posix()} doit contenir un dictionnaire YAML")
    return data


def _mapping(container: dict[str, Any], key: str) -> dict[str, Any]:
    value = container.get(key) or {}
    if not isinstance(value, dict):
        raise ProfileError(f"« {key} » doit être un dictionnaire")
    return value


def _string_list(container: dict[str, Any], key: str) -> list[str]:
    value = container.get(key) or []
    if not isinstance(value, list):
        raise ProfileError(f"« {key} » doit être une liste")
    return [str(item) for item in value]


def build_rules(profile: dict[str, Any]) -> list[Rule]:
    """Construit les règles à partir de l'identité et de ``privacy.sensitive_terms``."""
    identity = _mapping(profile, "identity")
    privacy = _mapping(profile, "privacy")
    name_allowed_in = frozenset(_string_list(privacy, "name_allowed_in"))
    rules: list[Rule] = []
    for field in TERM_FIELDS:
        value = identity.get(field)
        pattern = term_pattern(str(value)) if value is not None else None
        if pattern is not None:
            allowed = name_allowed_in if field in NAME_FIELDS else frozenset()
            rules.append(Rule(f"identity.{field}", pattern, allowed))
    phone = identity.get("phone")
    pattern = phone_pattern(str(phone)) if phone is not None else None
    if pattern is not None:
        rules.append(Rule("identity.phone", pattern))
    for index, term in enumerate(_string_list(privacy, "sensitive_terms")):
        pattern = term_pattern(term)
        if pattern is not None:
            rules.append(Rule(f"privacy.sensitive_terms[{index}]", pattern))
    return rules


def numbered_lines(text: str, *, commit_msg: bool = False) -> list[tuple[int, str]]:
    """Lignes numérotées à contrôler ; pour un message de commit, celles que Git garde."""
    lines = list(enumerate(text.splitlines(), 1))
    if not commit_msg:
        return lines
    kept = []
    for number, line in lines:
        if line == SCISSORS:
            break
        if not line.startswith("#"):
            kept.append((number, line))
    return kept


def scan_file(path: Path, rules: Sequence[Rule], *, commit_msg: bool = False) -> list[Finding]:
    """Cherche les règles dans le nom puis dans le texte du fichier (binaires : nom seul)."""
    display = path.as_posix()
    applicable = [rule for rule in rules if display not in rule.allowed_in]
    normalized_name = normalize(display)
    findings = [
        Finding(display, 0, rule.label)
        for rule in applicable
        if rule.pattern.search(normalized_name)
    ]
    try:
        data = path.read_bytes()
    except OSError:
        return [*findings, Finding(display, 0, "fichier illisible")]
    if b"\x00" in data[:BINARY_SNIFF_BYTES]:
        return findings
    text = data.decode("utf-8", errors="replace")
    for number, line in numbered_lines(text, commit_msg=commit_msg):
        normalized = normalize(line)
        findings.extend(
            Finding(display, number, rule.label)
            for rule in applicable
            if rule.pattern.search(normalized)
        )
    return findings


def main(argv: Sequence[str] | None = None) -> int:
    """Point d'entrée : 0 si aucun fichier ne contient de donnée personnelle, 1 sinon."""
    parser = argparse.ArgumentParser(
        description="Refuse les fichiers qui contiennent une donnée personnelle de l'utilisateur."
    )
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE, help="profil à protéger")
    parser.add_argument(
        "--commit-msg",
        action="store_true",
        help="les fichiers sont des messages de commit (commentaires de Git ignorés)",
    )
    parser.add_argument("files", nargs="*", type=Path, help="fichiers à contrôler")
    args = parser.parse_args(argv)
    try:
        profile = load_profile(args.profile)
        rules = build_rules(profile) if profile is not None else []
    except ProfileError as exc:
        print(f"check_personal_data : {exc} ; contrôle impossible, commit refusé.", file=sys.stderr)
        return 1
    if not rules:
        return 0
    findings = [
        finding
        for path in args.files
        for finding in scan_file(path, rules, commit_msg=args.commit_msg)
    ]
    for finding in findings:
        print(
            f"{finding.path}:{finding.line}: donnée personnelle ({finding.label})", file=sys.stderr
        )
    if findings:
        print(
            "Retire ces données. Pour ton nom uniquement, un fichier peut être autorisé "
            "dans privacy.name_allowed_in.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
