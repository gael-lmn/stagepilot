"""Réglages techniques, lus dans les variables d'environnement et le fichier ``.env``.

Toutes les variables portent le préfixe ``STAGEPILOT_`` : une variable homonyme définie ailleurs
sur la machine (un ``DRY_RUN`` générique, une clé ``ANTHROPIC_API_KEY`` utilisée par un autre
outil et facturée sur un autre budget) ne peut pas changer le comportement de StagePilot.

Les secrets sont des ``SecretStr`` : ils n'apparaissent ni dans ``repr()``, ni dans les journaux,
ni dans les exports JSON. Les réglages métier (critères, quotas, seuils) vivent dans la base de
données et se modifient depuis Telegram.
"""

from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "STAGEPILOT_"
DEFAULT_ENV_FILE = Path(".env")

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

# Identifiants attendus, regroupés par phase du plan de travail (affichés par « doctor »).
CREDENTIALS_BY_PHASE: dict[int, tuple[str, ...]] = {
    1: ("anthropic_api_key",),
    2: (
        "france_travail_client_id",
        "france_travail_client_secret",
        "adzuna_app_id",
        "adzuna_app_key",
    ),
    3: ("telegram_bot_token", "telegram_chat_id"),
}
# Même information indexée par champ : phase à partir de laquelle l'identifiant sert.
CREDENTIALS: dict[str, int] = {
    field: phase for phase, fields in CREDENTIALS_BY_PHASE.items() for field in fields
}


class Settings(BaseSettings):
    """Réglages techniques de StagePilot."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )

    # Mode simulation : aucun envoi réel tant que l'utilisateur ne l'a pas désactivé lui-même.
    # Une valeur illisible fait échouer le chargement au lieu de désactiver la protection.
    dry_run: bool = True
    data_dir: Path = Path("data")
    profile_path: Path = Path("config/profile.yaml")
    log_level: LogLevel = "INFO"

    anthropic_api_key: SecretStr | None = None
    france_travail_client_id: str | None = None
    france_travail_client_secret: SecretStr | None = None
    adzuna_app_id: str | None = None
    adzuna_app_key: SecretStr | None = None
    telegram_bot_token: SecretStr | None = None
    telegram_chat_id: int | None = None


def env_var_name(field_name: str) -> str:
    """Nom de la variable d'environnement qui alimente un champ de ``Settings``."""
    return f"{ENV_PREFIX}{field_name.upper()}"


def load_settings(env_file: Path = DEFAULT_ENV_FILE) -> Settings:
    """Charge les réglages. Lève ``pydantic.ValidationError`` si une valeur est invalide."""
    return Settings(_env_file=env_file)
