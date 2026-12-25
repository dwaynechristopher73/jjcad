"""Logging and crash reports.

Logs go to ``<app data>/logs/jjcad.log`` (rotating), the MCP server's to
``jjcad-mcp.log`` beside it (``SERVER_LOG``, item E8d), and no two processes
write one (``_log_of_its_own``). Unhandled exceptions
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
import errno
import faulthandler
import logging
import logging.handlers
import os
import platform
import re
import sys
import traceback
import weakref
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import TextIO

from jjcad import __version__

APP_NAME = "JJCAD"
APP_LOG, SERVER_LOG = "jjcad.log", "jjcad-mcp.log"  # the window's and the MCP server's
log = logging.getLogger(__name__)

if sys.platform == "win32":
    import msvcrt

    def take_lock(fd: int) -> None:
        """Hold the file's first byte until ``fd`` closes or the process ends; ``OSError`` where another holds it."""
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

else:  # development only, Windows is the target
    import fcntl

    def take_lock(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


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


HELD = (errno.EACCES, errno.EAGAIN, errno.EDEADLK)  # a lock's refusal that says another process has it


def _log_of_its_own(name: str) -> tuple[Path, int | None]:
    """The log this process writes, ``name``, or ``name`` with a number while another JJ CAD that runs writes that one
    (``jjcad-mcp-2.log``: a second MCP server at once, decision 589), and the lock that says so, held until the process
    ends however it ends (item E8d). Two processes on one file lose lines, a tenth of them where both write at once
    (measured), and Windows refuses the file its turn while both have it open, after which every line is lost. Where
    locks cannot be had (a network folder that takes none) the log is ``name`` with no lock: a launch never waits on it."""
    path = first = logs_dir() / name
    number = 1
    while True:
        try:
            fd = os.open(path.with_suffix(".lock"), os.O_RDWR | os.O_CREAT)
        except OSError:
            return first, None
        try:
            take_lock(fd)
            return path, fd
        except OSError as exc:
            os.close(fd)
            if exc.errno not in HELD:
                return first, None
        number += 1
        path = first.with_name(f"{first.stem}-{number}{first.suffix}")


def setup_logging(level: int = logging.INFO, name: str = APP_LOG) -> Path:
    """The rotating log this process writes (``_log_of_its_own``), its path; once in a process."""
    root = logging.getLogger()
    root.setLevel(level)
    held = next((h for h in root.handlers if getattr(h, "_jjcad", False)), None)
    if isinstance(held, logging.FileHandler):
        path = Path(held.baseFilename)
    else:
        path, lock = _log_of_its_own(name)
        handler = logging.handlers.RotatingFileHandler(path, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
        if lock is not None:
            weakref.finalize(handler, os.close, lock)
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


def install_crash_reports(on_report: Callable[[Path, BaseException], None] | None = None) -> None:
    """Both crash reports of a launch (``jjcad.core.launch``): what an earlier run's native crash left collected, this
    process's own report kept open for one, and Python's hook. The window's entry point makes the first two earlier
    still, before Qt is imported; made again here they change nothing."""
    collect_native_crashes()
    install_native_crash_report()
    install_crash_handler(on_report)


def install_crash_handler(on_report: Callable[[Path, BaseException], None] | None = None) -> None:
    previous = sys.excepthook

    def hook(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        if issubclass(exc_type, KeyboardInterrupt):  # stopped from its terminal: no crash
            previous(exc_type, exc, tb)
            return
        try:
            path = write_crash_report(exc_type, exc, tb)
            logging.getLogger("jjcad.crash").critical("Unhandled exception, report at %s", path, exc_info=(exc_type, exc, tb))
            if on_report is not None:
                on_report(path, exc)
        except Exception:  # noqa: BLE001 - the crash handler must never raise
            pass
        previous(exc_type, exc, tb)

    sys.excepthook = hook
