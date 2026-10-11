"""Qt application entry: load plugins, build the session and the host window."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from jjcad.core import logging_setup
from jjcad.core.plugins import plugin_manager
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from jjcad.ui.theme import DARK_STYLESHEET

__all__ = ["DARK_STYLESHEET", "MainWindow", "run", "show_crash_dialog"]


def show_crash_dialog(path: Path, exc: BaseException) -> None:
    if QApplication.instance() is None:
        return
    QMessageBox.critical(
        None,
        "JJ CAD crashed",
        f"{type(exc).__name__}: {exc}\n\nA crash report was written to:\n{path}",
    )


def run(argv: list[str]) -> int:
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName("JJ CAD")
    app.setStyleSheet(DARK_STYLESHEET)
    logging_setup.install_crash_handler(show_crash_dialog)
    plugin_manager.load_all(logging_setup.user_plugins_dir())
    session = Session(plugin_manager.registry)
    window = MainWindow(session)
    window.show()
    return app.exec()
