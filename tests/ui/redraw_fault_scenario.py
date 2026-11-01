"""The Redraw fault's scenario (fault session R1, 2026-11-01), run in its own process by
``tests/ui/test_redraw_fault.py`` because its failure is the process dying: pytest collects ``test_*.py`` only, so this
module runs only when named.

A closed window's scene is still held by a Python reference (as a failed assertion's frame held ``canvas.scene`` in
S124) while a second window draws. The reference is dropped with the second window's GL context current, which is
where Qt's compositing left it in the reproduction; the second window must keep drawing its box. Before the fix the
dead scene's OCCT context died here and deleted its GL objects by name in the live window's context, whose buffers of
the same names vanished under its next draw: "Windows fatal exception: access violation" in ``render_frame``.
"""

from __future__ import annotations

import gc

import pytest
from PySide6.QtWidgets import QApplication

from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from tests.ui.conftest import activate, add_box, discard_changes, require_scene
from tests.ui.sketch.conftest import settle
from tests.ui.test_viewer import _foreground_fraction


def test_a_scene_held_past_its_windows_close_leaves_the_next_window_drawing(window, canvas, session, qtbot, qapp):
    add_box(session)
    scene = canvas.scene  # the holder: a failed assertion's frame in S124
    scene.show_origin_planes()
    settle(qtbot, canvas, 2)
    discard_changes(window)  # the box made the document dirty: no unsaved-changes prompt
    assert window.close()
    qapp.processEvents()
    assert not scene.is_attached

    second_session = Session(global_registry)
    add_box(second_session)
    second_session.dirty = False
    second = MainWindow(second_session)
    qtbot.addWidget(second, before_close_func=discard_changes)
    second.show()
    qtbot.waitExposed(second)
    qapp.processEvents()
    activate(second, qtbot)
    canvas2 = require_scene(second)
    qtbot.waitUntil(lambda: canvas2.scene.size() != (0, 0))
    settle(qtbot, canvas2, 3)
    before = _foreground_fraction(canvas2.grabFramebuffer())
    assert before > 0.05, f"the second window shows no box: foreground {before:.3f}"

    canvas2.makeCurrent()  # the context the dead scene's objects get deleted under
    del scene
    gc.collect()
    canvas2.doneCurrent()
    settle(qtbot, canvas2, 3)
    after = _foreground_fraction(canvas2.grabFramebuffer())
    assert after == pytest.approx(before, abs=0.02), f"the second window's picture changed from {before:.3f} to {after:.3f} foreground"
    QApplication.processEvents()
