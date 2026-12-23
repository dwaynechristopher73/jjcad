"""Heavy work as a job in a worker process (Phase 2.5 item E11; ``jjcad.core.jobs``): the JSON-lines contract against a
stand-in worker, a cancel, a worker that dies, the time limit, and the STEP import as the first kind, with ``jobs.list``
and ``jobs.cancel``. The stand-in is a few lines of Python started as the job's worker (``Job(command=...)``); the STEP
worker is the real one, its faults forced with ``JJCAD_STEP_WORKER_FAULT`` as ``test_step.py`` does."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from OCP.BRep import BRep_Builder
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS_Compound

from jjcad import api
from jjcad.core import importers, jobs, schema, state
from jjcad.core.errors import CommandError
from jjcad.core.plugins import PluginManager
from jjcad.core.session import Session
from jjcad.kernel import step
from tests.unit.test_step import write_step

STAND_IN = r"""
import json, sys, time

start = json.loads(sys.stdin.readline())
params = start["params"]


def send(**message):
    sys.stdout.write(json.dumps({**message, "job": start["job"]}) + "\n")
    sys.stdout.flush()


def hold():  # until the parent says cancel: the line it sent is kept for the test to read
    line = sys.stdin.readline()
    with open(params["mark"], "w", encoding="utf-8") as mark:
        mark.write(line)
    sys.exit(0)


print("a library's own words, not a message")
print(json.dumps({"type": "progress", "job": "another job", "fraction": 0.9, "message": "not this job's"}))
send(type="progress", fraction=None, message="warming up")
if params["mode"] == "hold_early":
    hold()
send(type="progress", fraction=0.25, message="a quarter")
if params["mode"] == "hold":
    hold()
if params["mode"] == "done":
    send(type="done", result={"start": start})
elif params["mode"] == "error":
    send(type="error", error={"code": "import.step.read", "message": "The file holds nothing.", "detail": "no roots"})
elif params["mode"] == "bad_error":
    send(type="error", error={"code": "not.in.the.catalogue", "message": "x"})
elif params["mode"] == "die":
    sys.stderr.write("the last words\n")
    sys.exit(7)
elif params["mode"] == "deaf":
    time.sleep(60)
"""


@pytest.fixture
def stand_in(tmp_path):
    """Starts the stand-in worker as a job in the given mode."""
    script = tmp_path / "stand_in.py"
    script.write_text(STAND_IN, encoding="utf-8")
    started: list[jobs.Job] = []

    def start(mode: str, **options) -> jobs.Job:
        job = jobs.Job("job7", "stand.in", {"mode": mode, "mark": str(tmp_path / "cancel.txt")}, command=[sys.executable, str(script)], **options).start()
        started.append(job)
        return job

    yield start
    for job in started:
        job.cancel()
        job.wait(5)


@pytest.fixture
def session(registry):
    PluginManager(registry).discover_builtin()
    session = Session(registry)
    yield session
    session.jobs.cancel_all()


@pytest.fixture
def boxes_step(tmp_path):
    """Twelve boxes in one file: twelve bodies to check."""
    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    for i in range(12):
        builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(i * 30.0, 0, 0), 10.0, 10.0, 10.0).Shape())
    return write_step(tmp_path / "boxes.step", compound)


def run_worker(start: dict, command: list[str] | None = None) -> tuple[int, str, str]:
    """The worker by hand: one start line, its input held open until it has ended (a closed input is the parent
    gone, and ends it), then its exit code and what it wrote."""
    proc = subprocess.Popen(command or jobs.worker_command(start["kind"]), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        proc.stdin.write(json.dumps(start) + "\n")
        proc.stdin.flush()
        code = proc.wait(120)
        return code, proc.stdout.read(), proc.stderr.read()
    finally:
        proc.kill()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            stream.close()


# A cancel ends a job within a second (the SPEC's figure, this PC's limit); the hosted runner, slow for a whole job at
# times, gets a looser one (decision 168's tier, keyed on the runner, never a renderer). Each case is timed twice on a
# job of its own and the faster judged; the slower is printed.
CANCEL_LIMIT_S = 3.0 if os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI") else 1.0


def faster_of_two(case, what: str) -> float:
    took = sorted(case() for _ in range(2))
    print(f"\n{what}: {took[0] * 1000:.0f} ms, the faster of two (the slower {took[1] * 1000:.0f} ms; the limit {CANCEL_LIMIT_S:g} s)")
    return took[0]


def gone(pid: int, seconds: float) -> bool:
    """True once the process ``pid`` has ended, waited for up to ``seconds`` (Windows: its handle is signalled)."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.OpenProcess(0x00100000 | 0x0001, False, pid)  # SYNCHRONIZE, PROCESS_TERMINATE
    if not handle:
        return True  # no such process is left
    try:
        ended = kernel32.WaitForSingleObject(handle, int(seconds * 1000)) == 0
        if not ended:
            kernel32.TerminateProcess(handle, 9)  # the test leaves no process behind, whatever it found
        return ended
    finally:
        kernel32.CloseHandle(handle)


def until(condition, seconds: float = 10.0) -> bool:
    deadline = time.perf_counter() + seconds
    while not condition():
        if time.perf_counter() > deadline:
            return False
        time.sleep(0.005)
    return True


def test_the_contract_start_then_progress_then_done(stand_in):
    """The worker is handed one ``start`` line and answers with ``progress`` lines and ``done``; what is not a message
    of the contract, or is another job's, is passed over."""
    job = stand_in("done")
    assert job.wait(20) and job.state == jobs.DONE and job.error is None
    assert job.result == {"start": {"type": "start", "contract": "jjcad.job/1", "job": "job7", "kind": "stand.in", "params": job.params}}
    snapshot = job.snapshot()
    assert snapshot["id"] == "job7" and snapshot["kind"] == "stand.in" and snapshot["state"] == "done"
    assert snapshot["progress"] == 1.0 and snapshot["message"] == "a quarter" and "error" not in snapshot
    assert job.process.poll() == 0  # a job that is done holds no running process


def test_a_progress_figure_with_its_message_or_none_where_the_work_gives_none(stand_in):
    early = stand_in("hold_early")
    assert until(lambda: early.message == "warming up"), early.snapshot()
    assert early.progress is None and "progress" not in early.snapshot() and early.state == jobs.RUNNING and not early.done
    early.cancel()
    assert early.wait(5)
    job = stand_in("hold")
    assert until(lambda: job.message == "a quarter"), job.snapshot()
    assert job.progress == 0.25 and job.snapshot()["progress"] == 0.25  # the other job's 0.9 was not taken


HEARD: list = []  # the listener of the hook below while a test runs one (an audit hook stays for the process)
HOOKED: list = []


def hear(event: str, args) -> None:
    if HEARD and event in ("jjcad.job.sent", "jjcad.job.taken"):  # the names tools/gate_reach.py's recorder hears, as written there
        HEARD[0](event, args)


def test_a_job_s_start_message_passes_the_sent_event_in_the_thread_that_starts_the_job(stand_in):
    """Phase 2.5 item M-R23: ``Job.start`` raises ``jjcad.job.sent`` with the very message its worker is sent, in the
    caller's own thread, before the worker starts; the gate's reach record keys the job by it."""
    if not HOOKED:
        sys.addaudithook(hear)
        HOOKED.append(True)
    heard = []
    HEARD.append(lambda event, args: heard.append((event, threading.current_thread().name, json.loads(json.dumps(args[0])))))
    try:
        job = stand_in("done")
    finally:
        HEARD.clear()
    assert job.wait(20) and job.state == jobs.DONE, job.snapshot()
    assert [(event, thread) for event, thread, _message in heard] == [("jjcad.job.sent", threading.current_thread().name)], heard
    assert heard[0][2] == job.result["start"]  # the message the worker read is the one the event carried


def test_the_worker_raises_the_taken_event_with_the_start_message_it_read():
    """Phase 2.5 item M-R23: ``worker_main`` raises ``jjcad.job.taken`` with the start message once it has read it."""
    script = (
        "import json, sys\n"
        "sys.addaudithook(lambda event, args: event == 'jjcad.job.taken' and print('TAKEN ' + json.dumps(args[0]), file=sys.stderr, flush=True))\n"
        "from jjcad.core.jobs import worker_main\n"
        "sys.exit(worker_main(['sketch.count']))\n"
    )
    start = {"type": "start", "contract": jobs.CONTRACT, "job": "job9", "kind": "sketch.count", "params": {"not": "a sketch"}}
    code, _out, err = run_worker(start, [sys.executable, "-c", script])
    assert code == 0 and [json.loads(line[len("TAKEN ") :]) for line in err.splitlines() if line.startswith("TAKEN ")] == [start], err


def cancelled_in(job: jobs.Job, cancel=None) -> float:
    """The seconds from a cancel (the job's own, or ``cancel``) to the job's end."""
    started = time.perf_counter()
    (cancel or job.cancel)()
    assert job.wait(5), "the job did not end after its cancel"
    return time.perf_counter() - started


@pytest.mark.timing
def test_a_cancel_is_sent_as_a_message_and_ends_the_job_within_a_second(stand_in, tmp_path):
    def case() -> float:
        held = stand_in("hold")
        assert until(lambda: held.message == "a quarter")
        return cancelled_in(held)

    assert faster_of_two(case, "a cancel the worker heard ended the job in") < CANCEL_LIMIT_S
    job = stand_in("hold")
    assert until(lambda: job.message == "a quarter")
    cancelled_in(job)
    assert job.state == jobs.CANCELLED and job.cancelled and job.result is None
    assert job.error == CommandError("job.cancelled", "The stand.in job was cancelled.")
    assert json.loads((tmp_path / "cancel.txt").read_text(encoding="utf-8")) == {"type": "cancel", "job": "job7"}
    assert job.process.poll() is not None
    job.cancel()  # a second cancel, of a job that has ended, changes nothing
    assert job.state == jobs.CANCELLED


@pytest.mark.timing
def test_a_worker_that_does_not_hear_the_cancel_is_killed_within_a_second(stand_in):
    ended: list[jobs.Job] = []

    def case() -> float:
        job = stand_in("deaf")  # asleep for a minute, as a worker inside one long call of the kernel is
        assert until(lambda: job.message == "a quarter")
        ended.append(job)
        return cancelled_in(job)

    assert jobs.CANCEL_GRACE_S <= faster_of_two(case, "a cancel the worker did not hear ended the job in") < CANCEL_LIMIT_S
    assert all(job.state == jobs.CANCELLED and job.process.poll() is not None for job in ended)
    assert all(job.exit_code not in (jobs.CANCEL_EXIT, jobs.ORPHAN_EXIT) for job in ended)  # killed: it never heard


def test_a_worker_that_dies_gives_a_clean_error_object(stand_in):
    job = stand_in("die")
    assert job.wait(20) and job.state == jobs.FAILED and job.result is None
    error = job.error
    assert error.code == "job.worker_crashed" and error.code in api.ERROR_CODES
    assert error.message == "The stand.in job stopped: its worker exited with code 7. JJ CAD itself was not affected."
    assert error.detail == "the last words"  # what the worker last printed is for the log, never the sentence
    assert CommandError.from_dict(json.loads(json.dumps(job.snapshot()["error"]))) == error


def test_a_worker_killed_part_way_gives_a_clean_error_object(boxes_step, monkeypatch):
    """The real STEP worker, killed from outside while it reads: the job fails with ``job.worker_crashed`` and the
    import words it for the user."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")
    read = importers.StepImport(boxes_step).start()
    assert until(lambda: read.job.message == step.READING, 30), read.job.snapshot()
    read.job.process.kill()
    assert read.wait(10) and read.job.state == jobs.FAILED
    assert not Path(read.job.params["out_dir"]).exists()  # the worker's folder goes after a crash too
    assert read.job.error.code == "job.worker_crashed" and "its worker" in read.job.error.message
    with pytest.raises(importers.StepImportError) as info:
        read.finish()
    words = jobs.describe_exit(read.job.exit_code)
    assert (
        str(info.value) == f"The import of boxes.step failed: the reader crashed ({words}). The file is probably malformed; the application was not affected."
    )
    assert info.value.code == "job.worker_crashed"


def test_a_worker_s_own_error_keeps_its_code_and_one_that_does_not_read_is_a_fault_of_our_own(stand_in):
    job = stand_in("error")
    assert job.wait(20) and job.state == jobs.FAILED
    assert job.error == CommandError("import.step.read", "The file holds nothing.", detail="no roots")
    job = stand_in("bad_error")
    assert job.wait(20) and job.state == jobs.FAILED
    assert job.error.code == "internal.error" and "not.in.the.catalogue" in job.error.detail and "not.in.the.catalogue" not in job.error.message


def test_a_job_past_its_time_limit_is_stopped(stand_in):
    job = stand_in("deaf", timeout=0.5)
    assert job.wait(10), "the job did not end at its time limit"
    assert job.state == jobs.FAILED and job.error.code == "job.timed_out" and job.process.poll() is not None
    assert job.error.message == "The stand.in job did not finish within its time limit and was stopped."


def test_the_step_read_says_each_stage_and_counts_the_bodies_it_checks(boxes_step):
    """OCCT's two stages give no figure through OCP (``kernel.step``'s note) and say so with None; the check of the
    bodies counts them."""
    said: list[tuple[float | None, str]] = []
    result = step.read_step(boxes_step, lambda fraction, message: said.append((fraction, message)))
    assert len(result.bodies) == 12
    assert said[:2] == [(None, "reading the file"), (None, "translating the shapes")]
    assert said[2:] == [(n / 12, f"checking body {n + 1} of 12") for n in range(12)]


def test_the_step_worker_speaks_the_contract_and_nothing_else_on_its_output(boxes_step, tmp_path):
    """``python -m jjcad --job import.step`` by hand: every line it writes to standard output is a message, the
    kernel's own printing included (it goes to standard error), and ``done`` is the last."""
    out = tmp_path / "out"
    start = {"type": "start", "contract": jobs.CONTRACT, "job": "job1", "kind": "import.step", "params": {"path": str(boxes_step), "out_dir": str(out)}}
    code, stdout, stderr = run_worker(start)
    assert code == 0, stderr
    lines = [json.loads(line) for line in stdout.splitlines()]
    assert [line["type"] for line in lines] == ["progress"] * 14 + ["done"] and all(line["job"] == "job1" for line in lines)
    assert lines[0] == {"type": "progress", "job": "job1", "fraction": None, "message": "reading the file"}
    assert lines[-1]["result"]["bodies"][0] == {"index": 1, "label": "boxes", "healed": False} and len(lines[-1]["result"]["bodies"]) == 12
    assert (out / "bodies" / "12.brep").is_file()
    assert "QApplication" not in stderr  # no Qt in the worker
    code, stdout, stderr = run_worker({**start, "kind": "no.such.kind"}, [*jobs.worker_command("import.step")[:-1], "no.such.kind"])
    assert code == 2 and "import.step" in stderr and stdout == ""
    code, stdout, stderr = run_worker({**start, "contract": "jjcad.job/0"})  # a start of another contract is not run
    assert code == 2 and "jjcad.job/1" in stderr and stdout == ""


def test_a_worker_whose_parent_has_gone_ends_by_itself(boxes_step, tmp_path, monkeypatch):
    """The worker's input closing is the parent gone (the app closed or killed while a file is read): the worker ends,
    so none is left running behind a window that is no longer there."""
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")
    start = {
        "type": "start",
        "contract": jobs.CONTRACT,
        "job": "job1",
        "kind": "import.step",
        "params": {"path": str(boxes_step), "out_dir": str(tmp_path / "out")},
    }
    proc = subprocess.Popen(jobs.worker_command("import.step"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        proc.stdin.write(json.dumps(start) + "\n")
        proc.stdin.flush()
        assert json.loads(proc.stdout.readline())["message"] == "reading the file"  # the work has begun
        proc.stdin.close()
        assert proc.wait(10) == jobs.ORPHAN_EXIT
    finally:
        proc.kill()
        proc.stdout.close()


@pytest.mark.timing
def test_a_step_import_on_the_job_class_reports_progress(boxes_step, session):
    read = importers.StepImport(boxes_step, jobs_list=session.jobs).start()
    seen: list[tuple[float | None, str]] = []
    while not read.done:
        now = read.readout()
        if not seen or seen[-1] != now:
            seen.append(now)
        time.sleep(0.002)
    result = read.finish()
    assert [body.id for body in result.bodies] == [f"Body{n}" for n in range(1, 13)]
    assert 0 < result.seconds < 120 and result.seconds >= read.job.seconds - 1  # the read's own time, the job's within it
    assert read.job.id == "job1" and read.job.state == jobs.DONE and read.job.message == "loading body 12 of 12"
    for stage in ("checking body", "loading body"):  # a figure was read while each ran, and a stage's only rises
        figures = [fraction for fraction, message in seen if message.startswith(stage)]
        assert figures and None not in figures and figures == sorted(figures), (stage, seen)
    assert all(fraction is None for fraction, message in seen if not message.startswith(("checking body", "loading body"))), seen
    listed = session.execute("jobs.list", {}).unwrap()
    assert schema.validate(listed, session.registry.command("jobs.list").result) == []
    assert [(job["id"], job["kind"], job["state"], job["progress"]) for job in listed["jobs"]] == [("job1", "import.step", "done", 1.0)]


@pytest.mark.timing
def test_a_step_import_cancels_within_a_second_and_leaves_the_design_unchanged(boxes_step, session, monkeypatch):
    session.execute("solid.box", {"length": 40, "width": 20, "height": 10}).unwrap()
    before = state.dumps(api.state_dump(session, model=True))
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")  # a read that would never end
    reads: list[importers.StepImport] = []

    def case() -> float:
        read = importers.StepImport(boxes_step, jobs_list=session.jobs).start()
        reads.append(read)
        assert until(lambda: read.job.message == step.READING, 30), read.job.snapshot()
        if len(reads) == 1:
            running = session.execute("jobs.list", {}).unwrap()["jobs"]
            assert [(job["id"], job["state"], job["message"]) for job in running] == [("job1", "running", "reading the file")]
            assert "progress" not in running[0] and "error" not in running[0]  # the stage gives no figure, and the list says none
        started = time.perf_counter()
        answer = session.execute("jobs.cancel", {"job": read.job.id}).unwrap()
        assert read.wait(5), "the read did not end after jobs.cancel"
        assert answer == {"cancelled": [read.job.id]}
        return time.perf_counter() - started

    assert faster_of_two(case, "jobs.cancel ended the STEP read in") < CANCEL_LIMIT_S
    read = reads[0]
    assert all(r.job.process.poll() is not None and r.cancelled for r in reads)
    assert all(r.job.exit_code == jobs.CANCEL_EXIT for r in reads)  # the real worker heard the cancel and left by itself
    with pytest.raises(importers.StepImportCancelled, match="Import of boxes.step cancelled"):
        read.finish()
    assert state.dumps(api.state_dump(session, model=True)) == before  # the design is as it was
    after = session.execute("jobs.list", {}).unwrap()
    assert schema.validate(after, session.registry.command("jobs.list").result) == []
    assert after["jobs"][0]["state"] == "cancelled" and after["jobs"][0]["error"]["code"] == "job.cancelled"
    assert session.execute("jobs.cancel", {}).unwrap() == {"cancelled": []}  # nothing runs: nothing to stop, nothing refused
    assert session.execute("jobs.cancel", {"job": "job1"}).unwrap() == {"cancelled": []}  # a job that has ended is left


def test_jobs_cancel_of_an_id_no_job_has_is_refused_in_words(session):
    result = session.execute("jobs.cancel", {"job": "job99"})
    assert not result.ok and result.error.code == "job.unknown" and result.error.params == ("job",)
    assert result.error.message == "There is no job called job99."
    with pytest.raises(jobs.JobError, match="There is no kind of job called slice: import.step.") as info:
        session.jobs.start("slice", {})
    assert info.value.code == "job.unknown"


def test_the_session_s_open_of_a_step_file_is_a_job_in_its_list(boxes_step, session):
    document = session.open_step(boxes_step)
    assert len(document.base_bodies) == 12 and len(document.bodies) == 12
    assert [(job.kind, job.state) for job in session.jobs.all()] == [("import.step", "done")]


def test_the_list_keeps_the_running_jobs_and_the_last_that_ended(stand_in, monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, "KEPT", 2)
    script = tmp_path / "stand_in.py"
    listed = jobs.Jobs()
    made = [listed.start("stand.in", {"mode": "done"}, command=[sys.executable, str(script)]) for _ in range(3)]
    assert all(job.wait(20) for job in made) and [job.id for job in made] == ["job1", "job2", "job3"]
    fourth = listed.start("stand.in", {"mode": "done"}, command=[sys.executable, str(script)])
    assert [job.id for job in listed.all()] == ["job2", "job3", "job4"]  # job1, the oldest that ended, has gone
    assert fourth.wait(20)


def test_the_readout_gives_a_stage_s_figure_as_a_percentage_or_says_there_is_none():
    """The status bar's words for a running read (the window's tests hold them on its pixels, tests/ui/test_step_open.py)."""
    from jjcad.plugins.shell.file_commands import import_readout

    assert import_readout("a.step", None, "") == "Reading a.step..."
    assert import_readout("a.step", 0.25, "checking body 4 of 12") == "Reading a.step: checking body 4 of 12 (25%)"
    assert import_readout("a.step", None, "translating the shapes") == "Reading a.step: translating the shapes (no progress figure for this stage)"


IMPORT_STAND_IN = r"""
import json, os, shutil, sys, time

start = json.loads(sys.stdin.readline())
out = start["params"]["out_dir"]
mode = os.environ["JJCAD_TEST_IMPORT_MODE"]


def send(**message):
    sys.stdout.write(json.dumps({**message, "job": start["job"]}) + "\n")
    sys.stdout.flush()


if mode == "healed":
    os.makedirs(os.path.join(out, "bodies"), exist_ok=True)
    shutil.copyfile(os.environ["JJCAD_TEST_IMPORT_BREP"], os.path.join(out, "bodies", "1.brep"))
    send(type="done", result={"bodies": [{"index": 1, "label": "plate", "healed": True}], "skipped": ["plate_2: its faces do not close"], "unit": "MM"})
elif mode == "empty":
    send(type="done", result={"bodies": [], "skipped": [], "unit": "MM"})
elif mode == "fault":
    send(type="error", error={"code": "internal.error", "message": "JJ CAD met a fault of its own.", "detail": "KeyError: 'path'"})
elif mode == "asleep":
    time.sleep(60)
"""


@pytest.fixture
def stand_in_import(tmp_path, monkeypatch, box_brep):
    """A STEP read whose worker is a stand-in in the given mode: what the import makes of each answer a worker can give."""
    script = tmp_path / "import_stand_in.py"
    script.write_text(IMPORT_STAND_IN, encoding="utf-8")
    monkeypatch.setenv("JJCAD_TEST_IMPORT_BREP", str(box_brep))
    source = tmp_path / "plate.step"
    source.write_text("ISO-10303-21;", encoding="utf-8")

    class StandIns(jobs.Jobs):
        def start(self, kind, params=None, **options):
            return super().start(kind, params, command=[sys.executable, str(script)], **options)

    def read(mode: str, timeout: float = importers.DEFAULT_TIMEOUT_S) -> importers.StepImport:
        monkeypatch.setenv("JJCAD_TEST_IMPORT_MODE", mode)
        started = importers.StepImport(source, timeout, StandIns()).start()
        assert started.wait(30), "the read did not end"
        return started

    return read


@pytest.fixture
def box_brep(tmp_path):
    from jjcad.core.fileformat import shape_to_brep

    path = tmp_path / "box.brep"
    path.write_bytes(shape_to_brep(BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()))
    return path


def test_a_healed_body_and_a_skipped_one_are_named_in_the_import_s_notes(stand_in_import):
    read = stand_in_import("healed")
    result = read.finish()
    assert not Path(read.job.params["out_dir"]).exists()  # the worker's folder goes once the bodies are loaded
    assert [body.id for body in result.bodies] == ["Body1"] and result.bodies[0].created_by == "import:plate.step"
    assert result.notes == ["plate_2: its faces do not close", "plate needed healing to pass the geometry check"]
    assert result.source.endswith("plate.step") and result.seconds > 0


def test_a_read_that_gives_no_body_a_worker_s_own_fault_and_a_read_past_its_limit_are_each_said_in_the_import_s_words(stand_in_import):
    with pytest.raises(importers.StepImportError) as empty:
        nothing = stand_in_import("empty")
        assert not Path(nothing.job.params["out_dir"]).exists()  # and on a refusal
        nothing.finish()
    assert str(empty.value) == "plate.step has no valid geometry" and empty.value.code == "import.step.failed"
    with pytest.raises(importers.StepImportError) as fault:
        stand_in_import("fault").finish()
    # a fault that is not the reader's refusal: the import's plain sentence, the worker's words in the detail only
    assert str(fault.value) == "plate.step could not be read." and fault.value.code == "import.step.failed" and fault.value.detail == "KeyError: 'path'"
    with pytest.raises(importers.StepImportError) as late:
        stand_in_import("asleep", timeout=0.6).finish()
    assert str(late.value) == "Reading plate.step did not finish within 0 minutes; the import was stopped" and late.value.code == "job.timed_out"


def test_a_read_says_nothing_before_it_starts_and_cannot_be_finished_before_it_ends(boxes_step, monkeypatch):
    read = importers.StepImport(boxes_step)
    assert read.readout() == (None, "") and not read.done and not read.cancelled
    read.cancel()  # nothing runs yet: nothing to stop, nothing raised
    with pytest.raises(importers.StepImportError, match=r"^The read of boxes\.step has not ended$"):
        read.finish()
    missing = boxes_step.with_name("missing.step")
    with pytest.raises(importers.StepImportError) as info:
        importers.StepImport(missing).start()
    assert str(info.value) == f"{missing} does not exist"


def test_a_cancel_while_the_bodies_are_loaded_stops_at_the_next_body(boxes_step, monkeypatch):
    """The worker has answered and the app is loading its bodies: a cancel still ends the read as cancelled."""
    real, loaded = importers.brep_to_shape, []
    holder: dict[str, importers.StepImport] = {}

    def load(data):
        loaded.append(1)
        holder["read"].cancel()  # after the first body is read
        return real(data)

    monkeypatch.setattr(importers, "brep_to_shape", load)
    holder["read"] = read = importers.StepImport(boxes_step)
    read.start()
    assert read.wait(60) and read.cancelled and len(loaded) == 1
    assert read.job.state == jobs.CANCELLED and read.job.result is None and read.job.error.code == "job.cancelled"
    with pytest.raises(importers.StepImportCancelled, match=r"^Import of boxes\.step cancelled$"):
        read.finish()


def test_a_fault_while_the_bodies_are_loaded_is_the_import_s_error_not_a_hang(boxes_step, monkeypatch):
    def load(data):
        raise RuntimeError("the body's file is cut short")

    monkeypatch.setattr(importers, "brep_to_shape", load)
    read = importers.StepImport(boxes_step).start()
    assert read.wait(60) and not read.cancelled
    with pytest.raises(importers.StepImportError) as info:
        read.finish()
    # Python's own words for a fault are for the log and the detail, never the sentence (the review's note)
    assert str(info.value) == "boxes.step could not be read." and info.value.detail == "RuntimeError: the body's file is cut short"
    assert read.job.state == jobs.FAILED and read.job.error.code == "internal.error"


# -- the review's round 1 (S164) -----------------------------------------------------------------------------------------


PARENT = r"""
import os, sys, time
from jjcad.core import jobs

job = jobs.Job("job1", "stand.in", {"mode": "deaf", "mark": ""}, command=[sys.executable, sys.argv[1]]).start()
while job.message != "a quarter":
    time.sleep(0.01)
print(jobs.__file__, job.process.pid, flush=True)
os._exit(0)  # the app gone at once, as a crash leaves it: nothing is cancelled, no handler runs
"""


def test_a_worker_that_cannot_notice_its_parent_has_gone_ends_with_it(tmp_path):
    """A worker inside one long kernel call hears nothing (the stand-in's sleep stands for it: it never reads its
    input), so only the app's own tie ends it: every worker joins a job object that Windows closes with the app."""
    script = tmp_path / "stand_in.py"
    script.write_text(STAND_IN, encoding="utf-8")
    parent = tmp_path / "parent.py"
    parent.write_text(PARENT, encoding="utf-8")
    # the parent runs the very package under test (a copy of it in the mutation step), not whichever is installed
    package = str(Path(jobs.__file__).resolve().parents[2])
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([package, *filter(None, [os.environ.get("PYTHONPATH")])])}
    proc = subprocess.run([sys.executable, str(parent), str(script)], capture_output=True, text=True, timeout=60, env=env)
    assert proc.returncode == 0, proc.stderr
    assert Path(proc.stdout.split()[-2]).resolve() == Path(jobs.__file__).resolve()
    worker = int(proc.stdout.split()[-1])
    assert gone(worker, 5.0), f"the worker {worker} was still running 5 s after its parent had gone"


def test_a_worker_is_tied_to_the_app_as_soon_as_it_is_started():
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    try:
        assert jobs.tie_to_this_process(proc) is (sys.platform == "win32")
    finally:
        proc.kill()
        proc.communicate()


def test_a_figure_outside_nought_to_one_is_brought_inside_and_what_is_no_number_is_no_figure():
    job = jobs.Job("job1", "stand.in")
    for given, kept in ((1.7, 1.0), (-0.5, 0.0), (0.25, 0.25), (1, 1.0), (True, None), ("0.5", None), (None, None)):
        job._report(given, "a stage")
        assert job.progress == kept and job.message == "a stage", given


def test_the_worker_s_exit_codes_are_its_own():
    """A killed process's code on Windows is 1 (TerminateProcess's, from Popen.kill): the worker's two are not."""
    assert (jobs.CANCEL_EXIT, jobs.ORPHAN_EXIT) == (4, 5)


def test_a_job_that_fails_in_the_app_leaves_no_worker_running(stand_in):
    job = jobs.Job("job7", "stand.in", {"mode": "deaf", "mark": ""}, command=stand_in("done").command)

    def broken(line: str) -> None:
        raise RuntimeError("the line could not be taken")

    job._take = broken
    job.start()
    assert job.wait(10) and job.state == jobs.FAILED and job.error.code == "internal.error"
    assert job.process.poll() is not None  # a job that has ended holds no process


def test_what_comes_before_a_worker_runs_on_the_jobs_thread_and_its_end_starts_the_worker(stand_in):
    seen: list[tuple[str, bool]] = []
    job = stand_in("done", before=lambda job: seen.append((threading.current_thread().name, job.process is None)))
    assert job.wait(20) and job.state == "done", job.snapshot()
    assert seen == [(f"job-{job.id}", True)]


@pytest.mark.parametrize("how", ["cancelled", "failed"])
def test_a_job_stopped_before_its_worker_starts_none(stand_in, how):
    """``before`` has seen the cancel, or fails: the job ends so, tidied, with no worker ever started."""
    reached, tidied = threading.Event(), []

    def before(job: jobs.Job) -> None:
        reached.set()
        if how == "failed":
            raise OSError("the disk is full")
        until(lambda: job.cancel_requested)
        raise jobs.JobCancelled

    job = stand_in("done", before=before, cleanup=lambda: tidied.append(1))
    assert reached.wait(10)
    if how == "cancelled":
        job.cancel()
    assert job.wait(10) and job.state == how and job.process is None and tidied == [1]
    assert job.error.code == {"cancelled": "job.cancelled", "failed": "internal.error"}[how]


def test_what_a_job_made_is_given_once_and_nothing_of_its_work_stays_with_it(stand_in):
    job = stand_in("done", after=lambda job, _report: [job.result["start"]["job"]])
    assert job.wait(20) and job.state == "done", job.snapshot()
    assert job.take() == ["job7"] and job.take() is None
    assert job.params == {} == job._start_message and job._after is None and job.snapshot()["state"] == "done"


def test_a_cancel_that_comes_as_the_last_of_the_work_here_is_done_is_a_cancel(stand_in):
    job = stand_in("done", after=lambda job, _report: job.cancel() or "made")
    assert job.wait(20) and job.state == jobs.CANCELLED
    assert job.take() is None and job.error.code == "job.cancelled"


@pytest.mark.parametrize("kind, brings", [("import.step", True), ("sketch.insert", True), ("sketch.read", False)])
def test_the_jobs_that_bring_a_file_in_are_told_from_the_rest(tmp_path, kind, brings):
    script, held = tmp_path / "stand_in.py", jobs.Jobs()
    script.write_text(STAND_IN, encoding="utf-8")
    assert not held.bringing_a_file()
    job = held.start(kind, {"mode": "hold", "mark": str(tmp_path / "cancel.txt")}, command=[sys.executable, str(script)])
    try:
        assert held.bringing_a_file() is brings
    finally:
        held.cancel_all(5)
    assert job.done and not held.bringing_a_file()


def test_a_cancel_before_the_worker_is_up_waits_for_its_start(stand_in):
    """``cancel`` is never a worker's first line: a cancel that comes at once is sent after ``start``, and the job
    still ends as cancelled."""

    class Input:
        closed = False

        def __init__(self) -> None:
            self.lines: list[dict] = []

        def write(self, text: str) -> None:
            self.lines.append(json.loads(text))

        def flush(self) -> None:
            pass

    class Worker:
        def __init__(self) -> None:
            self.stdin = Input()

        def wait(self, timeout=None) -> int:
            return 0

    job, worker = jobs.Job("job9", "stand.in"), Worker()
    job.process = worker
    job.cancel()
    time.sleep(0.1)
    assert worker.stdin.lines == []  # nothing is said to a worker before its start
    job._send(worker, {"type": "start", "job": "job9"})
    job._start_sent.set()
    assert until(lambda: len(worker.stdin.lines) == 2, 5), worker.stdin.lines
    assert [line["type"] for line in worker.stdin.lines] == ["start", "cancel"]
    at_once = stand_in("hold")
    at_once.cancel()
    assert at_once.wait(10) and at_once.state == jobs.CANCELLED and at_once.process.poll() is not None


def test_the_real_worker_hears_a_cancel_and_leaves_by_itself(boxes_step, tmp_path, monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "hang")
    start = {
        "type": "start",
        "contract": jobs.CONTRACT,
        "job": "job1",
        "kind": "import.step",
        "params": {"path": str(boxes_step), "out_dir": str(tmp_path / "out")},
    }
    proc = subprocess.Popen(jobs.worker_command("import.step"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        proc.stdin.write(json.dumps(start) + "\n")
        proc.stdin.flush()
        assert json.loads(proc.stdout.readline())["message"] == "reading the file"
        proc.stdin.write("not a message\n" + json.dumps({"type": "progress", "job": "job1"}) + "\n")  # passed over
        proc.stdin.flush()
        time.sleep(0.3)
        assert proc.poll() is None
        proc.stdin.write(json.dumps({"type": "cancel", "job": "job1"}) + "\n")
        proc.stdin.flush()
        assert proc.wait(10) == jobs.CANCEL_EXIT  # no kill: the worker's own exit
    finally:
        proc.kill()
        proc.stdin.close()
        proc.stdout.close()


def test_the_job_is_one_job_while_its_bodies_are_loaded(boxes_step, session, monkeypatch):
    """The worker has answered and the bodies are being loaded in the app: the job is still running, the list and the
    readout say the stage with its figure (never "no figure" for a counted stage), and ``jobs.cancel`` stops it with
    the design unchanged."""
    session.execute("solid.box", {"length": 40, "width": 20, "height": 10}).unwrap()
    before = state.dumps(api.state_dump(session, model=True))
    real_load, real_brep = importers.StepImport._load, importers.brep_to_shape
    at_entry, at_body, go_on, go_body = threading.Event(), threading.Event(), threading.Event(), threading.Event()

    def load(self, job, report, out_dir):
        at_entry.set()
        assert go_on.wait(30)
        return real_load(self, job, report, out_dir)

    def brep(data):
        at_body.set()
        assert go_body.wait(30)
        return real_brep(data)

    monkeypatch.setattr(importers.StepImport, "_load", load)
    monkeypatch.setattr(importers, "brep_to_shape", brep)
    read = importers.StepImport(boxes_step, jobs_list=session.jobs).start()
    assert at_entry.wait(60)
    # between the worker's answer and the first body: the last stage the worker counted, with its figure
    assert read.readout() == (11 / 12, "checking body 12 of 12") and not read.done
    listed = session.execute("jobs.list", {}).unwrap()["jobs"]
    assert [(job["state"], job["progress"], job["message"]) for job in listed] == [("running", 11 / 12, "checking body 12 of 12")]
    go_on.set()
    assert at_body.wait(30)
    assert read.readout() == (0.0, "loading body 1 of 12")
    listed = session.execute("jobs.list", {}).unwrap()["jobs"]
    assert [(job["state"], job["progress"], job["message"]) for job in listed] == [("running", 0.0, "loading body 1 of 12")]
    assert session.execute("jobs.cancel", {"job": "job1"}).unwrap() == {"cancelled": ["job1"]}
    go_body.set()
    assert read.wait(30) and read.cancelled and read.job.state == jobs.CANCELLED
    with pytest.raises(importers.StepImportCancelled):
        read.finish()
    assert state.dumps(api.state_dump(session, model=True)) == before
    assert session.execute("jobs.list", {}).unwrap()["jobs"][0]["error"]["code"] == "job.cancelled"


def test_how_a_worker_ended_is_said_in_words():
    assert jobs.describe_exit(None) == "still running"
    assert jobs.describe_exit(-9) == "killed by signal 9"
    assert jobs.describe_exit(0xC0000005) == "crashed with status 0xC0000005"
    assert jobs.describe_exit(0xC0000000) == "crashed with status 0xC0000000"
    assert jobs.describe_exit(0) == "exited with code 0" and jobs.describe_exit(3) == "exited with code 3"


def test_a_job_is_started_once(stand_in):
    job = stand_in("done")
    with pytest.raises(jobs.JobError, match=r"^job7 was already started$") as info:
        job.start()
    assert info.value.code == "job.failed" and job.wait(20) and job.state == jobs.DONE


def test_worker_command_for_install_and_frozen_app(monkeypatch):
    assert jobs.worker_command("import.step") == [sys.executable, "-m", "jjcad", "--job", "import.step"]
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert jobs.worker_command("import.step") == [sys.executable, "--job", "import.step"]


LOADS_A_LIBRARY = """
import sys
from jjcad.core import jobs


def run(params, report):
    import numpy  # a library's DLLs loaded while the worker waits for its cancel: the DXF reader's ezdxf loads numpy

    return {"loaded": numpy.__name__}


jobs.KINDS["stand.in.loads"] = "__main__:run"
sys.exit(jobs.worker_main(["stand.in.loads"]))
"""


@pytest.mark.skipif(sys.platform != "win32", reason="the pipe is asked on Windows alone")
def test_a_worker_learns_of_a_line_of_a_closed_pipe_and_of_an_input_that_is_no_pipe_without_reading(tmp_path):
    """``_input_waits``: True once a line stands in the pipe, and not before; False once the parent has closed it; True
    for an input that is no pipe (a file, a stream with no handle), whose own read then waits or ends."""
    read, write = os.pipe()
    with os.fdopen(read, encoding="utf-8") as stream:
        told: list[bool] = []
        waiting = threading.Thread(target=lambda: told.append(jobs._input_waits(stream)), daemon=True)
        waiting.start()
        waiting.join(0.3)
        assert told == [], "an empty pipe was said to hold a line"
        os.write(write, b"cancel\n")
        waiting.join(5)
        assert told == [True] and stream.readline() == "cancel\n"
        os.close(write)
        assert jobs._input_waits(stream) is False
    (tmp_path / "input.txt").write_text("", encoding="utf-8")
    with open(tmp_path / "input.txt", encoding="utf-8") as plain:
        assert jobs._input_waits(plain) is True
    assert jobs._input_waits(io.StringIO("a line\n")) is True


SLEEPS = """
import sys, time

from jjcad.core import jobs


def run(params, report):
    time.sleep(60)


jobs.KINDS["stand.in.sleeps"] = "__main__:run"
sys.exit(jobs.worker_main(["stand.in.sleeps"]))
"""


def test_a_worker_whose_input_is_a_file_ends_as_an_orphan_once_the_file_is_read(tmp_path):
    """Its input at its end is the parent gone, whatever the input is: the worker ends at once, its work unfinished."""
    script, start = tmp_path / "sleeps.py", tmp_path / "start.json"
    script.write_text(SLEEPS, encoding="utf-8")
    start.write_text(json.dumps({"type": "start", "contract": jobs.CONTRACT, "kind": "stand.in.sleeps", "job": "job1", "params": {}}) + "\n", encoding="utf-8")
    with start.open("rb") as given:
        ended = subprocess.run([sys.executable, str(script)], stdin=given, capture_output=True, timeout=30)
    assert ended.returncode == jobs.ORPHAN_EXIT, ended.stderr.decode("utf-8", "replace")[-400:]


def test_a_worker_that_loads_a_library_while_it_waits_for_its_cancel_finishes(tmp_path):
    """On Windows a read left pending on the worker's input held the pipe, and a library loading meanwhile (numpy,
    under the DXF reader's ezdxf) asked Windows of the standard handles and waited behind it for ever: an Insert DXF in
    a worker hung at its read (item E28, session PP76). The worker looks for its cancel without a read pending, so the
    job ends done, its library loaded."""
    script = tmp_path / "loads.py"
    script.write_text(LOADS_A_LIBRARY, encoding="utf-8")
    job = jobs.Job("job9", "stand.in.loads", {}, command=[sys.executable, str(script)]).start()
    try:
        assert job.wait(60), f"the worker hung: {job.snapshot()}"
        assert job.state == jobs.DONE and job.result == {"loaded": "numpy"}, job.snapshot()
    finally:
        job.cancel()
        job.wait(5)
