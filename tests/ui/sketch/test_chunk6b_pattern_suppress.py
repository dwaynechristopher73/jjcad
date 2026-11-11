"""Chunk 6b item N25 (backlog P29, decision 73, decision 127; Confirm row U103) on the real window: the pattern
dialogs' Suppress setting. Autodesk's help (SKT-CREATE-RECTANGULAR-PATTERN and SKT-CREATE-CIRCULAR-PATTERN, Tips):
"Uncheck the Suppress setting to turn off suppression for the pattern. The check boxes are removed from the canvas."
Ticked when the dialog opens (U103): a check box at each copy. Unticked: the boxes leave the canvas and every copy is
made; ticked again, the boxes come back as they were. And the copy check box's tick reads over the light shaded part
(decision 127: the style's light tick vanished there). QTest clicks on the toolbar, the canvas, the dialog's fields,
its Suppress box, a copy's box and OK, never the real pointer; the verdicts from screen grabs."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.pattern import members
from tests.ui.sketch.conftest import LEFT, at, grab_canvas, has_colour_near, is_sketch_blue, move_to, pixel, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_offset import choose_direction
from tests.ui.sketch.test_sketch_chunk5_pattern import RADIUS, SEED, dialogs, retype, rim, the_pattern

FAR = (2, 1)  # the copy 40 mm right and 15 mm up of the seed: over the sample's light top face in this framing


def tick(qtbot, box) -> None:
    """A click on a check box's own square, at its left, as the user clicks it (a check box takes no click beside it)."""
    qtbot.mouseClick(box, LEFT, pos=QPoint(8, box.height() // 2))


def box_rect(canvas, box) -> QRect:
    return QRect(canvas.mapFromGlobal(box.mapToGlobal(QPoint(0, 0))), box.size())


def counts(image, ratio, rect: QRect, inner: bool = False) -> tuple[int, int]:
    """(light, dark) pixels in a box's rect, or in its inner 6 x 6 where only the tick draws."""
    if inner:
        rect = QRect(rect.center().x() - 2, rect.center().y() - 2, 6, 6)
    light = dark = 0
    for y in range(rect.top(), rect.bottom() + 1):
        for x in range(rect.left(), rect.right() + 1):
            total = sum(pixel(image, ratio, QPoint(x, y)))
            light += total > 690
            dark += total < 240  # the light face reads about 590, the tick about 735
    return light, dark


def a_3_x_2_pattern(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(SEED, RADIUS)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    ed.set_selection(["C1"])  # selected before the tool: the Objects
    toolbar_run(qtbot, window, "sketch.pattern.rectangular")
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    choose_direction(qtbot, type("D", (), {"direction": dialog.distance_type})(), "Spacing")
    retype(qtbot, dialog.distance[1], "20")
    retype(qtbot, dialog.quantity[2], "2")
    retype(qtbot, dialog.distance[2], "15")
    move_to(canvas, at(canvas, session, -50.0, 35.0))
    settle(qtbot, canvas, 3)
    return ed, dialog


def test_suppress_unticked_takes_the_check_boxes_off_the_canvas_and_makes_every_copy(window, canvas, session, qtbot):
    ed, dialog = a_3_x_2_pattern(window, canvas, session, qtbot)
    # the Suppress row, last in the form, ticked when the dialog opens (U103), its label and tick drawn
    assert dialog.suppress.isVisible() and dialog.suppress.isChecked()
    label = dialog.form.labelForField(dialog.suppress)
    ticked = lit(grab(window, dialog.suppress))  # the theme draws a ticked box as its tick alone, as Move's Create Copy
    assert label is not None and label.text() == "Suppress" and lit(grab(window, label)) > 10 and ticked >= 5, ticked
    boxes = ed.tool.checks.widgets
    assert len(boxes) == 5 and all(b.isVisible() for b in boxes.values())
    rects = {k: box_rect(canvas, b) for k, b in boxes.items()}
    qtbot.mouseClick(boxes[FAR], LEFT)  # leave the far copy out
    settle(qtbot, canvas, 3)
    far = (SEED[0] + 40.0, SEED[1] + 15.0)
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *rim(far)), is_sketch_blue, 1), "the unticked copy is still previewed"
    # Suppress unticked: every box gone from the canvas, the far copy previewed again
    tick(qtbot, dialog.suppress)
    settle(qtbot, canvas, 3)
    assert not dialog.suppress.isChecked() and not ed.tool.checks.widgets
    assert lit(grab(window, dialog.suppress)) < ticked, "the Suppress box still draws its tick"
    image, ratio = grab_canvas(window, canvas)
    for key, rect in rects.items():
        light, _dark = counts(image, ratio, rect, inner=True)
        assert light == 0, f"copy {key}'s check box is still drawn ({light} light pixels where its tick was)"
    assert has_colour_near(image, ratio, at(canvas, session, *rim(far)), is_sketch_blue, 1), "with Suppress off the far copy is not previewed"
    # ticked again: the boxes back as they were, the far one unticked
    tick(qtbot, dialog.suppress)
    settle(qtbot, canvas, 3)
    assert len(ed.tool.checks.widgets) == 5
    image, ratio = grab_canvas(window, canvas)
    near = box_rect(canvas, ed.tool.checks.widgets[(1, 0)])
    assert counts(image, ratio, near, inner=True)[0] >= 4, "a ticked copy's box draws no tick"
    assert not ed.tool.checks.widgets[FAR].isChecked() and ed.tool.params["suppressed"] == [list(FAR)]  # its look over the face: the next test
    assert not has_colour_near(image, ratio, at(canvas, session, *rim(far)), is_sketch_blue, 1), "the far copy came back though its box is unticked"
    # unticked once more, OK: the pattern makes every copy
    tick(qtbot, dialog.suppress)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    link = the_pattern(ed.sketch)
    assert link is not None and sorted(tuple(i) for i, _ids in members(link)[1]) == [(0, 1), (1, 0), (1, 1), (2, 0), (2, 1)]
    move_to(canvas, at(canvas, session, -50.0, 35.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, *rim(far)), is_sketch_blue, 1), "the far copy was not made"


def test_a_copy_check_box_over_the_light_part_draws_its_tick_on_a_dark_edge(window, canvas, session, qtbot):
    """Decision 127 (Dwayne, 2026-10-30, the golden batch's check): the copy check box's tick was invisible on a copy
    drawn over the light shaded part (golden ``pattern_rectangular``). The box and its tick are drawn light on a dark
    edge: over the light face the dark edge shows, over the dark canvas the light tick does."""
    ed, dialog = a_3_x_2_pattern(window, canvas, session, qtbot)
    image, ratio = grab_canvas(window, canvas)
    over_face = []
    for key, box in ed.tool.checks.widgets.items():
        rect = box_rect(canvas, box)
        c = rect.center()
        around = [c + QPoint(dx, dy) for dx, dy in ((-13, 0), (13, 0), (0, -13), (0, 13), (-11, -11), (11, -11), (-11, 11), (11, 11))]
        if sum(sum(pixel(image, ratio, p)) > 450 for p in around) >= 6:  # the face's dark grid lines may cross a sample
            over_face.append((key, rect))
    assert over_face, "no copy's check box lies over the light face: the case is not tested"
    for key, rect in over_face:
        light, dark = counts(image, ratio, rect)
        assert dark >= 20 and light >= 6, f"copy {key}'s box over the light face: {light} light and {dark} dark pixels (the tick does not read)"
    for key, box in ed.tool.checks.widgets.items():
        if key not in dict(over_face):
            light, _dark = counts(image, ratio, box_rect(canvas, box), inner=True)
            assert light >= 4, f"copy {key}'s box over the dark canvas draws no tick ({light} light pixels)"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)


def test_suppress_unticked_takes_away_a_refusal_it_answers(window, canvas, session, qtbot):
    """N25's review, major 1: every copy unticked, OK is refused in words; Suppress unticked then makes every copy, so
    the refusal no longer holds and its words go (the refusal line's rule, decisions 63, 65 and 92); OK makes six."""
    ed, dialog = a_3_x_2_pattern(window, canvas, session, qtbot)
    for box in list(ed.tool.checks.widgets.values()):
        qtbot.mouseClick(box, LEFT)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is not None and "unticked" in dialog.message.text() and lit(grab(window, dialog.message)) > 10, dialog.message.text()
    tick(qtbot, dialog.suppress)
    settle(qtbot, canvas, 3)
    # an empty message line hides and gives its room back (N22), so its place on screen shows OK and Cancel
    assert dialog.message.text() == "" and not dialog.message.isVisible(), f"the refusal stays though Suppress is off: '{dialog.message.text()}'"
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    link = the_pattern(ed.sketch)
    assert ed.tool is None and link is not None and len(members(link)[1]) == 5


def test_the_circular_dialog_has_the_suppress_row_too(window, canvas, session, qtbot):
    """N25's review, major 2: Circular Pattern's Suppress row, ticked at the opening with the copies' boxes on the
    canvas; unticked, the boxes leave it."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((22.0, 0.0), RADIUS)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    ed.set_selection(["C1"])
    toolbar_run(qtbot, window, "sketch.pattern.circular")
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    qtbot.mouseClick(dialog.center, LEFT)
    qtbot.mouseClick(canvas, LEFT, pos=at(canvas, session, 0.0, 0.0))  # the sketch origin
    move_to(canvas, at(canvas, session, -50.0, 35.0))
    settle(qtbot, canvas, 3)
    assert dialog.objectName() == "pattern_circular_dialog" and ed.tool.params["center"] == "origin"
    assert dialog.suppress.isChecked() and lit(grab(window, dialog.suppress)) >= 5, "Circular's Suppress row does not read ticked at the opening"
    boxes = {k: box_rect(canvas, b) for k, b in ed.tool.checks.widgets.items()}
    image, ratio = grab_canvas(window, canvas)
    assert len(boxes) == 2 and all(counts(image, ratio, rect, inner=True)[0] >= 4 for rect in boxes.values()), "the copies' boxes are not drawn ticked"
    tick(qtbot, dialog.suppress)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert not ed.tool.checks.widgets and all(counts(image, ratio, rect, inner=True)[0] == 0 for rect in boxes.values()), "the boxes stay with Suppress unticked"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
