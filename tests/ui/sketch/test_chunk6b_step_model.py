"""Item F9 (decision 217 rule 1, S49): Create Sketch on an opened STEP model emptied the view, the imported body gone
until the file was opened again, and a sketch on one of its faces could not be made. The model stays now, through the
sketch, Finish Sketch and Ctrl+Z, as Fusion makes a sketch on a face of an inserted body. File > Open's native dialog
cannot be driven by test input, so ``file.open`` runs with the path, as test_step_open.py does; Create Sketch's button,
the face, the XY square, Finish Sketch and Ctrl+Z are real clicks and keys, and the model is judged on the canvas's
pixels.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt

from jjcad.plugins.shell import file_commands
from jjcad.plugins.sketch.controller import controller
from tests.ui.conftest import logical_point
from tests.ui.sketch.conftest import LEFT, click, editor, grab_canvas, key, pixel, settle
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button
from tests.ui.sketch.test_toolbar_row_height import finish_sketch

INCH_BOX = Path(__file__).resolve().parents[2] / "data" / "inch_box.step"  # 1 x 2 x 0.5 inch, a corner on the origin
INCH = 25.4
TOP = 0.5 * INCH
CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture(autouse=True)
def opened(canvas, session, qtbot):
    """This folder's session opens on the sample: the STEP model opened in its place, seen from the iso corner."""
    session.new_document()
    session.run("file.open", str(INCH_BOX))
    qtbot.waitUntil(lambda: not file_commands.import_running(session), timeout=60000)
    assert session.document.view_only and list(session.document.bodies) == ["Body1"]
    session.run("view.iso")
    settle(qtbot, canvas, 3)


def is_model(rgb) -> bool:
    """The model's shaded grey-blue (about 134, 141, 151 from the iso corner, 187, 197, 210 square on): not the canvas
    background (40), a grid line (about 67) or the sketch's blue."""
    r, g, b = rgb
    return min(rgb) >= 100 and r <= g <= b and b - r <= 40


def drawn(window, canvas) -> float:
    """The share of 30 points spread over the model's top face, those on the canvas, whose pixel on the screen is the
    model's colour; a point off the canvas (the face seen close from above) does not count either way."""
    image, ratio = grab_canvas(window, canvas)
    points = [
        logical_point(canvas, *canvas.scene.project(x * INCH, y * INCH, TOP)) for x in (0.2, 0.35, 0.5, 0.65, 0.8) for y in (0.2, 0.5, 0.8, 1.2, 1.5, 1.8)
    ]
    on = [p for p in points if canvas.rect().contains(p)]
    assert len(on) >= 10, f"only {len(on)} of the face's points are on the canvas"
    return sum(is_model(pixel(image, ratio, p)) for p in on) / len(on)


def create_sketch(window, canvas, session, qtbot) -> None:
    qtbot.mouseClick(toolbar_button(window, "solid", "sketch.create"), LEFT)
    settle(qtbot, canvas)
    assert controller(session).picking_plane


def test_a_sketch_on_the_models_top_face_keeps_the_model(window, canvas, session, qtbot):
    assert drawn(window, canvas) > 0.9
    create_sketch(window, canvas, session, qtbot)
    click(qtbot, canvas, logical_point(canvas, *canvas.scene.project(0.5 * INCH, INCH, TOP)))
    assert session.mode == "sketch"
    plane = editor(session).plane
    assert plane.normal == pytest.approx((0, 0, 1)) and plane.origin[2] == pytest.approx(TOP)
    settle(qtbot, canvas, 3)
    assert drawn(window, canvas) > 0.7  # the face seen square on, the sketch grid over it
    finish_sketch(window, canvas, qtbot)
    assert [f.name for f in session.document.features] == ["Sketch1"]
    assert drawn(window, canvas) > 0.9
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert session.document.features == [] and drawn(window, canvas) > 0.9


def test_a_sketch_on_the_xy_plane_keeps_the_model(window, canvas, session, qtbot):
    create_sketch(window, canvas, session, qtbot)
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch" and editor(session).plane.origin == pytest.approx((0, 0, 0))
    settle(qtbot, canvas, 3)
    assert drawn(window, canvas) > 0.7  # seen from above, the model stands on the plane
    finish_sketch(window, canvas, qtbot)
    assert drawn(window, canvas) > 0.9 and list(session.document.bodies) == ["Body1"]
