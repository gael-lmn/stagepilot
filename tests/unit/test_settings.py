"""Réglages : DRY_RUN activé par défaut, préfixe obligatoire, secrets jamais affichés."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from stagepilot.config.settings import CREDENTIALS, Settings, env_var_name, load_settings
from tests.conftest import FAKE_SECRET


@pytest.mark.usefixtures("workdir")
def test_dry_run_is_enabled_by_default() -> None:
    assert load_settings().dry_run is True


@pytest.mark.usefixtures("workdir")
def test_dry_run_can_only_be_disabled_explicitly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STAGEPILOT_DRY_RUN", "false")
    assert load_settings().dry_run is False


@pytest.mark.usefixtures("workdir")
def test_unprefixed_variables_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    # Une variable générique ou la clé d'un autre outil ne doit rien changer.
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_SECRET)
    settings = load_settings()
    assert settings.dry_run is True
    assert settings.anthropic_api_key is None


@pytest.mark.usefixtures("workdir")
def test_unreadable_dry_run_value_fails_instead_of_disabling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STAGEPILOT_DRY_RUN", "peut-etre")
    with pytest.raises(ValidationError):
        load_settings()


def test_values_are_read_from_env_file(workdir: Path) -> None:
    (workdir / ".env").write_text(
        "STAGEPILOT_TELEGRAM_CHAT_ID=123456\nSTAGEPILOT_LOG_LEVEL=DEBUG\n", encoding="utf-8"
    )
    settings = load_settings()
    assert settings.telegram_chat_id == 123456
    assert settings.log_level == "DEBUG"


def test_empty_values_count_as_missing(workdir: Path) -> None:
    (workdir / ".env").write_text(
        "STAGEPILOT_DRY_RUN=\nSTAGEPILOT_ANTHROPIC_API_KEY=\n", encoding="utf-8"
    )
    settings = load_settings()
    assert settings.dry_run is True
    assert settings.anthropic_api_key is None


@pytest.mark.usefixtures("workdir")
def test_secrets_are_never_rendered(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STAGEPILOT_ANTHROPIC_API_KEY", FAKE_SECRET)
    settings = load_settings()
    assert settings.anthropic_api_key is not None
    assert settings.anthropic_api_key.get_secret_value() == FAKE_SECRET
    for rendering in (repr(settings), str(settings), settings.model_dump_json()):
        assert FAKE_SECRET not in rendering


def test_credentials_are_settings_fields() -> None:
    assert set(CREDENTIALS) <= set(Settings.model_fields)


def test_env_var_name_uses_the_prefix() -> None:
    assert env_var_name("dry_run") == "STAGEPILOT_DRY_RUN"
