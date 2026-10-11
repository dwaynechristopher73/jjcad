"""UI fixtures: a registry with the built-in shell and solid plugins, a
session, and the host window."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QGuiApplication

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


def simulated_screen(width: int, height: int) -> QRect:
    """A simulated display for layout tests, clamped to the real screen.

    On the native Windows platform the window manager clamps any window
    larger than the display and Qt warns, so a simulated screen may be
    smaller than the real one but never larger.
    """
    real = QGuiApplication.primaryScreen().availableGeometry()
    return QRect(real.x(), real.y(), min(width, real.width()), min(height, real.height()))


@pytest.fixture
def window(qtbot, qapp, session):
    """The host window sized from the real available screen (no simulation),
    so layout tests never depend on a display size the machine lacks."""
    apply_theme(qapp)
    window = MainWindow(session)
    qtbot.addWidget(window)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()  # deferred frame-aware refit
    return window
