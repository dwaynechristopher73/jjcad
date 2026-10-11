"""Saving from the app writes a real thumbnail: the model as seen in the
view, 256 x 256, no ViewCube. Saving must not disturb the view: the camera
and the pixels on the canvas are the same before and after, and no frame
with a different picture is painted in between.

The save is a real click on the app bar's Save button (the document has a
path, so no file dialog opens; the native dialog cannot be driven by test
input)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from jjcad.core import fileformat, thumbnail
from jjcad.core.sample import sample_document
from jjcad.ui.viewer.scene import BACKGROUND
from tests.ui.conftest import png_to_image, save_output

BG = tuple(round(c * 255) for c in BACKGROUND)


def _camera(canvas) -> tuple:
    return (*canvas.scene.camera_eye(), *canvas.scene.camera_direction(), canvas.scene.camera_scale())


def _frame(canvas, qapp) -> QImage:
    qapp.processEvents()
    return canvas.grabFramebuffer().convertToFormat(QImage.Format.Format_RGB888)


def _near(colour, rgb, tolerance=20) -> bool:
    return max(abs(colour.red() - rgb[0]), abs(colour.green() - rgb[1]), abs(colour.blue() - rgb[2])) <= tolerance


def test_save_button_writes_a_real_thumbnail_without_disturbing_the_view(canvas, window, session, qtbot, qapp, tmp_path):
    session.set_document(sample_document(session.registry))
    session.run("view.iso")
    session.document.path = str(tmp_path / "part.jjcad")
    canvas.scene.zoom(1.4)  # an arbitrary camera, not the fitted one
    camera_before = _camera(canvas)
    frame_before = _frame(canvas, qapp)
    paints = []
    original = canvas.scene.render_frame

    def counting_render():
        paints.append(True)
        return original()

    canvas.scene.render_frame = counting_render
    try:
        save_button = window.region("app_bar").panels.button("file.save")
        assert save_button is not None and save_button.isEnabled()
        qtbot.mouseClick(save_button, Qt.MouseButton.LeftButton)
        qapp.processEvents()
        frame_after = _frame(canvas, qapp)
    finally:
        canvas.scene.render_frame = original

    # the file
    path = tmp_path / "part.jjcad"
    assert path.is_file() and not session.dirty
    png = fileformat.read_thumbnail(path)
    assert png is not None and not thumbnail.is_placeholder(png)
    image = png_to_image(png)
    save_output("thumbnail.png", png)
    assert (image.width(), image.height()) == (thumbnail.THUMBNAIL_SIZE, thumbnail.THUMBNAIL_SIZE)
    assert _near(image.pixelColor(128, 128), (0, 0, 0), 0) is False  # something there
    assert not _near(image.pixelColor(128, 128), BG)  # the body, not background, in the middle
    for x, y in ((2, 2), (253, 2), (2, 253), (253, 253)):
        assert _near(image.pixelColor(x, y), BG), (x, y, image.pixelColor(x, y).getRgb())
    # fitted: the body reaches close to the edges horizontally, with a margin kept clear
    columns_with_body = [x for x in range(256) if any(not _near(image.pixelColor(x, y), BG) for y in range(0, 256, 8))]
    assert columns_with_body and columns_with_body[0] < 40 and columns_with_body[-1] > 215, (columns_with_body[0], columns_with_body[-1])

    # the view is untouched: same camera, same pixels, and every frame
    # painted during the save showed the same picture
    assert _camera(canvas) == pytest.approx(camera_before, abs=1e-9)  # restored (floating point round trip)
    assert frame_after == frame_before
    assert len(paints) <= 2, len(paints)  # at most the redraw the dump requests
    assert _frame(canvas, qapp) == frame_before


def test_thumbnail_is_none_without_bodies_and_placeholder_is_saved(canvas, session, tmp_path):
    assert canvas.thumbnail() is None
    session.document.path = str(tmp_path / "empty.jjcad")
    session.run("file.save")
    png = fileformat.read_thumbnail(tmp_path / "empty.jjcad")
    assert png is not None and thumbnail.is_placeholder(png)


def test_thumbnail_follows_the_current_orientation(canvas, session):
    session.set_document(sample_document(session.registry))
    session.run("view.top")
    top = png_to_image(canvas.thumbnail())
    session.run("view.front")
    front = png_to_image(canvas.thumbnail())
    assert top != front
    # top view of a 40 x 20 box: wider than tall; front view (40 x 10): even flatter
    def rows_with_body(image):
        return [y for y in range(256) if any(not _near(image.pixelColor(x, y), BG) for x in range(0, 256, 4))]
    assert len(rows_with_body(top)) > len(rows_with_body(front)) > 20
