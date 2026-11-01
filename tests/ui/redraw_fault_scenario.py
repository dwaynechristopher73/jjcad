"""The Redraw fault's scenarios (fault session R1, 2026-11-01), run in their own process by
``tests/ui/test_redraw_fault.py`` because their failure is the process dying: pytest collects ``test_*.py`` only, so
this module runs only when named.

A closed window's scene, or a decoration of it, is still held by a Python reference (as a failed assertion's frame
held ``canvas.scene`` in S124) while a second window draws. The reference is dropped with the second window's GL
context current, which is where Qt's compositing left it in the reproduction; the second window must keep drawing its
box. Before the fix the dead scene's OCCT context died here and deleted its GL objects by name in the live window's
context, whose buffers of the same names vanished under its next draw: "Windows fatal exception: access violation" in
``render_frame``.
"""

from __future__ import annotations

import gc

import pytest
from PySide6.QtCore import Qt

from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, add_box, discard_changes, logical_point, require_scene
from tests.ui.sketch.conftest import settle
from tests.ui.test_viewer import _foreground_fraction, find_viewcube_pixel


def _close(window, qapp) -> None:
    discard_changes(window)  # the box made the document dirty: no unsaved-changes prompt
    assert window.close()
    qapp.processEvents()


def _second_window(qtbot, qapp):
    """A second window with a box, exposed, painted, and its canvas."""
    session = Session(global_registry)
    add_box(session)
    session.dirty = False
    second = MainWindow(session)
    qtbot.addWidget(second, before_close_func=discard_changes)
    second.show()
    qtbot.waitExposed(second)
    qapp.processEvents()
    activate(second, qtbot)
    canvas = require_scene(second)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    settle(qtbot, canvas, 3)
    return canvas


def _drop_under(canvas, holder: dict, qtbot) -> None:
    """Drop the dead scene's last reference with ``canvas``'s context current (the context the dead scene's objects
    get deleted under), then check the canvas still draws its box."""
    before = _foreground_fraction(canvas.grabFramebuffer())
    assert before > 0.05, f"the second window shows no box: foreground {before:.3f}"
    canvas.makeCurrent()
    holder.clear()
    gc.collect()
    canvas.doneCurrent()
    settle(qtbot, canvas, 3)
    after = _foreground_fraction(canvas.grabFramebuffer())
    assert after == pytest.approx(before, abs=0.02), f"the second window's picture changed from {before:.3f} to {after:.3f} foreground"


def test_a_scene_held_past_its_windows_close_leaves_the_next_window_drawing(window, canvas, session, qtbot, qapp):
    add_box(session)
    holder = {"scene": canvas.scene}  # the holder: a failed assertion's frame in S124
    canvas.scene.show_origin_planes()
    settle(qtbot, canvas, 2)
    _close(window, qapp)
    assert not holder["scene"].is_attached
    _drop_under(_second_window(qtbot, qapp), holder, qtbot)


def test_a_clicked_viewcube_held_past_its_windows_close_leaves_the_next_window_drawing(window, canvas, session, qtbot, qapp):
    """A ViewCube click starts OCCT's camera animation, which holds the view: the cube must drop it in its teardown
    (the reviewer's finding 1 on the fix, S128)."""
    add_box(session)
    cube = canvas.scene.decoration("viewcube")
    cube.set_duration(0.0)
    pixel = find_viewcube_pixel(canvas)
    assert pixel is not None, "ViewCube not detected in the top-right quarter"
    canvas.repaint()
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=logical_point(canvas, *pixel))
    holder = {"cube": cube}  # the holder: a test's frame keeping the decoration, as test_viewer's does
    qtbot.waitUntil(lambda: not holder["cube"].animating())
    settle(qtbot, canvas, 2)
    del cube
    _close(window, qapp)
    _drop_under(_second_window(qtbot, qapp), holder, qtbot)
