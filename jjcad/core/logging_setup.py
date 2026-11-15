"""Logging and crash reports.

Logs go to ``<app data>/logs/jjcad.log`` (rotating). Unhandled exceptions
are written to ``<app data>/crashes/crash-<timestamp>.txt`` with the
traceback, versions, and the path of the open document. Nothing is uploaded
anywhere. The UI may pass ``on_report`` to show the user where the file went;
``core`` itself never imports Qt.
"""

from __future__ import annotations

import logging
import logging.handlers
import os
import platform
import sys
import traceback
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from types import TracebackType

from jjcad import __version__

APP_NAME = "JJCAD"
log = logging.getLogger(__name__)

# Set by the UI when a document is opened, so crash reports can mention it.
current_document_path: str | None = None


def app_data_dir() -> Path:
    override = os.environ.get("JJCAD_DATA_DIR")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / APP_NAME
    else:  # only used by CI and development, Windows is the target
        base = Path.home() / ".local" / "share" / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def logs_dir() -> Path:
    d = app_data_dir() / "logs"
    d.mkdir(exist_ok=True)
    return d


def crashes_dir() -> Path:
    d = app_data_dir() / "crashes"
    d.mkdir(exist_ok=True)
    return d


def journal_dir() -> Path:
    """Where the records of commands are kept (``jjcad.core.journal``): JJ CAD's own folder, never a design's."""
    d = app_data_dir() / "journal"
    d.mkdir(exist_ok=True)
    return d


def user_plugins_dir() -> Path:
    d = app_data_dir() / "plugins"
    d.mkdir(exist_ok=True)
    return d


def setup_logging(level: int = logging.INFO) -> Path:
    root = logging.getLogger()
    root.setLevel(level)
    path = logs_dir() / "jjcad.log"
    if not any(getattr(h, "_jjcad", False) for h in root.handlers):
        handler = logging.handlers.RotatingFileHandler(
            path, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
        )
        handler._jjcad = True  # type: ignore[attr-defined]
        root.addHandler(handler)
    log.info("JJ CAD %s starting, Python %s on %s", __version__, platform.python_version(), platform.platform())
    return path


def _versions() -> dict[str, str]:
    out = {"jjcad": __version__, "python": platform.python_version(), "platform": platform.platform()}
    for name in ("OCP", "PySide6"):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "?")
        except Exception:  # noqa: BLE001
            out[name] = "not importable"
    return out


def write_crash_report(
    exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None
) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = crashes_dir() / f"crash-{stamp}.txt"
    lines = [f"JJ CAD crash report {stamp}", ""]
    lines += [f"{k}: {v}" for k, v in _versions().items()]
    lines += [f"document: {current_document_path or '(none)'}", "", "Traceback:"]
    lines += traceback.format_exception(exc_type, exc, tb)
    path.write_text("".join(line if line.endswith("\n") else line + "\n" for line in lines), encoding="utf-8")
    return path


def install_crash_handler(on_report: Callable[[Path, BaseException], None] | None = None) -> None:
    previous = sys.excepthook

    def hook(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        try:
            path = write_crash_report(exc_type, exc, tb)
            logging.getLogger("jjcad.crash").critical("Unhandled exception, report at %s", path, exc_info=(exc_type, exc, tb))
            if on_report is not None:
                on_report(path, exc)
        except Exception:  # noqa: BLE001 - the crash handler must never raise
            pass
        previous(exc_type, exc, tb)

    sys.excepthook = hook
