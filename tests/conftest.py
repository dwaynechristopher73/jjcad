"""Shared fixtures and the Qt test platform.

Platform choice: on Windows the suite runs on the native ``windows`` Qt
platform so tests exercise the real window system and style (dock title
painting, fonts). Elsewhere it runs on ``xcb`` when a display exists (the
Linux dev container under Xvfb, which gives the viewer an OpenGL window)
and on ``offscreen`` otherwise. Set ``QT_QPA_PLATFORM`` yourself to override.

Viewer guard: the viewer, picking and screenshot tests skip when the
platform has no OpenGL window (offscreen). On Windows, the target platform,
such a skip is turned into a failure so a broken viewer can never pass CI
quietly.

Any Qt warning fails the test that produced it (``qt_log_level_fail`` in
pyproject). The only ignored messages are ones the *offscreen* platform
plugin itself prints; they are added only when that platform is in use, so
a real font or window warning on Windows is never hidden.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# JJ CAD's own data folder (its record of commands, logs, crash reports, preferences and layout) is never the user's
# while tests run: set here, before any test module is imported, for the whole run and every process it starts. Each
# test still gets a folder of its own (``_isolated_app_data``); this one is what is left when that is taken away (a
# ``monkeypatch.undo()``, a fixture of wider scope, code run while tests are collected), so nothing falls back to
# ``%LOCALAPPDATA%\\JJCAD`` (invariant 7; item E20's review found 78 records written there by one test). The folder is
# the build's own, git-ignored; a record found in it after a run names a test that lost its own folder.
RUN_APP_DATA = Path(__file__).resolve().parents[1] / ".gate" / "appdata" / "pytest"
os.environ["JJCAD_DATA_DIR"] = str(RUN_APP_DATA)

if sys.platform == "win32":
    DEFAULT_PLATFORM = "windows"
elif os.environ.get("DISPLAY"):
    DEFAULT_PLATFORM = "xcb"
else:
    DEFAULT_PLATFORM = "offscreen"
os.environ.setdefault("QT_QPA_PLATFORM", DEFAULT_PLATFORM)
QT_PLATFORM = os.environ["QT_QPA_PLATFORM"]

# Test modules that need a real OpenGL view. They may skip on a platform
# without one, never on Windows.
GL_TEST_MODULES = ("test_viewer", "test_shortcuts", "test_unsaved", "test_layout", "test_relaunch", "test_menu_ticks", "test_picking", "test_picking_scale", "test_screenshot", "test_e2e_window", "test_selection", "test_thumbnail", "test_step_open", "test_benchmark", "test_status_bar", "test_save", "test_recovery", "test_marking_menu", "test_command_search", "test_box_selection", "test_sketch_chunk1", "test_sketch_timing", "test_unsaved_sketch")


@pytest.fixture(scope="session")
def qapp_args():
    """Runs before pytest-qt creates the QApplication: the viewer needs
    depth and stencil buffers on the default surface format."""
    from jjcad.ui.viewer import configure_surface_format

    configure_surface_format()
    return []

# Messages the platform plugin prints that are not the app's doing.
PLATFORM_NOISE: dict[str, list[str]] = {
    "offscreen": [
        "This plugin does not support propagateSizeHints",
        "This plugin does not support raise",
        # The offscreen plugin has no OpenGL: the canvas (a QOpenGLWidget)
        # cannot start there and the viewer tests skip (see the guard below).
        "QOpenGLWidget is not supported on this platform",
        "QOpenGLWidget: Failed to create context",
        # The offscreen plugin ships its own font database and expects a
        # fonts directory PySide6 does not bundle.
        "QFontDatabase: Cannot find font directory",
    ],
}


def platform_noise() -> list[str]:
    return list(PLATFORM_NOISE.get(QT_PLATFORM, []))


UI_TESTS = Path(__file__).resolve().parent / "ui"


def is_ui_test(path) -> bool:
    """A test of the UI tier: any module under ``tests/ui``. The tiers split by folder (chunk 6 item B1): the
    headless folders ``tests/unit``, ``tests/golden`` and ``tests/regen`` need no display (``tests/unit/test_tiers.py``)."""
    return UI_TESTS in Path(path).resolve().parents


def pytest_collection_modifyitems(items):
    noise = platform_noise()
    for item in items:
        if noise:
            item.add_marker(pytest.mark.qt_log_ignore(*noise, extend=True))
        if is_ui_test(item.path):
            item.add_marker(pytest.mark.ui)


_desktop = None


def pytest_configure(config):
    """The memory ceiling on every test process (decision 442, ``tools/memory_ceiling.py``): registered here so every run
    of the suite has it; a run that already named it with ``-p tools.memory_ceiling`` keeps that one. The ``timing``
    marker is registered here, not in ``pyproject.toml``'s pytest table (item M-R22, S292)."""
    from tools import memory_ceiling

    if not config.pluginmanager.is_registered(memory_ceiling):
        config.pluginmanager.register(memory_ceiling, "memory_ceiling")
    config.addinivalue_line(
        "markers",
        "timing: the test judges a wall-clock time (a clock reading against a limit), so its verdict can turn on a busy "
        "machine; tests/unit/test_timing_marker.py holds the rule, docs/testing/timing-tests.md the reading (item M-R22)",
    )


def pytest_collection_finish(session):
    """A run that will show windows (it collected a ``tests/ui`` test) holds the desktop lock until it ends
    (``tools/desktop_lock.py``, chunk 6 item B5), so a hands-on check or a second run cannot share the screen with
    it; a run started inside a holder's lock (the one ``tools/gate.py full`` starts) uses that lock instead."""
    global _desktop
    ui = sum(1 for item in session.items if is_ui_test(item.path))
    if not ui or session.config.option.collectonly:
        return
    import importlib.util

    spec = importlib.util.spec_from_file_location("desktop_lock", Path(__file__).resolve().parents[1] / "tools" / "desktop_lock.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("desktop_lock", module)
    spec.loader.exec_module(module)
    lock = module.DesktopLock(f"pytest, {ui} UI test(s)")
    try:
        lock.acquire()
    except module.DesktopLockTimeout as exc:
        pytest.exit(str(exc), returncode=3)
    _desktop = lock


def pytest_unconfigure(config):
    if _desktop is not None:
        _desktop.release()


def is_gl_test(item) -> bool:
    return item.module is not None and item.module.__name__.rsplit(".", 1)[-1] in GL_TEST_MODULES


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if sys.platform == "win32" and report.skipped and is_gl_test(item):
        report.outcome = "failed"
        report.longrepr = f"Viewer tests must not skip on Windows (the target platform): {report.longrepr}"


@pytest.fixture(autouse=True)
def _isolated_app_data(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("JJCAD_DATA_DIR", str(tmp_path_factory.mktemp("appdata")))


@pytest.fixture
def registry():
    """A clean registry with the built-in solid plugin loaded, torn down after."""
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def box_doc(registry):
    """Document with parameters L, W, H and a parametric box."""
    from jjcad.core.commands import AddFeature, UndoStack
    from jjcad.core.document import Document
    from jjcad.plugins.solid.features import BoxFeature

    doc = Document()
    doc.parameters.update({"L": 40.0, "W": 20.0, "H": 10.0})
    undo = UndoStack()
    undo.push(AddFeature(doc, BoxFeature("Box1", {"length": "L", "width": "W", "height": "H"})))
    return doc, undo
