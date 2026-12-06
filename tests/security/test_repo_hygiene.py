"""Hygiène du dépôt public : les fichiers sensibles sont ignorés et jamais suivis par Git."""

import shutil
import subprocess

import pytest

from tests.conftest import REPO_ROOT

GIT = shutil.which("git")

pytestmark = pytest.mark.skipif(
    GIT is None or not (REPO_ROOT / ".git").exists(), reason="dépôt Git indisponible"
)

SENSITIVE_PATHS = [
    ".env",
    ".env.local",
    "config/profile.yaml",
    "config/target_companies.yaml",
    "data/stagepilot.db",
    "data/inbox/cv.pdf",
    "PROMPT_StagePilot.md",
    "token.json",
    "client_secret_123.json",
    # Réglages personnels de Claude Code : chemins absolus, donc nom d'utilisateur de la machine.
    ".claude/settings.local.json",
]
VERSIONED_FILES = [".env.example", "config/profile.example.yaml", ".claude/settings.json"]


def git(*args: str) -> subprocess.CompletedProcess[str]:
    assert GIT is not None
    return subprocess.run([GIT, *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False)


@pytest.mark.parametrize("path", SENSITIVE_PATHS)
def test_sensitive_paths_are_ignored(path: str) -> None:
    assert git("check-ignore", "--quiet", "--no-index", path).returncode == 0


@pytest.mark.parametrize("path", VERSIONED_FILES)
def test_shared_files_stay_versionable(path: str) -> None:
    assert git("check-ignore", "--quiet", "--no-index", path).returncode == 1


def test_no_ignored_file_is_tracked() -> None:
    """Un fichier ignoré mais ajouté de force (git add -f) serait publié malgré tout."""
    result = git("ls-files", "--cached", "--ignored", "--exclude-standard")
    assert result.returncode == 0
    assert result.stdout.splitlines() == []
