"""Qt application entry: load plugins, build the session and the host window."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox

from jjcad.core import logging_setup
from jjcad.core.plugins import plugin_manager
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from jjcad.ui.theme import DARK_STYLESHEET, FONT_PT
from jjcad.ui.viewer import configure_surface_format

__all__ = ["DARK_STYLESHEET", "MainWindow", "apply_theme", "run", "show_crash_dialog"]


def apply_theme(app: QApplication) -> None:
    """Dark stylesheet plus a point-sized application font (see ``theme.FONT_PT``)."""
    font = QFont(app.font())
    font.setPointSize(FONT_PT)
    app.setFont(font)
    app.setStyleSheet(DARK_STYLESHEET)


def show_crash_dialog(path: Path, exc: BaseException) -> None:
    if QApplication.instance() is None:
        return
    QMessageBox.critical(
        None,
        "JJ CAD crashed",
        f"{type(exc).__name__}: {exc}\n\nA crash report was written to:\n{path}",
    )


def run(argv: list[str]) -> int:
    """``--sample`` opens the sample part (box with a filleted edge) so the
    viewer has something to show before file import exists."""
    show_sample = "--sample" in argv
    qt_argv = [a for a in argv if a != "--sample"]
    configure_surface_format()
    app = QApplication.instance() or QApplication(qt_argv)
    app.setApplicationName("JJ CAD")
    apply_theme(app)
    logging_setup.install_crash_handler(show_crash_dialog)
    plugin_manager.load_all(logging_setup.user_plugins_dir())
    session = Session(plugin_manager.registry)
    if show_sample:
        session.set_document(sample_document(plugin_manager.registry))
    window = MainWindow(session)
    window.show()
    return app.exec()
