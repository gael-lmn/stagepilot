"""Fichiers d'exemple versionnés : cohérents avec le code et sans donnée réelle."""

from typing import Any

import yaml

from stagepilot.config.settings import CREDENTIALS, Settings, env_var_name
from tests.conftest import REPO_ROOT


def read_env_example() -> dict[str, str]:
    values = {}
    for raw in (REPO_ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            key, _, value = line.partition("=")
            values[key] = value
    return values


def read_example_profile() -> dict[str, Any]:
    text = (REPO_ROOT / "config" / "profile.example.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    assert isinstance(data, dict)
    return data


def test_env_example_documents_every_setting() -> None:
    expected = {env_var_name(field) for field in Settings.model_fields}
    assert set(read_env_example()) == expected


def test_env_example_keeps_dry_run_on_and_secrets_empty() -> None:
    values = read_env_example()
    assert values["STAGEPILOT_DRY_RUN"] == "true"
    for field in CREDENTIALS:
        assert values[env_var_name(field)] == ""


def test_example_profile_has_exactly_one_active_search_profile() -> None:
    profiles = read_example_profile()["search_profiles"]
    assert sum(1 for profile in profiles if profile["active"]) == 1


def test_example_profile_includes_a_disabled_5a_template() -> None:
    profiles = read_example_profile()["search_profiles"]
    assert any(profile["level"] == "5A" and not profile["active"] for profile in profiles)


def test_example_profile_uses_a_reserved_example_domain() -> None:
    email = read_example_profile()["identity"]["email"]
    assert email.endswith("@example.com")
