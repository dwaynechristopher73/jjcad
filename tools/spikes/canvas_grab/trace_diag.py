"""pytest plugin (session 4c diagnosis, not committed): a per-test trace of
the canvas: resizes, painted frames, the projection (where the origin and
a 100 mm X point land) at every ``at()`` call, mouse event and grab, and the
view-size staleness. The trace is written only for a test that fails."""

from __future__ import annotations

import os
import sys
import time

import pytest
from PySide6.QtCore import QEvent, QObject

LOG = os.environ.get("TRACE_DIAG_LOG", "trace_diag.log")
_trace: list[str] = []
_t0 = [time.perf_counter()]
_last_grab: list = []


def _blue(image) -> int:
    n = 0
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            c = image.pixelColor(x, y)
            n += c.blue() >= 120 and c.blue() > c.red() + 40 and c.green() > c.red()
    return n


def _note(canvas, what: str) -> None:
    sig = "-"
    scene = getattr(canvas, "scene", None)
    if scene is not None and scene.is_attached:
        try:
            sig = f"{scene.project(0, 0, 0)} {scene.project(100, 0, 0)} view {scene.size()}"
        except Exception as exc:  # noqa: BLE001
            sig = f"? {exc}"
    ratio = canvas.devicePixelRatioF()
    _trace.append(f"{(time.perf_counter() - _t0[0]) * 1000:8.1f} ms f{canvas.frame_count:<4} widget {round(canvas.width() * ratio)}x{round(canvas.height() * ratio)} proj {sig}: {what}")


class _Watch(QObject):
    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        canvas.frame_painted.connect(lambda: _note(canvas, "frame painted"))

    def eventFilter(self, obj, event):  # noqa: N802
        kind = event.type()
        if kind == QEvent.Type.Resize:
            _note(self.canvas, f"resize event {event.oldSize().toTuple()} -> {event.size().toTuple()}")
        elif kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            _note(self.canvas, f"{kind.name} at {event.position().toPoint().toTuple()}")
        return False


def _wrap_module(module) -> None:
    at = getattr(module, "at", None)
    if at is not None and not getattr(at, "_trace", False):
        def at_trace(canvas, session, x, y, _at=at):
            p = _at(canvas, session, x, y)
            _note(canvas, f"at({x:.2f}, {y:.2f}) -> {p.toTuple()}")
            return p
        at_trace._trace = True
        module.at = at_trace
    grab = getattr(module, "grab_canvas", None)
    if grab is not None and not getattr(grab, "_trace", False):
        def grab_trace(window, canvas, _grab=grab):
            _note(canvas, "grab")
            out = _grab(window, canvas)
            _last_grab[:] = [window, canvas, _grab, out[0]]
            return out
        grab_trace._trace = True
        module.grab_canvas = grab_trace


def pytest_runtest_setup(item):
    _trace.clear()
    _last_grab.clear()
    _t0[0] = time.perf_counter()
    for name, module in list(sys.modules.items()):
        if name.startswith("tests.ui") and module is not None:
            _wrap_module(module)


class _OverlayWatch(QObject):
    def __init__(self, overlay, canvas):
        super().__init__(overlay)
        self.overlay, self.canvas = overlay, canvas

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() in (QEvent.Type.Paint, QEvent.Type.Resize, QEvent.Type.Move):
            _note(self.canvas, f"overlay {event.type().name} geometry {self.overlay.geometry().getRect()} canvas at {self.canvas.mapTo(self.overlay.parentWidget(), self.canvas.rect().topLeft()).toTuple()}")
        return False


def pytest_runtest_call(item):
    canvas = item.funcargs.get("canvas") if hasattr(item, "funcargs") else None
    if canvas is not None:
        watch = _Watch(canvas)
        canvas.installEventFilter(watch)
        overlay = getattr(canvas.window(), "canvas_overlay", None)
        if overlay is not None:
            overlay.installEventFilter(_OverlayWatch(overlay, canvas))
        _note(canvas, "test body starts")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        if _last_grab:
            from PySide6.QtWidgets import QApplication

            window, canvas, grab, before = _last_grab
            try:
                end = time.perf_counter() + 0.5
                while time.perf_counter() < end:
                    QApplication.processEvents()
                    time.sleep(0.01)
                after = grab(window, canvas)[0]
                same = before.size() == after.size()
                diff = sum(1 for y in range(0, after.height(), 2) for x in range(0, after.width(), 2) if same and before.pixel(x, y) != after.pixel(x, y)) if same else -1
                _note(canvas, f"a grab 500 ms after the failure: {diff} of {(after.width() // 2) * (after.height() // 2)} sampled pixels differ from the test's last grab (blue {_blue(before)} then {_blue(after)})")
                before.save(LOG + f".{item.name}.last.png")
                after.save(LOG + f".{item.name}.later.png")
            except Exception as exc:  # noqa: BLE001
                _trace.append(f"regrab failed: {exc}")
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(f"===== {item.nodeid}\n" + "\n".join(_trace) + f"\n--- {str(call.excinfo.value)[:300]}\n")
