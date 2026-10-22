"""pytest plugin (session 4c diagnosis, not committed): log every moment the
canvas widget's size and the OCCT view's size disagree (the view takes the
new size only at the next paint): an ``at()`` call, a mouse event reaching
the canvas, a canvas grab; and each canvas resize with the frame count."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QEvent, QObject

LOG = os.environ.get("STALE_DIAG_LOG", "stale_diag.log")
_filters = []


def _write(text: str) -> None:
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{os.environ.get('PYTEST_CURRENT_TEST', '?').split(' ')[0]}: {text}\n")


def _stale(canvas):
    scene = getattr(canvas, "scene", None)
    if scene is None or not scene.is_attached:
        return None
    ratio = canvas.devicePixelRatioF()
    widget = (round(canvas.width() * ratio), round(canvas.height() * ratio))
    view = scene.size()
    return (widget, view) if widget != view else None


class _Watch(QObject):
    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas

    def eventFilter(self, obj, event):  # noqa: N802
        kind = event.type()
        if kind == QEvent.Type.Resize:
            _write(f"canvas resized to {self.canvas.width()}x{self.canvas.height()} at frame {self.canvas.frame_count}")
        elif kind in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            s = _stale(self.canvas)
            if s:
                _write(f"{kind.name} at {event.position().toPoint().toTuple()} while the view is stale: widget {s[0]}, view {s[1]} (frame {self.canvas.frame_count})")
        return False


def _wrap_module(module) -> None:
    at = getattr(module, "at", None)
    if at is not None and not getattr(at, "_diag", False):
        def at_diag(canvas, session, x, y, _at=at):
            s = _stale(canvas)
            if s:
                _write(f"at({x:.2f}, {y:.2f}) while the view is stale: widget {s[0]}, view {s[1]} (frame {canvas.frame_count})")
            return _at(canvas, session, x, y)
        at_diag._diag = True
        module.at = at_diag
    grab = getattr(module, "grab_canvas", None)
    if grab is not None and not getattr(grab, "_stale_diag", False):
        def grab_diag(window, canvas, _grab=grab):
            s = _stale(canvas)
            if s:
                _write(f"grab while the view is stale: widget {s[0]}, view {s[1]} (frame {canvas.frame_count})")
            return _grab(window, canvas)
        grab_diag._stale_diag = True
        module.grab_canvas = grab_diag


def pytest_runtest_setup(item):
    for name, module in list(sys.modules.items()):
        if name.startswith("tests.ui") and module is not None:
            _wrap_module(module)


def pytest_runtest_call(item):
    canvas = item.funcargs.get("canvas") if hasattr(item, "funcargs") else None
    if canvas is not None:
        watch = _Watch(canvas)
        canvas.installEventFilter(watch)
        _filters.append(watch)
