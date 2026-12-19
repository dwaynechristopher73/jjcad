"""PP77's plugin: whenever the event loop has not ticked for 150 ms, where each thread stands, by phase."""

import collections
import sys
import threading
import time
import pytest


def where(frame):
    out = []
    while frame is not None and len(out) < 3:
        f = frame.f_code.co_filename.replace("\\", "/")
        if "jjcad/" in f and "site-packages" not in f:
            out.append(f"{f.split('/')[-1]}:{frame.f_lineno} {frame.f_code.co_name}")
        frame = frame.f_back
    return " < ".join(out)


@pytest.fixture(autouse=True)
def _stalls(monkeypatch):
    from tests.ui.sketch import test_insert_large as module

    made, real = [], module.Ticks.__init__

    def init(self):
        real(self)
        made.append(self)

    monkeypatch.setattr(module.Ticks, "__init__", init)
    hits, on, main = collections.Counter(), [True], threading.main_thread().ident

    def watch():
        while on[0]:
            time.sleep(0.03)
            if made and time.perf_counter() - made[-1].last > 0.15:
                frames = sys._current_frames()
                names = {t.ident: t.name for t in threading.enumerate()}
                for ident, frame in frames.items():
                    if ident == threading.get_ident():
                        continue
                    at = where(frame)
                    if at:
                        hits[(made[-1].phase, "main" if ident == main else names.get(ident, "?"), at)] += 1

    t = threading.Thread(target=watch, name="watch")
    t.start()
    yield
    on[0] = False
    t.join()
    for (phase, who, at), n in hits.most_common(30):
        print(f"PP77 stall [{phase}] {who} x{n}: {at}")
