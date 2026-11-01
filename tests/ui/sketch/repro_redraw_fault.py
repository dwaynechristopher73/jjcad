"""The Redraw fault reproduced on this PC's NVIDIA renderer (session M4, 2026-11-01; STATUS.md, the Redraw fault's
stop rule). Not a test of the suite: pytest collects ``test_*.py`` only, so this module runs only when named, through
``tools/spikes/redraw_fault/repro_m4.py``, which runs the three tests in one process and reports the exit code.

``test_a_insert_in_sketch_left_failing`` and ``test_b_insert_on_plane_left_failing`` leave Insert DXF's dialog open
(OK made to do nothing by monkeypatch, as the stub run S1 of item X4 did) and fail; ``test_c_victim`` then dies at its
first paint with "Windows fatal exception: access violation" in ``Scene.render_frame`` (``V3d_View::Redraw``), exit
0xC0000005, every time so far (S1's run 3 of 3, this module 2 of 2). What ``test_b`` must hold: it is item X4's own
``test_insert_dxf_with_no_sketch_active...``, run with OK dead; a copy of its steps that fails by ``raise`` instead of
its last ``assert`` does not crash (nor with its first canvas grab added), and neither did one failed test of any kind
before the victim, nor two failed tests of Mirror's dialog and Create Sketch's plane pick. At the victim's start no
other ``Scene`` object is alive and, with every closed window deleted in the teardown, no other main window either;
``gc.collect()`` first changes nothing. The native cause is the fault session's: a dump of this process (WER
LocalDumps or ProcDump on three tests) read with cdb.

Rooted by fault session R1 (2026-11-01, S125): ``test_b``'s failing assertion kept ``canvas.scene`` in its frame
(pytest's rewritten ``@py_assert`` temporaries), so the closed window's ``Scene`` outlived ``Scene.release`` and died
at a garbage collection inside ``test_c``'s first paint, with the new window's GL context current; OCCT's context
destructor then deleted its GL objects by name in that context. ``Scene.release`` now destroys the OCCT objects under
the scene's own context, and ``tests/ui/test_redraw_fault.py`` holds the scenario; this module stays as the record.
"""

from __future__ import annotations

import pytest

from jjcad.plugins.sketch.insert_tools import InsertDxfDialog
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import BRACKET, answer_file_dialogs, open_dialog, retype, untick


@pytest.fixture
def dead_ok(monkeypatch):
    monkeypatch.setattr(InsertDxfDialog, "accept", lambda self: None)
    answer_file_dialogs(monkeypatch, BRACKET)


def test_a_insert_in_sketch_left_failing(window, canvas, session, qtbot, dead_ok):
    start_sketch_on_xy(qtbot, canvas, session)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    untick(qtbot, dialog.layers, "HOLES")
    retype(qtbot, dialog.x, "10")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    raise AssertionError("left failing with Insert DXF's dialog open in a sketch")


def test_b_insert_on_plane_left_failing(window, canvas, session, qtbot, monkeypatch, dead_ok):
    from tests.ui.sketch.test_insert_dxf import test_insert_dxf_with_no_sketch_active_takes_the_clicked_plane_and_one_sketch_per_layer_is_one_undo_step as real

    real(window, canvas, session, qtbot, monkeypatch)


def test_c_victim(window, canvas, session, qtbot):
    settle(qtbot, canvas, 3)
    session.run("file.open", str(BRACKET))
    settle(qtbot, canvas, 3)
