"""The golden-image harness (Phase 2 chunk 6 item T2, ``docs/specs/phase-2-chunk-6.md``): the ``golden`` fixture, the
window the goldens are made in, the machine profile and the collection rule.

``golden(name, region="canvas", masks=())`` captures the canvas as the user sees it and compares it with
``tests/golden/screen/<name>.png`` by ``tools/golden.py``'s rule (T, P and A, set from spike T2a's measured noise:
``tools/spikes/golden_capture.py``, S33). The capture renders the canvas host over the canvas's rectangle into a
transparent 64-bit image: the OpenGL view with the overlay and the widgets above it (the host's children, not the
canvas's: ``canvas.grab()`` leaves the overlay out), never the screen grab of the canvas-grab fault (KB B8), with the
overlay's text in greyscale as the screen shows it (spike T2a). A failing golden writes its before, after and diff
images to ``golden_pending/<name>/`` and fails naming any library or driver version changed since its approval; a
golden test with no approved golden writes its candidate there and is skipped as NEW-VIEW, which ``tools/gate.py``
lists by name and lets pass (decision 108); ``python tools/golden.py promote`` is the only writer under
``tests/golden/screen``.

The window is built for the simulated 1024 x 728 screen on whatever real display (``tests/ui/conftest.py``'s
``simulated_screen``), so the canvas has one size every run; the view comes from the named cameras and a fit; the
preferences come from the isolated app data folder (``tests/conftest.py``). A golden test runs only where the
renderer, the screen size and the device pixel ratio match its golden's profile; elsewhere it is deselected at
collection with one line naming both renderers (D1). With no approved golden yet, a software renderer (the runner's
llvmpipe) deselects it: goldens are made on a GPU.

The final compare settings (spike T2a, 2026-10-29, S33): the worst difference between repeats of one view was 0 pixels,
even at threshold 0, over 20 fresh windows of each of five views, so T 16, P 0.1 % and A 40, the starting values.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from importlib import metadata
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QRegion

REPO = Path(__file__).resolve().parents[2]
SIMULATED = (1024, 728)


def _tool():
    """``tools/golden.py``, entered in ``sys.modules`` first (KB B14)."""
    if "golden_tool" in sys.modules:
        return sys.modules["golden_tool"]
    spec = importlib.util.spec_from_file_location("golden_tool", REPO / "tools" / "golden.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["golden_tool"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


tool = _tool()


# ---------------------------------------------------------------------------- capture
def capture(canvas) -> QImage:
    """The canvas as the user sees it, as RGB888 (spike T2a's ``render64``)."""
    ratio = canvas.devicePixelRatioF()
    image = QImage(round(canvas.width() * ratio), round(canvas.height() * ratio), QImage.Format.Format_RGBA64_Premultiplied)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    canvas.parentWidget().render(image, QPoint(0, 0), QRegion(canvas.geometry()))
    return image.convertToFormat(QImage.Format.Format_RGB888)


def rgb_bytes(image: QImage) -> bytes:
    """An RGB888 image's pixels, row after row, without the rows' padding."""
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    width, height, line = image.width(), image.height(), image.bytesPerLine()
    bits = bytes(image.constBits())
    return b"".join(bits[y * line : y * line + width * 3] for y in range(height))


def from_rgb_bytes(data: bytes, width: int, height: int) -> QImage:
    return QImage(data, width, height, width * 3, QImage.Format.Format_RGB888).copy()


# ---------------------------------------------------------------------------- the machine profile
def gl_strings() -> tuple[str, str]:
    """The OpenGL renderer and version strings of this process's default context."""
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext

    surface = QOffscreenSurface()
    surface.create()
    context = QOpenGLContext()
    if not context.create() or not context.makeCurrent(surface):
        return "no OpenGL", ""
    try:
        functions = context.functions()
        return str(functions.glGetString(0x1F01) or ""), str(functions.glGetString(0x1F02) or "")  # GL_RENDERER, GL_VERSION
    finally:
        context.doneCurrent()


def machine_profile() -> dict:
    import PySide6
    from PySide6.QtCore import qVersion
    from PySide6.QtGui import QGuiApplication

    screen = QGuiApplication.primaryScreen()
    renderer, version = gl_strings()
    try:
        ocp = metadata.version("cadquery-ocp")
    except metadata.PackageNotFoundError:
        ocp = "not installed"
    return {
        "renderer": renderer,
        "gl_version": version,
        "screen": [screen.size().width(), screen.size().height()],
        "device_pixel_ratio": screen.devicePixelRatio(),
        "simulated_screen": f"{SIMULATED[0]}x{SIMULATED[1]}",
        "qt": qVersion(),
        "pyside6": PySide6.__version__,
        "ocp": ocp,
    }


def golden_profile(name: str, screen: Path | None = None) -> dict | None:
    path = (screen or tool.SCREEN) / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def deselect(config, items, here: dict | None = None, screen: Path | None = None) -> None:
    """``pytest_collection_modifyitems`` for the golden tests (called from ``tests/ui/conftest.py``): each golden test
    runs only where ``tools/golden.py``'s ``runs_here`` says (D1); the others are deselected, and one line gives the
    counts, which ``tools/gate.py`` prints in its golden summary, with the first reason naming both renderers."""
    goldens = [item for item in items if item.get_closest_marker("golden")]
    if not goldens:
        return
    if here is None:
        from PySide6.QtWidgets import QApplication

        if QApplication.instance() is None:  # the GL query needs the application; pytest-qt reuses this one
            from jjcad.ui.viewer import configure_surface_format

            configure_surface_format()
            QApplication([])
        here = machine_profile()
    dropped, reasons = [], []
    for item in goldens:
        ok, why = tool.runs_here(golden_profile(item.get_closest_marker("golden").args[0], screen), here)
        if not ok:
            dropped.append(item)
            reasons.append(why)
    if dropped:
        items[:] = [item for item in items if item not in dropped]
        config.hook.pytest_deselected(items=dropped)
    line = f"golden tests: {len(goldens)} collected, {len(dropped)} deselected" + (f": {reasons[0]}" if reasons else "")
    reporter = config.pluginmanager.get_plugin("terminalreporter")
    if reporter is not None:
        reporter.write_line(line)
    else:
        print(line)


# ---------------------------------------------------------------------------- the fixtures
@pytest.fixture
def golden_window(qtbot, qapp, session, dialog_answers):
    """The main window built for the simulated 1024 x 728 screen, whatever ``JJCAD_TEST_SCREEN`` says."""
    from jjcad.ui.app import apply_theme
    from jjcad.ui.main_window import MainWindow
    from tests.ui.conftest import activate, discard_changes, simulated_screen

    apply_theme(qapp)
    window = MainWindow(session, available_geometry=simulated_screen(*SIMULATED))
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()
    activate(window, qtbot)
    return window


@pytest.fixture
def golden_canvas(golden_window, qtbot):
    from tests.ui.conftest import require_scene

    canvas = require_scene(golden_window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    return canvas


def check_golden(canvas, qtbot, name: str, masks=(), screen: Path | None = None, pending: Path | None = None):
    """The canvas compared with ``screen/<name>.png`` (``tests/golden/screen`` unless given): the comparison when it
    passes; NEW-VIEW (a skip) with the candidate written when there is no golden; a failure with the before, after and
    diff images and the figures written to ``pending/<name>`` (``golden_pending`` unless given) when it differs."""
    from tests.ui.sketch.conftest import settle

    screen, pending = screen or tool.SCREEN, pending or tool.PENDING
    settle(qtbot, canvas, 3)
    image = capture(canvas)
    width, height = image.width(), image.height()
    after = rgb_bytes(image)
    here = machine_profile()
    settings = {"T": tool.T, "P": tool.P, "A": tool.A}
    folder = pending / name
    approved = screen / f"{name}.png"
    if not approved.is_file():
        if folder.is_dir():
            shutil.rmtree(folder)  # no earlier reading or image stays beside this picture (T2's third review)
        folder.mkdir(parents=True)
        image.save(str(folder / "after.png"))
        info = {"name": name, "state": "NEW-VIEW", "profile": here, "settings": settings, "size": [width, height]}
        (folder / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        pytest.skip(f"NEW-VIEW {name}: no approved golden; candidate written to {pending.name}/{name}")
    profile = golden_profile(name, screen) or {}
    settings.update({k: v for k, v in profile.get("compare_settings", {}).items() if k in ("T", "P", "A")})
    before_image = QImage(str(approved)).convertToFormat(QImage.Format.Format_RGB888)
    if (before_image.width(), before_image.height()) != (width, height):
        result = tool.Comparison(width, height, settings=settings)
        result.size_mismatch = f"the sizes differ: the golden is {before_image.width()} x {before_image.height()}, the canvas {width} x {height}"
    else:
        result = tool.compare(rgb_bytes(before_image), after, width, height, settings["T"], settings["P"], settings["A"], masks)
    if result.ok:
        if folder.is_dir():
            shutil.rmtree(folder)
        return result
    versions = tool.version_changes(profile, here)
    if folder.is_dir():
        shutil.rmtree(folder)  # no image from an earlier failure stays beside this one's (T2's second review)
    folder.mkdir(parents=True)
    before_image.save(str(folder / "before.png"))
    image.save(str(folder / "after.png"))
    if not result.size_mismatch:
        from_rgb_bytes(tool.diff_image(after, result), width, height).save(str(folder / "diff.png"))
    info = {"name": name, "state": "FAIL", "profile": here, "settings": settings, "figures": result.figures(), "versions": versions}
    (folder / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    pytest.fail(
        f"golden {name} differs: {result.reason()}"
        + (f"; versions changed since its approval: {versions}" if versions else "")
        + f"; before, after{'' if result.size_mismatch else ' and diff'} in {pending.name}/{name}",
        pytrace=False,
    )


@pytest.fixture
def golden(request, golden_canvas, qtbot):
    """``golden(name, region="canvas", masks=())``: the canvas compared with its approved golden (``check_golden``)."""
    marker = request.node.get_closest_marker("golden")
    assert marker is not None, "a golden test carries @pytest.mark.golden(name)"

    def check(name: str, region: str = "canvas", masks=()):
        assert name == marker.args[0], f"the test is marked golden({marker.args[0]!r}) but checks {name!r}"
        if region != "canvas":
            raise ValueError(f"no golden region {region!r}: only the canvas")
        return check_golden(golden_canvas, qtbot, name, masks)

    return check
