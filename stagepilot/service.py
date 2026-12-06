"""Boucle principale du service : tourne jusqu'à une demande d'arrêt (Ctrl+C, SIGTERM).

Le bot Telegram et le planificateur s'y brancheront en phase 3. Rester en vie sans rien faire
évite qu'un conteneur en ``restart: unless-stopped`` redémarre en boucle.
"""

import asyncio
import contextlib
import logging
import signal

logger = logging.getLogger(__name__)


async def serve(stop: asyncio.Event) -> None:
    """Fait tourner le service jusqu'à ce que ``stop`` soit déclenché."""
    logger.info("Service démarré")
    await stop.wait()
    logger.info("Service arrêté")


async def _main() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        # Windows ne permet pas ces gestionnaires : Ctrl+C y lève KeyboardInterrupt.
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(signum, stop.set)
    await serve(stop)


def run_until_stopped() -> None:
    """Point d'entrée synchrone du service."""
    asyncio.run(_main())
