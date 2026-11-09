"""Item F14 (S96, p2c4 steps 5, 8 and 11): a sketch point's marker, a circle with a plus, is drawn whole wherever it
stands on the screen. A clicked point lies exactly on the corner of the pixel clicked (the click goes through
``ConvertWithProj`` at a whole pixel), where OCCT's 13 x 13 px point sprite sampled its bitmap on texel edges and lost
its cross bar or a row of its circle (``tools/spikes/sketch_point_marker.py``). Twenty points placed by real clicks with
the Point tool, each marker judged on the screen's pixels: 11 rows and 11 columns lit, 45 pixels, both bars 11 px long,
and the same upside down and mirrored (a lost row breaks the symmetry). The marker's shader program must build (F14's
review: without a GLSL version Mesa refused it and OCCT drew on with its own program, saying so only on stdout)."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication

from tests.ui.sketch.conftest import LEFT, at, click, editor, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button

HALF = 8  # the window round each marker: 17 x 17 logical pixels
BACKGROUND = (40, 40, 40)
WHOLE = 45  # lit pixels of a whole marker, circle and plus (tools/spikes/sketch_point_marker.py)
GLSL_ERROR = "TKOpenGl | Type: Error"  # what OCCT prints when a shader program does not build


def marker_pixels(canvas, centre: QPoint) -> set[tuple[int, int]]:
    """The lit pixels of the screen in a 17 x 17 window round ``centre`` (canvas coordinates), as offsets."""
    g = canvas.mapToGlobal(centre)
    image = QGuiApplication.primaryScreen().grabWindow(0, g.x() - HALF, g.y() - HALF, 2 * HALF + 1, 2 * HALF + 1).toImage()
    lit = set()
    for y in range(image.height()):
        for x in range(image.width()):
            rgb = image.pixelColor(x, y).getRgb()[:3]
            if max(abs(c - b) for c, b in zip(rgb, BACKGROUND)) > 60 and rgb[2] > rgb[0] + 40:
                lit.add((x, y))
    return lit


def whole(lit: set[tuple[int, int]]) -> str:
    """'' for a whole marker, else what is wrong with it."""
    if not lit:
        return "nothing drawn"
    xs, ys = [p[0] for p in lit], [p[1] for p in lit]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    rows = [sum(1 for p in lit if p[1] == y) for y in range(y0, y1 + 1)]
    cols = [sum(1 for p in lit if p[0] == x) for x in range(x0, x1 + 1)]
    if (x1 - x0 + 1, y1 - y0 + 1) != (11, 11):
        return f"{x1 - x0 + 1} x {y1 - y0 + 1} px, not 11 x 11"
    if len(lit) != WHOLE:
        return f"{len(lit)} px lit, not a whole marker's {WHOLE}"
    if max(rows) != 11 or max(cols) != 11:
        return f"the longest row {max(rows)} px and column {max(cols)} px, not both bars of 11"
    if {(x, y1 + y0 - y) for x, y in lit} != lit or {(x1 + x0 - x, y) for x, y in lit} != lit:
        return f"rows {rows} not the same upside down or mirrored"
    return ""


def test_a_clicked_points_marker_is_drawn_whole_wherever_it_stands(window, canvas, session, qtbot, capfd):
    start_sketch_on_xy(qtbot, canvas, session)
    qtbot.mouseClick(toolbar_button(window, "sketch", "sketch.point"), LEFT)
    settle(qtbot, canvas)
    middle = QPoint(canvas.width() // 2, canvas.height() // 2)
    places = [middle + QPoint(dx, dy) for dx in (-120, -67, -13, 41, 94) for dy in (-77, -26, 25, 76)]
    for place in places:
        click(qtbot, canvas, place)
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, QPoint(12, canvas.height() - 12))  # no point under the cursor: no hover marker over one
    settle(qtbot, canvas, 3)
    points = [e for e in editor(session).sketch.entities.values() if e.type == "point"]
    assert len(points) == len(places), [e.id for e in points]
    centres = {p.id: at(canvas, session, *p.at) for p in points}
    broken: dict[str, str] = {}
    for _ in range(10):  # a grab compared for a state is polled for up to a second
        broken = {pid: why for pid, c in centres.items() if (why := whole(marker_pixels(canvas, c)))}
        if not broken:
            break
        qtbot.wait(100)
    printed = "".join(capfd.readouterr())  # a marker program that does not build leaves OCCT's own drawing and this error
    assert GLSL_ERROR not in printed, f"a shader program did not build: {printed[printed.index(GLSL_ERROR) :][-1500:]}"
    assert not broken, f"{len(broken)} of {len(points)} clicked points' markers are not whole: {broken}"
