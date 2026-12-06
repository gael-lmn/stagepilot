"""Règles de refus de Claude Code : ses outils de fichiers n'atteignent pas les secrets.

Syntaxe des motifs (documentation de Claude Code, « Read and Edit ») : un nom de fichier nu
suit la sémantique de .gitignore et vaut à toute profondeur ; un motif qui commence par « ! »
retire des fichiers aux règles placées avant lui dans la même liste.
"""

import json

import pytest

from tests.conftest import REPO_ROOT

SETTINGS = REPO_ROOT / ".claude" / "settings.json"
# Mêmes motifs que la section « Secrets » et « Jetons » de .gitignore.
SECRET_PATTERNS = [".env", ".env.*", "token*.json", "credentials*.json", "client_secret*.json"]
TOOLS = ["Read", "Edit"]


def deny_rules() -> list[str]:
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    rules = settings["permissions"]["deny"]
    assert isinstance(rules, list)
    return [str(rule) for rule in rules]


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("pattern", SECRET_PATTERNS)
def test_secret_files_are_denied(tool: str, pattern: str) -> None:
    assert f"{tool}({pattern})" in deny_rules()


@pytest.mark.parametrize("tool", TOOLS)
def test_env_example_stays_reachable(tool: str) -> None:
    rules = deny_rules()
    # Une exception placée avant la règle qu'elle vise ne retire rien.
    assert rules.index(f"{tool}(!.env.example)") > rules.index(f"{tool}(.env.*)")


def test_no_allow_or_ask_rules_are_shared() -> None:
    """Les autorisations restent personnelles (.claude/settings.local.json, ignoré par Git)."""
    permissions = json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]
    assert set(permissions) == {"deny"}
