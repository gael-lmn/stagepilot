"""Interface en ligne de commande."""

import runpy
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from stagepilot import __version__, service
from stagepilot.cli import app
from tests.conftest import FAKE_SECRET

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_python_m_entry_point(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["stagepilot", "--version"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("stagepilot", run_name="__main__")
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


@pytest.mark.usefixtures("workdir")
def test_doctor_on_a_fresh_install() -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "activé : aucun envoi réel" in result.output
    assert "STAGEPILOT_ANTHROPIC_API_KEY" in result.output
    assert "manquant" in result.output


def test_doctor_never_prints_secret_values(workdir: Path) -> None:
    (workdir / ".env").write_text(f"STAGEPILOT_ANTHROPIC_API_KEY={FAKE_SECRET}\n", encoding="utf-8")
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert FAKE_SECRET not in result.output
    assert "défini" in result.output


def test_doctor_reports_invalid_values_without_echoing_them(workdir: Path) -> None:
    (workdir / ".env").write_text("STAGEPILOT_DRY_RUN=peut-etre\n", encoding="utf-8")
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "STAGEPILOT_DRY_RUN" in result.output
    assert "peut-etre" not in result.output


@pytest.mark.usefixtures("workdir")
def test_run_starts_and_stops_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "run_until_stopped", lambda: None)
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 0
    assert "DRY_RUN : activé" in result.output
    assert "arrêté" in result.output


@pytest.mark.usefixtures("workdir")
def test_run_stops_cleanly_on_ctrl_c(monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupt() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(service, "run_until_stopped", interrupt)
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 0
    assert "arrêté" in result.output


def test_run_refuses_an_invalid_configuration(workdir: Path) -> None:
    (workdir / ".env").write_text("STAGEPILOT_DRY_RUN=peut-etre\n", encoding="utf-8")
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 1
