"""pytest plugin (session 4c diagnosis, not committed): wrap each test module's
``grab_canvas`` so every grab is compared with a second grab taken after
500 ms more of painting. A grab whose sketch-blue pixel count differs from
the later one is logged with the frame counts, so a failing pixel check can
be told apart: the geometry there later (a grab taken too early) or never
there (the app did not redisplay)."""

from __future__ import annotations

import os
import time

LOG = os.environ.get("GRAB_DIAG_LOG", "grab_diag.log")


def _blue(image) -> int:
    n = 0
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            c = image.pixelColor(x, y)
            r, g, b = c.red(), c.green(), c.blue()
            n += b >= 120 and b > r + 40 and g > r
    return n


def _wrap(module) -> None:
    original = getattr(module, "grab_canvas", None)
    if original is None or getattr(original, "_diag", False):
        return
    from PySide6.QtWidgets import QApplication

    def grab_canvas(window, canvas):
        frames0 = canvas.frame_count
        image, ratio = original(window, canvas)
        frames1 = canvas.frame_count
        first = _blue(image)
        end = time.perf_counter() + 0.5
        while time.perf_counter() < end:
            QApplication.processEvents()
            time.sleep(0.01)
        later, _r = original(window, canvas)
        second = _blue(later)
        frames2 = canvas.frame_count
        if abs(first - second) > max(20, 0.1 * max(first, second)):
            with open(LOG, "a", encoding="utf-8") as fh:
                fh.write(f"{os.environ.get('PYTEST_CURRENT_TEST', '?')}: blue {first} then {second} after 500 ms; "
                         f"frames {frames0} at the call, {frames1} after the grab, {frames2} after the wait\n")
        return image, ratio

    grab_canvas._diag = True
    module.grab_canvas = grab_canvas


def pytest_runtest_setup(item):
    import sys

    for name, module in list(sys.modules.items()):
        if name.startswith("tests.ui") and module is not None:
            _wrap(module)
