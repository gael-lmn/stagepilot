"""Diagnostic de l'installation."""

from pathlib import Path

import pytest

from stagepilot import doctor
from stagepilot.doctor import Check, Status


def find(checks: list[Check], label_prefix: str) -> Check:
    return next(check for check in checks if check.label.startswith(label_prefix))


@pytest.mark.usefixtures("workdir")
def test_fresh_install_has_no_error() -> None:
    checks = doctor.run_checks()
    assert not doctor.has_errors(checks)
    assert find(checks, "Fichier .env").status is Status.INFO
    assert find(checks, "Profil").status is Status.WARNING
    assert find(checks, "Données").status is Status.INFO


@pytest.mark.usefixtures("workdir")
def test_disabled_dry_run_is_flagged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STAGEPILOT_DRY_RUN", "false")
    check = find(doctor.run_checks(), "Mode DRY_RUN")
    assert check.status is Status.WARNING
    assert "DÉSACTIVÉ" in check.detail


def test_valid_profile_is_accepted(workdir: Path) -> None:
    (workdir / "config").mkdir()
    (workdir / "config" / "profile.yaml").write_text("identity: {}\n", encoding="utf-8")
    assert find(doctor.run_checks(), "Profil").status is Status.OK


def test_unreadable_profile_reports_the_line(workdir: Path) -> None:
    (workdir / "config").mkdir()
    (workdir / "config" / "profile.yaml").write_text("identity:\n  a: [\n", encoding="utf-8")
    check = find(doctor.run_checks(), "Profil")
    assert check.status is Status.ERROR
    assert "ligne" in check.detail


def test_profile_that_is_not_utf8_is_an_error(workdir: Path) -> None:
    (workdir / "config").mkdir()
    (workdir / "config" / "profile.yaml").write_bytes(b"identity: \xff\xfe\n")
    check = find(doctor.run_checks(), "Profil")
    assert check.status is Status.ERROR
    assert check.detail == "fichier illisible"


def test_profile_must_be_a_mapping(workdir: Path) -> None:
    (workdir / "config").mkdir()
    (workdir / "config" / "profile.yaml").write_text("- a\n- b\n", encoding="utf-8")
    assert find(doctor.run_checks(), "Profil").status is Status.ERROR


def test_data_directory_states(workdir: Path) -> None:
    (workdir / "data").write_text("", encoding="utf-8")
    assert find(doctor.run_checks(), "Données").status is Status.ERROR
    (workdir / "data").unlink()
    (workdir / "data").mkdir()
    assert find(doctor.run_checks(), "Données").status is Status.OK


@pytest.mark.usefixtures("workdir")
def test_old_python_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "MIN_PYTHON", (99, 0))
    assert find(doctor.run_checks(), "Python").status is Status.ERROR


def test_render_aligns_labels() -> None:
    lines = doctor.render([Check(Status.OK, "Court", "a"), Check(Status.ERROR, "Plus long", "b")])
    assert lines == ["[OK]     Court      a", "[ERREUR] Plus long  b"]
