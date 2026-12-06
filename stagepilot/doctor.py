"""Diagnostic de l'installation, affiché par ``stagepilot doctor``.

Le diagnostic n'affiche jamais la valeur d'un secret, seulement « défini » ou « manquant ».
Les erreurs de validation sont rapportées sans la valeur fautive, qui peut être un secret.
"""

import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import ValidationError

from stagepilot.config.settings import (
    CREDENTIALS,
    DEFAULT_ENV_FILE,
    Settings,
    env_var_name,
    load_settings,
)

MIN_PYTHON = (3, 14)

# Explications des erreurs de validation les plus courantes, sans jamais citer la valeur.
VALIDATION_HINTS = {
    "bool_parsing": "valeur invalide (attendu : true ou false)",
    "int_parsing": "valeur invalide (attendu : un nombre entier)",
    "literal_error": "valeur non autorisée",
}


class Status(StrEnum):
    """Résultat d'un contrôle."""

    OK = "OK"
    INFO = "--"
    WARNING = "!!"
    ERROR = "ERREUR"


@dataclass(frozen=True)
class Check:
    """Un contrôle du diagnostic."""

    status: Status
    label: str
    detail: str


def run_checks(env_file: Path = DEFAULT_ENV_FILE) -> list[Check]:
    """Effectue tous les contrôles, dans l'ordre d'affichage."""
    checks = [_python_check(), _env_file_check(env_file)]
    try:
        settings = load_settings(env_file)
    except ValidationError as exc:
        return checks + _validation_checks(exc)
    return [
        *checks,
        _dry_run_check(settings),
        _profile_check(settings.profile_path),
        _data_dir_check(settings.data_dir),
        *_credential_checks(settings),
    ]


def has_errors(checks: list[Check]) -> bool:
    """Vrai si au moins un contrôle a échoué."""
    return any(check.status is Status.ERROR for check in checks)


def render(checks: list[Check]) -> list[str]:
    """Met en forme les contrôles, une ligne par contrôle."""
    width = max((len(check.label) for check in checks), default=0)
    return [
        f"{'[' + check.status.value + ']':<9}{check.label:<{width}}  {check.detail}"
        for check in checks
    ]


def _python_check() -> Check:
    found = ".".join(str(part) for part in sys.version_info[:3])
    if sys.version_info >= MIN_PYTHON:
        return Check(Status.OK, "Python", found)
    required = ".".join(str(part) for part in MIN_PYTHON)
    return Check(Status.ERROR, "Python", f"{found} : version {required} minimum requise")


def _env_file_check(env_file: Path) -> Check:
    if env_file.is_file():
        return Check(Status.OK, "Fichier .env", "présent")
    return Check(Status.INFO, "Fichier .env", "absent : copie .env.example en .env le moment venu")


def _validation_checks(exc: ValidationError) -> list[Check]:
    checks = []
    for error in exc.errors(include_input=False, include_url=False):
        field = str(error["loc"][0]) if error["loc"] else "configuration"
        hint = VALIDATION_HINTS.get(error["type"], "valeur invalide")
        checks.append(Check(Status.ERROR, env_var_name(field), hint))
    return checks


def _dry_run_check(settings: Settings) -> Check:
    if settings.dry_run:
        return Check(Status.OK, "Mode DRY_RUN", "activé : aucun envoi réel")
    return Check(Status.WARNING, "Mode DRY_RUN", "DÉSACTIVÉ : les envois seront réels")


def _profile_check(path: Path) -> Check:
    label = f"Profil ({path.as_posix()})"
    if not path.is_file():
        return Check(
            Status.WARNING, label, "absent : copie config/profile.example.yaml et complète-le"
        )
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" (ligne {mark.line + 1})" if mark is not None else ""
        return Check(Status.ERROR, label, f"YAML illisible{where}")
    except OSError, UnicodeDecodeError:
        return Check(Status.ERROR, label, "fichier illisible")
    if not isinstance(data, dict):
        return Check(Status.ERROR, label, "doit contenir un dictionnaire YAML")
    return Check(Status.OK, label, "présent")


def _data_dir_check(path: Path) -> Check:
    label = f"Données ({path.as_posix()})"
    if path.is_dir():
        return Check(Status.OK, label, "présent")
    if path.exists():
        return Check(Status.ERROR, label, "existe mais n'est pas un dossier")
    return Check(Status.INFO, label, "absent : sera créé au premier besoin")


def _credential_checks(settings: Settings) -> list[Check]:
    checks = []
    for field, phase in CREDENTIALS.items():
        if getattr(settings, field) is None:
            detail = f"manquant (nécessaire à partir de la phase {phase})"
            checks.append(Check(Status.INFO, env_var_name(field), detail))
        else:
            checks.append(Check(Status.OK, env_var_name(field), "défini"))
    return checks
