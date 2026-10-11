"""The app starts with zero Qt warnings.

``qt_log_level_fail = WARNING`` in pyproject already fails any test that
logs a Qt warning; this test exercises the real launch path (all built-in
plugins, theme, host window) and asserts explicitly.
"""

from __future__ import annotations

import re

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui import theme
from jjcad.ui.app import apply_theme
from jjcad.ui.main_window import MainWindow

# The offscreen platform plugin used for tests prints this on every window
# show; it is the test platform talking, not the app (ignored in pyproject).
PLATFORM_NOISE = (
    "This plugin does not support propagateSizeHints()",
    "This plugin does not support raise()",
)


def test_launch_emits_no_qt_warnings(qtbot, qapp, qtlog):
    global_registry.clear()
    manager = PluginManager(global_registry)
    try:
        loaded = manager.load_all()
        assert {p.name for p in loaded} >= {"shell", "solid"}
        apply_theme(qapp)
        window = MainWindow(Session(global_registry))
        qtbot.addWidget(window)
        window.show()
        qtbot.waitExposed(window)
        for dock in window.docks.values():
            dock.setFloating(True)  # repaints every dock title bar
            dock.setFloating(False)
        qapp.processEvents()
    finally:
        manager.unload_all()
        global_registry.clear()
    records = [r.message for r in qtlog.records if not r.message.startswith(PLATFORM_NOISE)]
    assert records == []


def test_theme_fonts_are_point_sized():
    """A pixel-size font reports pointSize() -1, which the Windows style turns
    into 'QFont::setPointSize: Point size <= 0 (-1)' when painting dock titles."""
    assert f"font-size: {theme.FONT_PT}pt" in theme.DARK_STYLESHEET
    sizes = re.findall(r"font-size:\s*([^;]+);", theme.DARK_STYLESHEET)
    assert sizes and all(value.strip().endswith("pt") for value in sizes), sizes
