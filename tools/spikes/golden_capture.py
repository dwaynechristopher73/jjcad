"""Spike T2a (Phase 2 chunk 6 item T2, ``docs/specs/phase-2-chunk-6.md``): which capture method the golden images use.

Five views (the sample part at home; a sketch in mixed constraint colours; dimensions; a 3 x 2 rectangular pattern
with its copy check boxes; the Move/Copy manipulator) are built in a fresh window 20 times each, ``settle`` before
every capture, and each time captured by four methods:

    grab         canvas.grab(): the canvas and its own children
    host         the canvas host's grab over the canvas's rectangle: the canvas with the overlay and the widgets
                 above it, which are the host's children, not the canvas's (``jjcad/ui/viewer/sketch_overlay.py``)
    render64     the same region rendered into a transparent 64-bit image (``render_host``): every text greyscale
    framebuffer  canvas.grabFramebuffer(): the OpenGL content alone
    screen       grab_canvas(), the screen grab by window handle (the canvas-grab fault's path, KB B8)

Then the three canvas-grab fault tests run 12 times each with ``grab_canvas`` replaced by the chosen method, under
``tools/spikes/canvas_grab/burn.py``'s load, each capture saved: a capture with no sketch blue where the geometry is
fails its test (stop rule (a)).

Run (it needs the sketch fixtures, so copy it in and delete it after, as ``rep_canvas_grab.py`` is run):

    copy tools\\spikes\\golden_capture.py tests\\ui\\sketch\\test_golden_capture_spike.py
    $env:JJCAD_TEST_SCREEN = "1024x728"; $env:SPIKE_OUT = ".gate\\spike_golden"
    python -m pytest tests/ui/sketch/test_golden_capture_spike.py -k views -p no:cacheprovider
    (start python tools\\spikes\\canvas_grab\\burn.py 600 in another process, then)
    $env:SPIKE_METHOD = "render64"; python -m pytest tests/ui/sketch/test_golden_capture_spike.py -k fault -p no:cacheprovider
    python tools/spikes/golden_capture.py .gate\\spike_golden    (the figures; numpy, from the handson extra)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPEATS = int(os.environ.get("SPIKE_REPEATS", "20"))
FAULT_REPEATS = int(os.environ.get("SPIKE_FAULT_REPEATS", "12"))
METHODS = ("grab", "host", "render64", "framebuffer", "screen")
VIEWS = ("part_home", "sketch_colours", "dimensions", "pattern_checks", "move_manipulator")
THRESHOLDS = (0, 8, 16)


def render_host(canvas, fmt: str = "Format_RGBA64_Premultiplied"):
    """The canvas host rendered over the canvas's rectangle into a transparent image. Measured on the RTX PC: the
    screen draws the overlay's text (dimensions, labels) with greyscale anti-aliasing, a translucent layer over the
    OpenGL texture, and an opaque widget's text (a value box) with ClearType's coloured fringes; ``grab`` (an opaque
    pixmap) and an ARGB32 image give every text ClearType, and a 64-bit image every text greyscale."""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QImage, QRegion

    ratio = canvas.devicePixelRatioF()
    image = QImage(round(canvas.width() * ratio), round(canvas.height() * ratio), getattr(QImage.Format, fmt))
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    canvas.parentWidget().render(image, QPoint(0, 0), QRegion(canvas.geometry()))
    return image


def capture(method: str, window, canvas):
    from PySide6.QtGui import QImage

    from tests.ui.sketch.conftest import grab_canvas

    if method == "grab":
        image = canvas.grab().toImage()
    elif method == "host":
        image = canvas.parentWidget().grab(canvas.geometry()).toImage()
    elif method == "render32":
        image = render_host(canvas, "Format_ARGB32_Premultiplied")
    elif method == "render64":
        image = render_host(canvas)
    elif method == "framebuffer":
        image = canvas.grabFramebuffer()
    else:
        image = grab_canvas(window, canvas)[0]
    return image.convertToFormat(QImage.Format.Format_RGB888)


def build(view: str, window, canvas, session, qtbot) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from jjcad.solver.backend import ORIGIN
    from tests.ui.sketch.conftest import LEFT, at, click, key, move_to, settle, start_sketch_on_xy
    from tests.unit.sketch.conftest import rectangle

    if view == "part_home":
        settle(qtbot, canvas, 3)
        return
    ed = start_sketch_on_xy(qtbot, canvas, session)
    sketch = ed.sketch
    if view == "sketch_colours":
        sketch.add_line((-45.0, 20.0), (-15.0, 32.0))  # free
        rectangle(sketch, -40.0, -25.0, 25.0, 15.0)  # partly constrained
        circle = sketch.add_circle((0.0, 0.0), 6.0)  # fully constrained: on the origin, a diameter
        sketch.add_constraint("coincident", [f"{circle.id}.center", ORIGIN])
        sketch.add_dimension("diameter", [circle.id], 12.0, dimension_id=session.document.allocate_dimension_id())
    elif view == "dimensions":
        line = sketch.add_line((-40.0, -20.0), (0.0, -20.0))
        sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 40.0, dimension_id=session.document.allocate_dimension_id())
        circle = sketch.add_circle((20.0, 10.0), 8.0)
        sketch.add_dimension("diameter", [circle.id], 16.0, dimension_id=session.document.allocate_dimension_id())
    elif view == "pattern_checks":
        from tests.ui.sketch.test_sketch_chunk5_offset import choose_direction
        from tests.ui.sketch.test_sketch_chunk5_pattern import RADIUS, SEED, retype
        from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

        sketch.add_circle(SEED, RADIUS)
        ed.commit("Spike geometry")
        settle(qtbot, canvas, 3)
        ed.set_selection([next(iter(sketch.entities))])
        qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)
        QApplication.instance().processEvents()
        dialog = window.region("command_dialogs").active_widget
        choose_direction(qtbot, type("D", (), {"direction": dialog.distance_type})(), "Spacing")
        retype(qtbot, dialog.distance[1], "20")
        retype(qtbot, dialog.quantity[2], "2")
        retype(qtbot, dialog.distance[2], "15")
        move_to(canvas, at(canvas, session, -50.0, 35.0))
        settle(qtbot, canvas, 3)
        return
    elif view == "move_manipulator":
        from tests.ui.sketch.test_sketch_chunk5_move import RECT, side_mids

        rectangle(sketch, *RECT)
        ed.commit("Spike geometry")
        settle(qtbot, canvas, 3)
        key(qtbot, window, Qt.Key.Key_M)
        for m in side_mids(*RECT):
            click(qtbot, canvas, at(canvas, session, *m))
        move_to(canvas, at(canvas, session, -60.0, 40.0))
        settle(qtbot, canvas, 3)
        return
    ed.commit("Spike geometry")
    move_to(canvas, at(canvas, session, -60.0, 40.0))
    settle(qtbot, canvas, 3)


def out_dir() -> Path:
    return Path(os.environ.get("SPIKE_OUT", ".gate/spike_golden"))


@pytest.mark.parametrize("repeat", range(REPEATS))
@pytest.mark.parametrize("view", VIEWS)
def test_views(window, canvas, session, qtbot, view, repeat):
    from tests.ui.sketch.conftest import settle

    build(view, window, canvas, session, qtbot)
    folder = out_dir() / "views" / view
    folder.mkdir(parents=True, exist_ok=True)
    for method in METHODS:
        settle(qtbot, canvas)
        image = capture(method, window, canvas)
        assert image.save(str(folder / f"{method}_{repeat:02d}.png")), method


FAULT_TESTS = {
    "zone": ("tests.ui.sketch.test_sketch_chunk3_dimension_tool", "test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter"),
    "sweep": ("tests.ui.sketch.test_sketch_chunk4_arcs", "test_center_point_arc_sweep_follows_the_cursor_both_ways"),
    "table": ("tests.ui.sketch.test_sketch_chunk4_arcs", "test_the_parameters_table_takes_a_sweep_as_an_angle"),
}


@pytest.mark.parametrize("repeat", range(FAULT_REPEATS))
@pytest.mark.parametrize("name", list(FAULT_TESTS))
def test_fault(window, canvas, session, qtbot, monkeypatch, name, repeat):
    """A fault test with its screen grabs taken by the chosen method, each saved."""
    import importlib

    module_name, test_name = FAULT_TESTS[name]
    module = importlib.import_module(module_name)
    method = os.environ.get("SPIKE_METHOD", "render64")
    folder = out_dir() / "fault" / name
    folder.mkdir(parents=True, exist_ok=True)
    count = [0]

    def chosen(window_, canvas_):
        image = capture(method, window_, canvas_)
        image.save(str(folder / f"{repeat:02d}_{count[0]:02d}.png"))
        if method != "screen":  # the screen grab of the same moment beside it, to compare what the user sees
            capture("screen", window_, canvas_).save(str(folder / f"{repeat:02d}_{count[0]:02d}_screen.png"))
        count[0] += 1
        return image, canvas_.devicePixelRatioF()

    monkeypatch.setattr(module, "grab_canvas", chosen)
    getattr(module, test_name)(window, canvas, session, qtbot)
    assert count[0] > 0, "the test took no grab"


# ---------------------------------------------------------------------------- the figures
def _load(path: Path):
    import numpy as np
    from PIL import Image

    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def _differing(a, b, threshold: int):
    import numpy as np

    if a.shape != b.shape:
        return None
    return (np.abs(a - b) > threshold).any(axis=2)


def _largest_cluster(mask) -> int:
    """The largest eight-connected cluster of True pixels (a flood fill; the masks here are sparse)."""
    import numpy as np

    seen = np.zeros_like(mask, dtype=bool)
    best = 0
    h, w = mask.shape
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack, size = [(y, x)], 0
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            size += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        best = max(best, size)
    return best


def analyse(root: Path) -> None:
    views = root / "views"
    print(f"# T2a figures from {root}")
    print("\n## Repeats of one view by one method, against repeat 00: the worst over the repeats")
    print("| view | method | size | differing px at 0 / 8 / 16 | worst % at 16 | largest cluster at 16 |")
    print("|---|---|---|---|---|---|")
    for view in VIEWS:
        for method in METHODS:
            files = sorted((views / view).glob(f"{method}_*.png"))
            if not files:
                continue
            first = _load(files[0])
            worst = {t: 0 for t in THRESHOLDS}
            cluster = 0
            for other in files[1:]:
                b = _load(other)
                for t in THRESHOLDS:
                    d = _differing(first, b, t)
                    n = -1 if d is None else int(d.sum())
                    worst[t] = max(worst[t], n)
                    if t == 16 and d is not None and n:
                        cluster = max(cluster, _largest_cluster(d))
            pct = 100.0 * worst[16] / (first.shape[0] * first.shape[1])
            print(f"| {view} | {method} | {first.shape[1]} x {first.shape[0]} | {worst[0]} / {worst[8]} / {worst[16]} | {pct:.4f} | {cluster} |")
    print("\n## Between methods, repeat 00 (differing px at 0 / 8 / 16, and the share at 16)")
    pairs = (("render64", "screen"), ("render64", "host"), ("host", "screen"), ("host", "grab"), ("framebuffer", "screen"))
    print("| view | " + " | ".join(f"{a} vs {b}" for a, b in pairs) + " |")
    print("|---|" + "---|" * len(pairs))
    for view in VIEWS:
        imgs = {m: _load(views / view / f"{m}_00.png") for m in METHODS if (views / view / f"{m}_00.png").exists()}
        cells = []
        for a, b in pairs:
            if a in imgs and b in imgs:
                ds = [_differing(imgs[a], imgs[b], t) for t in THRESHOLDS]
                if ds[0] is None:
                    cells.append(f"sizes differ {imgs[a].shape} {imgs[b].shape}")
                    continue
                total = ds[0].size
                cells.append(" / ".join(str(int(d.sum())) for d in ds) + f" ({100.0 * ds[2].sum() / total:.3f} %)")
            else:
                cells.append("-")
        print(f"| {view} | " + " | ".join(cells) + " |")
    fault = root / "fault"
    if fault.exists():
        print("\n## The fault tests' captures under load")
        for name in FAULT_TESTS:
            files = sorted((fault / name).glob("*.png"))
            print(f"- {name}: {len(files)} captures")


if __name__ == "__main__":
    analyse(Path(sys.argv[1] if len(sys.argv) > 1 else ".gate/spike_golden"))
