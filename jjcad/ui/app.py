"""Qt application entry: load plugins, build the session and the host window."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox

from jjcad.core import logging_setup
from jjcad.core.plugins import plugin_manager
from jjcad.core.preferences import Preferences
from jjcad.core.sample import sample_document
from jjcad.core.session import Session
from jjcad.ui import handson_probe, recovery_timer, state_writer
from jjcad.ui.layout_store import layout_path
from jjcad.ui.main_window import MainWindow
from jjcad.ui.theme import DARK_STYLESHEET, FONT_PT
from jjcad.ui.viewer import configure_surface_format

__all__ = ["DARK_STYLESHEET", "MainWindow", "apply_theme", "build", "run", "show_crash_dialog"]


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


def open_path(session: Session, path: str) -> None:
    """Open a ``.jjcad`` project, a STEP file (as a new design, item E19) or a type an add-on registered (a DXF) at launch."""
    from jjcad.core.importers import StepImportError
    from jjcad.kernel.step import is_step_path

    opener = session.registry.file_opener_for(path)
    try:
        if is_step_path(path):
            session.open_step(path)
        elif opener is not None:
            opener.callback(session, path)
        else:
            session.open(path)
            status_bar = getattr(session.ui, "statusBar", None)
            if session.document.open_message and callable(status_bar):  # decision 176, as File > Open says it
                status_bar().showMessage(session.document.open_message)
    except (StepImportError, OSError, ValueError, RuntimeError) as exc:
        QMessageBox.warning(None, "Cannot open file", f"{path}\n\n{exc}")


def build(argv: list[str]) -> tuple[QApplication, MainWindow, Session]:
    """Everything ``run`` does before the event loop: the application, the
    plugins, the session, the window with its saved layout, shown. Tests
    that relaunch the real app use this and drive the window themselves.

    ``--sample`` opens the sample part (box with a filleted edge);
    ``--benchmark`` loads the one-million-triangle mesh with the frame-rate
    readout; a file argument (``.jjcad``, ``.step``, ``.stp``) opens that file."""
    show_sample = "--sample" in argv
    benchmark = "--benchmark" in argv
    files = [a for a in argv[1:] if not a.startswith("-")]
    qt_argv = [a for a in argv if a not in ("--sample", "--benchmark") and a not in files]
    configure_surface_format()
    app = QApplication.instance() or QApplication(qt_argv)
    app.setApplicationName("JJ CAD")
    apply_theme(app)
    handson_probe.hide_text_caret(app)  # test-only: no text caret to blink in a screen grab when JJCAD_HANDSON_RECTS is set
    logging_setup.install_crash_handler(show_crash_dialog)
    plugin_manager.load_all(logging_setup.user_plugins_dir())
    session = Session(plugin_manager.registry)
    session.preferences = Preferences.load()  # preferences.json beside layout.json; defaults when absent
    session.document.display_unit = session.default_design_unit()  # the launch's empty design, as a new one (N26)
    if show_sample:
        session.set_document(sample_document(plugin_manager.registry))
    window = MainWindow(session)
    window.enable_layout_persistence(layout_path())  # last layout back, or the default with a message
    window.show()
    handson_probe.install(window)  # test-only: writes widget screen rects when JJCAD_HANDSON_RECTS is set
    state_writer.install(window, session)  # test-only: keeps the state dump in the file JJCAD_STATE_DUMP names
    recovery_timer.install(window)  # recovery copies while there is something unsaved; a crash's copies offered (item E13)
    handson_probe.shorten_recovery(window)  # test-only: the hands-on check's shorter minute
    if files:
        open_path(session, files[0])
    if benchmark:
        session.invoke("view.benchmark")  # loads now, or when the view comes up
    return app, window, session


def run(argv: list[str]) -> int:
    app, _window, _session = build(argv)
    return app.exec()
