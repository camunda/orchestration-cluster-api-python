"""A stop request while a worker process is still starting is a normal shutdown.

Guards examples/multi_process_workers.py (synced into README.md): whichever point of the
startup the request lands on, the workers are closed and the script exits 0.
"""

from __future__ import annotations

import asyncio
import importlib.util
import multiprocessing
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path
from types import ModuleType

import pytest

from camunda_orchestration_sdk.runtime.job_worker import JobWorker

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "multi_process_workers.py"

# Nothing listens here: activation fails and backs off, which is all these tests need.
UNREACHABLE = "http://127.0.0.1:9/v2"

# Runs at interpreter startup, before the child has imported anything. The first child
# signals the whole process group, as a terminal (Ctrl+C) or a service manager (SIGTERM)
# does. Only once: a second Ctrl+C is a different request, to stop waiting.
SIGNAL_GROUP_FROM_STARTING_CHILD = """
import os, signal, sys
signal.signal(signal.SIGINT, signal.default_int_handler)
if "--multiprocessing-fork" in sys.orig_argv:
    try:
        os.mkdir(os.environ["TEST_SIGNAL_SENT"])
    except FileExistsError:
        pass
    else:
        os.killpg(os.getpgrp(), int(os.environ["TEST_STOP_SIGNAL"]))
"""


def _load_example() -> ModuleType:
    spec = importlib.util.spec_from_file_location("multi_process_workers", EXAMPLE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _semaphores_available() -> bool:
    """False in sandboxes that deny POSIX shared memory, where the script cannot run."""
    try:
        multiprocessing.get_context("spawn").Event()
    except PermissionError:
        return False
    return True


def test_stop_set_before_workers_start_closes_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CAMUNDA_REST_ADDRESS", UNREACHABLE)
    closed: list[JobWorker] = []
    aclose = JobWorker.aclose

    async def recording_aclose(self: JobWorker) -> None:
        await aclose(self)
        closed.append(self)

    monkeypatch.setattr(JobWorker, "aclose", recording_aclose)
    stop = threading.Event()  # same interface, without needing OS semaphores
    stop.set()

    asyncio.run(_load_example().run_workers(stop))

    assert closed


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX process groups")
@pytest.mark.skipif(not _semaphores_available(), reason="no OS semaphores here")
@pytest.mark.parametrize("stop_signal", [signal.SIGINT, signal.SIGTERM])
def test_group_signal_during_child_startup_exits_cleanly(
    tmp_path: Path, stop_signal: signal.Signals
) -> None:
    (tmp_path / "sitecustomize.py").write_text(SIGNAL_GROUP_FROM_STARTING_CHILD)
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            [str(tmp_path), *filter(None, [os.environ.get("PYTHONPATH")])]
        ),
        "CAMUNDA_REST_ADDRESS": UNREACHABLE,
        "WORKER_PROCESSES": "2",
        "TEST_SIGNAL_SENT": str(tmp_path / "signal-sent"),
        "TEST_STOP_SIGNAL": str(int(stop_signal)),
    }

    # The timeout is a safety net for a hung shutdown, not a correctness signal.
    result = subprocess.run(
        [sys.executable, str(EXAMPLE)],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        start_new_session=True,
    )

    assert (tmp_path / "signal-sent").exists(), "no child sent the stop signal"
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
