"""UI fixtures: a registry with the built-in shell and solid plugins, a
session, and the host window."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRect

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from jjcad.ui.app import apply_theme


@pytest.fixture
def manager():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.shell", "builtin")
    yield manager
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def session(manager):
    return Session(global_registry)


# A roomy simulated display, so layout tests see the same window size on
# every platform (the offscreen screen is only 800 x 600).
TEST_SCREEN = QRect(0, 0, 1600, 1000)


@pytest.fixture
def window(qtbot, qapp, session):
    apply_theme(qapp)
    window = MainWindow(session, available_geometry=TEST_SCREEN)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()  # deferred frame-aware refit
    return window
