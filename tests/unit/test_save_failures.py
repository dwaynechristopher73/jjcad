"""Phase 2.5 item E20 (b): a save that fails, or whose process is stopped, at each step in turn leaves the design
file on disk the old one or the new one, never a broken one, and it opens.

The steps of a save (``fileformat.save``): the temporary file beside the design is opened; each entry of the archive
is written to it (the manifest, the history, each body, the thumbnail); the archive is closed (its directory of
entries written); it is flushed to the disk; it replaces the
design file. ``arm`` makes one step fail (an ``OSError``, as a full disk or a lost drive gives) or stop the process
there (``os._exit``, as a crash or the power does), before the step or just after it. The failures run in this
process through ``Session.save``; the stops in a process of their own, which writes only under the test's temporary
folder (invariant 7).

There is one writer of a design file today, ``fileformat.save``; item E13's recovery copies go through the same
check when they are built (``WRITERS``).
"""

from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from jjcad.core import fileformat
from jjcad.core.sample import sample_document
from jjcad.core.session import Session

REPO = Path(__file__).resolve().parents[2]
ENTRIES = 4  # the sample design's archive: manifest.json, history.json, bodies/Body1.brep, thumbnail.png
STEPS = ["open", *(f"entry {k} {when}" for k in range(ENTRIES) for when in ("before", "after")), "close", "sync", "replace"]
STOPS = [*STEPS, "done"]  # a process can also stop once the new file is in place
WRITERS = [fileformat.save]  # every function that writes a design file: E13 adds the recovery copy's


def the_old(registry):
    return sample_document(registry)


def the_new(registry):
    """The sample design with one parameter changed and its body made again: a save of it writes other bytes."""
    document = sample_document(registry)
    document.parameters["L"] = {**document.parameters["L"], "expr": "55", "value": 55.0}
    document.regenerate()
    return document


def arm(step: str, act, patch) -> None:
    """Make the save meet ``act`` at ``step``: ``patch(owner, name, value)`` swaps one function of the save's."""
    if step == "open":
        patch(fileformat, "open", lambda *a, **k: act())
    elif step.startswith("entry"):
        _entry, number, when = step.split()
        real, calls = fileformat._write_entry, [0]

        def write_entry(zf, name, data):
            mine = calls[0] == int(number)
            calls[0] += 1
            if mine and when == "before":
                act()
            real(zf, name, data)
            if mine and when == "after":
                zf.fp.flush()  # what was written so far is on the disk when the step fails, as a full disk leaves it
                act()

        patch(fileformat, "_write_entry", write_entry)
    elif step == "close":  # the archive's own end, its directory of entries, is written when it closes
        real_close, met = zipfile.ZipFile.close, [False]

        def close(zf):
            if zf.mode == "w" and not met[0]:
                met[0] = True
                zf.fp = None  # the archive is left without its end, and its later clean-up has nothing to close
                act()
            real_close(zf)

        patch(zipfile.ZipFile, "close", close)
    elif step == "sync":
        patch(os, "fsync", lambda fd: act())
    elif step in ("replace", "done"):
        real_replace = os.replace

        def replace(src, dst):
            if step == "done":
                real_replace(src, dst)
            act()

        patch(os, "replace", replace)
    else:
        raise ValueError(step)


def fail():
    raise OSError(28, "No space left on device")


def beside(path: Path) -> list[str]:
    return sorted(p.name for p in path.parent.iterdir())


@pytest.mark.parametrize("writer", WRITERS, ids=lambda w: f"{w.__module__.split('.')[-1]}.{w.__name__}")
def test_the_save_has_the_steps_this_file_fails(registry, tmp_path, monkeypatch, writer):
    """The steps above are the save's own: a save of the sample design opens one file, writes four entries, flushes
    once and replaces once, in that order (a step added to the save and not to this file fails here)."""
    seen: list[str] = []
    real_open, real_entry, real_sync, real_replace = open, fileformat._write_entry, os.fsync, os.replace
    monkeypatch.setattr(fileformat, "open", lambda *a, **k: (seen.append("open"), real_open(*a, **k))[1], raising=False)
    monkeypatch.setattr(fileformat, "_write_entry", lambda zf, name, data: (seen.append(f"entry {name}"), real_entry(zf, name, data))[1])
    monkeypatch.setattr(os, "fsync", lambda fd: (seen.append("sync"), real_sync(fd))[1])
    monkeypatch.setattr(os, "replace", lambda a, b: (seen.append("replace"), real_replace(a, b))[1])
    writer(the_old(registry), tmp_path / "plate.jjcad")
    assert seen == ["open", "entry manifest.json", "entry history.json", "entry bodies/Body1.brep", "entry thumbnail.png", "sync", "replace"]


@pytest.mark.parametrize("step", STEPS)
def test_a_save_that_fails_at_any_step_leaves_the_old_file_whole(registry, tmp_path, monkeypatch, step):
    target = tmp_path / "plate.jjcad"
    fileformat.save(the_old(registry), target)
    old = target.read_bytes()
    session = Session(registry)
    session.set_document(the_new(registry))
    session.dirty = True
    with monkeypatch.context() as fault:  # its own patcher: undoing the shared one would also take the test's app data folder away
        arm(step, fail, lambda owner, name, value: fault.setattr(owner, name, value, raising=False))
        with pytest.raises(OSError, match="No space left"):
            session.save(target)
    assert target.read_bytes() == old, f"a save that failed at '{step}' changed the design file on disk"
    assert fileformat.load(target).serialize() == the_old(registry).serialize(), (
        f"the file left by a save that failed at '{step}' does not open as the old design"
    )
    assert beside(target) == ["plate.jjcad"], f"a save that failed at '{step}' left a file beside the design: {beside(target)}"
    assert session.dirty and session.document.path is None, "a failed save was taken for a save: the design reads as saved"
    # and the next save, the fault gone, writes the new design
    session.save(target)
    assert fileformat.load(target).serialize() == the_new(registry).serialize() and not session.dirty and beside(target) == ["plate.jjcad"]
    # the save's line in the record of commands is in the test's own app data folder, never the user's (invariant 7)
    assert session.journal.path is not None and Path(os.environ["JJCAD_DATA_DIR"]) in session.journal.path.parents, session.journal.path
    assert tmp_path.parent in session.journal.path.parents, f"the record of commands was written outside the tests' temporary folder: {session.journal.path}"


def stopped_save(target: str, step: str) -> None:
    """The process a stop is tried in (``python -c``): the new design saved over ``target``, stopped dead at ``step``."""
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry

    registry = Registry()
    PluginManager(registry).discover_builtin()
    document = the_new(registry)
    arm(step, lambda: os._exit(7), lambda owner, name, value: setattr(owner, name, value))
    fileformat.save(document, target)
    os._exit(0)  # not reached: every step of STOPS is met


@pytest.mark.parametrize("step", STOPS)
def test_a_save_whose_process_stops_at_any_step_leaves_the_old_file_or_the_new_one(registry, tmp_path, step):
    target = tmp_path / "plate.jjcad"
    fileformat.save(the_old(registry), target)
    old = target.read_bytes()
    program = f"from tests.unit.test_save_failures import stopped_save; stopped_save({str(target)!r}, {step!r})"
    done = subprocess.run([sys.executable, "-c", program], cwd=str(REPO), capture_output=True, text=True, timeout=120)
    assert done.returncode == 7, f"the saving process did not stop at '{step}' (exit code {done.returncode}):\n{done.stderr[-2000:]}"
    loaded = fileformat.load(target).serialize()  # it opens
    if step == "done":
        assert loaded == the_new(registry).serialize(), "the save's process stopped after the new file was in place, and the file is not the new design"
    else:
        assert target.read_bytes() == old, f"a save whose process stopped at '{step}' changed the design file on disk"
        assert loaded == the_old(registry).serialize()
    # whatever the stopped save left beside the design, the next save takes away
    fileformat.save(the_new(registry), target)
    assert fileformat.load(target).serialize() == the_new(registry).serialize() and beside(target) == ["plate.jjcad"]
