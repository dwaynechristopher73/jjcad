"""The Phase 0 shell: a dark window opens and reports loaded plugins."""

from jjcad import __version__
from jjcad.core.plugins import plugin_manager
from jjcad.ui.app import DARK_STYLESHEET, MainWindow


def test_main_window_opens(qtbot, registry):
    plugin_manager.loaded = {"solid": object()}  # what load_all() would leave behind
    try:
        window = MainWindow()
        qtbot.addWidget(window)
        window.show()
        qtbot.waitExposed(window)
        assert window.isVisible()
        assert window.windowTitle() == f"JJ CAD {__version__}"
        assert "solid" in window.status.text()
    finally:
        plugin_manager.loaded = {}


def test_dark_theme_applied(qtbot, qapp):
    qapp.setStyleSheet(DARK_STYLESHEET)
    assert "#2b2b2b" in qapp.styleSheet()
