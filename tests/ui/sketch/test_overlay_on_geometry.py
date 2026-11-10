"""Chunk 6b item N22 (decision 209; S39): what the overlay draws stands on the geometry it belongs to. The overlay took
its places from ``V3d_View.Convert``, which cuts a place to whole pixels after taking one row off, so every dimension,
badge, glyph and highlight stood one to two pixels above the curve OCCT drew, in y only. Judged on the window's pixels:
Trim's highlight, which the overlay draws over the piece it would remove, against the rest of the same line, which OCCT
draws."""

from __future__ import annotations

from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import at, editor, grab_canvas, key, move_to, settle, start_sketch_on_xy


def drawn_centre(image, x: int, y: int, along_x: bool) -> float:
    """Where the stroke through pixel (x, y) is centred across itself, in pixels from the canvas's edge (a pixel's own
    centre is its number plus a half): each pixel of the 17 across weighs as far as its colour is from the ground's."""

    def rgb(offset: int) -> tuple[int, int, int]:
        return image.pixelColor(x if along_x else x + offset, y + offset if along_x else y).getRgb()[:3]

    ground = rgb(-8)
    weights = {offset: max(abs(a - b) for a, b in zip(rgb(offset), ground)) for offset in range(-8, 9)}
    total = sum(weights.values())
    assert total > 100, f"nothing is drawn across ({x}, {y}): {weights}"
    return (y if along_x else x) + 0.5 + sum(offset * weight for offset, weight in weights.items()) / total


def test_trims_highlight_stands_on_the_piece_it_would_remove(window, canvas, session, qtbot):
    """A level line crossed by an upright one, and an upright line crossed by a level one. Trim, the cursor on a piece:
    the highlight's stroke is centred where the line's own stroke is, up and down for the level line and left and right
    for the upright one, to within three quarters of a pixel (it stood a pixel and a half above the level line)."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((10.0, 12.0), (50.0, 12.0))  # level
    ed.sketch.add_line((30.0, 2.0), (30.0, 22.0))  # crosses it at (30, 12)
    ed.sketch.add_line((-30.0, -20.0), (-30.0, 20.0))  # upright
    ed.sketch.add_line((-40.0, 0.0), (-20.0, 0.0))  # crosses it at (-30, 0)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_T)
    assert editor(session).tool_id == "trim"
    for cursor, on_highlight, on_line, along_x in (
        ((40.0, 12.0), (45.0, 12.0), (20.0, 12.0), True),  # the level line: its piece right of the crossing lit
        ((-30.0, 10.0), (-30.0, 15.0), (-30.0, -10.0), False),  # the upright line: its piece above the crossing lit
    ):
        move_to(canvas, at(canvas, session, *cursor))
        settle(qtbot, canvas, 3)
        image, ratio = grab_canvas(window, canvas)
        assert ratio == 1.0
        lit, plain = at(canvas, session, *on_highlight), at(canvas, session, *on_line)
        highlight = drawn_centre(image, lit.x(), lit.y(), along_x)
        line = drawn_centre(image, plain.x(), plain.y(), along_x)
        lit_colour, plain_colour = image.pixelColor(lit).getRgb()[:3], image.pixelColor(plain).getRgb()[:3]
        assert max(abs(a - b) for a, b in zip(lit_colour, plain_colour)) > 40, (
            f"the piece under the cursor is highlighted ({lit_colour} against the line's {plain_colour})"
        )
        assert abs(highlight - line) <= 0.75, (
            f"the highlight is centred at {highlight:.2f} and the line it lies on at {line:.2f} ({'rows' if along_x else 'columns'})"
        )
    key(qtbot, window, Qt.Key.Key_Escape)
