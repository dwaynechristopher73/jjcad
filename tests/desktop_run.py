"""A test run and the desktop lock (item M-R25, decision 560 (f); the lock itself is ``tools/desktop_lock.py``, chunk 6 item B5).

``tests/conftest.py`` calls this from its hooks and holds none of it, so the gate at an item's base, which holds the
conftest whole (S284 (3)), still lets an item's tests run the item's own version of this module.

A run that will show windows (it collected a ``tests/ui`` test) holds the desktop lock until it ends, so a hands-on check or
a second run cannot share the screen with it. Across pytest-xdist's workers (``-n``) no UI test runs at all: they run one
at a time until stage C1, and eight workers would ask for one screen. Each worker collects for itself, so a worker that
collected one takes no lock (it would wait on another worker for half an hour) and the run's main process, which hears
what each worker collected before any test starts, ends the run with a sentence. A headless run across workers takes no
lock; a level of ``tools/gate.py`` that shows windows holds it round both its runs, and every process inside uses that one.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

DESKTOP_LOCK = Path(__file__).resolve().parents[1] / "tools" / "desktop_lock.py"
UI_TESTS = "tests/ui/"
REFUSED = 3  # the exit code of a run the desktop refused, as when the lock's wait gives up

_held: list = []


def is_worker(config) -> bool:
    """Whether this process is one of pytest-xdist's workers."""
    return hasattr(config, "workerinput")


def collected(session, is_ui_test: Callable[[Path], bool]) -> None:
    """The run's tests are known: one that will show windows takes the desktop lock, or uses the lock of the process that
    started it (``tools/gate.py full``)."""
    ui = sum(1 for item in session.items if is_ui_test(item.path))
    if not ui or session.config.option.collectonly or is_worker(session.config):
        return
    spec = importlib.util.spec_from_file_location("desktop_lock", DESKTOP_LOCK)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("desktop_lock", module)
    spec.loader.exec_module(module)
    lock = module.DesktopLock(f"pytest, {ui} UI test(s)")
    try:
        lock.acquire()
    except module.DesktopLockTimeout as exc:
        pytest.exit(str(exc), returncode=REFUSED)
    _held.append(lock)


def collected_by_worker(ids: Iterable[str]) -> None:
    """What one worker collected, heard by the run's main process before any test starts."""
    ui = sum(1 for test in ids if test.startswith(UI_TESTS))
    if ui:
        pytest.exit(
            f"{ui} UI test(s) in a run across workers: UI tests share one screen and run one at a time until stage C1 (item M-R25). "
            "Run tests/ui without -n, and the headless tests with --ignore=tests/ui.",
            returncode=REFUSED,
        )


def release() -> None:
    """The run has ended."""
    while _held:
        _held.pop().release()
