"""Phase 2.5 item E15 (decision 586 (a), the STEP limits): a STEP file past the import's size is refused whole in one
sentence before any worker starts, and the import's worker runs under a cap on the memory it may commit, so a file
that would exhaust memory ends in a refusal sentence and the worker gone, never a stalled PC.

The worker is the real one; ``JJCAD_STEP_WORKER_FAULT=memory`` makes it ask for memory until it is refused, 2 GiB at
most (with no cap it gives up there and reads the file, which is how the test fails without one).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from jjcad.core import importers, jobs
from jjcad.core.importers import StepImport, StepImportError, read_step_validated

DATA = Path(__file__).resolve().parents[1] / "data"
TWO_BOXES = DATA / "two_boxes.step"  # 33,428 bytes
INCH_BOX = DATA / "inch_box.step"  # 6,317 bytes
CAP = 512 * 2**20  # the test's cap: the worker with the kernel loaded takes some 120 MB of it
WAIT_S = 120


def ended(read: StepImport) -> jobs.Job:
    assert read.wait(WAIT_S), "the read did not end"
    assert read.job is not None
    return read.job


def test_a_step_worker_that_passes_its_memory_cap_ends_in_a_refusal_sentence_and_the_worker_gone(monkeypatch):
    monkeypatch.setenv("JJCAD_STEP_WORKER_FAULT", "memory")
    read = StepImport(TWO_BOXES, memory=CAP).start()
    job = ended(read)
    with pytest.raises(StepImportError) as caught:
        read.finish()
    assert str(caught.value) == "two_boxes.step was not imported: reading it needed more than 0.5 GB of memory, the most JJ CAD gives one import on this PC."
    assert caught.value.code == "job.memory" and job.error is not None and job.error.code == "job.memory"
    assert job.process is not None and job.process.poll() is not None, "the worker is still running"
    assert 0.8 * CAP <= job.peak <= CAP, f"the worker's peak was {job.peak / 2**20:.0f} MB under a cap of {CAP / 2**20:.0f} MB"


def test_a_worker_that_dies_at_its_cap_without_an_answer_is_read_as_memory_too():
    """The kernel's own out-of-memory can end the worker with no Python error to answer with: the peak says why."""
    script = "import os\nheld = []\ntry:\n    while len(held) < 64:\n        held.append(bytearray(32 << 20))\nexcept MemoryError:\n    os._exit(3)\n"
    job = jobs.Job("job1", "test.memory", command=[sys.executable, "-c", script], memory=256 * 2**20).start()
    assert job.wait(WAIT_S)
    assert job.state == jobs.FAILED and job.error is not None and job.error.code == "job.memory", job.error
    assert "needed more than 0.2 GB of memory" in job.error.message and job.exit_code == 3


def test_a_worker_that_fails_far_below_its_cap_is_not_called_memory():
    job = jobs.Job("job1", "test.crash", command=[sys.executable, "-c", "import os; os._exit(3)"], memory=CAP).start()
    assert job.wait(WAIT_S)
    assert job.error is not None and job.error.code == "job.worker_crashed" and job.peak < 0.5 * CAP


def test_a_read_inside_its_cap_is_as_before_and_every_worker_has_a_cap_by_default():
    result = read_step_validated(TWO_BOXES, memory=1024 * 2**20)
    assert len(result.bodies) == 2
    read = StepImport(INCH_BOX).start()
    job = ended(read)
    assert len(read.finish().bodies) == 1
    assert job.memory == jobs.memory_most() and 2**30 <= job.memory, "half the PC's memory, a gigabyte at the least on any PC JJ CAD runs on"
    assert 50 * 2**20 < job.peak < job.memory, f"the peak read from the worker's job object: {job.peak}"


def test_a_step_file_past_the_most_is_refused_whole_in_one_sentence_before_any_worker_starts(monkeypatch):
    assert importers.MOST_BYTES == 512 * 2**20
    assert (
        importers.too_large("plant.step", 700 * 2**20) == "plant.step was not imported: it is 700.00 MB, more than the 512 MB JJ CAD reads from one STEP file."
    )
    monkeypatch.setattr(importers, "MOST_BYTES", 20_000)  # between the two samples' sizes
    session_jobs = jobs.Jobs()
    with pytest.raises(StepImportError) as caught:
        StepImport(TWO_BOXES, jobs_list=session_jobs).start()
    assert (
        str(caught.value).startswith("two_boxes.step was not imported: it is 0.03 MB, more than the 0 MB JJ CAD reads")
        and caught.value.code == "import.file.too_much"
    )
    assert session_jobs.all() == [], "a worker was started for a file past the most"
    assert len(read_step_validated(INCH_BOX, jobs_list=session_jobs).bodies) == 1  # a file inside it is read


# -- the edges, each held after the item's mutation step (a survivor each) ---------------------------------------------


def total_memory() -> int:
    """The PC's memory as Windows counts it (``GlobalMemoryStatusEx``, the figure the cap is made from)."""
    import ctypes
    from ctypes import wintypes

    class Status(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD), *((name, ctypes.c_ulonglong) for name in "abcdefg")]

    status = Status()
    status.length = ctypes.sizeof(status)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return int(status.a)


def test_the_cap_is_half_the_pc_s_memory():
    assert jobs.MEMORY_SHARE == 0.5 and jobs.MEMORY_AT_THE_CAP == 0.8
    assert jobs.memory_most() == int(total_memory() * 0.5) > 2**30


def test_a_job_given_no_cap_runs_with_none_and_reads_no_peak(monkeypatch):
    released = []
    real = jobs.release_cap
    monkeypatch.setattr(jobs, "release_cap", lambda handle: (released.append(handle), real(handle))[1])
    read = StepImport(INCH_BOX, memory=0).start()
    job = ended(read)
    assert len(read.finish().bodies) == 1 and job.memory == 0 and job.peak == 0
    assert released == [0], "no job object was made for a job with no cap"
    capped = ended(StepImport(INCH_BOX, memory=CAP).start())
    assert capped.memory == CAP and capped.peak > 50 * 2**20
    assert len(released) == 2 and released[1] > 0, "the cap's job object is let go when its job ends"


def test_a_file_exactly_the_most_is_read(monkeypatch):
    monkeypatch.setattr(importers, "MOST_BYTES", TWO_BOXES.stat().st_size)
    assert len(read_step_validated(TWO_BOXES).bodies) == 2


def test_the_worker_s_own_memory_error_is_answered_as_memory_far_below_the_cap():
    """A worker whose work raises ``MemoryError`` answers it itself (the peak plays no part here) and leaves in order."""
    script = (
        "import sys, types\nfrom jjcad.core import jobs\n"
        "def run(params, report):\n    raise MemoryError\n"
        "m = types.ModuleType('m_e15'); m.run = run; sys.modules['m_e15'] = m\n"
        "jobs.KINDS['test.memory'] = 'm_e15:run'\nsys.exit(jobs.worker_main(['test.memory']))\n"
    )
    job = jobs.Job("job1", "test.memory", command=[sys.executable, "-c", script], memory=4 * 2**30).start()
    assert job.wait(WAIT_S)
    assert job.error is not None and job.error.code == "job.memory" and job.exit_code == 0, (job.error, job.exit_code)
    assert job.peak < 0.5 * job.memory and "needed more than 4.0 GB of memory" in job.error.message


def test_a_crash_at_the_cap_keeps_what_the_crash_said_in_its_detail():
    script = "import os\nheld = []\ntry:\n    while len(held) < 64:\n        held.append(bytearray(32 << 20))\nexcept MemoryError:\n    os._exit(3)\n"
    job = jobs.Job("job1", "test.memory", command=[sys.executable, "-c", script], memory=256 * 2**20).start()
    assert job.wait(WAIT_S) and job.error is not None
    assert job.error.detail == "The test.memory job stopped: its worker exited with code 3. JJ CAD itself was not affected."


def test_the_tie_to_the_app_is_made_once_with_no_warning(monkeypatch, caplog):
    import subprocess

    monkeypatch.setattr(jobs, "_tie", None)
    with caplog.at_level("WARNING", logger="jjcad.core.jobs"):
        handle = jobs._tie_handle()
        proc = subprocess.Popen([sys.executable, "-c", "pass"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            assert jobs.tie_to_this_process(proc) is True
        finally:
            proc.communicate()
    assert handle and jobs._tie_handle() == handle and not caplog.records, [r.getMessage() for r in caplog.records]
    jobs.release_cap(handle)  # the test's own: the app's is put back by monkeypatch


# -- item-check's findings (the reviewer's and Mr. Hamilton's) ----------------------------------------------------------


def own_peak(proc) -> int:
    """The most the process this one started ever had committed, read from its own handle."""
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD), *((name, ctypes.c_size_t) for name in "abcdefgh")]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    assert psapi.GetProcessMemoryInfo(int(proc._handle), ctypes.byref(counters), counters.cb)
    return int(counters.h)


def test_the_worker_is_this_process_s_own_child_so_the_cap_holds_it_from_its_start():
    """In a virtual environment ``sys.executable`` is Python's launcher, whose own peak is a megabyte and whose child
    could start before the cap was on it: the process a job starts is the interpreter itself."""
    read = StepImport(INCH_BOX, memory=CAP).start()
    job = ended(read)
    assert len(read.finish().bodies) == 1
    assert own_peak(job.process) > 50 * 2**20, "the process the job started is not the worker (Python's launcher?)"
    assert abs(own_peak(job.process) - job.peak) < 16 * 2**20, (own_peak(job.process), job.peak)
    command, env = jobs.direct([sys.executable, "-m", "jjcad", "--job", "import.step"])
    if sys.prefix != sys.base_prefix:  # a virtual environment: the base interpreter, told where its environment is
        assert command[0] == sys._base_executable and command[1:] == ["-m", "jjcad", "--job", "import.step"]
        assert env is not None and env["__PYVENV_LAUNCHER__"] == sys.executable
    assert jobs.direct(["other.exe", "x"]) == (["other.exe", "x"], None)


def test_what_windows_refuses_is_no_cap_said_so_and_nothing_leaked(monkeypatch, caplog):
    import subprocess

    assert jobs._job_object(0x80000000) == 0, "a limit flag Windows does not know"
    proc = subprocess.Popen([sys.executable, "-c", "pass"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    proc.communicate()
    assert jobs.peak_memory(int(proc._handle)) == 0, "a process's handle is no job object's"
    released = []
    real = jobs.release_cap
    monkeypatch.setattr(jobs, "release_cap", lambda handle: (released.append(handle), real(handle))[1])
    with caplog.at_level("WARNING", logger="jjcad.core.jobs"):
        assert jobs.cap_memory(proc, CAP) == 0, "a process that has ended joins no job object"
    assert len(released) == 1 and released[0] > 0, "the job object made for it was let go"
    assert any("runs with no memory cap" in record.getMessage() for record in caplog.records)
    monkeypatch.setattr(sys, "platform", "linux")
    assert jobs.memory_most() == 0 and jobs.cap_memory(proc, CAP) == 0 and jobs.peak_memory(5) == 0


def test_a_worker_with_no_cap_that_runs_out_of_memory_is_told_without_a_figure(monkeypatch):
    monkeypatch.setattr(jobs, "cap_memory", lambda proc, most: 0)  # Windows refused the cap
    script = (
        "import sys, types\nfrom jjcad.core import jobs\n"
        "def run(params, report):\n    raise MemoryError\n"
        "m = types.ModuleType('m_e15'); m.run = run; sys.modules['m_e15'] = m\n"
        "jobs.KINDS['test.memory'] = 'm_e15:run'\nsys.exit(jobs.worker_main(['test.memory']))\n"
    )
    job = jobs.Job("job1", "test.memory", command=[sys.executable, "-c", script], memory=CAP).start()
    assert job.wait(WAIT_S)
    assert job.memory == 0 and job.error is not None and job.error.code == "job.memory"
    assert job.error.message == "The test.memory job was stopped: its worker needed more memory than this PC could give it. JJ CAD itself was not affected."
    failure = StepImport(INCH_BOX)._failure(job)
    assert str(failure) == "inch_box.step was not imported: reading it needed more memory than this PC could give it."


def test_a_job_past_its_time_limit_with_its_memory_at_the_cap_is_told_as_the_time_limit():
    script = "import time\nheld = [bytearray(32 << 20) for _ in range(7)]\ntime.sleep(60)\n"  # 224 MB of 256 held, then a hang
    job = jobs.Job("job1", "test.slow", command=[sys.executable, "-c", script], memory=256 * 2**20, timeout=4.0).start()
    assert job.wait(WAIT_S)
    assert job.peak >= 0.8 * job.memory and job.error is not None and job.error.code == "job.timed_out", (job.peak, job.error)


def test_the_size_sentence_tells_the_two_figures_apart_just_past_the_most():
    words = importers.too_large("near.step", importers.MOST_BYTES + 40_000)
    assert words == "near.step was not imported: it is 512.04 MB, more than the 512 MB JJ CAD reads from one STEP file."


def test_a_step_file_occt_does_not_always_finish_reading_ends_every_time_read_or_refused_in_words():
    """``unsteady.step`` (a damaged ``two_boxes.step`` the fuzz found, S358 (1) (d); item E29): OCCT's ``ReadFile`` reads it
    in one process and turns for ever in the next, about one in three through this worker, nothing of JJ CAD's running
    beside it. The worker's limit is what ends it: twelve reads under a limit of 5 s, four at a time."""
    ends: dict[str, int] = {}
    for _ in range(3):
        reads = [StepImport(DATA / "unsteady.step", timeout=5.0).start() for _ in range(4)]
        try:
            for read in reads:
                assert read.wait(40), "a read did not end: the worker's limit did not hold it"
                try:
                    how = f"{len(read.finish().bodies)} bodies"
                except StepImportError as exc:
                    assert "unsteady.step" in str(exc) and exc.code in ("job.timed_out", "job.worker_crashed", "import.step.read", "import.step.failed"), str(exc)
                    how = exc.code
                ends[how] = ends.get(how, 0) + 1
                assert read.job is not None and read.job.process is not None and read.job.process.poll() is not None, "the worker is still running"
        finally:
            for read in reads:
                read.cancel()
    print(f"\nunsteady.step, twelve reads: {ends}")
    assert sum(ends.values()) == 12
