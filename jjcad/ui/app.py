"""Minimal Qt application shell. Phase 1 replaces this with the full layout."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox

from jjcad import __version__
from jjcad.core import logging_setup
from jjcad.core.plugins import plugin_manager

DARK_STYLESHEET = """
QMainWindow, QWidget { background-color: #2b2b2b; color: #d8d8d8; }
QLabel { font-size: 14px; }
"""


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"JJ CAD {__version__}")
        self.resize(1280, 800)
        plugins = ", ".join(sorted(plugin_manager.loaded)) or "none"
        self.status = QLabel(f"JJ CAD {__version__}\nPlugins loaded: {plugins}")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCentralWidget(self.status)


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
    app.setStyleSheet(DARK_STYLESHEET)
    logging_setup.install_crash_handler(show_crash_dialog)
    plugin_manager.load_all(logging_setup.user_plugins_dir())
    window = MainWindow()
    window.show()
    return app.exec()
