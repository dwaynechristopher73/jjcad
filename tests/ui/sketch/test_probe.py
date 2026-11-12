"""The hands-on probe (``jjcad.ui.handson_probe``) lists the sketch
rectangles the check script clicks on: entity points, the green check
mark, the Sketch tab buttons, Finish Sketch, the Browser's sketch rows, the
timeline markers and the origin-plane squares."""

from __future__ import annotations

import json

from PySide6.QtCore import QPoint, Qt

from jjcad.ui.handson_probe import HandsOnProbe
from tests.ui.sketch.conftest import at, click, draw_lines, editor, grab_canvas, key, move_to, settle, start_sketch_on_xy


def test_probe_gives_no_rectangle_for_a_palette_box_its_dock_cuts(window, canvas, session, qtbot, tmp_path):
    """A palette check box only partly in view, cut by the palette's scroll area, is listed without a rectangle, as
    one scrolled out of view is: its whole rectangle reached under the dock below, and a script read its tick off pixels
    that were not the box's (p2c2 step 9 in chunk 6b item N22's whole run: 'seen unknown'). A box whole in view keeps
    its rectangle."""
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    palette = window.regions["sketch_palette"]
    window.resizeDocks([window.docks["sketch_palette"]], [190], Qt.Orientation.Vertical)  # short enough to scroll on any screen
    settle(qtbot, canvas, 3)
    bar = palette.scroll.verticalScrollBar()
    assert bar.maximum() > 0, "the shortened palette scrolls"

    def cut() -> list[str]:
        return [key for key, box in palette.boxes.items() if not box.visibleRegion().isEmpty() and box.visibleRegion().boundingRect() != box.rect()]

    for value in range(0, bar.maximum() + 1, 3):
        bar.setValue(value)
        settle(qtbot, canvas)
        if cut():
            break
    partly = cut()
    assert partly, "a scroll position cuts one of the palette's boxes"
    boxes = HandsOnProbe(window, tmp_path / "rects.json").snapshot()["palette"]["boxes"]
    assert all(boxes[key] is None for key in partly), f"a box only partly in view has no rectangle: {[(key, boxes[key]) for key in partly]}"
    whole = [key for key, box in palette.boxes.items() if box.visibleRegion().boundingRect() == box.rect()]
    assert whole and all(boxes[key] is not None and len(boxes[key]) == 4 for key in whole), "a box whole in view keeps its rectangle"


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
    assert data["sketch"]["selection"] == ["L2"] and data["sketch"]["selection_text"] == "1 Sketch Line selected" and data["sketch"]["profiles"] == 0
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
    # chunk 4, as chunk 6b item N22 left it: each panel's name (the button that opens its drop-down) and where each
    # command's entry is, a family's variant inside its group; the docks (the command line hidden by default), the sketch
    # origin, the constraint types
    data = probe.snapshot()
    names = data["toolbar"]["panel_menus"]
    assert set(names) == {"sketch.create", "sketch.modify", "sketch.constraints", "sketch.insert", "sketch.select"} and all(len(r) == 4 and r[2] > 0 for r in names.values())
    where = data["toolbar"]["menu_of"]
    assert where["sketch.line"] == {"panel": "sketch.create", "group": None} and where["sketch.arc.tangent"] == {"panel": "sketch.create", "group": "group:sketch.arc"}
    assert where["sketch.break"] == {"panel": "sketch.modify", "group": None} and where["sketch.insert_svg"]["panel"] == "sketch.insert"
    assert "sketch.arc" not in data["toolbar"]["buttons"] and "arrows" not in data["toolbar"] and "scroll_bar" not in data["toolbar"]
    assert data["command_line"] is None and data["docks"]["command_line"] is None and data["docks"]["timeline"] is not None
    assert "view.layout_menu" in data["app_bar"] and data["popup_menu"] is None and data["text_dialog"] is None
    origin = canvas.mapToGlobal(at(canvas, session, 0, 0))
    assert abs(data["sketch"]["origin"][0] - origin.x()) <= 1 and data["sketch"]["x100"][0] > data["sketch"]["origin"][0]
    assert kid in data["sketch"]["constraint_types"] and data["sketch"]["constraint_types"][kid] == "horizontal"
    session.invoke("sketch.finish")
    settle(qtbot, canvas)
    qtbot.waitUntil(lambda: not window.dock_visible("sketch_palette"))
    assert probe.snapshot()["palette"] is None


def test_probe_status_message_ends_at_the_selection_label(window, canvas, session, qtbot, tmp_path):
    """The probe's ``status_message`` is the status bar's message area: from the bar's left edge to the left edge
    of its leftmost permanent widget, the selection label (``status_labels["selection"]``, present from launch).
    p2c5's ``new_then_open`` views mask that rectangle as it comes (``Run.status_message_mask``, chunk 6 T3D), so a
    rectangle reaching past the label would hide the selection text from the comparison (T3D's review round 2)."""
    probe = HandsOnProbe(window, tmp_path / "rects.json")

    def ends_at_the_selection_label() -> None:
        data = probe.snapshot()
        bar, message, labels = data["status_bar"], data["status_message"], data["status_labels"]
        assert message[0] == bar[0] and message[1] == bar[1] and message[3] == bar[3]
        assert message[0] + message[2] == labels["selection"][0]
        assert all(message[0] + message[2] <= rect[0] for rect in labels.values() if rect)

    ends_at_the_selection_label()  # the solid workspace: selection (empty) and renderer labels
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-30, 0), (10, 0)], window=window)
    narrow = probe.snapshot()["status_message"][2]
    click(qtbot, canvas, at(canvas, session, -10, 0))
    qtbot.waitUntil(lambda: probe.snapshot()["sketch"]["selection_text"] == "1 Sketch Line selected")
    ends_at_the_selection_label()  # the sketch label added, the selection label widened by its text
    assert probe.snapshot()["status_message"][2] < narrow


def test_probe_lists_the_chunk_5_dialog_grips_manipulator_highlights_check_boxes_and_origin_cross(window, canvas, session, qtbot, tmp_path):
    """Chunk 5 item 11: where the ``p2c5`` script clicks and looks (the probe only says where; the verdicts are the
    screenshots'): a modify dialog's widgets and row labels, the running tool's grips, Trim's highlight piece,
    Move/Copy's manipulator, the sketch origin's cross and the pattern copies' check boxes."""
    from jjcad.plugins.sketch.move_tools import RING_PIXELS
    from tests.ui.sketch.test_sketch_chunk5_move import side_mids
    from tests.unit.sketch.conftest import rectangle

    probe = HandsOnProbe(window, tmp_path / "rects.json")
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rect = (-45.0, -12.0, 20.0, 15.0)
    rectangle(ed.sketch, *rect)  # L1 to L4
    ed.sketch.add_line((10.0, 10.0), (50.0, 10.0))  # L5
    ed.sketch.add_line((30.0, 0.0), (30.0, 20.0))  # L6, crossing L5 at (30, 10)
    ed.sketch.add_circle((-20.0, 30.0), 4.0)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    data = probe.snapshot()
    assert data["modify_dialog"] is None and data["sketch"]["grips"] == {} and data["sketch"]["highlights"] == [] and data["sketch"]["manipulator"] is None
    assert data["sketch"]["origin_cross"] is None and data["sketch"]["pattern_checks"] == {}
    # Trim: the highlight piece under the cursor (the piece of L5 right of its crossing with L6)
    key(qtbot, window, Qt.Key.Key_T)
    assert ed.tool_id == "trim"
    move_to(canvas, at(canvas, session, 40.0, 10.0))
    settle(qtbot, canvas, 3)
    highlights = probe.snapshot()["sketch"]["highlights"]
    piece = canvas.mapToGlobal(at(canvas, session, 40.0, 10.0))
    assert len(highlights) == 1 and highlights[0][0] <= piece.x() <= highlights[0][0] + highlights[0][2] and highlights[0][1] <= piece.y() <= highlights[0][1] + highlights[0][3], highlights
    key(qtbot, window, Qt.Key.Key_Escape)
    # Move/Copy: the dialog's widgets and row labels, the grips and the manipulator
    key(qtbot, window, Qt.Key.Key_M)
    assert ed.tool_id == "move"
    for m in side_mids(*rect):
        click(qtbot, canvas, at(canvas, session, *m))
    settle(qtbot, canvas, 3)
    data = probe.snapshot()
    dialog = data["modify_dialog"]
    assert dialog is not None and dialog["name"] == "move_dialog" and len(dialog["rect"]) == 4
    widgets = dialog["widgets"]
    assert widgets["move_objects"]["text"] == "4 selected" and widgets["move_objects"]["checked"] is True and widgets["move_type"]["text"] == "Free Move"
    assert widgets["move_dx"]["text"] == "0" and widgets["move_copy"]["checked"] is False and widgets["move_ok"]["kind"] == "QPushButton" and len(widgets["move_ok"]["rect"]) == 4
    assert {"Move Object", "Move Type", "Set Pivot", "X Distance", "Y Distance", "Angle", "Create Copy"} <= set(dialog["labels"])
    sketch = data["sketch"]
    assert set(sketch["grips"]) == {"x", "y", "ring"} and all(len(r) == 4 for r in sketch["grips"].values())
    hub = canvas.mapToGlobal(at(canvas, session, *ed.tool.hub()))
    man = sketch["manipulator"]
    assert man is not None and abs(man["hub"][0] - hub.x()) <= 1 and abs(man["hub"][1] - hub.y()) <= 1 and len(man["tips"]) == 2 and man["ring"] == RING_PIXELS
    x_grip = sketch["grips"]["x"]
    assert abs(man["tips"][0][0] - (x_grip[0] + x_grip[2] / 2)) <= 1.5  # the X tip is where the x grip is drawn
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    data = probe.snapshot()
    assert data["modify_dialog"] is None and data["sketch"]["grips"] == {} and data["sketch"]["manipulator"] is None
    # the sketch origin's cross while the origin is selected (P20)
    click(qtbot, canvas, at(canvas, session, 0.0, 0.0))
    settle(qtbot, canvas, 3)
    assert "origin" in ed.selection
    origin = canvas.mapToGlobal(at(canvas, session, 0.0, 0.0))
    cross = probe.snapshot()["sketch"]["origin_cross"]
    assert cross is not None and cross[0] <= origin.x() <= cross[0] + cross[2] and cross[1] <= origin.y() <= cross[1] + cross[3], cross
    key(qtbot, window, Qt.Key.Key_Escape)
    # the pattern copies' check boxes on the canvas while the dialog is open
    session.invoke("sketch.pattern.rectangular")
    assert ed.tool_id == "pattern.rectangular"
    click(qtbot, canvas, at(canvas, session, -16.0, 30.0))  # the circle's rim
    settle(qtbot, canvas, 3)
    data = probe.snapshot()
    assert data["modify_dialog"] is not None and data["modify_dialog"]["name"].startswith("pattern")
    checks = data["sketch"]["pattern_checks"]
    assert len(checks) >= 2 and all(len(c["rect"]) == 4 and c["checked"] is True for c in checks.values()), checks
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    assert probe.snapshot()["sketch"]["pattern_checks"] == {}


def _differing(a, b) -> int:
    """Pixels of two same-size grabs whose colours differ by more than a renderer's noise."""
    assert a.size() == b.size()
    count = 0
    for y in range(a.height()):
        for x in range(a.width()):
            p, q = a.pixelColor(x, y), b.pixelColor(x, y)
            if abs(p.red() - q.red()) + abs(p.green() - q.green()) + abs(p.blue() - q.blue()) > 24:
                count += 1
    return count


def test_the_probe_reading_the_origin_planes_leaves_no_origin_plane_lit(window, canvas, session, qtbot, tmp_path):
    """F23 (S116, S158: the origin planes drawn lit in a hands-on view, one whole run in three). The probe asks the scene
    for a pixel on each origin plane every 100 ms; the question moved the scene's pick point onto the squares, so the next
    frame drew one in its hover colour with the pointer resting on the canvas's empty corner. With the pointer there,
    the canvas reads the same on screen before and after the probe's reading. An empty design's launch view, as steps 19
    and 30 of p2c6b have it (measured there: 108 pixels lit; the sample's view shows none)."""
    session.new_document()
    settle(qtbot, canvas, 3)
    move_to(canvas, QPoint(12, canvas.height() - 12))  # where a hands-on script rests the pointer: nothing drawn there
    session.invoke("sketch.create")
    settle(qtbot, canvas, 4)
    assert canvas.scene.origin_planes_shown
    lit = _lit_after_the_probe(window, canvas, qtbot, tmp_path)
    assert lit <= 4, f"{lit} pixels of the canvas changed after the probe read the origin planes: a square is drawn lit with the pointer in the corner"


def test_the_probe_reading_the_origin_planes_lights_none_when_the_pointer_has_no_place_on_the_canvas(window, canvas, session, qtbot, tmp_path):
    """F23's review, major 1: a sketch entered and finished leaves the scene with no pointer place (``clear_hover``), and
    Create Sketch run with no move on the canvas keeps it so: the probe's reading then leaves nothing detected, where
    before the fix a square stayed lit with the pointer on the toolbar."""
    session.new_document()
    settle(qtbot, canvas, 3)
    start_sketch_on_xy(qtbot, canvas, session, zoom=1.0)
    session.invoke("sketch.finish")
    settle(qtbot, canvas, 3)
    assert canvas.scene._last_pointer is None, "a finished sketch leaves the scene no pointer place"
    session.invoke("sketch.create")
    settle(qtbot, canvas, 4)
    assert canvas.scene.origin_planes_shown and canvas.scene._last_pointer is None
    lit = _lit_after_the_probe(window, canvas, qtbot, tmp_path)
    assert lit <= 4, f"{lit} pixels of the canvas changed after the probe read the origin planes: a square is drawn lit with no pointer on the canvas"
    assert canvas.scene._last_pointer is None and not canvas.scene.context.HasDetected()


def _lit_after_the_probe(window, canvas, qtbot, tmp_path) -> int:
    """The canvas's pixels on screen that change once the probe has read the origin planes and a later frame is drawn (a
    status bar's change, a timer, another window moved over the canvas): the first changed grab of five over half a
    second, since the screen shows a frame a little after it is painted."""
    settle(qtbot, canvas, 3)
    before, _ratio = grab_canvas(window, canvas)
    planes = HandsOnProbe(window, tmp_path / "rects.json").snapshot()["origin_planes"]
    assert planes and sorted(planes) == ["XY", "XZ", "YZ"]
    canvas.scene.redraw()
    lit = 0
    for _ in range(5):
        settle(qtbot, canvas, 2)
        after, _ratio = grab_canvas(window, canvas)
        lit = _differing(before, after)
        if lit > 4:
            break
        qtbot.wait(100)
    return lit
