"""Fixtures communes : aucun test ne voit la configuration réelle de l'utilisateur."""

import os
from pathlib import Path

import pytest

from stagepilot.config.settings import ENV_PREFIX

REPO_ROOT = Path(__file__).resolve().parent.parent
FAKE_SECRET = "valeur-secrete-de-test"


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Retire les variables STAGEPILOT_* éventuellement définies sur la machine."""
    for name in list(os.environ):
        if name.upper().startswith(ENV_PREFIX):
            monkeypatch.delenv(name)


@pytest.fixture
def workdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dossier de travail vide : ni .env ni profil réel n'y sont visibles."""
    monkeypatch.chdir(tmp_path)
    return tmp_path
