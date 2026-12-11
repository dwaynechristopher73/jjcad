"""STEP import through the worker process (headless).

Fixtures: a box written by OCCT's own STEP writer in millimetres and in
inches, a two-solid file, a garbage file, and ``tests/data/inch_box.step``
written by hand (``make_step_fixture.py``), not by OCCT, in INCH units.
Faults are forced in the worker with ``JJCAD_STEP_WORKER_FAULT`` so a crash,
a hang and a slow read are exercised for real. Since Phase 2.5 item E11 the
worker is a job (``jjcad.core.jobs``; ``tests/unit/test_jobs.py`` holds the
Job class's own tests, the worker's command line among them).
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

import pytest
from OCP.BRep import BRep_Builder
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopoDS import TopoDS_Compound
from OCP.gp import gp_Pnt

from jjcad.core import importers
from jjcad.core.importers import StepImport, StepImportError, read_step_validated
from jjcad.core.session import Session
from jjcad.kernel import step
from jjcad.kernel.topo import volume

DATA = Path(__file__).resolve().parents[1] / "data"
HAND_WRITTEN = DATA / "inch_box.step"
INCH = 25.4


def write_step(path: Path, shape, unit: str = "MM") -> Path:
    """``shape`` written as a STEP file in ``unit``. The writer is made first: OCCT defines the unit's parameter when the
    process makes its first STEP writer or reader, and a value set before that is dropped, so the inch test passed only
    after another STEP test had run in its process (item M-R25: found with the tests across workers)."""
    writer = STEPControl_Writer()
    assert Interface_Static.SetCVal_s("write.step.unit", unit), f"OCCT did not take the unit {unit}"
    try:
        writer.Transfer(shape, STEPControl_AsIs)
        writer.Write(str(path))
    finally:
        Interface_Static.SetCVal_s("write.step.unit", "MM")
    return path


@pytest.fixture
def box_step(tmp_path):
    return write_step(tmp_path / "box.step", BRepPrimAPI_MakeBox(40.0, 20.0, 10.0).Shape())


def test_hand_written_inch_file_was_not_made_by_occt():
    text = HAND_WRITTEN.read_text()
    assert "Open CASCADE" not in text and "hand written" in text
    assert "CONVERSION_BASED_UNIT('INCH'" in text


def test_kernel_reads_the_hand_written_inch_box_in_millimetres():
    result = step.read_step(HAND_WRITTEN)
    assert len(result.bodies) == 1 and not result.skipped
    body = result.bodies[0]
    assert body.label == "inch_box" and not body.healed
    assert volume(body.shape) == pytest.approx(1 * 2 * 0.5 * INCH**3, rel=1e-6)
    assert result.unit == "inch"  # the file's own unit since item E19; the shape is in millimetres all the same


def test_occt_written_inch_file_is_scaled_to_mm(tmp_path):
    path = write_step(tmp_path / "inch.step", BRepPrimAPI_MakeBox(1.0, 1.0, 1.0).Shape(), unit="INCH")
    result = read_step_validated(path)
    assert volume(result.bodies[0].shape) == pytest.approx(INCH**3, rel=1e-6)


def test_worker_returns_named_valid_bodies(box_step):
    result = read_step_validated(box_step)
    assert [b.id for b in result.bodies] == ["Body1"]
    body = result.bodies[0]
    assert volume(body.shape) == pytest.approx(8000.0)
    assert body.names.ids("face") == [f"F:box:f{i}" for i in range(1, 7)]
    assert len(body.names.ids("edge")) == 12 and len(body.names.ids("vertex")) == 8
    assert body.created_by == "import:box.step" and result.notes == []
    assert result.seconds > 0


def test_two_solids_become_two_bodies(tmp_path):
    compound = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(compound)
    builder.Add(compound, BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape())
    builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(50, 0, 0), 20.0, 5.0, 5.0).Shape())
    path = write_step(tmp_path / "pair.step", compound)
    result = read_step_validated(path)
    assert [b.id for b in result.bodies] == ["Body1", "Body2"]
    assert sorted(round(volume(b.shape)) for b in result.bodies) == [500, 1000]
    assert {b.names.ids("face")[0] for b in result.bodies} == {"F:pair:f1", "F:pair_2:f1"}


def test_garbage_file_gives_a_plain_english_error_and_logs_the_reader_status(tmp_path, caplog):
    bad = tmp_path / "bad.step"
    bad.write_bytes(b"ISO-10303-21;\nHEADER;\nthis is not step\n" * 10)
    with caplog.at_level("WARNING", logger="jjcad.core.importers"):
        with pytest.raises(StepImportError) as info:
            read_step_validated(bad)
    message = str(info.value)
    assert message.startswith("bad.step could not be read as a STEP file") or "contains no" in message, message
    assert "IFSelect" not in message and "RetFail" not in message and "status" not in message
    assert any("bad.step" in r.message and ("IFSelect" in r.message or "reader status" in r.message or "no roots" in r.message) for r in caplog.records), [r.message for r in caplog.records]
    with pytest.raises(StepImportError, match="does not exist"):
        read_step_validated(tmp_path / "missing.step")


def test_kernel_error_keeps_the_reader_status_as_detail(tmp_path):
    bad = tmp_path / "bad.step"
    bad.write_text("nothing here")
    with pytest.raises(step.StepReadError) as info:
        step.read_step(bad)
    assert "IFSelect" not in str(info.value)
    assert "IFSelect" in info.value.detail or "reader status" in info.value.detail


def test_worker_crash_is_reported_not_propagated(box_step, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "crash")
    with pytest.raises(StepImportError, match="reader crashed") as info:
        read_step_validated(box_step)
    assert "application was not affected" in str(info.value)
    # the sentence ends at the exit's description: the reader's last line of output, which can be the kernel's own
    # text, is in the detail and the log only (item E6a's review)
    assert re.search(r"the reader crashed \([^():]*\)\. The file is probably malformed", str(info.value)), str(info.value)


@pytest.mark.skipif(sys.platform != "win32", reason="the process error mode is a Windows setting")
def test_the_deliberate_crash_hides_itself_from_windows_error_reporting(monkeypatch):
    """The Actions run's pytest step clears the process error mode so a real crash leaves a dump (chunk 5 decision 34);
    the worker's forced crash sets SEM_NOGPFAULTERRORBOX first, so it leaves none (run 275's artifact held two)."""
    import ctypes

    from jjcad.kernel import step_worker

    kernel32 = ctypes.windll.kernel32
    before = kernel32.GetErrorMode()
    try:
        kernel32.SetErrorMode(before & ~0x0002)
        assert not kernel32.GetErrorMode() & 0x0002

        def abort():
            raise SystemExit(3)

        monkeypatch.setattr(step_worker.os, "abort", abort)
        with pytest.raises(SystemExit):
            step_worker._fault("crash")
        assert kernel32.GetErrorMode() & 0x0002
    finally:
        kernel32.SetErrorMode(before)


@pytest.mark.timing
def test_worker_hang_hits_the_time_limit(box_step, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")
    started = time.perf_counter()
    with pytest.raises(StepImportError, match="did not finish"):
        read_step_validated(box_step, timeout=3)
    assert time.perf_counter() - started < 20


def test_default_time_limit_is_generous():
    assert importers.DEFAULT_TIMEOUT_S == 30 * 60


def test_job_runs_in_the_background(box_step, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "slow")
    monkeypatch.setenv("JJCAD_STEP_WORKER_SLOW_S", "1.5")
    job = StepImport(box_step).start()
    assert not job.done  # the caller got control back while the worker runs
    assert job.wait(30)
    assert [b.id for b in job.finish().bodies] == ["Body1"]


@pytest.mark.timing
def test_job_cancel_stops_the_worker_quickly(box_step, monkeypatch):
    """Cancel during a slow read: the job ends as cancelled well before the
    worker would have finished, and the worker process is gone."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")  # would never finish on its own
    job = StepImport(box_step).start()
    deadline = time.perf_counter() + 20
    while job.job.process is None and time.perf_counter() < deadline:
        time.sleep(0.05)
    assert job.job.process is not None and job.job.process.poll() is None  # the worker is running
    started = time.perf_counter()
    job.cancel()
    assert job.wait(30) and job.cancelled
    assert time.perf_counter() - started < 15
    assert job.job.process.poll() is not None  # the worker process has ended
    with pytest.raises(importers.StepImportCancelled) as info:
        job.finish()
    assert str(info.value) == f"Import of {box_step.name} cancelled"


def test_uppercase_step_suffix_counts_as_step():
    from jjcad.kernel.step import is_step_path

    assert is_step_path("PART.STEP") and is_step_path("Part.Stp") and not is_step_path("part.jjcad")


def test_session_opens_step_as_a_design_with_no_file_yet(box_step, registry, tmp_path):
    """Since item E19 an opened STEP model is a design: named after the file until it is saved, and it saves."""
    session = Session(registry)
    doc = session.open_step(box_step)
    assert doc.source == str(box_step) and doc.path is None and not session.dirty
    assert list(doc.bodies) == ["Body1"] and list(doc.base_bodies) == ["Body1"] and doc.features == []
    assert session.title == "box.step"
    with pytest.raises(ValueError, match="No path to save to"):
        session.save()
    session.save(tmp_path / "x.jjcad")
    assert session.title == "x.jjcad" and doc.path == str(tmp_path / "x.jjcad")
    session.new_document()
    assert session.title == "Untitled"


def test_entry_point_dispatches_the_worker_flag(box_step, tmp_path):
    import json
    import subprocess

    out = tmp_path / "out"
    start = {"type": "start", "contract": "jjcad.job/1", "job": "job1", "kind": "import.step", "params": {"path": str(box_step), "out_dir": str(out)}}
    proc = subprocess.Popen([sys.executable, "-m", "jjcad", "--job", "import.step"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:  # the worker's input stays open while it works: a closed input is the parent gone (tests/unit/test_jobs.py)
        proc.stdin.write(json.dumps(start) + "\n")
        proc.stdin.flush()
        assert proc.wait(120) == 0
        stdout, stderr = proc.stdout.read(), proc.stderr.read()
    finally:
        proc.kill()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            stream.close()
    assert json.loads(stdout.splitlines()[-1])["type"] == "done" and (out / "bodies" / "1.brep").is_file()
    assert "QApplication" not in stderr  # no Qt in the worker
