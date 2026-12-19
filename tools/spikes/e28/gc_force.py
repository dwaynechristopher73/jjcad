"""PP77's plugin: one full collection forced at the end of each read, on the reading thread (T) or the caller's (M); none else."""

import gc
import os
import sys
import threading
import pytest

where = os.environ.get("PP77_FORCE", "")
from PySide6.QtCore import QTimer  # noqa: E402


@pytest.fixture(autouse=True)
def _gc(monkeypatch):
    from jjcad.core.sketch import dxf, imported, svg

    real = imported.on_its_own_thread

    def collect(who):
        timers = sum(isinstance(o, QTimer) for o in gc.get_objects())
        n = gc.collect()
        left = sum(isinstance(o, QTimer) for o in gc.get_objects())
        sys.stderr.write(f"\n{who} on {threading.current_thread().name}: {n} unreachable, QTimers {timers} -> {left}\n")
        sys.stderr.flush()

    def forced(read, *args):
        def run(*a):
            try:
                return read(*a)
            finally:
                if where == "T":
                    collect("forced")

        out = real(run, *args)
        if where == "M":
            collect("forced")
        return out

    for module in (imported, svg, dxf):
        monkeypatch.setattr(module, "on_its_own_thread", forced)
    gc.disable()
    yield
