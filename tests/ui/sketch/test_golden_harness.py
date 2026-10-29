"""The golden harness itself (Phase 2 chunk 6 item T2, ``tests/ui/golden.py``), in a temporary folder so no approved
golden is touched: a view with no golden is NEW-VIEW with its candidate written, the same view passes once its
candidate is promoted, and a changed view fails with its before, after and diff images. Not a golden test itself
(no ``golden`` marker), so it runs on every machine, the runner included: both pictures come from one window."""

from __future__ import annotations

import pytest

from tests.ui.golden import check_golden, tool

from .conftest import settle, start_sketch_on_xy


def test_new_view_then_promoted_then_a_changed_canvas_fails_with_before_after_and_diff(window, canvas, session, qtbot, tmp_path):
    screen, pending = tmp_path / "screen", tmp_path / "golden_pending"
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-20.0, -10.0), 8.0)
    ed.commit("Harness geometry")
    settle(qtbot, canvas, 3)
    with pytest.raises(pytest.skip.Exception, match="NEW-VIEW harness_selftest: no approved golden"):
        check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    assert (pending / "harness_selftest" / "after.png").is_file()
    assert tool.promote(["harness_selftest"], False, pending, screen) == ["harness_selftest"]
    result = check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    assert result.ok and result.differing == 0, result.figures()
    ed.sketch.add_line((5.0, -20.0), (30.0, 15.0))  # one more entity on the canvas
    ed.commit("Harness change")
    settle(qtbot, canvas, 3)
    with pytest.raises(pytest.fail.Exception, match="golden harness_selftest differs"):
        check_golden(canvas, qtbot, "harness_selftest", screen=screen, pending=pending)
    folder = pending / "harness_selftest"
    assert {p.name for p in folder.iterdir()} == {"before.png", "after.png", "diff.png", "info.json"}
