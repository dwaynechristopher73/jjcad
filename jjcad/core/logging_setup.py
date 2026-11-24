"""Logging and crash reports.

Logs go to ``<app data>/logs/jjcad.log`` (rotating). Unhandled exceptions
are written to ``<app data>/crashes/crash-<timestamp>.txt`` with the
traceback, versions, the path of the open document and its recovery copy
(``jjcad.core.recovery``). Nothing is uploaded anywhere. The UI may pass
``on_report`` to show the user where the file went; ``core`` itself never
imports Qt.

A native crash (an access violation inside OCCT or Qt) never reaches Python's
hook, so the running app keeps one report open for it
(``install_native_crash_report``; Phase 2.5 item E13):
``<app data>/crashes/native-<timestamp>-<pid>.txt``, its header kept current,
into which ``faulthandler`` writes the Python traceback of every thread as the
process dies. A normal end removes it; the next launch makes the one a crash
left a ``crash-<timestamp>.txt`` and removes one left by a process that was
only ended (``collect_native_crashes``).
"""

from __future__ import annotations

import contextlib
import faulthandler
import logging
import logging.handlers
import os
import platform
import re
import sys
import traceback
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import TextIO

from jjcad import __version__

APP_NAME = "JJCAD"
log = logging.getLogger(__name__)

# The open document's path and its recovery copy's, so crash reports can name them (``note_document``, ``note_recovery``).
current_document_path: str | None = None
current_recovery_path: str | None = None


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


def recovery_dir() -> Path:
    """Where the recovery copies of unsaved work are kept (``jjcad.core.recovery``): JJ CAD's own folder (decision 197)."""
    d = app_data_dir() / "recovery"
    d.mkdir(exist_ok=True)
    return d


def backup_dir() -> Path:
    """Where a saved file's previous versions are kept (``jjcad.core.recovery``): JJ CAD's own folder (decision 197)."""
    d = app_data_dir() / "backup"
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


def _report_header(stamp: str, versions: dict[str, str]) -> list[str]:
    lines = [f"JJ CAD crash report {stamp}", ""]
    lines += [f"{k}: {v}" for k, v in versions.items()]
    return [*lines, f"document: {current_document_path or '(none)'}", f"recovery copy: {current_recovery_path or '(none)'}", "", "Traceback:"]


def write_crash_report(
    exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None
) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = crashes_dir() / f"crash-{stamp}.txt"
    lines = [*_report_header(stamp, _versions()), *traceback.format_exception(exc_type, exc, tb)]
    path.write_text("".join(line if line.endswith("\n") else line + "\n" for line in lines), encoding="utf-8")
    return path


def note_document(path: str | None) -> None:
    """The open document's path, for the crash reports."""
    global current_document_path
    current_document_path = path
    if _native is not None:
        _native.write_header()


def note_recovery(path: str | None) -> None:
    """The open document's recovery copy, for the crash reports; None when it has none."""
    global current_recovery_path
    current_recovery_path = path
    if _native is not None:
        _native.write_header()


_NATIVE_NAME = re.compile(r"^native-(\d{8}-\d{6})-\d+\.txt$")
# what faulthandler writes when a fault ends the process; a Windows exception that is only passing (an RPC status a COM
# call meets inside a file dialog, 0x8001010D) is written too and is no crash
_FATAL = re.compile(r"^(Fatal Python error: |Windows fatal exception: (access violation|stack overflow|in page error|int |float |code 0xc0))", re.MULTILINE)


class _NativeReport:
    """The one report kept open for a native crash of this process."""

    def __init__(self) -> None:
        self.stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.path = crashes_dir() / f"native-{self.stamp}-{os.getpid()}.txt"
        self.versions = _versions()
        self.file: TextIO = open(self.path, "w", encoding="utf-8")  # noqa: SIM115 - open for as long as the process runs
        self.write_header()
        faulthandler.enable(file=self.file, all_threads=True)

    def write_header(self) -> None:
        """The header as it is now, the file's end after it: a fault is written there."""
        with contextlib.suppress(OSError, ValueError):
            self.file.seek(0)
            self.file.truncate()
            self.file.write("\n".join(_report_header(self.stamp, self.versions)) + "\n")
            self.file.flush()

    def close(self) -> None:
        faulthandler.disable()
        with contextlib.suppress(OSError):
            self.file.close()
        with contextlib.suppress(OSError):
            self.path.unlink(missing_ok=True)


_native: _NativeReport | None = None


def install_native_crash_report() -> Path | None:
    """Keep a report open for a native crash of this process (the module); None when it cannot be opened."""
    global _native
    if _native is None:
        try:
            _native = _NativeReport()
        except OSError as exc:
            log.warning("No report is kept for a native crash: %s", exc)
            return None
    return _native.path


def close_native_crash_report() -> None:
    """The process ends normally: the report kept open for a crash goes."""
    global _native
    if _native is not None:
        _native.close()
        _native = None


def collect_native_crashes() -> list[Path]:
    """The reports native crashes left, made ``crash-<timestamp>.txt``; one a process left without a fault in it (it
    was ended from outside) is removed, and one a running JJ CAD holds open is left as it is."""
    kept: list[Path] = []
    for path in sorted(crashes_dir().glob("native-*.txt")):
        name = _NATIVE_NAME.match(path.name)
        if name is None or (_native is not None and path == _native.path):
            continue
        try:
            crashed = _FATAL.search(path.read_text(encoding="utf-8", errors="replace")) is not None
            if not crashed:
                path.unlink()
                continue
            target = path.with_name(f"crash-{name[1]}.txt")
            number = 1
            while target.exists():
                number += 1
                target = path.with_name(f"crash-{name[1]}-{number}.txt")
            path.rename(target)
        except OSError:  # held open by a JJ CAD that runs, or not ours to move
            continue
        log.warning("The last run ended in a native crash, report at %s", target)
        kept.append(target)
    return kept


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
