"""Phase 2.5 item E19 at the window: Save on an opened STEP model asks for a name and writes a design that brings the
model and the sketch made on it back with the STEP file gone (decision 250); and a design changed while a STEP file is
read is asked about again before the model replaces it (decision 394: work edited since a question was answered is
never replaced unasked).

File > Open's and Save As's native dialogs cannot be driven by test input: ``file.open`` runs with the path, as
test_step_open.py does, and Save As's dialog function is stood in for once, which also shows the name it was offered.
Create Sketch, the face, the line, Finish Sketch, Ctrl+S and the question's buttons are real clicks and keys; the model
and the line are judged on the canvas's pixels."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog

from jjcad.plugins.shell import file_commands
from tests.ui.conftest import add_box, logical_point
from tests.ui.sketch.conftest import coverage, draw_lines, editor, grab_canvas, is_sketch_blue, key, pixel, settle
from tests.ui.sketch.test_chunk6b_step_model import INCH, TOP, create_sketch, drawn, is_model
from tests.ui.sketch.test_toolbar_row_height import finish_sketch
from tests.ui.test_permission_box import answer
from tests.ui.test_recovery import ink

INCH_BOX = Path(__file__).resolve().parents[2] / "data" / "inch_box.step"  # 1 x 2 x 0.5 inch, a corner on the origin
CTRL = Qt.KeyboardModifier.ControlModifier
LINE = ((4.0, 6.0), (20.0, 40.0))  # the sketch's one line, in millimetres on the model's top face


def wait_read(session, qtbot) -> None:
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=60000)


def line_drawn(window, canvas, session) -> float:
    """How much of the sketch's line, between its two ends on the model's top face, is drawn in the sketch's blue."""
    plane = session.document.sketches["Sketch1"].plane
    a, b = (logical_point(canvas, *canvas.scene.project(*plane.to_3d(*point))) for point in LINE)
    image, ratio = grab_canvas(window, canvas)
    return coverage(image, ratio, a, b, is_sketch_blue)


def box_drawn(window, canvas) -> float:
    """The share of 15 points spread over the top face of ``add_box``'s 40 x 20 x 10 box whose pixel on the screen is a
    body's shaded colour: the box's own place in the view (an empty view holds colours enough of its own)."""
    image, ratio = grab_canvas(window, canvas)
    points = [logical_point(canvas, *canvas.scene.project(x, y, 10.0)) for x in (6.0, 13.0, 20.0, 27.0, 34.0) for y in (5.0, 10.0, 15.0)]
    assert all(canvas.rect().contains(p) for p in points), "the box's top face is on the canvas"
    return sum(is_model(pixel(image, ratio, p)) for p in points) / len(points)


def worker_up(session, qtbot) -> None:
    """The read's worker has said its first stage: from here the read ends within the delay the test set, so a box
    that comes at its end comes inside ``answer``'s five seconds of looking, on a slow runner too."""
    read = file_commands._jobs[id(session)][0]
    qtbot.waitUntil(lambda: read.job is not None and read.job.message != "", timeout=60000)


def test_save_on_an_opened_step_model_asks_for_a_name_and_the_saved_design_brings_the_model_and_its_sketch_back(
    window, canvas, session, qtbot, tmp_path, monkeypatch
):
    source = Path(shutil.copy(INCH_BOX, tmp_path / "bracket.step"))
    session.new_document()
    session.run("file.open", str(source))
    wait_read(session, qtbot)
    app_bar = window.region("app_bar")
    assert app_bar.title.text() == "bracket.step"
    session.run("view.iso")
    settle(qtbot, canvas, 3)
    # a sketch on the model's top face, one line in it
    create_sketch(window, canvas, session, qtbot)
    from tests.ui.sketch.conftest import click

    click(qtbot, canvas, logical_point(canvas, *canvas.scene.project(0.5 * INCH, INCH, TOP)))
    assert session.mode == "sketch" and editor(session).plane.origin[2] == pytest.approx(TOP)
    settle(qtbot, canvas, 3)
    plane = editor(session).plane
    ends = [plane.to_2d((x, y, TOP)) for x, y in LINE]
    draw_lines(qtbot, canvas, session, ends, window=window)
    finish_sketch(window, canvas, qtbot)
    assert [f.name for f in session.document.features] == ["Sketch1"] and len(session.document.features[0].params["entities"]) == 1
    assert app_bar.title.text() == "bracket.step*"
    # Ctrl+S: the design has no file yet, so Save asks for a name, offering the STEP file's own beside it
    target = tmp_path / "bracket.jjcad"
    asked: list[tuple] = []

    def dialog(*args):
        asked.append(args)
        return str(target), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(dialog))
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    assert len(asked) == 1 and asked[0][1] == "Save project as" and asked[0][2] == str(target)
    assert target.is_file() and app_bar.title.text() == "bracket.jjcad" and not session.dirty
    assert window.statusBar().currentMessage() == "Saved bracket.jjcad"
    # the STEP file gone, another design opened in between: the saved design brings both back, on the screen
    source.unlink()
    session.run("file.new")
    settle(qtbot, canvas, 3)
    session.run("file.open", str(target))
    assert list(session.document.base_bodies) == ["Body1"] and [f.name for f in session.document.features] == ["Sketch1"]
    assert app_bar.title.text() == "bracket.jjcad" and session.document.display_unit.value == "in"
    session.run("view.iso")
    settle(qtbot, canvas, 3)
    shown, line = drawn(window, canvas), line_drawn(window, canvas, session)
    print(f"\nafter the reopen: {shown:.2f} of the model's top face is drawn, {line:.2f} of the sketch's line")
    assert shown > 0.9, "the model is drawn again"  # blanked: line and message in the commit
    assert line > 0.7, "the sketch's line is drawn again on the model's face"


def test_a_design_changed_while_a_step_file_is_read_is_asked_about_again_before_the_model_replaces_it(window, canvas, session, qtbot, monkeypatch):
    """Decision 394. Open's question is asked when Open starts; the window stays live while the file is read, so the
    design can be changed after the answer. The read then ends on unsaved work nobody was asked about: it asks, Cancel
    keeps the design and gives the read's result up, saying so, and Don't Save lets the model in."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "slow")
    monkeypatch.setenv("JJCAD_STEP_WORKER_SLOW_S", "1.5")
    session.new_document()
    settle(qtbot, canvas, 3)
    seen: list = []
    session.run("file.open", str(INCH_BOX))  # nothing unsaved: no question now
    assert file_commands.import_running(session) and seen == []
    add_box(session)  # the design is changed while the file is read
    session.run("view.iso")
    settle(qtbot, canvas, 3)
    assert box_drawn(window, canvas) > 0.9, "the box is drawn in the view"
    worker_up(session, qtbot)
    answer(qtbot, "unsaved_changes", "unsaved_changes_cancel", seen)
    qtbot.waitUntil(lambda: bool(seen), timeout=60000)
    wait_read(session, qtbot)
    assert seen == [
        {"text": "Save changes to Untitled?", "more": "Your changes will be lost if you don't save them.", "drawn": True, "button": True, "default": "Save"}
    ]
    assert [f.name for f in session.document.features] == ["Box1"] and session.dirty and not session.document.base_bodies
    assert window.statusBar().currentMessage() == "inch_box.step was not opened: Untitled was kept as it is."
    assert ink(window, window.statusBar()) > 300, "the sentence is drawn in the status bar"  # blanked: line and message in the commit
    settle(qtbot, canvas, 3)
    # (the canvas is a few rows taller once the status bar's Cancel button has gone, so two grabs are not compared whole)
    assert box_drawn(window, canvas) > 0.9, "Cancel keeps the design: the view still shows the box"
    # again, the question answered at Open's start (Don't Save) and nothing changed since: it is not asked twice
    answer(qtbot, "unsaved_changes", "unsaved_changes_dont_save", seen)
    session.run("file.open", str(INCH_BOX))
    assert len(seen) == 2 and file_commands.import_running(session)
    wait_read(session, qtbot)
    assert len(seen) == 2 and list(session.document.base_bodies) == ["Body1"] and session.document.features == []
    # and a change made during that read, answered Don't Save, lets the model in
    session.run("file.new")
    session.run("file.open", str(INCH_BOX))
    add_box(session)
    worker_up(session, qtbot)
    answer(qtbot, "unsaved_changes", "unsaved_changes_dont_save", seen)
    qtbot.waitUntil(lambda: len(seen) == 3, timeout=60000)
    wait_read(session, qtbot)
    qtbot.waitUntil(lambda: bool(session.document.base_bodies), timeout=5000)
    assert session.document.features == [] and not session.dirty and window.region("app_bar").title.text() == "inch_box.step"
    # the model is changed while another file is read: the question names the design made from the STEP file (Save
    # writes a design, never that file); Save, and its dialog then cancelled, keeps the design as Cancel does
    session.run("file.open", str(INCH_BOX))
    add_box(session)
    worker_up(session, qtbot)
    asked: list[tuple] = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *args: asked.append(args) or ("", "")))
    answer(qtbot, "unsaved_changes", "unsaved_changes_save", seen)
    qtbot.waitUntil(lambda: len(seen) == 4, timeout=60000)
    wait_read(session, qtbot)
    assert seen[3]["text"] == "Save changes to the design made from inch_box.step?"
    assert len(asked) == 1 and asked[0][2].endswith("inch_box.jjcad")  # the name offered: the STEP file's own, beside it
    assert [f.name for f in session.document.features] == ["Box1"] and session.dirty and list(session.document.base_bodies) == ["Body1"]
    assert window.statusBar().currentMessage() == "inch_box.step was not opened: inch_box.step was kept as it is."
