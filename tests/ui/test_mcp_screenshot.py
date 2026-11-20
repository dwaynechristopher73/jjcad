"""The MCP add-on's ``screenshot`` (Phase 2.5 item E8): the design drawn off screen through the viewer's own scene, read
against the window's view of the same design. In the UI tier because the picture needs OpenGL, which the hosted headless
job has not."""

from __future__ import annotations

from PySide6.QtGui import QColor, QImage

from jjcad.plugins.mcp.screenshot import render_png
from jjcad.ui.viewer.scene import BACKGROUND
from tests.ui.conftest import add_box, png_to_image

TOLERANCE = 12  # per channel: the same scene, styles and lights in both views


def rgb(image: QImage, x: int, y: int) -> tuple[int, int, int]:
    colour = QColor(image.pixel(x, y))
    return colour.red(), colour.green(), colour.blue()


def near(a: tuple[int, int, int], b: tuple[int, int, int]) -> bool:
    return all(abs(p - q) <= TOLERANCE for p, q in zip(a, b))


def test_the_screenshot_draws_the_box_the_window_shows_framed_to_fit_on_the_window_s_background(window, canvas, session, qtbot):
    add_box(session)
    qtbot.wait(150)
    view = canvas.grab().toImage()
    background = tuple(round(channel * 255) for channel in BACKGROUND)
    centre = (view.width() // 2, view.height() // 2)
    body = rgb(view, *centre)
    assert not near(body, background), f"the window's view shows no body at its centre: {body}"

    picture = png_to_image(render_png(session.document, 320, 240))
    assert (picture.width(), picture.height()) == (320, 240)
    for corner in ((2, 2), (317, 2), (2, 237), (317, 237)):
        assert near(rgb(picture, *corner), background), f"the picture's corner {corner} is not the window's background: {rgb(picture, *corner)}"
    # the window's own face at its centre: the same face is at the picture's only when the picture is framed as the
    # window frames the box (a picture left on the launch camera shows the lighter top face there)
    assert near(rgb(picture, 160, 120), body), f"the picture's centre {rgb(picture, 160, 120)} is not the body's colour in the window, {body}"
