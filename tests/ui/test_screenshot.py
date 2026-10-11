"""Phase 1 screenshot test: the reference scene (the sample part, isometric,
fitted, shaded, no ViewCube) rendered offscreen at a fixed size matches
``tests/golden/viewer/reference_scene.png``.

The comparison is renderer-tolerant (see ``imagecompare.py``) so the same
golden passes on Mesa llvmpipe in CI and on a real GPU. Set
``JJCAD_UPDATE_GOLDEN=1`` to rewrite the golden on purpose; say so in the
commit message.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from jjcad.core.sample import sample_document
from jjcad.ui.viewer.scene import BACKGROUND
from tests.ui import imagecompare
from tests.ui.conftest import OUTPUT_DIR, png_to_image, save_output

GOLDEN = Path(__file__).resolve().parents[1] / "golden" / "viewer" / "reference_scene.png"
SIZE = (640, 480)
BG = tuple(round(c * 255) for c in BACKGROUND)


def render_reference_scene(canvas, session) -> bytes:
    session.set_document(sample_document(session.registry))
    session.run("view.iso")
    return canvas.scene.dump(*SIZE, decorations=False, fit=True)


def test_reference_scene_matches_golden(canvas, session):
    actual_png = render_reference_scene(canvas, session)
    if os.environ.get("JJCAD_UPDATE_GOLDEN") == "1":
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_bytes(actual_png)
        pytest.fail("Golden rewritten from this renderer; unset JJCAD_UPDATE_GOLDEN and rerun")
    assert GOLDEN.is_file(), f"Missing golden {GOLDEN}; run once with JJCAD_UPDATE_GOLDEN=1"
    actual = png_to_image(actual_png)
    golden = png_to_image(GOLDEN.read_bytes())
    report = imagecompare.compare(actual, golden, BG)
    if not report.ok:
        save_output("reference_scene_actual.png", actual_png)
        imagecompare.diff_image(actual, golden, BG).save(str(OUTPUT_DIR / "reference_scene_diff.png"))
    renderer = canvas.renderer_info().get("renderer", "?")
    assert report.ok, f"{report}; renderer {renderer}; actual and diff written to {OUTPUT_DIR}"


def test_comparison_rejects_a_different_scene(canvas, session):
    """The tolerance is not so wide that a wrong view passes."""
    reference = png_to_image(render_reference_scene(canvas, session))
    session.run("view.top")
    top = png_to_image(canvas.scene.dump(*SIZE, decorations=False))
    assert not imagecompare.compare(top, reference, BG).ok
    session.run("view.iso")
    canvas.scene.zoom(1.5)
    zoomed = png_to_image(canvas.scene.dump(*SIZE, decorations=False))
    assert not imagecompare.compare(zoomed, reference, BG).ok
    same = png_to_image(render_reference_scene(canvas, session))
    assert imagecompare.compare(same, reference, BG).ok


def test_dump_is_independent_of_the_canvas_shape(canvas, session, window, qapp, qtbot):
    """The Windows runner's canvas is a different shape from the one that made
    the golden (CI run 14 failed on exactly this); a fitted dump must not care."""
    wide = png_to_image(render_reference_scene(canvas, session))
    size = window.size()
    window.resize(max(size.width() - 300, window.minimumSizeHint().width()), size.height())
    qapp.processEvents()
    qtbot.waitUntil(lambda: canvas.scene.size()[0] < round(size.width() * canvas.devicePixelRatioF()) - 150)
    narrow = png_to_image(render_reference_scene(canvas, session))
    report = imagecompare.compare(narrow, wide, BG)
    window.resize(size)
    qapp.processEvents()
    assert report.ok, report
    assert report.iou > 0.99, report
