"""Phase 1 selection: a left click selects the face, edge or vertex under
the cursor, Ctrl + click adds or removes, a click on empty space or Esc
clears, and the selection is highlighted in Fusion blue. The view and
``Session.selection`` stay in step both ways (browser, commands). A left
drag is a box selection since chunk 5 (``test_box_selection.py``).

Clicks are real press and release pairs at positions projected from the
geometry. Highlighting is checked on the rendered pixels: a dump of the
scene at the canvas's own size reproduces the screen, and the pixel at a
selected face's centroid (or next to a selected edge or vertex) turns blue
while an unselected face stays grey.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from jjcad.ui.viewer.scene import SELECTED_COLOUR
from tests.ui.conftest import add_box, logical_point, move_mouse, png_to_image

L, W, H = 40, 20, 10
TOP = (L / 2, W / 2, H)  # centroid of F:Box1:top
FRONT = (L, W / 2, H / 2)  # centroid of F:Box1:front (+X face)
LEFT = (L / 2, 0, H / 2)  # centroid of F:Box1:left (-Y face)
TOP_FRONT_EDGE = (L, W / 2, H)  # midpoint of E:Box1:front|Box1:top
CORNER = (L, 0, H)  # V:Box1:front|Box1:left|Box1:top
# A top-face point with no edge behind it in the iso view. Picking ignores
# unpickable faces, so a point with a hidden edge behind it (the centroid
# has E:Box1:bottom|Box1:right behind it) would pick that edge under an
# edge-only filter.
TOP_OFF_CENTRE = (L / 2, W / 4, H)
FAR_CORNER = QPoint(3, 3)  # empty canvas


def _screen(canvas) -> QImage:
    """The scene as rendered at the canvas's physical size: what is on screen."""
    w, h = canvas.scene.size()
    return png_to_image(canvas.scene.dump(w, h))


def _pixel(canvas, image: QImage, model_point) -> tuple[int, int, int]:
    px, py = canvas.scene.project(*model_point)
    colour = image.pixelColor(px, py)
    return colour.red(), colour.green(), colour.blue()


def _is_blue(rgb) -> bool:
    r, g, b = rgb
    return b > r + 60 and b > g


def _is_grey(rgb) -> bool:
    r, g, b = rgb
    return max(r, g, b) - min(r, g, b) < 24 and max(r, g, b) > 60


def _click(canvas, qtbot, model_point, modifier=Qt.KeyboardModifier.NoModifier) -> None:
    point = model_point if isinstance(model_point, QPoint) else logical_point(canvas, *canvas.scene.project(*model_point))
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, modifier, point)


def _park_cursor(canvas) -> None:
    """Hover empty space so no dynamic (hover) highlight is in the picture."""
    move_mouse(canvas, FAR_CORNER)


@pytest.fixture
def box(canvas, session):
    add_box(session, size=(L, W, H))
    session.run("view.iso")
    return canvas


def test_click_selects_a_face_and_highlights_it(box, session, window, qtbot):
    canvas = box
    before = _screen(canvas)
    assert _is_grey(_pixel(canvas, before, TOP)) and _is_grey(_pixel(canvas, before, FRONT))
    _click(canvas, qtbot, TOP)
    assert session.selection == ["F:Box1:top"]
    assert canvas.scene.selected_ids() == ["F:Box1:top"]
    _park_cursor(canvas)
    after = _screen(canvas)
    top, front = _pixel(canvas, after, TOP), _pixel(canvas, after, FRONT)
    assert _is_blue(top), top
    assert _is_grey(front), front
    label = window.findChild(QLabel, "status:selection")
    assert label is not None and label.text() == "1 Face selected"


def test_selection_colour_matches_the_theme_blue(box, session, qtbot):
    canvas = box
    _click(canvas, qtbot, TOP)
    _park_cursor(canvas)
    r, g, b = _pixel(canvas, _screen(canvas), TOP)
    er, eg, eb = (round(c * 255) for c in SELECTED_COLOUR)
    # shaded with the default lights, so the hue is kept while the value may shift
    assert r < 60 and b >= 100 and b > g > r, (r, g, b)
    assert abs(g / b - eg / eb) < 0.3, (r, g, b)  # same hue as the theme blue


def _screen_grab(window) -> QImage:
    """What is on the screen (the compositor's frame), not a dump."""
    QTest.qWait(250)
    screen = window.screen() or QGuiApplication.primaryScreen()
    return screen.grabWindow(window.winId()).toImage().convertToFormat(QImage.Format.Format_RGB888)


def _blue_fraction(image: QImage, centre: QPoint, radius: int) -> float:
    blue = total = 0
    for dx in range(-radius, radius + 1, 2):
        for dy in range(-radius, radius + 1, 2):
            c = image.pixelColor(centre.x() + dx, centre.y() + dy)
            total += 1
            blue += _is_blue((c.red(), c.green(), c.blue()))
    return blue / total


def test_selected_face_is_blue_from_every_angle(box, session, window, qtbot):
    """Found by the automated hands-on check: a selected face looked at
    square on rendered near white, because OCCT's default highlight
    material has a strong specular term. On screen and in the dump the
    face must be the selection blue in the isometric view, after Look At
    and in the top view."""
    canvas = box
    _click(canvas, qtbot, TOP)
    assert session.selection == ["F:Box1:top"]
    _park_cursor(canvas)
    for name, make_view in (("iso", lambda: None), ("look at", lambda: session.run("view.look_at")), ("top", lambda: session.run("view.top"))):
        make_view()
        window.update()
        shot = _screen_grab(window)
        ratio = window.devicePixelRatioF()
        centre_logical = canvas.mapTo(window, logical_point(canvas, *canvas.scene.project(*TOP)))
        centre = QPoint(round(centre_logical.x() * ratio), round(centre_logical.y() * ratio))
        on_screen = _blue_fraction(shot, centre, 12)
        dump = _screen(canvas)
        px, py = canvas.scene.project(*TOP)
        in_dump = _blue_fraction(dump, QPoint(px, py), 12)
        assert on_screen > 0.9 and in_dump > 0.9, (name, on_screen, in_dump, shot.pixelColor(centre).getRgb())
        c = shot.pixelColor(centre)
        assert c.red() < 60 and c.blue() > 100, (name, c.getRgb())  # blue, not washed out towards white


def test_click_selects_an_edge(box, session, qtbot):
    canvas = box
    _click(canvas, qtbot, TOP_FRONT_EDGE)
    assert session.selection == ["E:Box1:front|Box1:top"]
    _park_cursor(canvas)
    image = _screen(canvas)
    px, py = canvas.scene.project(*TOP_FRONT_EDGE)
    # the thick highlighted edge covers a few pixels around the midpoint
    blues = sum(_is_blue((c.red(), c.green(), c.blue())) for c in (image.pixelColor(px + dx, py + dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)))
    assert blues >= 3, blues
    assert _is_grey(_pixel(canvas, image, TOP))


def test_click_selects_a_vertex(box, session, qtbot):
    canvas = box
    _click(canvas, qtbot, CORNER)
    assert session.selection == ["V:Box1:front|Box1:left|Box1:top"]
    _park_cursor(canvas)
    image = _screen(canvas)
    px, py = canvas.scene.project(*CORNER)
    blues = sum(_is_blue((c.red(), c.green(), c.blue())) for c in (image.pixelColor(px + dx, py + dy) for dx in range(-4, 5) for dy in range(-4, 5)))
    assert blues >= 6, blues


def test_ctrl_click_adds_and_removes(box, session, window, qtbot):
    canvas = box
    ctrl = Qt.KeyboardModifier.ControlModifier
    _click(canvas, qtbot, TOP)
    _click(canvas, qtbot, FRONT, ctrl)
    assert sorted(session.selection) == ["F:Box1:front", "F:Box1:top"]
    assert window.findChild(QLabel, "status:selection").text() == "2 Faces selected"
    _park_cursor(canvas)
    image = _screen(canvas)
    assert _is_blue(_pixel(canvas, image, TOP)) and _is_blue(_pixel(canvas, image, FRONT))
    assert _is_grey(_pixel(canvas, image, LEFT))
    _click(canvas, qtbot, TOP, ctrl)  # toggles it off
    assert session.selection == ["F:Box1:front"]
    _click(canvas, qtbot, LEFT)  # plain click replaces
    assert session.selection == ["F:Box1:left"]


def test_click_on_empty_space_and_escape_clear(box, session, window, qtbot):
    canvas = box
    _click(canvas, qtbot, TOP)
    assert session.selection == ["F:Box1:top"]
    _click(canvas, qtbot, FAR_CORNER)
    assert session.selection == []
    assert canvas.scene.selected_ids() == []
    assert window.findChild(QLabel, "status:selection").text() == ""
    _click(canvas, qtbot, TOP)
    _click(canvas, qtbot, FRONT, Qt.KeyboardModifier.ControlModifier)
    _click(canvas, qtbot, FAR_CORNER, Qt.KeyboardModifier.ControlModifier)  # Ctrl + empty keeps the selection
    assert len(session.selection) == 2
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert session.selection == []
    _park_cursor(canvas)
    assert _is_grey(_pixel(canvas, _screen(canvas), TOP))


def test_escape_clears_a_navigation_mode_before_the_selection(box, session, qtbot):
    canvas = box
    _click(canvas, qtbot, TOP)
    session.run("view.orbit")
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert canvas.mode is None and session.selection == ["F:Box1:top"]
    qtbot.keyClick(canvas, Qt.Key.Key_Escape)
    assert session.selection == []


def test_browser_body_selection_highlights_the_body_in_the_view(box, session, window, qtbot):
    canvas = box
    browser = window.region("browser")
    item = browser.body_items()[0]
    assert item.text(0) == "Body1"
    rect = browser.tree.visualItemRect(item)
    qtbot.mouseClick(browser.tree.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
    assert session.selection == ["Body1"]
    assert canvas.scene.selected_ids() == ["Body1"]
    _park_cursor(canvas)
    image = _screen(canvas)
    assert _is_blue(_pixel(canvas, image, TOP)) and _is_blue(_pixel(canvas, image, FRONT)) and _is_blue(_pixel(canvas, image, LEFT))
    assert window.findChild(QLabel, "status:selection").text() == "1 Body selected"
    # picking a face in the view replaces the body selection and the browser follows
    _click(canvas, qtbot, TOP)
    assert session.selection == ["F:Box1:top"]
    assert not item.isSelected()
    _park_cursor(canvas)
    image = _screen(canvas)
    assert _is_blue(_pixel(canvas, image, TOP)) and _is_grey(_pixel(canvas, image, FRONT))


def test_selection_set_from_the_session_shows_in_the_view(box, session, qtbot):
    canvas = box
    session.set_selection(["F:Box1:front", "E:Box1:front|Box1:top"])
    assert sorted(canvas.scene.selected_ids()) == ["E:Box1:front|Box1:top", "F:Box1:front"]
    _park_cursor(canvas)
    image = _screen(canvas)
    assert _is_blue(_pixel(canvas, image, FRONT)) and _is_grey(_pixel(canvas, image, TOP))
    session.run("select.clear")
    assert session.selection == [] and canvas.scene.selected_ids() == []
    assert _is_grey(_pixel(canvas, _screen(canvas), FRONT))


def test_selection_survives_a_regeneration(box, session, qtbot):
    """The history changed (undo, a new feature): the view rebuilds its
    shapes and shows the same selection again."""
    canvas = box
    _click(canvas, qtbot, TOP)
    add_box(session, name="Box2", size=(5, 5, 5))
    assert session.selection == ["F:Box1:top"]
    assert canvas.scene.selected_ids() == ["F:Box1:top"]


def test_selection_filter_api(box, session, qtbot):
    canvas = box
    assert canvas.selection_filter() == {"face", "edge", "vertex"}
    canvas.set_selection_filter(["edge"])
    _click(canvas, qtbot, TOP_OFF_CENTRE)
    assert session.selection == []  # faces are not pickable now
    _click(canvas, qtbot, TOP_FRONT_EDGE)
    assert session.selection == ["E:Box1:front|Box1:top"]
    canvas.set_selection_filter(["body"])
    assert session.selection == []  # changing the filter clears
    _click(canvas, qtbot, TOP)
    assert session.selection == ["Body1"]
    with pytest.raises(ValueError, match="Unknown selection kinds"):
        canvas.set_selection_filter(["wire"])
    canvas.set_selection_filter(["face", "edge", "vertex"])
    _click(canvas, qtbot, TOP)
    assert session.selection == ["F:Box1:top"]


def test_pick_tolerance_scales_with_the_display(canvas):
    from jjcad.ui.viewer.scene import PICK_TOLERANCE

    assert canvas.scene.pick_tolerance == max(1, round(PICK_TOLERANCE * canvas.devicePixelRatioF()))
    # OCCT adds the entities' own sensitivity on top of the custom tolerance
    assert canvas.scene.context.PixelTolerance() >= canvas.scene.pick_tolerance


def test_viewcube_click_does_not_change_the_selection(box, session, qtbot):
    from tests.ui.test_viewer import find_viewcube_pixel

    canvas = box
    _click(canvas, qtbot, TOP)
    cube = canvas.scene.decoration("viewcube")
    cube.set_duration(0.0)
    pixel = find_viewcube_pixel(canvas)
    assert pixel is not None
    canvas.repaint()
    qtbot.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=logical_point(canvas, *pixel))
    qtbot.waitUntil(lambda: not cube.animating())
    assert session.selection == ["F:Box1:top"]
