"""Garde-fou anti-fuite de données personnelles, testé avec un profil fictif."""

from pathlib import Path
from typing import Any

import pytest
import yaml

import check_personal_data as guard

# Personne fictive. L'indicatif +999 n'est attribué à aucun pays.
PROFILE: dict[str, Any] = {
    "identity": {
        "first_name": "Zélie",
        "last_name": "Quorvant",
        "email": "zelie.quorvant@example.org",
        "phone": "+999 123 456 789",
        "linkedin_url": None,
        "school": "École fictive du Plateau",
        "program": None,
    },
    "privacy": {
        "sensitive_terms": ["Projet Zorglub", "ab"],
        "name_allowed_in": ["LICENSE"],
    },
}
NAME = {"identity.first_name", "identity.last_name"}


@pytest.fixture
def rules() -> list[guard.Rule]:
    return guard.build_rules(PROFILE)


@pytest.fixture
def profile_file(tmp_path: Path) -> Path:
    path = tmp_path / "profile.yaml"
    path.write_text(yaml.safe_dump(PROFILE, allow_unicode=True), encoding="utf-8")
    return path


def write(directory: Path, name: str, content: str) -> Path:
    path = directory / name
    path.write_text(content, encoding="utf-8")
    return path


def labels(findings: list[guard.Finding]) -> set[str]:
    return {finding.label for finding in findings}


def test_normalize_removes_case_and_accents() -> None:
    assert guard.normalize("Zélie ÉCOLE") == "zelie ecole"


@pytest.mark.parametrize(
    "text", ["M. QUORVANT a écrit", "zélie-quorvant", "Zelie_Quorvant", "(Quorvant)"]
)
def test_terms_match_whatever_the_case_accents_and_separators(
    rules: list[guard.Rule], text: str
) -> None:
    assert any(rule.pattern.search(guard.normalize(text)) for rule in rules)


@pytest.mark.parametrize("text", ["Quorvantes", "XQuorvant", "quorvant2"])
def test_terms_do_not_match_inside_words(text: str) -> None:
    pattern = guard.term_pattern("Quorvant")
    assert pattern is not None
    assert pattern.search(guard.normalize(text)) is None


def test_too_short_values_are_ignored() -> None:
    assert guard.term_pattern("ab") is None
    assert guard.phone_pattern("12 34") is None


@pytest.mark.parametrize(
    "text", ["+999 123 456 789", "00999-123-456-789", "123.456.789", "0123456789", "tél:123456789"]
)
def test_phone_matches_whatever_the_formatting(text: str) -> None:
    pattern = guard.phone_pattern("+999 123 456 789")
    assert pattern is not None
    assert pattern.search(text)


def test_phone_must_be_a_whole_number() -> None:
    pattern = guard.phone_pattern("+999 123 456 789")
    assert pattern is not None
    assert pattern.search("11234567890") is None


def test_rules_skip_missing_fields_and_short_terms(rules: list[guard.Rule]) -> None:
    assert {rule.label for rule in rules} == NAME | {
        "identity.email",
        "identity.school",
        "identity.phone",
        "privacy.sensitive_terms[0]",
    }


@pytest.mark.parametrize(
    "broken",
    [{"identity": ["pas", "un", "dictionnaire"]}, {"privacy": {"sensitive_terms": "Zorglub"}}],
)
def test_malformed_sections_are_rejected(broken: dict[str, Any]) -> None:
    with pytest.raises(guard.ProfileError):
        guard.build_rules(broken)


def test_scan_reports_the_line(tmp_path: Path, rules: list[guard.Rule]) -> None:
    path = write(tmp_path, "notes.md", "Bonjour\nDiplômée de l'École fictive du Plateau\n")
    findings = guard.scan_file(path, rules)
    assert [(finding.line, finding.label) for finding in findings] == [(2, "identity.school")]


def test_name_is_allowed_only_in_listed_files(
    tmp_path: Path, rules: list[guard.Rule], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    write(tmp_path, "LICENSE", "Copyright Zélie Quorvant\nzelie.quorvant@example.org\n")
    assert labels(guard.scan_file(Path("LICENSE"), rules)) == {"identity.email"}
    write(tmp_path, "README.md", "Auteur : Zélie Quorvant\n")
    assert labels(guard.scan_file(Path("README.md"), rules)) == NAME


def test_file_names_are_checked_too(tmp_path: Path, rules: list[guard.Rule]) -> None:
    path = tmp_path / "CV_Zelie_Quorvant.pdf"
    path.write_bytes(b"%PDF\x00binaire")
    findings = guard.scan_file(path, rules)
    assert {finding.line for finding in findings} == {0}
    assert labels(findings) == NAME


def test_binary_content_is_not_decoded(tmp_path: Path, rules: list[guard.Rule]) -> None:
    path = tmp_path / "image.png"
    path.write_bytes(b"\x89PNG\x00Quorvant")
    assert guard.scan_file(path, rules) == []


def test_unreadable_file_fails_closed(tmp_path: Path, rules: list[guard.Rule]) -> None:
    findings = guard.scan_file(tmp_path / "absent.txt", rules)
    assert labels(findings) == {"fichier illisible"}


def test_commit_message_skips_git_comments_and_verbose_diff(
    tmp_path: Path, rules: list[guard.Rule]
) -> None:
    message = write(
        tmp_path,
        "COMMIT_EDITMSG",
        f"docs: add notes\n# Author: Zélie Quorvant\n{guard.SCISSORS}\n+Projet Zorglub\n",
    )
    assert guard.scan_file(message, rules, commit_msg=True) == []
    assert labels(guard.scan_file(message, rules)) == NAME | {"privacy.sensitive_terms[0]"}


def test_commit_message_with_personal_data_is_refused(tmp_path: Path, profile_file: Path) -> None:
    message = write(tmp_path, "COMMIT_EDITMSG", "feat: add the Projet Zorglub page\n")
    assert guard.main(["--profile", str(profile_file), "--commit-msg", str(message)]) == 1


def test_main_blocks_without_echoing_the_data(
    tmp_path: Path, profile_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    leaked = write(tmp_path, "doc.md", "Projet Zorglub, mené par Zélie.\n")
    clean = write(tmp_path, "ok.md", "Rien de personnel ici.\n")
    code = guard.main(["--profile", str(profile_file), str(leaked), str(clean)])
    error = capsys.readouterr().err
    assert code == 1
    assert "doc.md:1" in error
    assert "privacy.sensitive_terms[0]" in error
    assert "Zorglub" not in error
    assert "Zélie" not in error
    assert "ok.md" not in error


def test_main_accepts_clean_files(tmp_path: Path, profile_file: Path) -> None:
    clean = write(tmp_path, "ok.md", "Rien de personnel ici.\n")
    assert guard.main(["--profile", str(profile_file), str(clean)]) == 0


def test_main_without_profile_has_nothing_to_protect(tmp_path: Path) -> None:
    anything = write(tmp_path, "doc.md", "Zélie Quorvant\n")
    assert guard.main(["--profile", str(tmp_path / "absent.yaml"), str(anything)]) == 0


@pytest.mark.parametrize("content", ["identity: [\n", "- une liste\n", "identity: [a, b]\n"])
def test_main_refuses_an_unusable_profile(
    tmp_path: Path, content: str, capsys: pytest.CaptureFixture[str]
) -> None:
    profile = write(tmp_path, "profile.yaml", content)
    assert guard.main(["--profile", str(profile)]) == 1
    assert "contrôle impossible" in capsys.readouterr().err
