"""Phase 2.5 item E13, with no window: the recovery copies, whose they are and how long they stay, the previous versions a
save keeps, and the crash reports that name them (``jjcad.core.recovery``, ``jjcad.core.logging_setup``).

The processes that are killed are real ones, ended from outside (``Popen.kill``); every one of them, and this one,
writes only under the test's own folders (``tests/conftest.py``, invariant 7).
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
import signal
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import NamedTuple

import pytest

from jjcad.core import fileformat, logging_setup, recovery
from jjcad.core.errors import CommandError
from jjcad.core.execute import CommandRefused
from jjcad.core.plugins import PluginManager
from jjcad.core.preferences import DEFAULTS, RECOVERY_RANGE_MIN, Preferences
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def registry():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.discover_builtin()
    yield global_registry
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def session(registry):
    session = Session(registry)
    yield session
    session.recovery.close()


def box(session, length: float = 40.0) -> None:
    done = session.execute("solid.box", {"length": length, "width": 20.0, "height": 10.0})
    assert done.ok, done.error


def design(path) -> dict:
    return fileformat.load(path).serialize()


def files(folder: Path, pattern: str = "*") -> list[str]:
    return sorted(p.name for p in folder.glob(pattern))


# -- a process of its own -----------------------------------------------------------------------------------------------
def child_session() -> Session:
    PluginManager(global_registry).discover_builtin()
    return Session(global_registry)


def edits_and_waits(path: str = "") -> None:
    """A process with unsaved work and its copy written: it says so and waits to be killed."""
    session = child_session()
    box(session)
    if path:
        session.save(path)
        box(session, 55.0)
    print(os.getpid(), session.recovery.write(), flush=True)
    time.sleep(120)


def stops_in_a_write() -> None:
    """A process with one whole copy, stopped in the middle of writing the next: it says so once a part is on the disk."""
    session = child_session()
    box(session)
    first = session.recovery.write()
    box(session, 55.0)
    real = fileformat._write_entry

    def write_entry(zf, name, data):
        real(zf, name, data)
        zf.fp.flush()
        print(os.getpid(), first, flush=True)
        time.sleep(120)

    fileformat._write_entry = write_entry
    session.recovery.write()


class Child(NamedTuple):
    proc: subprocess.Popen
    pid: int  # the interpreter's: the venv's python.exe is a launcher, and killing it leaves the interpreter running


def start(call: str) -> tuple[Child, Path]:
    proc = subprocess.Popen(
        [sys.executable, "-c", f"from tests.unit import test_recovery as t; t.{call}"], cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    line = proc.stdout.readline().strip()
    assert line, proc.stderr.read()
    pid, copy = line.split(" ", 1)
    return Child(proc, int(pid)), Path(copy)


def kill(child: Child) -> None:
    os.kill(child.pid, signal.SIGTERM)  # TerminateProcess: nothing in it runs again
    child.proc.wait(30)  # the launcher ends with its interpreter
    child.proc.stdout.close()
    child.proc.stderr.close()


# -- what a copy is -----------------------------------------------------------------------------------------------------
def test_a_copy_is_the_design_without_its_body_cache_in_jj_cads_own_folder_and_leaves_the_design_as_it_was(session, tmp_path):
    target = tmp_path / "designs" / "bracket.jjcad"
    target.parent.mkdir()
    box(session)
    session.save(target)
    saved = target.read_bytes()
    box(session, 55.0)
    copy = session.recovery.write()
    assert copy.parent == Path(os.environ["JJCAD_DATA_DIR"]) / "recovery"
    with zipfile.ZipFile(copy) as zf:
        assert zf.namelist() == ["manifest.json", "history.json"]  # no bodies/Body1.brep and no thumbnail
        assert "recovery" in json.loads(zf.read("manifest.json"))  # the key a later JJ CAD finds it by
        history = zf.read("history.json").decode("utf-8")
    assert history == json.dumps(json.loads(history), sort_keys=True)  # the same design gives the same bytes
    assert fileformat.load(copy).serialize() == session.document.serialize()
    about = fileformat.read_copy(copy)
    assert (about["name"], about["path"], about["from"]) == ("bracket.jjcad", str(target), [])
    assert session.dirty and session.document.path == str(target) and target.read_bytes() == saved
    assert files(target.parent) == ["bracket.jjcad"]  # nothing beside the design


def test_a_copy_is_written_only_for_unsaved_changes_it_does_not_hold(session):
    assert session.recovery.write() is None  # nothing unsaved
    assert not files(logging_setup.recovery_dir())
    box(session)
    copy = session.recovery.write()
    first = copy.read_bytes()
    stamp = copy.stat().st_mtime_ns
    assert session.recovery.write() is None and copy.stat().st_mtime_ns == stamp  # unchanged since
    session.execute("edit.undo", {})
    assert session.recovery.write() == copy and copy.read_bytes() != first  # one file, written again


def test_a_provisional_steps_feature_is_left_out_of_a_copy_as_a_save_leaves_it_out(session):
    box(session)
    held = session.hold("sketch.create", {"plane": "XY"})
    assert [f.name for f in session.document.features] == ["Box1", "Sketch1"]
    copy = session.recovery.write()
    assert [f.name for f in fileformat.load(copy).features] == ["Box1"]
    assert [f.name for f in session.document.features] == ["Box1", "Sketch1"]  # and the design has it still
    held.withdraw()


def test_a_copy_that_cannot_be_written_stops_nothing_and_says_why_and_the_next_write_tries_again(session, monkeypatch, caplog):
    assert session.recovery.problem == "" and session.previous_problem == ""
    box(session)

    def full(*_args):
        raise OSError(28, "No space left on device.")

    with monkeypatch.context() as fault:
        fault.setattr(fileformat, "write_copy", full)
        for _ in range(3):  # said in the log once, not at every look of a full disk's afternoon
            assert session.recovery.write() is None
    assert [r.getMessage() for r in caplog.records if r.name == "jjcad.core.recovery"] == ["The recovery copy could not be written"]
    assert session.recovery.problem == "The recovery copy could not be written: No space left on device."
    assert session.recovery.file is None and session.dirty
    assert session.recovery.write() is not None and session.recovery.problem == ""


# -- when a copy goes ---------------------------------------------------------------------------------------------------
def test_the_designs_copy_goes_when_it_is_saved_when_another_takes_its_place_and_at_a_normal_close(session, tmp_path):
    folder = logging_setup.recovery_dir()
    box(session)
    copy = session.recovery.write()
    session.save(tmp_path / "a.jjcad")
    assert not copy.exists() and not files(folder, "*.jjcad")
    box(session)
    assert session.recovery.write().exists()
    session.new_document()  # Don't Save was the answer, or this would not run
    assert not files(folder, "*.jjcad")
    box(session)
    session.recovery.write()
    session.recovery.close()
    assert not files(folder)  # the lock file too


def test_each_design_of_a_session_has_a_copy_of_its_own_name(session):
    names = []
    for _ in range(3):
        box(session)
        names.append(session.recovery.write().name)
        session.new_document()
    assert [re.search(r"-(\d+)\.jjcad$", name)[1] for name in names] == ["1", "2", "3"], names


def test_a_copy_that_cannot_be_taken_away_is_said_in_the_log_and_stays_listed(session, tmp_path, caplog):
    box(session)
    copy = session.recovery.write()
    with open(copy, "rb"):  # another program has it open: Windows does not let it go
        session.save(tmp_path / "a.jjcad")
    assert copy.exists() and [r.getMessage() for r in caplog.records if "could not be removed" in r.getMessage()][0].startswith(
        f"{copy} could not be removed: "
    )
    session.recovery.close(keep=True)
    assert [c.file for c in recovery.copies()] == [copy]


def test_a_close_nobody_was_asked_about_keeps_the_copy(session):
    box(session)
    copy = session.recovery.write()
    session.recovery.close(keep=True)
    assert [c.file for c in recovery.copies()] == [copy]


def test_a_step_withdrawn_back_to_the_saved_design_takes_its_copy_with_it(session, tmp_path):
    box(session)
    session.save(tmp_path / "a.jjcad")
    held = session.hold("sketch.create", {"plane": "XY"})
    copy = session.recovery.write()
    assert copy.exists()
    held.withdraw()
    assert not session.dirty and not copy.exists()


# -- whose a copy is ----------------------------------------------------------------------------------------------------
def test_a_running_processs_copy_is_not_offered_and_a_killed_ones_is(session):
    child, copy = start("edits_and_waits()")
    try:
        assert copy.is_file() and recovery.copies() == []
    finally:
        kill(child)
    assert [c.file for c in recovery.copies()] == [copy]
    box(session)
    own = session.recovery.write()
    assert own is not None and [c.file for c in recovery.copies()] == [copy]  # this process's own is not offered to it


def test_a_process_killed_while_it_writes_a_copy_leaves_the_earlier_copy_readable_and_the_part_is_swept_away():
    child, copy = start("stops_in_a_write()")
    part = copy.with_name(copy.name + ".tmp")
    closed = copy.with_name(copy.name.replace("-1.jjcad", "-9.jjcad.tmp"))  # a part of the running process's that nothing holds open
    closed.write_bytes(b"")
    try:
        assert part.is_file(), files(copy.parent)
        recovery.sweep()
        assert part.is_file() and closed.is_file() and list(copy.parent.glob("*.lock"))  # a running process's files are left to it
    finally:
        kill(child)
    (found,) = recovery.copies()
    assert found.file == copy and found.problem == ""
    assert fileformat.load(copy).features[0].params["length"] == 40.0  # the earlier copy, whole
    recovery.sweep()
    assert files(copy.parent) == [copy.name]


def test_a_lock_that_cannot_be_looked_at_is_taken_to_be_a_running_processs(session, monkeypatch):
    box(session)
    copy = session.recovery.write()
    session.recovery.close(keep=True)
    instance = re.match(r"(.+)-\d+\.jjcad", copy.name)[1]

    def denied(path, *_args):
        raise PermissionError(13, "Permission denied")

    with monkeypatch.context() as fault:
        fault.setattr(recovery.os, "open", denied)
        assert recovery.running(copy.parent, instance)
    assert not recovery.running(copy.parent, instance)  # no lock file: ended


# -- a copy opened ------------------------------------------------------------------------------------------------------
def left_copy(registry, path: Path | None = None, length: float = 55.0) -> recovery.Copy:
    """A copy left as a crash leaves it: a session whose close asked nobody."""
    session = Session(registry)
    box(session)
    if path is not None:
        session.save(path)
    box(session, length)
    session.recovery.write()
    session.recovery.close(keep=True)
    return recovery.copies()[0]


def test_a_copy_opened_is_the_unsaved_design_under_its_own_name_and_stays_until_it_is_saved(session, registry, tmp_path):
    target = tmp_path / "bracket.jjcad"
    copy = left_copy(registry, target)
    before = target.read_bytes()
    assert (copy.name, copy.path) == ("bracket.jjcad", str(target))
    session.open_recovered(copy.id)
    assert session.title == "bracket.jjcad*" and session.document.path == str(target) and session.dirty
    assert [f.params["length"] for f in session.document.features] == [40.0, 55.0]
    assert target.read_bytes() == before and copy.file.exists()
    assert session.recovery.write() is None  # the crash's copy holds it as it is: nothing to copy yet
    session.save()
    assert not copy.file.exists() and design(target) == session.document.serialize() and recovery.copies() == []
    (kept,) = recovery.previous(target)  # the file as it was before the recovered design took its place
    assert kept.read_bytes() == before


def test_a_copy_opened_and_not_saved_stays_and_the_copy_made_since_goes_with_dont_save(session, registry):
    copy = left_copy(registry)
    session.open_recovered(copy.id)
    assert session.title == "Untitled*" and session.document.path is None
    box(session, 70.0)
    own = session.recovery.write()
    assert own != copy.file and fileformat.read_copy(own)["from"] == [copy.id]
    session.new_document()
    assert not own.exists() and [c.id for c in recovery.copies()] == [copy.id]  # decision 296


def test_an_open_designs_copy_taken_away_from_outside_is_written_again(session, registry):
    """The review's major 2: the crash's copy stays in the list while the design opened from it is open, so it can be
    deleted (by the person, or by another JJ CAD that saved it); the design then has no copy and has not changed."""
    copy = left_copy(registry)
    session.open_recovered(copy.id)
    recovery.delete(copy.id)
    own = session.recovery.write()
    assert own is not None and [f.params["length"] for f in fileformat.load(own).features] == [40.0, 55.0]
    own.unlink()
    assert session.recovery.write() == own and own.exists()


def test_a_save_is_done_though_what_it_came_from_cannot_be_looked_for(session, registry, tmp_path, monkeypatch, caplog):
    first, second = left_copy(registry), left_copy(registry)
    session.open_recovered(first.id)
    session.recovered_from = (first.id, second.id)
    real, asked = logging_setup.recovery_dir, []

    def gone_once():
        asked.append(1)
        if len(asked) == 1:
            raise PermissionError(13, "Permission denied")
        return real()

    with monkeypatch.context() as fault:
        fault.setattr(logging_setup, "recovery_dir", gone_once)
        session.save(tmp_path / "a.jjcad")
    assert not session.dirty and (tmp_path / "a.jjcad").is_file()
    assert first.file.exists() and not second.file.exists()  # one that could not be looked for holds back no other
    assert f"The recovery copy {first.id} could not be looked for: [Errno 13] Permission denied" in [r.getMessage() for r in caplog.records]


def test_a_lock_another_jj_cad_only_looks_at_is_not_taken_for_a_running_processs(session, registry, monkeypatch):
    copy = left_copy(registry)
    (copy.file.parent / f"{copy.id.rsplit('-', 1)[0]}.lock").write_bytes(b"")  # a crash leaves its lock file, not held
    real, refused = recovery._take, []

    def take(fd):
        if len(refused) < 2:  # another launch holds it for the moment it looks
            refused.append(fd)
            raise PermissionError(13, "Permission denied")
        real(fd)

    monkeypatch.setattr(recovery, "_take", take)
    assert [c.id for c in recovery.copies()] == [copy.id]


def test_delete_asks_though_the_list_did_not_name_the_copy_that_moment(session, registry, monkeypatch):
    copy = left_copy(registry)
    session.ui = AnsweringWindow(False)
    with monkeypatch.context() as fault:
        fault.setattr(recovery, "copies", lambda: [])
        assert session.execute("recovery.delete", {"copy": copy.id}).error.code == "permission.declined"
    assert session.ui.asked == ["a recovery copy would be gone, and the changes in it with it"] and copy.file.exists()


def test_a_copy_of_a_recovered_design_that_is_saved_takes_the_one_it_came_from_with_it(session, registry, tmp_path):
    older = left_copy(registry)
    second = Session(registry)
    second.open_recovered(older.id)
    box(second, 70.0)
    newer = second.recovery.write()
    second.recovery.close(keep=True)  # JJ CAD stops again
    assert {c.file for c in recovery.copies()} == {older.file, newer}
    session.open_recovered(next(c.id for c in recovery.copies() if c.file == newer))
    assert [f.params["length"] for f in session.document.features] == [40.0, 55.0, 70.0]
    session.save(tmp_path / "both.jjcad")
    assert recovery.copies() == []


def test_the_list_passes_over_what_is_not_a_copy_and_a_running_processs_and_lists_the_rest(session, registry, monkeypatch):
    folder = logging_setup.recovery_dir()
    dead = [left_copy(registry).file for _ in range(3)]
    box(session)
    session.recovery.write()
    for file, number in zip(dead, (1, 2, 4)):  # names in order: a stray file, a running process's, then the dead ones round a gone one
        file.rename(folder / f"20991231-235959-9-{number}-1.jjcad")
    (folder / "00 a note.txt").write_text("not a copy", encoding="utf-8")
    (folder / "20991231-235959-9-3-1.jjcad").write_bytes(b"gone before it is read")
    unreadable = folder / "20991231-235959-9-4-1.jjcad"
    real_running, real_stat, real_read = recovery.running, Path.stat, fileformat.read_copy

    def running(place, instance):
        if instance.endswith("-9-3"):
            (place / f"{instance}-1.jjcad").unlink()
        return real_running(place, instance)

    def stat(path, **kwargs):
        if path == unreadable:
            raise PermissionError(13, "Permission denied")
        return real_stat(path, **kwargs)

    def read_copy(path):
        if Path(path) == unreadable:
            raise PermissionError(13, "Permission denied")
        return real_read(path)

    monkeypatch.setattr(recovery, "running", running)
    monkeypatch.setattr(Path, "stat", stat)
    monkeypatch.setattr(fileformat, "read_copy", read_copy)
    found = recovery.copies()
    assert sorted(c.id[-5:] for c in found) == ["9-1-1", "9-2-1", "9-4-1"]
    last = found[-1]  # one whose date may not be read is listed all the same, as the oldest
    assert (last.file, last.name, last.path, last.came_from) == (unreadable, unreadable.name, "", ())
    assert last.problem == f"{unreadable.name} could not be read (Permission denied)"
    with pytest.raises(dataclasses.FrozenInstanceError):
        last.name = "another"


def test_a_design_saved_under_a_copys_name_is_listed_and_opens_with_no_file_of_its_own(session, registry):
    copy = left_copy(registry)
    fileformat.save(fileformat.load(copy.file), copy.file)  # no longer a copy: its manifest names no design
    (found,) = recovery.copies()
    assert (found.name, found.path, found.problem) == (copy.file.name, "", "")
    session.open_recovered(found.id)
    assert session.document.path is None and session.dirty


def test_forgetting_a_copy_that_is_gone_already_is_nothing_to_say(registry, caplog):
    copy = left_copy(registry)
    copy.file.unlink()
    recovery.forget((copy.id,))
    assert [r for r in caplog.records if r.name == "jjcad.core.recovery"] == []


def test_a_copys_list_of_where_it_came_from_takes_away_nothing_but_recovery_copies(registry, tmp_path):
    outside = logging_setup.app_data_dir() / "20261124-120400-1-1-1.jjcad"
    outside.write_bytes(b"not a copy")
    inside = logging_setup.recovery_dir() / "mine.jjcad"
    inside.write_bytes(b"not a copy")
    recovery.forget(("../20261124-120400-1-1-1", "mine", "..\\20261124-120400-1-1-1", str(outside.with_suffix(""))))
    assert outside.exists() and inside.exists()


def test_a_copy_with_a_date_the_clock_does_not_take_is_listed_all_the_same(registry):
    copy = left_copy(registry)
    copy.file.write_bytes(b"not an archive")  # the file's own date is all there is to show
    os.utime(copy.file, (1_000, 1_000))
    (found,) = recovery.copies()
    assert found.id == copy.id and found.at == ""


def test_a_damaged_copy_is_listed_with_why_and_is_refused_when_it_is_opened_and_nothing_changes(session, registry, caplog):
    copy = left_copy(registry)
    with zipfile.ZipFile(copy.file, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", b'{"recovery": {"name": "x"}}' * 40)
    held = bytearray(copy.file.read_bytes())
    held[50:60] = bytes([255]) * 10  # its compressed text damaged: the archive opens and its reading raises
    for damaged in (b"not an archive", bytes(held)):
        copy.file.write_bytes(damaged)
        (found,) = recovery.copies()
        assert found.problem == f"{copy.file.name} could not be read" and (found.name, found.path) == (copy.file.name, "")
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", found.at)  # the file's own date
    copy.file.write_bytes(b"not an archive")
    box(session)
    assert f"The recovery copy {copy.file} could not be read" in [r.getMessage() for r in caplog.records]
    with pytest.raises(fileformat.FileFormatError):
        session.open_recovered(copy.id)
    assert session.title == "Untitled*" and copy.file.exists()


# -- the operations -----------------------------------------------------------------------------------------------------
class AnsweringWindow:
    """What the permission check and the needs check ask of a window."""

    moves_machines = False

    def __init__(self, answer: bool) -> None:
        self.answer, self.asked = answer, []

    def confirm_command(self, spec, risk, who):
        self.asked.append(risk)
        return self.answer


def test_the_list_gives_the_copies_the_newest_first(session, registry, tmp_path):
    first = left_copy(registry, tmp_path / "a.jjcad")
    second = left_copy(registry)
    os.utime(first.file, (1_000, 1_000))
    listed = session.execute("recovery.list", {}).value["copies"]
    assert [(c["copy"], c["name"], c["path"], c["problem"]) for c in listed] == [
        (second.id, "Untitled", "", ""),
        (first.id, "a.jjcad", str(tmp_path / "a.jjcad"), ""),
    ]
    assert all(re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]", c["at"]) for c in listed)


def test_delete_asks_first_and_a_no_keeps_the_copy(session, registry):
    copy = left_copy(registry)
    session.ui = AnsweringWindow(False)
    refused = session.execute("recovery.delete", {"copy": copy.id})
    assert refused.error.code == "permission.declined" and copy.file.exists()
    (risk,) = session.ui.asked
    assert risk.startswith("the recovery copy of Untitled of ") and risk.endswith(" would be gone, and the changes in it with it")
    session.ui = AnsweringWindow(True)
    assert session.execute("recovery.delete", {"copy": copy.id}).value == {"copy": copy.id, "name": "Untitled"}
    assert not copy.file.exists()


def test_a_copy_that_cannot_be_deleted_is_said_so_and_one_gone_meanwhile_too(session, registry, monkeypatch):
    copy = left_copy(registry)
    session.ui = AnsweringWindow(True)
    with open(copy.file, "rb"):
        refused = session.execute("recovery.delete", {"copy": copy.id}).error
    words = "The recovery copy of Untitled could not be deleted: The process cannot access the file because it is being used by another process."
    assert (refused.code, refused.message, refused.params) == ("file.format", words, ("copy",)) and copy.file.exists()
    copy.file.unlink()
    monkeypatch.setattr(recovery, "find", lambda _id: copy)  # listed a moment ago, gone as it is deleted
    gone = session.execute("recovery.delete", {"copy": copy.id}).error
    assert (gone.code, gone.message, gone.params) == ("recovery.gone", "That recovery copy is not kept any more.", ("copy",))


@pytest.mark.parametrize("command", ["recovery.open", "recovery.delete"])
def test_a_copy_that_is_gone_is_said_so_and_with_no_window_nothing_is_opened_or_deleted(session, registry, command):
    copy = left_copy(registry)
    assert session.execute(command, {"copy": copy.id}).error.code == "needs.window" and copy.file.exists()
    session.ui = AnsweringWindow(True)
    gone = session.execute(command, {"copy": "20261124-120400-1-1-1"}).error
    assert isinstance(gone, CommandError) and (gone.code, gone.message, gone.params) == ("recovery.gone", "That recovery copy is not kept any more.", ("copy",))


def test_open_asks_about_the_open_designs_changes_and_opens_the_copy(session, registry):
    copy = left_copy(registry)
    box(session, 12.0)
    session.ui = AnsweringWindow(False)
    assert session.execute("recovery.open", {"copy": copy.id}, source="script").error.code == "permission.declined"
    assert [f.params["length"] for f in session.document.features] == [12.0]
    session.ui = AnsweringWindow(True)
    assert session.execute("recovery.open", {"copy": copy.id}, source="script").value == {"path": "", "unit": "mm", "message": ""}
    assert session.dirty and [f.params["length"] for f in session.document.features] == [40.0, 55.0]


def test_an_open_that_meets_a_file_that_may_not_be_read_is_refused_in_plain_words(session, registry, monkeypatch):
    copy = left_copy(registry)
    session.ui = AnsweringWindow(True)

    def denied(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(fileformat, "load", denied)
    with pytest.raises(CommandRefused) as refused:
        session.invoke("recovery.open", {"copy": copy.id})
    assert refused.value.error.message == "Could not open the recovery copy: another program has it open, or it may not be read."


# -- the previous versions ----------------------------------------------------------------------------------------------
def test_a_save_keeps_the_file_as_it_was_in_jj_cads_own_folder_and_leaves_nothing_beside_the_design(session, tmp_path):
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    assert recovery.previous(target) == []  # nothing was written over
    first = target.read_bytes()
    box(session, 55.0)
    session.save()
    (kept,) = recovery.previous(target)
    assert kept.read_bytes() == first and kept.parent.parent == Path(os.environ["JJCAD_DATA_DIR"]) / "backup"
    assert [f.params["length"] for f in fileformat.load(kept).features] == [40.0]  # it opens as the design it was
    assert files(tmp_path, "*.*") == ["bracket.jjcad"] and session.previous_problem == ""


def test_the_last_five_versions_of_a_design_are_kept_and_saving_it_unchanged_pushes_none_out(session, tmp_path):
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    for length in range(50, 57):
        box(session, float(length))
        session.save()
    for _ in range(4):
        session.save()
        assert session.previous_problem == ""  # the same file again: nothing to keep, nothing to say
    kept = [len(fileformat.load(p).features) for p in recovery.previous(target)]
    assert kept == [8, 7, 6, 5, 4]  # the seven boxes' file is there once; the oldest went
    assert recovery.KEEP_PREVIOUS == 5


def test_a_version_kept_after_the_clock_went_back_is_the_newest_and_is_not_the_one_pushed_out(session, tmp_path):
    """The review's major 4: the order is the one they were kept in, whatever the PC's clock said (the autumn's repeated
    hour, a clock that was ahead and is corrected)."""
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    for length in range(50, 55):
        box(session, float(length))
        session.save()
    for kept in recovery.previous(target):
        kept.rename(kept.with_name(re.sub(r"2\d{7}-\d{6}", "29991231-235959", kept.name)))
    last = target.read_bytes()
    box(session, 60.0)
    session.save()
    assert recovery.previous(target)[0].read_bytes() == last and len(recovery.previous(target)) == 5
    assert [len(fileformat.load(p).features) for p in recovery.previous(target)] == [6, 5, 4, 3, 2]


def test_a_full_disk_while_the_version_is_copied_leaves_no_part_and_the_save_its_room(session, tmp_path, monkeypatch):
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    box(session, 55.0)

    def full(source, part):
        part.write(b"as much as went in")
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as fault:
        fault.setattr(recovery.shutil, "copyfileobj", full)
        session.save()
    assert files(recovery.previous_folder(target)) == [] and design(target) == session.document.serialize()
    assert session.previous_problem == "its previous version could not be kept (No space left on device)"


def test_a_save_with_no_room_beside_the_version_just_kept_gives_it_up_and_is_tried_once_more(session, tmp_path, monkeypatch):
    """The review's major 3: the version kept took the room the save needs; the save is what keeps the work."""
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    box(session, 55.0)
    real, tries = fileformat.save, []

    def save(*args):
        tries.append(len(recovery.previous(target)))
        if len(tries) == 1:
            raise OSError(28, "No space left on device")
        return real(*args)

    with monkeypatch.context() as fault:
        fault.setattr(fileformat, "save", save)
        session.save()
    assert tries == [1, 0] and not session.dirty and design(target) == session.document.serialize()
    assert session.previous_problem == "its previous version could not be kept (the disk is full)"
    box(session, 60.0)
    tries.clear()

    def never(*_args):
        tries.append(1)
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as fault:  # a file that was not there keeps no version, so there is nothing to give up
        fault.setattr(fileformat, "save", never)
        with pytest.raises(OSError):
            session.save(tmp_path / "new.jjcad")
    assert tries == [1]
    held = target.read_bytes()
    for error in (OSError(28, "No space left on device"), PermissionError(13, "Permission denied")):

        def refused(*_args, error=error):
            raise error

        with monkeypatch.context() as fault:
            fault.setattr(fileformat, "save", refused)
            with pytest.raises(OSError):
                session.save()
        assert session.dirty and target.read_bytes() == held


def test_what_a_save_stopped_in_the_middle_left_in_the_backup_goes_with_the_next(session, tmp_path):
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    box(session, 55.0)
    session.save()
    (folder,) = {p.parent for p in recovery.previous(target)}
    (folder / "20261124-120400-000000 bracket.jjcad.tmp").write_bytes(b"half a file")
    box(session, 60.0)
    session.save()
    assert files(folder, "*.tmp") == [] and len(recovery.previous(target)) == 2


def test_two_designs_of_one_name_keep_their_versions_apart_and_save_as_keeps_what_it_writes_over(session, tmp_path):
    one, other = tmp_path / "a" / "bracket.jjcad", tmp_path / "b" / "bracket.jjcad"
    for place in (one, other):
        place.parent.mkdir()
    box(session)
    session.save(one)
    first = one.read_bytes()
    box(session)
    session.save(other)
    box(session)
    session.save(one)  # Save As over the first design's file
    assert [p.read_bytes() for p in recovery.previous(one)] == [first] and recovery.previous(other) == []


def test_a_version_that_cannot_be_kept_never_stops_the_save_and_the_save_says_so(session, tmp_path, monkeypatch, caplog):
    target = tmp_path / "bracket.jjcad"
    box(session)
    session.save(target)
    box(session, 55.0)

    def full():
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as fault:
        fault.setattr(logging_setup, "backup_dir", full)
        value = session.execute("file.save", {}).value
    assert value == {"path": str(target), "problem": "its previous version could not be kept (No space left on device)"}
    assert design(target) == session.document.serialize() and not session.dirty
    assert f"The previous version of {target} could not be kept: [Errno 28] No space left on device" in [r.getMessage() for r in caplog.records]
    box(session, 60.0)
    assert session.execute("file.save", {}).value["problem"] == ""


# -- when a copy is due (the window's timer and the MCP server's loop go by it; item E8d) ------------------------------
class Clock:
    """``recovery``'s clock in a test: it stands until it is moved."""

    def __init__(self) -> None:
        self.now, self.sleep = 1000.0, time.sleep

    def monotonic(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(recovery, "time", clock)
    return clock


def follow(session) -> recovery.Schedule:
    schedule = recovery.Schedule(session)
    session.subscribe(schedule.follow)
    return schedule


def test_a_copy_is_due_five_minutes_after_the_first_unsaved_change_then_after_the_last_copy_and_looked_for_every_second(session, clock, tmp_path):
    assert recovery.EVERY_S == 1.0
    schedule = follow(session)
    clock.now += 1000
    assert schedule.look() == "" and not schedule.on and session.recovery.file is None  # nothing is unsaved
    box(session)
    assert schedule.on
    clock.now += 200
    box(session, 41.0)  # a further change is no new start
    session.set_selection([])
    clock.now += 99.9
    assert schedule.look() == "" and session.recovery.file is None
    clock.now += 0.1
    assert schedule.look(waits=lambda: True) == "" and session.recovery.file is None  # a dialog of the design is open
    assert schedule.look() == "" and session.recovery.file is not None
    copy = session.recovery.file
    box(session, 42.0)
    clock.now += 299.9
    schedule.look()
    assert len(fileformat.load(copy).features) == 2
    clock.now += 0.1
    schedule.look()
    assert len(fileformat.load(copy).features) == 3
    session.save(tmp_path / "a.jjcad")
    assert not schedule.on and session.recovery.at == ""
    clock.now += 1000
    box(session)  # saved, then changed: the count starts at this change
    clock.now += 299.9
    schedule.look()
    assert session.recovery.file is None
    clock.now += 0.1
    schedule.look()
    assert session.recovery.file is not None and session.recovery.at


def test_another_design_starts_the_count_again_and_a_design_changed_before_the_schedule_is_counted_from_its_start(session, clock):
    box(session)
    schedule = follow(session)  # the design has unsaved changes already
    assert schedule.on
    clock.now += 200
    session.new_document()
    assert not schedule.on
    box(session)
    clock.now += 299.9
    schedule.look()
    assert session.recovery.file is None
    clock.now += 0.1
    schedule.look()
    assert session.recovery.file is not None
    session.dirty = False  # cleared with nobody told
    assert schedule.look() == "" and not schedule.on
    clock.now += 100
    session.dirty = True
    session.notify("document")  # another design with something unsaved: a recovery copy opened
    clock.now += 200
    session.recovery.saved()
    session.notify("document")  # and another, with the first still counted
    clock.now += 200
    session.notify("dirty")  # said again of the same design: no new start
    clock.now += 99.9
    schedule.look()
    assert schedule.on and session.recovery.file is None
    clock.now += 0.1
    schedule.look()
    assert session.recovery.file is not None


def test_a_copy_that_could_not_be_written_is_tried_again_after_half_a_minute_and_its_words_are_said_once(session, clock, monkeypatch):
    schedule, tries = follow(session), []

    def full(*_args):
        tries.append(clock.now)
        raise OSError(28, "No space left on device")

    box(session)
    said = "The recovery copy could not be written: No space left on device."
    with monkeypatch.context() as fault:
        fault.setattr(fileformat, "write_copy", full)
        clock.now += 300
        assert schedule.look() == said and len(tries) == 1
        clock.now += 29.9
        assert schedule.look() == "" and len(tries) == 1
        clock.now += 0.1
        assert schedule.look() == "" and len(tries) == 2, "not tried again, or its words said twice"
        clock.now += 30
    assert schedule.look() == "" and session.recovery.file is not None
    box(session)
    clock.now += 299.9
    schedule.look()
    assert len(fileformat.load(session.recovery.file).features) == 1, "a copy that was written waits the whole interval again"


def test_a_problem_goes_with_the_design_it_was_met_on(session, clock, monkeypatch, tmp_path):
    def full(*_args):
        raise OSError(28, "No space left on device")

    for end in (lambda: session.save(tmp_path / "a.jjcad"), session.new_document):
        box(session)
        with monkeypatch.context() as fault:
            fault.setattr(fileformat, "write_copy", full)
            assert session.recovery.write() is None and session.recovery.problem
        end()
        assert session.recovery.problem == "", "an earlier design's failure is given as this one's"


# -- the crash reports --------------------------------------------------------------------------------------------------
def test_the_crash_report_names_the_recovery_copy(session, tmp_path):
    def report() -> str:
        try:
            raise ValueError("kaboom")
        except ValueError as exc:
            return logging_setup.write_crash_report(type(exc), exc, exc.__traceback__).read_text(encoding="utf-8")

    box(session)
    copy = session.recovery.write()
    text = report()
    assert f"recovery copy: {copy}\n" in text and re.match(r"JJ CAD crash report \d{8}-\d{6}\n\njjcad: ", text)
    session.save(tmp_path / "a.jjcad")
    assert "recovery copy: (none)\n" in report() and f"document: {tmp_path / 'a.jjcad'}\n" in report()


CRASH = (
    "import ctypes\nfrom tests.unit import test_recovery as t\nfrom jjcad.core import logging_setup\n"
    "import threading; threading.Thread(target=threading.Event().wait, name='other', daemon=True).start()\n"
    "session = t.child_session()\nlogging_setup.install_native_crash_report()\nt.box(session)\nprint(session.recovery.write(), flush=True)\n{end}\n"
)
FAULT = "ctypes.windll.kernel32.SetErrorMode(0x8003); ctypes.c_int.from_address(0).value"  # no Windows error box; a read of address 0


def run_to_its_end(end: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-c", CRASH.format(end=end)], cwd=str(REPO), capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout.strip()


def test_a_native_crash_leaves_a_report_with_the_traceback_the_design_and_its_recovery_copy():
    code, copy = run_to_its_end(FAULT)
    assert code == 0xC0000005 or code == -1073741819, code
    folder = logging_setup.crashes_dir()
    assert files(folder, "crash-*.txt") == [] and len(files(folder, "native-*.txt")) == 1
    (report,) = logging_setup.collect_native_crashes()
    assert files(folder) == [report.name] and re.fullmatch(r"crash-\d{8}-\d{6}\.txt", report.name)
    text = report.read_text(encoding="utf-8")
    assert f"recovery copy: {copy}\n" in text and "document: (none)\n" in text and "OCP: " in text
    assert text.startswith(f"JJ CAD crash report {report.stem[len('crash-') :]}\n\njjcad: ") and "document: (none)\n" in text
    assert "Windows fatal exception: access violation" in text and 'File "<string>", line 9 in <module>' in text
    assert "in wait\n" in text  # the other thread's traceback too
    assert [str(c.file) for c in recovery.copies()] == [copy]
    assert logging_setup.collect_native_crashes() == []


@pytest.mark.parametrize("end", ["import os; os._exit(7)", "logging_setup.close_native_crash_report()"], ids=["ended from outside", "a normal end"])
def test_a_process_that_did_not_crash_leaves_no_report(end):
    run_to_its_end(end)
    left = files(logging_setup.crashes_dir())
    assert len(left) == (1 if "_exit" in end else 0)  # one ended from outside leaves its report open for a crash; a normal end removes it
    assert logging_setup.collect_native_crashes() == [] and files(logging_setup.crashes_dir()) == []


def test_the_report_is_opened_again_after_a_normal_end_and_one_that_cannot_be_opened_is_said_in_the_log(monkeypatch, caplog):
    program = "from jjcad.core import logging_setup as l; first = l.install_native_crash_report(); l.close_native_crash_report(); print(first.exists(), l.install_native_crash_report().exists())"
    done = subprocess.run([sys.executable, "-c", program], cwd=str(REPO), capture_output=True, text=True, timeout=120)
    assert done.stdout.split() == ["False", "True"], done.stderr

    def denied():
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(logging_setup, "_NativeReport", denied)
    assert logging_setup.install_native_crash_report() is None
    assert [r.getMessage() for r in caplog.records] == ["No report is kept for a native crash: [Errno 13] Permission denied"]


def test_a_report_a_running_process_holds_is_left_to_it_and_a_passing_exception_is_no_crash(caplog):
    folder = logging_setup.crashes_dir()
    held = folder / "native-20261124-120400-1.txt"
    with open(held, "w", encoding="utf-8") as handle:
        handle.write("Windows fatal exception: access violation\n")
        handle.flush()
        assert logging_setup.collect_native_crashes() == [] and held.exists()
    (folder / "native-0.txt").write_text("Fatal Python error: Aborted\n", encoding="utf-8")  # not a name of ours: left alone
    passing = folder / "native-20261124-115900-2.txt"
    passing.write_text("Traceback:\nWindows fatal exception: code 0x8001010d\n\nThread 0x1 (most recent call first):\n", encoding="utf-8")
    other = folder / "native-20261124-120400-3.txt"
    other.write_text("Traceback:\nFatal Python error: Aborted\n", encoding="utf-8")
    with open(folder / "native-20261124-120000-4.txt", "w", encoding="utf-8") as handle:  # a running one's, before the two
        handle.write("Fatal Python error: Aborted\n")
        handle.flush()
        kept = logging_setup.collect_native_crashes()
    assert [p.name for p in kept] == ["crash-20261124-120400.txt", "crash-20261124-120400-2.txt"]
    assert files(folder) == sorted([*(p.name for p in kept), "native-0.txt", "native-20261124-120000-4.txt"])
    assert [r.getMessage() for r in caplog.records] == [f"The last run ended in a native crash, report at {p}" for p in kept]


# -- the preference, and what could stall -------------------------------------------------------------------------------
def test_the_interval_is_five_minutes_by_default_and_takes_fusions_range(session, tmp_path):
    assert DEFAULTS["recovery_minutes"] == 5 and RECOVERY_RANGE_MIN == (5, 120)
    for value in (4, 121, 7.5):
        assert session.execute("app.preferences.set", {"recovery_minutes": value}).error.code == "command.params.invalid"
    assert session.execute("app.preferences.set", {"recovery_minutes": 120}).value["values"] == {"recovery_minutes": 120}
    file = tmp_path / "preferences.json"
    file.write_text('{"schema_version": 1, "recovery_minutes": 0}', encoding="utf-8")
    assert Preferences(file).get("recovery_minutes") == 5  # a hand-edited value outside the range is not used


@pytest.mark.timing
def test_a_copy_of_an_8000_segment_sketch_is_written_in_a_fraction_of_a_second(session):
    """The copy is written on the window's own thread, so its time is what the person could feel: the faster of two."""
    from jjcad.core.sketch.model import Sketch
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = Sketch()
    for i in range(8000):
        sketch.add_line((float(i), 0.0), (i + 0.9, 1.0))
    session.document.features.append(SketchFeature("Sketch1", sketch.to_params()))
    times = []
    for _ in range(2):
        session._mark_dirty()
        begun = time.perf_counter()
        assert session.recovery.write() is not None
        times.append(time.perf_counter() - begun)
    limit = 1.0 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else 0.25
    print(f"\na recovery copy of 8,000 segments: {min(times) * 1000:.0f} ms, the slower {max(times) * 1000:.0f} ms, limit {limit * 1000:.0f} ms")
    assert min(times) < limit
