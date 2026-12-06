"""Boucle principale du service."""

import asyncio

import pytest

from stagepilot import service


def test_serve_returns_once_stop_is_requested() -> None:
    async def scenario() -> None:
        stop = asyncio.Event()
        task = asyncio.create_task(service.serve(stop))
        await asyncio.sleep(0.01)
        assert not task.done()
        stop.set()
        await asyncio.wait_for(task, timeout=1)

    asyncio.run(scenario())


def test_run_until_stopped_runs_the_service(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[bool] = []

    async def fake_serve(stop: asyncio.Event) -> None:
        calls.append(stop.is_set())

    monkeypatch.setattr(service, "serve", fake_serve)
    service.run_until_stopped()
    assert calls == [False]
