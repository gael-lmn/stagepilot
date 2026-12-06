"""StagePilot : assistant personnel de recherche de stage.

Principe directeur : l'IA prépare, l'utilisateur valide, du code déterministe exécute.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("stagepilot")
except PackageNotFoundError:  # pragma: no cover - exécution depuis les sources, sans installation
    __version__ = "0.0.0+inconnue"
