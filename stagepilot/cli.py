"""Interface en ligne de commande : ``stagepilot ...``."""

import contextlib
import logging
from typing import Annotated

import typer
from pydantic import ValidationError

from stagepilot import __version__, doctor, service
from stagepilot.config.settings import Settings, load_settings

app = typer.Typer(
    name="stagepilot",
    help="StagePilot : assistant de recherche de stage. L'IA prépare, tu valides, le code exécute.",
    no_args_is_help=True,
    add_completion=False,
)


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"StagePilot {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_show_version,
            is_eager=True,
            help="Affiche la version et quitte.",
        ),
    ] = False,
) -> None:
    """StagePilot : assistant de recherche de stage."""


@app.command("doctor")
def doctor_command() -> None:
    """Vérifie l'installation et la configuration, sans jamais afficher de secret."""
    checks = doctor.run_checks()
    typer.echo(f"StagePilot {__version__} : diagnostic")
    for line in doctor.render(checks):
        typer.echo(line)
    if doctor.has_errors(checks):
        raise typer.Exit(code=1)


@app.command("run")
def run_command() -> None:
    """Démarre le service StagePilot (Ctrl+C pour l'arrêter)."""
    settings = _load_settings_or_exit()
    logging.basicConfig(
        level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s : %(message)s"
    )
    mode = "activé (aucun envoi réel)" if settings.dry_run else "DÉSACTIVÉ (envois réels)"
    typer.echo(f"StagePilot {__version__} démarré. DRY_RUN : {mode}.")
    typer.echo("Le bot et le planificateur arrivent en phase 3. Ctrl+C pour arrêter.")
    with contextlib.suppress(KeyboardInterrupt):
        service.run_until_stopped()
    typer.echo("StagePilot arrêté.")


def _load_settings_or_exit() -> Settings:
    try:
        return load_settings()
    except ValidationError as exc:
        typer.echo("Configuration invalide : lance « stagepilot doctor » pour le détail.", err=True)
        raise typer.Exit(code=1) from exc
