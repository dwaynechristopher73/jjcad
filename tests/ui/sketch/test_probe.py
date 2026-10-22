"""The hands-on probe (``jjcad.ui.handson_probe``) lists the sketch
rectangles the check script clicks on: entity points, the green check
mark, the Sketch tab buttons, Finish Sketch, the Browser's sketch rows, the
timeline markers and the origin-plane squares."""

from __future__ import annotations

import json

from PySide6.QtCore import Qt

from jjcad.ui.handson_probe import HandsOnProbe
from tests.ui.sketch.conftest import at, click, draw_lines, editor, key, settle, start_sketch_on_xy


def test_probe_lists_sketch_rectangles(window, canvas, session, qtbot, tmp_path):
    path = tmp_path / "rects.json"
    probe = HandsOnProbe(window, path)
    data = probe.snapshot()
    assert "sketch.create" in data["toolbar"]["buttons"] and data["toolbar"]["tab"] == "solid" and data["sketch"] is None
    assert data["origin_planes"] is None
    session.invoke("sketch.create")
    settle(qtbot, canvas)
    data = probe.snapshot()
    assert set(data["origin_planes"]) == {"XY", "XZ", "YZ"}
    start_sketch_on_xy(qtbot, canvas, session)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -40, -10))
    click(qtbot, canvas, at(canvas, session, -10, 5))
    data = probe.snapshot()
    sketch = data["sketch"]
    assert sketch["name"] == "Sketch1" and sketch["tool"] == "line"
    assert set(sketch["entities"]) == {"L1"} and set(sketch["entities"]["L1"]["points"]) == {"start", "end", "mid"}
    start_global = canvas.mapToGlobal(at(canvas, session, -40, -10))
    assert abs(sketch["entities"]["L1"]["points"]["start"][0] - start_global.x()) <= 1
    assert sketch["check"] is not None and len(sketch["check"]) == 4  # the green check at the chain's current end
    assert data["toolbar"]["tab"] == "sketch" and data["toolbar"]["finish"] is not None
    assert {"sketch.line", "sketch.rectangle", "sketch.circle", "sketch.constraint.horizontal_vertical", "sketch.constraint.fix"} <= set(data["toolbar"]["buttons"])
    assert set(sketch["free_endpoints"]) == {"L1.start", "L1.end"}
    key(qtbot, window, Qt.Key.Key_Escape)
    data = probe.snapshot()
    assert data["sketch"]["tool"] == "" and data["sketch"]["check"] is None
    assert data["browser_sketches"] and "Sketch1" in data["browser_sketches"]
    assert "Sketch1" in data["timeline_markers"]
    probe.write()
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["sketch"]["name"] == "Sketch1" and written["status_labels"]["sketch"] is not None
    draw_lines(qtbot, canvas, session, [(10, 0), (30, 0)], window=window)
    assert len(probe.snapshot()["sketch"]["entities"]) == 2 and editor(session).report.dof == 7  # the second line is horizontal (inferred)
    # chunk 2: badge rectangles, the selection text, the palette's controls
    data = probe.snapshot()
    kid = next(c.id for c in editor(session).sketch.constraints.values() if c.type == "horizontal")
    assert kid in data["sketch"]["badges"] and len(data["sketch"]["badges"][kid][0]) == 4
    click(qtbot, canvas, at(canvas, session, 20, 0))
    data = probe.snapshot()
    assert data["sketch"]["selection"] == ["L2"] and data["sketch"]["selection_text"] == "1 line selected" and data["sketch"]["profiles"] == 0
    # chunk 3: dimension text rectangles (screen coordinates)
    assert data["sketch"]["dimensions"] == {}
    editor(session).add_dimension("distance", ["L2.start", "L2.end"], text_offset=(0.0, 6.0))
    settle(qtbot, canvas)
    rect = probe.snapshot()["sketch"]["dimensions"]["d1"]
    assert len(rect) == 4 and rect[2] > 10 and rect[3] > 10
    text_global = canvas.mapToGlobal(window.canvas_overlay.painter("sketch").dimension_boxes["d1"].center().toPoint())
    assert rect[0] <= text_global.x() <= rect[0] + rect[2] and rect[1] <= text_global.y() <= rect[1] + rect[3]
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    palette = probe.snapshot()["palette"]
    assert palette is not None and palette["linetype_value"] == "normal" and palette["look_at"] is not None
    assert {"show_profile", "show_constraints", "grid", "auto_look_at_sketch"} <= set(palette["boxes"]) and palette["checked"]["grid"] is True
    # chunk 4: the dropdown arrows, the docks (the command line hidden by default), the sketch origin, the constraint types
    data = probe.snapshot()
    assert {"sketch.rectangle", "sketch.circle", "sketch.arc"} <= set(data["toolbar"]["arrows"]) and "sketch.line" not in data["toolbar"]["arrows"]
    assert data["command_line"] is None and data["docks"]["command_line"] is None and data["docks"]["timeline"] is not None
    assert "view.layout_menu" in data["app_bar"] and data["popup_menu"] is None and data["text_dialog"] is None
    origin = canvas.mapToGlobal(at(canvas, session, 0, 0))
    assert abs(data["sketch"]["origin"][0] - origin.x()) <= 1 and data["sketch"]["x100"][0] > data["sketch"]["origin"][0]
    assert kid in data["sketch"]["constraint_types"] and data["sketch"]["constraint_types"][kid] == "horizontal"
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    qtbot.waitUntil(lambda: not window.dock_visible("sketch_palette"))
    assert probe.snapshot()["palette"] is None
