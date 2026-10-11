"""UI fixtures: a registry with the built-in shell and solid plugins, a
session, and the host window."""

from __future__ import annotations

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from jjcad.ui.theme import DARK_STYLESHEET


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


@pytest.fixture
def window(qtbot, qapp, session):
    qapp.setStyleSheet(DARK_STYLESHEET)
    window = MainWindow(session)
    qtbot.addWidget(window)
    window.resize(1280, 800)
    window.show()
    qtbot.waitExposed(window)
    return window
