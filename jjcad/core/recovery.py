"""Recovery copies of unsaved work, and the previous versions of saved files (Phase 2.5 item E13; decisions 197, 296
and 300). Both live in JJ CAD's own folder (``logging_setup.recovery_dir`` and ``backup_dir``): nothing is written
beside a design file but the save's own safe replace.

**Recovery copies.** ``<data folder>/recovery/<stamp>-<pid>-<k>-<n>.jjcad``, one for each design with unsaved changes:
the design as a save writes it without its body cache (``fileformat.write_copy``), written to a temporary name and then
renamed, so a write cut short leaves the earlier copy. The window's timer writes it (``jjcad.ui.recovery_timer``), and
the MCP server's own loop (item E8d), each when ``Schedule`` says one is due. The open design's own copy goes when the
design is saved, when another takes its place (the person chose Don't Save, or it had nothing unsaved) and at the
window's normal close; so a copy that is left is a copy nobody chose to lose: the process ended some other way, or it
was the MCP server's, whose end asks nobody and leaves it.

A left copy stays across later normal closes until it is opened and saved, or deleted (decision 296). Opened
(``Session.open_recovered``) it is the open design with unsaved changes, under its own file's name: Save makes it the
design and the copy goes then; New, Open or Don't Save before that leaves the copy where it is, and takes only the copy
the timer made of the design since (S181).

**Whose a copy is.** Two JJ CADs may run at once, and one's copies are not the other's to offer. A process that writes
a copy first holds a file of its own name open with a lock on it (``<instance>.lock``), which Windows releases however
the process ends; a copy whose lock is held is a running JJ CAD's and is not listed (``copies``).

**Previous versions.** ``<data folder>/backup/<name>-<key>/<number> <stamp> <name>.jjcad``: each save keeps the file as
it was before it (``keep_previous``), the last ``KEEP_PREVIOUS`` of each design file by their number, which the PC's
clock has no part in. A previous version that cannot be kept (a full disk) never stops the save, which is what keeps
the work: one that took the room the save then lacks is given up (``Kept.give_up``). The reason is said beside "Saved".
"""

from __future__ import annotations

import filecmp
import hashlib
import itertools
import logging
import os
import re
import shutil
import time
import weakref
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from jjcad.core import fileformat, logging_setup
from jjcad.core.errors import coded, plain_words
from jjcad.core.logging_setup import take_lock as _take

if TYPE_CHECKING:
    from jjcad.core.session import Session

log = logging.getLogger(__name__)

KEEP_PREVIOUS = 5  # the previous versions kept of one design file
UNTITLED = "Untitled"
GONE = "That recovery copy is not kept any more."

_INSTANCE = r"\d{8}-\d{6}-\d+-\d+"  # a process's stamp, its id and a number of its own
_COPY = re.compile(rf"^({_INSTANCE})-\d+{re.escape(fileformat.FILE_EXTENSION)}$")
_PART = re.compile(rf"^({_INSTANCE})-\d+{re.escape(fileformat.FILE_EXTENSION)}\.tmp$")  # a write cut short
_LOCK = re.compile(rf"^({_INSTANCE})\.lock$")
_VERSION = re.compile(rf"^(\d{{6}}) .*{re.escape(fileformat.FILE_EXTENSION)}$")
_numbers = itertools.count(1)
LOOKS, LOOK_S = 3, 0.02  # another launch looking at the same lock holds it for a moment; a running process holds it on
EVERY_S = 1.0  # how often a schedule is looked at, while something is unsaved
MINUTE_S = 60.0  # the preference's unit; the tests and the hands-on check shorten it
RETRY_S = 30.0  # a copy that could not be written is tried again after this, not after the whole interval


@dataclass(frozen=True)
class Copy:
    """A recovery copy on the disk: ``id`` is its file's name without its suffix, ``name`` the design's, ``path`` the
    design's own file ("" when it had none), ``at`` when it was written (local time with its offset), ``came_from``
    the copies that design had been opened from, unsaved; ``problem`` says why one could not be read."""

    id: str
    file: Path
    name: str
    path: str
    at: str
    came_from: tuple[str, ...] = ()
    problem: str = ""


# -- the copies the folder holds ----------------------------------------------------------------------------------------
def running(folder: Path, instance: str) -> bool:
    """Whether the process that made ``instance``'s copies still runs: its lock file is held. A lock that cannot be
    looked at is taken to be held, so a copy is never taken from a process that may be using it."""
    try:
        fd = os.open(folder / f"{instance}.lock", os.O_RDWR)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    try:
        for look in range(LOOKS):
            try:
                _take(fd)
                return False
            except OSError:
                if look + 1 < LOOKS:
                    time.sleep(LOOK_S)
        return True
    finally:
        os.close(fd)  # the lock just taken goes with it


def copies() -> list[Copy]:
    """The recovery copies no running JJ CAD holds, the newest first."""
    folder = logging_setup.recovery_dir()
    live: dict[str, bool] = {}
    found: list[tuple[float, Copy]] = []
    for entry in folder.iterdir():
        match = _COPY.match(entry.name)
        if match is None:
            continue
        if match[1] not in live:
            live[match[1]] = running(folder, match[1])
        if live[match[1]]:
            continue
        try:
            modified = entry.stat().st_mtime
        except FileNotFoundError:  # gone since it was listed
            continue
        except OSError:
            modified = 0.0
        found.append((modified, _read(entry, modified)))
    return [copy for _when, copy in sorted(found, key=lambda pair: pair[0], reverse=True)]


def _read(entry: Path, modified: float) -> Copy:
    """A copy as it is listed. One that does not read is listed too, with why: nothing the folder keeps is hidden."""
    copy_id = entry.name[: -len(fileformat.FILE_EXTENSION)]
    try:
        written = datetime.fromtimestamp(modified).astimezone().isoformat(timespec="seconds")
    except (OSError, OverflowError, ValueError):  # a file's date Windows' clock functions do not take
        written = ""
    try:
        about = fileformat.read_copy(entry)
    except OSError as exc:
        return Copy(copy_id, entry, entry.name, "", written, problem=f"{entry.name} could not be read ({exc.strerror or exc})")
    except Exception:  # noqa: BLE001 - whatever a damaged archive raises (the zip, its compression, its text): one copy never hides the rest
        log.warning("The recovery copy %s could not be read", entry, exc_info=True)
        return Copy(copy_id, entry, entry.name, "", written, problem=f"{entry.name} could not be read")
    if about is None:  # a design someone saved under a copy's name: listed, never hidden
        return Copy(copy_id, entry, entry.name, "", written)
    came_from = about.get("from")
    return Copy(
        copy_id,
        entry,
        str(about.get("name") or UNTITLED),
        str(about.get("path") or ""),
        str(about.get("at") or written),
        tuple(str(name) for name in came_from) if isinstance(came_from, list) else (),
    )


def find(copy_id: str) -> Copy:
    """The copy of that id, or the refusal ``recovery.gone``."""
    for copy in copies():
        if copy.id == copy_id:
            return copy
    raise coded(ValueError(GONE), "recovery.gone", params=("copy",))


def file_of(copy_id: str) -> Path | None:
    """The file a copy of that id has, or would have; None for text that is no copy's id, which is never a way out of
    the folder (an id is read from a copy's manifest too)."""
    name = f"{copy_id}{fileformat.FILE_EXTENSION}"
    return logging_setup.recovery_dir() / name if _COPY.match(name) else None


def delete(copy_id: str) -> Copy:
    """Take a copy away for good (File > Recover Documents' Delete, which asks first)."""
    copy = find(copy_id)
    try:
        copy.file.unlink()
    except FileNotFoundError:
        raise coded(ValueError(GONE), "recovery.gone", params=("copy",)) from None
    except OSError as exc:
        raise coded(OSError(f"The recovery copy of {copy.name} could not be deleted: {exc.strerror or exc}."), "file.format", params=("copy",)) from exc
    return copy


def forget(copy_ids: tuple[str, ...]) -> None:
    """The copies a design just saved had been opened from: the design is in its file now."""
    for copy_id in copy_ids:
        try:
            file = file_of(copy_id)
        except OSError as exc:  # the folder itself: the design is saved all the same
            log.warning("The recovery copy %s could not be looked for: %s", copy_id, exc)
            continue
        if file is not None:
            _remove(file)


def _remove(file: Path) -> None:
    try:
        file.unlink(missing_ok=True)
    except OSError as exc:  # it stays in the list, where Delete takes it away
        log.warning("%s could not be removed: %s", file, exc)


def sweep() -> None:
    """Take away what ended processes left that is no copy: a write cut short and their lock files."""
    folder = logging_setup.recovery_dir()
    for entry in list(folder.iterdir()):
        match = _PART.match(entry.name) or _LOCK.match(entry.name)
        if match is not None and not running(folder, match[1]):
            _remove(entry)


# -- the open design's own copy -----------------------------------------------------------------------------------------
class Recovery:
    """The recovery copy of one session's open design. Nothing is on the disk until the first ``write``."""

    def __init__(self, session: Session) -> None:
        self._session = weakref.ref(session)  # the session holds this
        self.file: Path | None = None  # the open design's copy
        self.at = ""  # when that copy was written: local time with its offset; "" with none
        self.problem = ""  # why the last write did not make one; "" once one does
        self._at: int | None = None  # the session's count of changes that ``_holder`` holds
        self._holder: Path | None = None  # the copy that holds the open design: its own, or the one it was opened from
        self._design = 0  # how many designs of this session have had a copy
        self._folder: Path | None = None
        self._instance = ""
        self._lock: weakref.finalize | None = None  # closes the lock's handle, at the latest when this object goes

    def write(self) -> Path | None:
        """Write the open design's copy, when it has unsaved changes the copy does not hold; None when there was
        nothing to write or it could not be written (``problem`` says why: it never stops the work)."""
        session = self._session()
        if session is None or not session.dirty:
            return None
        if self._at == session.changes and self._holder is not None and self._holder.exists():
            return None  # unchanged, and its copy is still there: one deleted from the list is written again
        try:
            folder = self._claim()
            file = self.file or folder / f"{self._instance}-{self._design + 1}{fileformat.FILE_EXTENSION}"
            path, source = session.document.path, session.document.source
            about: dict[str, Any] = {
                # a design with no file yet made by opening one (a STEP model) is listed under that file's name
                "name": Path(path).name if path else Path(source).name if source else UNTITLED,
                "path": path or "",
                "at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "from": list(session.recovered_from),
            }
            with session.as_saved() as document:
                fileformat.write_copy(document, file, about)
        except Exception as exc:  # noqa: BLE001 - the folder, the disk or a design that does not serialize: the work goes on
            reason = exc.strerror or str(exc) if isinstance(exc, OSError) else plain_words(exc)
            if not self.problem:
                log.exception("The recovery copy could not be written")
            self.problem = f"The recovery copy could not be written: {reason.rstrip('.')}."
            return None
        if self.file is None:
            self._design += 1
        self.file, self._holder, self._at, self.at, self.problem = file, file, session.changes, about["at"], ""
        logging_setup.note_recovery(str(file))
        return file

    def saved(self) -> None:
        """The open design has nothing unsaved any more (it was saved, or another design took its place): its own copy
        goes."""
        if self.file is not None:
            _remove(self.file)
            self.file, self.at = None, ""
            logging_setup.note_recovery(None)
        self._holder = self._at = None
        self.problem = ""  # it was met on the design that is saved or gone

    def opened(self, file: Path) -> None:
        """The open design was just opened from the copy ``file``, which holds it as it is: the next write waits for a
        change, as long as that copy is there."""
        session = self._session()
        self._holder, self._at = file, session.changes if session is not None else None

    def close(self, keep: bool = False) -> None:
        """The window closes: the design's copy goes (its changes were saved or the person chose Don't Save), unless
        ``keep`` says nobody was asked, and the process no longer holds its copies."""
        if not keep:
            self.saved()
        if self._lock is not None and self._folder is not None:
            self._lock()
            self._lock = None
            _remove(self._folder / f"{self._instance}.lock")

    def _claim(self) -> Path:
        """The folder, this process's lock held in it from the first copy on."""
        if self._lock is not None and self._folder is not None:
            return self._folder
        folder = logging_setup.recovery_dir()
        instance = f"{datetime.now():%Y%m%d-%H%M%S}-{os.getpid()}-{next(_numbers)}"
        fd = os.open(folder / f"{instance}.lock", os.O_RDWR | os.O_CREAT | os.O_EXCL)
        try:
            _take(fd)
        except OSError:
            os.close(fd)
            raise
        self._folder, self._instance = folder, instance
        self._lock = weakref.finalize(self, os.close, fd)
        return folder


class Schedule:
    """When the open design's copy is written while something in it is unsaved: every ``recovery_minutes`` (the
    preference, read at each look, so a new interval counts from the last copy at once), counted from the last copy or
    from when the design first had something unsaved. The window's timer and the MCP server's loop (item E8d) both go by
    it: each tells it of the session's events (``follow``) and looks every ``EVERY_S`` seconds while it is ``on``."""

    def __init__(self, session: Session, minute_s: float = MINUTE_S) -> None:
        self.session = session
        self.minute_s = minute_s
        self.on = False  # something is unsaved
        self.since = time.monotonic()  # when the last copy was written, or the design first had something unsaved
        self._problem = ""
        self.follow("")

    @property
    def interval_s(self) -> float:
        return float(self.session.preferences.get("recovery_minutes")) * self.minute_s

    def follow(self, event: str) -> bool:
        """The session said ``event``: whether something is unsaved now. Another design starts the count again."""
        if event in ("", "dirty", "document"):
            if self.session.dirty and (event == "document" or not self.on):
                self.since = time.monotonic()
            self.on = self.session.dirty
        return self.on

    def look(self, waits: Callable[[], bool] = lambda: False) -> str:
        """Write the copy when it is due and nothing ``waits``; the words of a problem not said before, else ""."""
        self.on = self.on and self.session.dirty  # cleared with nobody told
        if not self.on or time.monotonic() - self.since < self.interval_s or waits():
            return ""
        self.session.recovery.write()
        before, self._problem = self._problem, self.session.recovery.problem
        self.since = time.monotonic() - (max(0.0, self.interval_s - RETRY_S) if self._problem else 0.0)
        return self._problem if self._problem != before else ""


# -- the previous versions of a saved file ------------------------------------------------------------------------------
def previous_folder(target: str | os.PathLike[str]) -> Path:
    """Where ``target``'s previous versions are kept: a folder for each file, whatever its name shares with another."""
    path = Path(os.path.abspath(target))
    key = hashlib.sha256(os.path.normcase(str(path)).encode("utf-8", "surrogatepass")).hexdigest()[:12]
    return logging_setup.backup_dir() / f"{path.stem[:60].rstrip(' .')}-{key}"


def previous(target: str | os.PathLike[str]) -> list[Path]:
    """The previous versions kept of ``target``, the last kept first."""
    folder = previous_folder(target)
    found = [(int(match[1]), p) for p in folder.iterdir() if (match := _VERSION.match(p.name))] if folder.is_dir() else []
    return [p for _number, p in sorted(found, key=lambda pair: pair[0], reverse=True)]


@dataclass
class Kept:
    """What ``keep_previous`` did: the version's ``file`` (None when none was kept by this call), and ``problem``, why one
    could not be kept, or ""."""

    file: Path | None = None
    problem: str = ""

    def give_up(self) -> bool:
        """The version just kept goes, for the room the save needs; False when there is none to give up."""
        if self.file is None:
            return False
        _remove(self.file)
        self.file, self.problem = None, "its previous version could not be kept (the disk is full)"
        return True


def keep_previous(target: str | os.PathLike[str]) -> Kept:
    """Keep the file a save is about to write over, as it is, the oldest past ``KEEP_PREVIOUS`` going; a file that is
    the same as the last kept already is not kept twice, so saving again and again never pushes out what differs. It
    never raises: a save is not stopped for it."""
    path, part = Path(target), None
    try:
        if not path.is_file():
            return Kept()  # nothing is written over
        kept = previous(path)
        if kept and filecmp.cmp(path, kept[0], shallow=False):
            return Kept()
        folder = previous_folder(path)
        folder.mkdir(parents=True, exist_ok=True)
        number = int(kept[0].name[:6]) + 1 if kept else 1
        place = folder / f"{number:06d} {datetime.now():%Y%m%d-%H%M%S} {path.stem[:60].rstrip(' .')}{fileformat.FILE_EXTENSION}"
        for left in folder.glob("*.tmp"):  # what a process stopped in the middle of this left
            _remove(left)
        part = place.with_name(place.name + ".tmp")
        with open(path, "rb") as source, open(part, "wb") as target_file:
            shutil.copyfileobj(source, target_file)
            target_file.flush()
            os.fsync(target_file.fileno())  # on the disk before the save puts another file in its place
        os.replace(part, place)
        for old in previous(path)[KEEP_PREVIOUS:]:
            _remove(old)
    except OSError as exc:
        log.warning("The previous version of %s could not be kept: %s", path, exc)
        if part is not None:
            _remove(part)  # what it took of a full disk is the save's
        return Kept(None, f"its previous version could not be kept ({exc.strerror or exc})")
    return Kept(place)
