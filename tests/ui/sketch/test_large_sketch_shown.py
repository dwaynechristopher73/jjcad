"""Phase 2.5 item E28 on the real window: a large sketch is shown by arrays (``Scene.show_sketch``, ``arrays``) and
looks as the same sketch shown by its shapes does, finished and open; an Insert dialog's large drawing is shown where OK
would put it. Judged on the canvas's own pixels.

``shown.LARGE_SKETCH`` is what tells the two ways apart: set over the sketch's size for one grab and under it for the
other. Each kind of thing a sketch shows is read at its own place and by its own colour, so a kind left out fails on its
own line."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from jjcad.core.document import Document
from jjcad.core.sketch import shown
from jjcad.core.sketch.model import Circle, Line, Point, Sketch
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.ui import theme
from tests.ui.sketch.conftest import click, grab_canvas, move_to, settle
from tests.ui.sketch.test_sketch_chunk2_palette import tick

NEAR = 4  # pixels each way from a place


def drawn() -> Sketch:
    """One of each thing a finished sketch shows, apart from the others: a closed rectangle (a profile's fill), a fixed
    circle, a construction line, a sketch point, a line with one end fixed."""
    sketch = Sketch({"kind": "origin", "name": "XY"})
    corners = [(-60.0, -30.0), (-10.0, -30.0), (-10.0, 10.0), (-60.0, 10.0)]
    for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
        sketch._add(Line(id=sketch.new_id("line"), start=a, end=b))
    for at in range(4):
        sketch.add_constraint("coincident", [f"L{at + 1}.end", f"L{(at + 1) % 4 + 1}.start"])
    sketch._add(Circle(id=sketch.new_id("circle"), center=(30.0, 0.0), radius=15.0))
    sketch.add_constraint("fix", ["C1"])
    sketch._add(Line(id=sketch.new_id("line"), start=(-60.0, 30.0), end=(60.0, 30.0), linetype="construction"))
    sketch._add(Line(id=sketch.new_id("line"), start=(0.0, -40.0), end=(60.0, -40.0)))
    sketch.add_constraint("fix", ["L6.start"])
    sketch._add(Point(id=sketch.new_id("point"), at=(2.0, 0.0)))
    return sketch


def coloured(image, ratio: float, pos: QPoint, rgb: tuple[int, int, int], tolerance: int = 40) -> int:
    """How many pixels round ``pos`` are within ``tolerance`` of ``rgb`` in every channel."""
    cx, cy, found = round(pos.x() * ratio), round(pos.y() * ratio), 0
    for x in range(cx - NEAR, cx + NEAR + 1):
        for y in range(cy - NEAR, cy + NEAR + 1):
            c = image.pixelColor(x, y)
            found += all(abs(a - b) <= tolerance for a, b in zip((c.red(), c.green(), c.blue()), rgb, strict=True))
    return found


def differing(a, b, at_least: int = 60) -> int:
    """How many pixels of two grabs differ by ``at_least`` in some channel."""
    assert a.size() == b.size()
    one, other = a.constBits().tobytes(), b.constBits().tobytes()
    stride, width = a.bytesPerLine(), a.width()
    count = 0
    for y in range(a.height()):
        row, against = one[y * stride : y * stride + 3 * width], other[y * stride : y * stride + 3 * width]
        if row != against:
            count += sum(max(abs(row[i + k] - against[i + k]) for k in range(3)) >= at_least for i in range(0, 3 * width, 3))
    return count


def spot(canvas, x: float, y: float) -> QPoint:
    from jjcad.core.sketch.profiles import origin_plane

    place = canvas.plane_to_screen(origin_plane("XY"), x, y)
    return QPoint(int(place.x()), int(place.y()))


def parts(image, ratio: float, canvas) -> dict[str, int]:
    """How much of each kind of thing the grab shows at its own place."""
    # both off the open sketch's grid, whose step follows the canvas: a place on a line of it read as a fill (run 1407)
    inside, outside = spot(canvas, -33.7, -12.3), spot(canvas, 6.3, -22.3)
    fill = image.pixelColor(round(inside.x() * ratio), round(inside.y() * ratio))
    bare = image.pixelColor(round(outside.x() * ratio), round(outside.y() * ratio))
    dashes = [coloured(image, ratio, spot(canvas, x, 30.0), theme.SKETCH_UNDER) for x in range(-50, 55, 5)]
    return {
        "the free line": coloured(image, ratio, spot(canvas, 30.0, -40.0), theme.SKETCH_UNDER),
        "the fixed circle": coloured(image, ratio, spot(canvas, 30.0, 15.0), theme.SKETCH_FIXED),
        "the construction line": sum(dashes),
        "the sketch point": coloured(image, ratio, spot(canvas, 2.0, 0.0), theme.SKETCH_UNDER),
        "the fixed end": coloured(image, ratio, spot(canvas, 0.0, -40.0), theme.SKETCH_FIXED),
        "the free end": coloured(image, ratio, spot(canvas, 60.0, -40.0), theme.SKETCH_UNDER),
        "the profile's fill": abs(fill.red() - bare.red()) + abs(fill.green() - bare.green()) + abs(fill.blue() - bare.blue()),
    }


def opened(session, canvas, qtbot) -> None:
    document = Document()
    document.add_feature(SketchFeature("Sketch1", drawn().to_params()))
    document.regenerate()
    session.set_document(document)
    canvas.scene.set_view("top")
    canvas.fit()
    settle(qtbot, canvas, 3)


def test_a_large_finished_sketch_looks_as_it_does_shown_by_its_shapes(window, canvas, session, qtbot, monkeypatch):
    monkeypatch.setattr(shown, "LARGE_SKETCH", 10**9)
    opened(session, canvas, qtbot)
    move_to(canvas, QPoint(5, 5))
    settle(qtbot, canvas, 2)
    by_shapes, ratio = grab_canvas(window, canvas)
    before = parts(by_shapes, ratio, canvas)
    assert min(before.values()) > 0, f"the reading itself finds each thing in today's drawing: {before}"
    monkeypatch.setattr(shown, "LARGE_SKETCH", 1)
    canvas.scene.remove_sketch("Sketch1")
    canvas.scene.show_document(session.document)
    settle(qtbot, canvas, 3)
    by_arrays, ratio = grab_canvas(window, canvas)
    after = parts(by_arrays, ratio, canvas)
    for what, found in before.items():
        assert after[what] >= 0.6 * found, f"{what}: {after[what]} by arrays, {found} by shapes"
    apart = differing(by_shapes, by_arrays)
    print(f"\nby arrays against by shapes: {apart} of {by_shapes.width() * by_shapes.height()} pixels differ; {after}")
    assert apart <= 0.002 * by_shapes.width() * by_shapes.height()


def test_a_large_open_sketch_lights_what_is_hovered_and_selected_over_its_arrays(window, canvas, session, qtbot, monkeypatch):
    monkeypatch.setattr(shown, "LARGE_SKETCH", 1)
    opened(session, canvas, qtbot)
    session.invoke("sketch.edit", {"sketch": "Sketch1"})
    canvas.fit()
    settle(qtbot, canvas, 3)
    calls: list[int] = []
    real = shown.arrays_of
    monkeypatch.setattr(shown, "arrays_of", lambda *a, **k: calls.append(1) or real(*a, **k))
    line = spot(canvas, 30.0, -40.0)
    move_to(canvas, line)
    settle(qtbot, canvas, 2)
    lit, ratio = grab_canvas(window, canvas)
    assert coloured(lit, ratio, spot(canvas, 40.0, -40.0), theme.SKETCH_HOVER) > 0, "the line under the pointer is not lit"
    assert coloured(lit, ratio, spot(canvas, 30.0, 15.0), theme.SKETCH_FIXED) > 0, "the rest of the sketch went"
    click(qtbot, canvas, line)
    move_to(canvas, QPoint(5, 5))
    settle(qtbot, canvas, 2)
    chosen, ratio = grab_canvas(window, canvas)
    assert session.active_sketch.selection == ["L6"]
    assert coloured(chosen, ratio, spot(canvas, 40.0, -40.0), theme.SKETCH_SELECTED) > 0, "the selected line is not in the accent colour"
    assert not calls, "a hover and a click made the whole sketch's arrays again"
    qtbot.keyClick(canvas, Qt.Key.Key_Delete)
    move_to(canvas, QPoint(6, 6))
    settle(qtbot, canvas, 3)
    gone, ratio = grab_canvas(window, canvas)
    assert (
        coloured(gone, ratio, spot(canvas, 40.0, -40.0), theme.SKETCH_UNDER) == 0 == coloured(gone, ratio, spot(canvas, 40.0, -40.0), theme.SKETCH_SELECTED)
    ), "a deleted line is still drawn"


def looked_at(window, canvas, qtbot) -> dict[str, int]:
    """What the canvas shows of each thing, the pointer off all of them."""
    move_to(canvas, QPoint(5, 5))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    return parts(image, ratio, canvas)


def test_show_points_and_show_profile_hide_and_show_a_large_sketchs_points_and_fill(window, canvas, session, qtbot, monkeypatch):
    """The palette's two boxes clicked in the open sketch: the dots and the fill go and come back on the canvas, open and
    finished, the curves standing. (Before, a large sketch's arrays were kept as first made and neither box did anything.)"""
    monkeypatch.setattr(shown, "LARGE_SKETCH", 1)
    opened(session, canvas, qtbot)
    whole: dict[str, int] = {}
    for shows in (True, False, True):
        session.invoke("sketch.edit", {"sketch": "Sketch1"})
        qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
        if whole:
            tick(qtbot, window, canvas, "show_points")
            tick(qtbot, window, canvas, "show_profile")
        for state in ("open", "finished"):
            if state == "finished":
                session.invoke("sketch.finish", {})
            canvas.scene.set_view("top")
            canvas.fit()
            seen = looked_at(window, canvas, qtbot)
            whole = whole or seen
            assert seen["the free line"] > 0 and seen["the fixed circle"] > 0, f"{state}, the boxes {shows}: the curves went: {seen}"
            assert (seen["the fixed end"] > 0) is shows, f"{state}, Show Points {shows}: the fixed end's dot: {seen}"
            assert (seen["the free end"] >= 0.8 * whole["the free end"]) is shows, f"{state}, Show Points {shows}: the free end's ring: {seen}, {whole}"
            assert (seen["the profile's fill"] > 10) is shows, f"{state}, Show Profile {shows}: the fill: {seen}"


def test_a_construction_line_selected_in_a_large_sketch_is_hidden_with_the_rest(window, canvas, session, qtbot, monkeypatch):
    monkeypatch.setattr(shown, "LARGE_SKETCH", 1)
    opened(session, canvas, qtbot)
    session.invoke("sketch.edit", {"sketch": "Sketch1"})
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    canvas.fit()
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, spot(canvas, 30.0, 30.0))
    assert session.active_sketch.selection == ["L5"]

    def lit() -> int:
        move_to(canvas, QPoint(5, 5))
        settle(qtbot, canvas, 3)
        image, ratio = grab_canvas(window, canvas)
        return sum(coloured(image, ratio, spot(canvas, x, 30.0), theme.SKETCH_SELECTED) for x in range(-50, 55, 5))

    assert lit() > 0, "the selected construction line is not in the accent colour"
    tick(qtbot, window, canvas, "show_construction")
    assert session.active_sketch.selection == ["L5"] and lit() == 0, "a hidden construction line is still drawn"
