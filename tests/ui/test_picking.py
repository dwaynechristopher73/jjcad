"""Phase 1 picking test: hovering a known screen position reports the
expected face through the stable element ID (``F:Box1:top`` and friends).

Positions are chosen from the geometry, not from the renderer: the view
centre after a fit in a standard view, or the projection of a face
centroid in the isometric view. Mouse positions are logical Qt coordinates;
the widget converts them to physical pixels, which is what this test checks
at the display's own scale. ``test_picking_scale.py`` repeats it at 100,
125 and 150 percent.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint

from tests.ui.conftest import add_box, logical_point, move_mouse

L, W, H = 40, 20, 10

CASES = [
    # view, model point to hover (None = widget centre), expected element
    ("top", None, "F:Box1:top"),
    ("bottom", None, "F:Box1:bottom"),
    ("front", None, "F:Box1:left"),  # OCCT box naming: left is the -Y face, which the front view looks at
    ("back", None, "F:Box1:right"),
    ("left", None, "F:Box1:back"),  # -X face
    ("right", None, "F:Box1:front"),  # +X face
    ("iso", (L / 2, W / 2, H), "F:Box1:top"),
    ("iso", (L, W / 2, H / 2), "F:Box1:front"),
    ("iso", (L / 2, 0, H / 2), "F:Box1:left"),
]


def _hover(canvas, qtbot, point: QPoint) -> str | None:
    move_mouse(canvas, point)
    return canvas.hovered


@pytest.mark.parametrize("view, model_point, expected", CASES, ids=[f"{v}-{e}" for v, _p, e in CASES])
def test_hover_reports_the_expected_face(canvas, session, qtbot, view, model_point, expected):
    add_box(session, size=(L, W, H))
    session.run(f"view.{view}")
    if model_point is None:
        point = QPoint(canvas.width() // 2, canvas.height() // 2)
    else:
        point = logical_point(canvas, *canvas.scene.project(*model_point))
    assert _hover(canvas, qtbot, point) == expected


def test_hover_off_the_model_reports_nothing(canvas, session, qtbot):
    add_box(session, size=(L, W, H))
    session.run("view.top")
    assert _hover(canvas, qtbot, QPoint(canvas.width() // 2, canvas.height() // 2)) == "F:Box1:top"
    assert _hover(canvas, qtbot, QPoint(3, canvas.height() - 3)) is None


def test_device_conversion_uses_the_device_pixel_ratio(canvas):
    ratio = canvas.devicePixelRatioF()
    from PySide6.QtCore import QPointF

    assert canvas.to_device(QPointF(100, 40)) == (round(100 * ratio), round(40 * ratio))
    back = canvas.from_device(*canvas.to_device(QPointF(33, 77)))
    assert abs(back.x() - 33) < 1 and abs(back.y() - 77) < 1


def test_pick_in_physical_pixels_matches_hover(canvas, session, qtbot):
    add_box(session, size=(L, W, H))
    session.run("view.top")
    w, h = canvas.scene.size()
    assert canvas.scene.pick(w // 2, h // 2) == "F:Box1:top"
    assert canvas.scene.pick(1, 1) is None
