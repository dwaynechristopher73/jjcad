"""Phase 2.5 item E13, with no window: the recovery copies, whose they are and how long they stay, the previous versions a
save keeps, and the crash reports that name them (``jjcad.core.recovery``, ``jjcad.core.logging_setup``).

The processes that are killed are real ones, ended from outside (``Popen.kill``); every one of them, and this one,
writes only under the test's own folders (``tests/conftest.py``, invariant 7).
"""

from __future__ import annotations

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


def test_a_copy_that_cannot_be_written_stops_nothing_and_says_why_and_the_next_write_tries_again(session, monkeypatch):
    box(session)

    def full(*_args):
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as fault:
        fault.setattr(fileformat, "write_copy", full)
        assert session.recovery.write() is None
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


def test_a_damaged_copy_is_listed_with_why_and_is_refused_when_it_is_opened_and_nothing_changes(session, registry):
    copy = left_copy(registry)
    with zipfile.ZipFile(copy.file, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", b'{"recovery": {"name": "x"}}' * 40)
    held = bytearray(copy.file.read_bytes())
    held[50:60] = bytes([255]) * 10  # its compressed text damaged: the archive opens and its reading raises
    for damaged in (b"not an archive", bytes(held)):
        copy.file.write_bytes(damaged)
        (found,) = recovery.copies()
        assert found.problem == f"{copy.file.name} could not be read"
    copy.file.write_bytes(b"not an archive")
    box(session)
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
    kept = [len(fileformat.load(p).features) for p in recovery.previous(target)]
    assert kept == [8, 7, 6, 5, 4]  # the seven boxes' file is there once; the oldest went
    assert recovery.KEEP_PREVIOUS == 5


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


def test_a_version_that_cannot_be_kept_never_stops_the_save_and_the_save_says_so(session, tmp_path, monkeypatch):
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
    box(session, 60.0)
    assert session.execute("file.save", {}).value["problem"] == ""


# -- the crash reports --------------------------------------------------------------------------------------------------
def test_the_crash_report_names_the_recovery_copy(session, tmp_path):
    def report() -> str:
        try:
            raise ValueError("kaboom")
        except ValueError as exc:
            return logging_setup.write_crash_report(type(exc), exc, exc.__traceback__).read_text(encoding="utf-8")

    box(session)
    copy = session.recovery.write()
    assert f"recovery copy: {copy}\n" in report()
    session.save(tmp_path / "a.jjcad")
    assert "recovery copy: (none)\n" in report() and f"document: {tmp_path / 'a.jjcad'}\n" in report()


CRASH = (
    "import ctypes\nfrom tests.unit import test_recovery as t\nfrom jjcad.core import logging_setup\n"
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
    assert "Windows fatal exception: access violation" in text and 'File "<string>", line 8 in <module>' in text
    assert [str(c.file) for c in recovery.copies()] == [copy]
    assert logging_setup.collect_native_crashes() == []


@pytest.mark.parametrize("end", ["import os; os._exit(7)", "logging_setup.close_native_crash_report()"], ids=["ended from outside", "a normal end"])
def test_a_process_that_did_not_crash_leaves_no_report(end):
    run_to_its_end(end)
    left = files(logging_setup.crashes_dir())
    assert len(left) == (1 if "_exit" in end else 0)  # one ended from outside leaves its report open for a crash; a normal end removes it
    assert logging_setup.collect_native_crashes() == [] and files(logging_setup.crashes_dir()) == []


def test_a_report_a_running_process_holds_is_left_to_it_and_a_passing_exception_is_no_crash():
    folder = logging_setup.crashes_dir()
    held = folder / "native-20261124-120400-1.txt"
    with open(held, "w", encoding="utf-8") as handle:
        handle.write("Windows fatal exception: access violation\n")
        handle.flush()
        assert logging_setup.collect_native_crashes() == [] and held.exists()
    passing = folder / "native-20261124-120500-2.txt"
    passing.write_text("Traceback:\nWindows fatal exception: code 0x8001010d\n\nThread 0x1 (most recent call first):\n", encoding="utf-8")
    other = folder / "native-20261124-120400-3.txt"
    other.write_text("Traceback:\nFatal Python error: Aborted\n", encoding="utf-8")
    kept = logging_setup.collect_native_crashes()
    assert [p.name for p in kept] == ["crash-20261124-120400.txt", "crash-20261124-120400-2.txt"] and files(folder) == sorted(p.name for p in kept)


# -- the preference, and what could stall -------------------------------------------------------------------------------
def test_the_interval_is_five_minutes_by_default_and_takes_fusions_range(session, tmp_path):
    assert DEFAULTS["recovery_minutes"] == 5 and RECOVERY_RANGE_MIN == (5, 120)
    for value in (4, 121, 7.5):
        assert session.execute("app.preferences.set", {"recovery_minutes": value}).error.code == "command.params.invalid"
    assert session.execute("app.preferences.set", {"recovery_minutes": 120}).value["values"] == {"recovery_minutes": 120}
    file = tmp_path / "preferences.json"
    file.write_text('{"schema_version": 1, "recovery_minutes": 0}', encoding="utf-8")
    assert Preferences(file).get("recovery_minutes") == 5  # a hand-edited value outside the range is not used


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
