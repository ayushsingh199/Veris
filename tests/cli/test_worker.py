"""Tests for `veris worker`."""

from __future__ import annotations

import argparse
import asyncio
import signal
from typing import Any

import pytest

from veris.cli import worker


async def test_run_worker_starts_a_worker_and_stops_on_signal_handler(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`_run_worker` wires signal handlers that call `worker.stop()`."""
    registered: dict[int, Any] = {}

    class _FakeLoop:
        def add_signal_handler(self, sig: int, callback: Any) -> None:
            registered[sig] = callback

    monkeypatch.setattr(asyncio, "get_running_loop", lambda: _FakeLoop())

    stopped = {"value": False}

    class _FakeWorker:
        def __init__(self, queue: object, runner: object) -> None:
            pass

        def stop(self) -> None:
            stopped["value"] = True

        async def run_forever(self) -> None:
            # Simulate a signal firing mid-run by invoking the registered handler.
            for callback in registered.values():
                callback()

    monkeypatch.setattr(worker, "Worker", _FakeWorker)

    await worker._run_worker()

    assert signal.SIGINT in registered
    assert signal.SIGTERM in registered
    assert stopped["value"] is True


def test_run_returns_zero_after_the_worker_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    """run() blocks on `_run_worker` and always returns 0 for a graceful stop."""
    monkeypatch.setattr(asyncio, "run", lambda coro: coro.close())
    assert worker.run(argparse.Namespace()) == 0
