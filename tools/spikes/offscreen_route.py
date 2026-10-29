"""Decision 109's measurement (Phase 2 chunk 6 item T2's spike): the offscreen route on a sample of window tests.

A pytest plugin, on only with ``OFFSCREEN_ROUTE=1``: the main window is never shown on the desktop (Qt's
``WA_DontShowOnScreen``), so nothing exposes it; the wait for its exposure and its activation are skipped; a frame
is painted by rendering the canvas into its framebuffer (``QOpenGLWidget.grabFramebuffer``, which runs ``paintGL``)
instead of waiting for the screen; and every screen grab of the canvas (``grab_canvas``) becomes the golden capture
(``tests.ui.golden.capture``: the framebuffer with the overlay and widgets above it). Nothing in the app changes.

    $env:PYTHONPATH = "tools\\spikes"; $env:OFFSCREEN_ROUTE = "1"
    python -m pytest -p offscreen_route <the sample's node ids>

Its figures (how many of the sample pass, serially and in parallel processes) go to the planner chat; the five spike
views offscreen could not be compared with the on-screen captures by the golden rule, because the hidden window's
canvas came out 440 x 454 against 440 x 423 on screen (S36). Migrating the window tests is a later decision
(decision 109).
"""

from __future__ import annotations

import contextlib
import os

import pytest

ON = os.environ.get("OFFSCREEN_ROUTE") == "1"


def _settle(qtbot, canvas, frames: int = 2) -> None:
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    for _ in range(frames):
        app.processEvents()
        canvas.grabFramebuffer()  # paints a frame into the framebuffer: frame_count moves, frame_painted fires
    app.processEvents()


def _grab_canvas(window, canvas):
    from tests.ui.golden import capture

    return capture(canvas), canvas.devicePixelRatioF()


@contextlib.contextmanager
def _no_wait(*_args, **_kwargs):
    yield


def pytest_configure(config):
    if not ON:
        return
    from PySide6.QtCore import Qt
    from pytestqt.qtbot import QtBot

    from jjcad.ui.main_window import MainWindow

    show = MainWindow.show

    def hidden_show(self):
        self.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        show(self)

    MainWindow.show = hidden_show
    QtBot.waitExposed = lambda self, widget, timeout=5000: _no_wait()
    QtBot.waitActive = lambda self, widget, timeout=5000: _no_wait()


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    if not ON:
        return
    import sys

    for name in ("tests.ui.conftest", "tests.ui.sketch.conftest", "tests.ui.golden", item.module.__name__):
        module = sys.modules.get(name)
        if module is None:
            continue
        if hasattr(module, "activate"):
            module.activate = lambda window, qtbot: None
        if hasattr(module, "settle"):
            module.settle = _settle
        if hasattr(module, "grab_canvas"):
            module.grab_canvas = _grab_canvas
    for module in list(sys.modules.values()):  # helpers imported by name into other test modules
        if getattr(module, "__name__", "").startswith("tests.ui.sketch.test_"):
            if hasattr(module, "settle"):
                module.settle = _settle
            if hasattr(module, "grab_canvas"):
                module.grab_canvas = _grab_canvas
