"""The memory ceiling on every test process (decision 442; Windows now, Linux with stage C1).

Every pytest process loads this plugin (``tests/conftest.py`` registers it; a run of files outside ``tests`` names it
with ``-p tools.memory_ceiling``). At configure it puts itself, and so every process it starts, in a Windows job object
whose process-memory limit is the ceiling: a process asking for more committed memory than the ceiling is refused it.
A watcher process, started before the pytest process joins the job and so outside it, waits on the job's completion
port: at the job's memory-limit notice it writes one plain sentence naming the test that was running and the figure,
to the run's output and to a report file (``tools/gate.py`` reads it into its log), and ends every process in the job.
It is a process of its own so that the sentence is written even when the process that passed the ceiling cannot go on
(a refused C++ allocation can end a process at once).

The figure is set here, in one place, from a measurement (decision 442 (a)): the largest peak commit any test process
reached in one gate run of the unchanged tree, times four, never above half the machine's physical memory. A pytest
process started inside a ceiling (a test's own pytest run) adds none unless it asks for a lower one
(``JJCAD_MEMORY_CEILING_MB``, which can only lower the figure).

The run's processes together have a ceiling too (item M-R25, Mr. Hamilton's H2: "the memory ceiling bounds the run's
total"), the job's own memory limit: with the headless tests across pytest-xdist's workers, each worker alone would have
the whole per-process figure to itself. It is set as the first one is: twice the largest total measured, never above half
the machine's physical memory. Each worker writes the test it is running to a file of its own, so the sentence names the
test of the worker that asked, or every test running when the asker was none of them (a process a test started).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

# The measurement (decision 442 (a)), session PP38, 2026-11-27: `python tools/gate.py full` on the unchanged tree of
# `dd82168` (4397 passed in 1715.15 s), run inside a job object that set no limit and kept the job's accounting, a poll
# every 0.2 s keeping a handle on each of the 1,869 processes it saw so each one's peak commit (PeakPagefileUsage, the
# quantity a job's process-memory limit counts) was read after it ended. The largest: 2,707.7 MB, the main pytest
# process (the job's own PeakProcessMemoryUsed the same); the next 1,102.0 MB (the count check's collection run).
MEASURED_PEAK_MB = 2708
FACTOR = 4
CEILING_MB = FACTOR * MEASURED_PEAK_MB
# The run's total (item M-R25), session PP66, 2026-12-11: the headless tests of `1fc1a60`'s tree across eight workers (4279
# passed), run inside a job object with no limit that kept the job's accounting (PeakJobMemoryUsed, what a job's memory
# limit counts): 10,651 MB, its largest process 1,464 MB; across twelve workers 15,416 MB. A headless run in one process
# starts small processes alone (the mutation step's eight, 231 MB in all).
MEASURED_TOTAL_MB = 10651
TOTAL_FACTOR = 2
TOTAL_MB = TOTAL_FACTOR * MEASURED_TOTAL_MB

LOWER_VAR = "JJCAD_MEMORY_CEILING_MB"  # a lower figure for one run (the ceiling's own test)
LOWER_TOTAL_VAR = "JJCAD_MEMORY_TOTAL_MB"  # a lower total for one run (its own test)
ACTIVE_VAR = "JJCAD_MEMORY_CEILING_ACTIVE"  # the figure, in bytes, a process's run is already under
ACTIVE_TOTAL_VAR = "JJCAD_MEMORY_TOTAL_ACTIVE"  # the total, in bytes, it is already under
CURRENT_VAR = "JJCAD_MEMORY_CURRENT"  # the run's file naming the test running: a worker's own is beside it
REPORT_VAR = "JJCAD_MEMORY_REPORT"  # where the watcher writes its report (the gate sets it)
EXIT_CODE = 86  # every process of a run stopped by the ceiling ends with this code
REPO = Path(__file__).resolve().parents[1]
STATE_DIR = REPO / ".gate" / "memory-ceiling"

_MB = 2**20
_owned: dict = {}  # this process's job: {"current": Path, "report": Path, "figure": int, "watcher": Popen}


# ---------------------------------------------------------------------------- the figure
def physical_bytes() -> int:
    """The machine's physical memory in bytes (Windows; 0 elsewhere)."""
    if sys.platform != "win32":
        return 0
    import ctypes
    from ctypes import wintypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD),
            ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return int(status.ullTotalPhys)


def ceiling(environ=os.environ, physical: int | None = None) -> tuple[int, str]:
    """The ceiling in bytes and the sentence that says how it was set."""
    physical = physical_bytes() if physical is None else physical
    figure = CEILING_MB * _MB
    how = f"{FACTOR} x the measured peak of {MEASURED_PEAK_MB:,} MB"
    if physical and figure > physical // 2:
        figure = physical // 2
        how = f"half this machine's memory ({FACTOR} x the measured peak of {MEASURED_PEAK_MB:,} MB is more)"
    lower = environ.get(LOWER_VAR, "").strip()
    if lower.isdigit() and int(lower) * _MB < figure:
        figure = int(lower) * _MB
        how = f"{LOWER_VAR}={lower}, lower than the run's own figure"
    return figure, how


def total_ceiling(environ=os.environ, physical: int | None = None) -> tuple[int, str]:
    """The ceiling of the run's processes together, in bytes, and how it was set (item M-R25)."""
    physical = physical_bytes() if physical is None else physical
    total = TOTAL_MB * _MB
    how = f"{TOTAL_FACTOR} x the measured {MEASURED_TOTAL_MB:,} MB"
    if physical and total > physical // 2:
        total = physical // 2
        how = "half this machine's memory"
    lower = environ.get(LOWER_TOTAL_VAR, "").strip()
    if lower.isdigit() and int(lower) * _MB < total:
        total = int(lower) * _MB
        how = f"{LOWER_TOTAL_VAR}={lower}"
    return total, how


def start_line(figure: int, how: str, total: int, total_how: str, physical: int) -> str:
    return (
        f"memory ceiling (decision 442): {figure // _MB:,} MB of committed memory per test process ({how}), {total // _MB:,} MB for the run's "
        f"processes together ({total_how}); this machine has {physical / 2**30:.1f} GB"
    )


# ---------------------------------------------------------------------------- Windows: the job and the watcher
def _kernel32():
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    k32.OpenJobObjectW.restype = wintypes.HANDLE
    k32.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    k32.SetInformationJobObject.restype = wintypes.BOOL
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k32.AssignProcessToJobObject.restype = wintypes.BOOL
    k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k32.TerminateJobObject.restype = wintypes.BOOL
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.CreateIoCompletionPort.restype = wintypes.HANDLE
    k32.CreateIoCompletionPort.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.c_size_t, wintypes.DWORD]
    k32.GetQueuedCompletionStatus.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_size_t),
        wintypes.DWORD,
    ]
    k32.GetQueuedCompletionStatus.restype = wintypes.BOOL
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    k32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    return k32


_JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
_JOB_OBJECT_LIMIT_JOB_MEMORY = 0x00000200
_JOB_OBJECT_ALL_ACCESS = 0x1F001F
_EXTENDED_LIMIT_INFORMATION = 9
_ASSOCIATE_COMPLETION_PORT_INFORMATION = 7
_MSG_ACTIVE_PROCESS_ZERO = 4
_MSG_PROCESS_MEMORY_LIMIT = 9
_MSG_JOB_MEMORY_LIMIT = 10
_SYNCHRONIZE = 0x00100000
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _extended_limits(figure: int, total: int):
    import ctypes
    from ctypes import wintypes

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("Read", "Write", "Other", "ReadBytes", "WriteBytes", "OtherBytes")]

    class BASIC(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class EXTENDED(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", BASIC),
            ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    limits = EXTENDED()
    limits.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_PROCESS_MEMORY | _JOB_OBJECT_LIMIT_JOB_MEMORY
    limits.ProcessMemoryLimit = figure
    limits.JobMemoryLimit = total
    return limits


class CeilingError(RuntimeError):
    """The ceiling could not be put on this run (the run does not start without it)."""


def install(figure: int, total: int, report: Path) -> dict:
    """Put this process, and every process it starts from now on, under ``figure`` bytes of committed memory each and
    ``total`` together, with a watcher outside the job; returns what the hooks below need."""
    import ctypes
    import subprocess

    k32 = _kernel32()
    name = f"Local\\jjcad-memory-ceiling-{os.getpid()}-{time.time_ns()}"
    job = k32.CreateJobObjectW(None, name)
    if not job:
        raise CeilingError(f"the job object could not be made (Windows error {ctypes.get_last_error()})")
    limits = _extended_limits(figure, total)
    if not k32.SetInformationJobObject(job, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits)):
        raise CeilingError(f"the job's memory limit could not be set (Windows error {ctypes.get_last_error()})")
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    current = STATE_DIR / f"{os.getpid()}-current.txt"
    current.write_text("", encoding="utf-8")
    watcher = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "watch", name, str(figure), str(total), str(current), str(report), str(os.getpid())],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    assert watcher.stdout is not None
    ready = watcher.stdout.readline().strip()
    if ready != "ready":
        watcher.kill()
        raise CeilingError(f"the ceiling's watcher did not start ({ready or 'no answer'})")
    if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
        watcher.kill()
        raise CeilingError(f"this process could not join the ceiling's job (Windows error {ctypes.get_last_error()})")
    os.environ.update({ACTIVE_VAR: str(figure), ACTIVE_TOTAL_VAR: str(total), CURRENT_VAR: str(current)})
    return {"job": job, "current": current, "report": report, "figure": figure, "watcher": watcher}


def watch(name: str, figure: int, total: int, current: Path, report: Path, parent: int) -> int:
    """The watcher's loop (``python tools/memory_ceiling.py watch ...``): outside the job, it waits on the job's port; at
    a memory-limit notice it says which test was running, writes the report and ends every process in the job. It
    ends when the job has no process left or the pytest process that started it has ended."""
    import ctypes
    from ctypes import wintypes

    k32 = _kernel32()
    job = k32.OpenJobObjectW(_JOB_OBJECT_ALL_ACCESS, False, name)
    port = k32.CreateIoCompletionPort(wintypes.HANDLE(-1), None, 0, 1)  # INVALID_HANDLE_VALUE: a port with no file
    parent_handle = k32.OpenProcess(_SYNCHRONIZE, False, parent)

    class ASSOCIATE(ctypes.Structure):
        _fields_ = [("CompletionKey", ctypes.c_void_p), ("CompletionPort", wintypes.HANDLE)]

    link = ASSOCIATE(None, port)
    if not (job and port and parent_handle) or not k32.SetInformationJobObject(
        job, _ASSOCIATE_COMPLETION_PORT_INFORMATION, ctypes.byref(link), ctypes.sizeof(link)
    ):
        print(f"no port (Windows error {ctypes.get_last_error()})", flush=True)
        return 1
    print("ready", flush=True)
    sys.stdout.close()
    message = wintypes.DWORD()
    key = ctypes.c_size_t()
    overlapped = ctypes.c_size_t()
    while True:
        if not k32.GetQueuedCompletionStatus(port, ctypes.byref(message), ctypes.byref(key), ctypes.byref(overlapped), 500):
            if k32.WaitForSingleObject(parent_handle, 0) == 0:  # the pytest process has ended
                return 0
            continue
        if message.value == _MSG_ACTIVE_PROCESS_ZERO:
            return 0
        if message.value in (_MSG_PROCESS_MEMORY_LIMIT, _MSG_JOB_MEMORY_LIMIT):
            whole = message.value == _MSG_JOB_MEMORY_LIMIT
            stop(k32, job, int(overlapped.value), total if whole else figure, current, report, whole)
            return 0


def _image(k32, pid: int) -> str:
    import ctypes
    from ctypes import wintypes

    handle = k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return "a process that has ended"
    size = wintypes.DWORD(1024)
    buffer = ctypes.create_unicode_buffer(size.value)
    ok = k32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size))
    k32.CloseHandle(handle)
    return Path(buffer.value).name if ok else "a process"


def sentence(tests: list[str], pid: int, image: str, figure: int, whole: bool = False) -> str:
    """The one plain sentence a run stopped by the ceiling ends with; ``whole``, the ceiling of the run's total."""
    named = " and ".join([", ".join(tests[:-1]), tests[-1]] if len(tests) > 1 else tests)
    where = f"while {named} {'were' if len(tests) > 1 else 'was'} running" if tests else "before any test had started"
    if whole:
        return (
            f"Memory ceiling passed: the run's processes together asked for more than the ceiling of {figure // _MB:,} MB of committed "
            f"memory ({image}, pid {pid}, asked last) {where}; every process of this run was stopped (decision 442, item M-R25)."
        )
    return (
        f"Memory ceiling passed: a test process ({image}, pid {pid}) asked for more than the ceiling of {figure // _MB:,} MB "
        f"of committed memory {where}; every process of this run was stopped (decision 442)."
    )


def worker_current(current: Path, pid: int | str) -> Path:
    """A pytest-xdist worker's own file naming the test it is running, beside its run's (item M-R25)."""
    return current.with_name(f"{current.stem}-{pid}{current.suffix}")


def running(current: Path, pid: int) -> list[str]:
    """The test ``pid`` was running where it is a worker of the run; else every worker's, or the run's own (one process)."""
    named: dict[str, str] = {}
    for path in [current, *sorted(current.parent.glob(worker_current(current, "*").name))]:
        try:
            named[path.name] = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    own = named.pop(current.name, "")
    workers = [test for test in named.values() if test]
    mine = named.get(worker_current(current, pid).name)
    return [mine] if mine else sorted(dict.fromkeys(workers)) or ([own] if own else [])


def clear(current: Path) -> None:
    """The run's files naming its tests removed, its workers' with them (one a stopped worker left)."""
    for path in [current, *current.parent.glob(worker_current(current, "*").name)]:
        try:
            path.unlink()
        except OSError:
            pass


def stop(k32, job, pid: int, figure: int, current: Path, report: Path, whole: bool = False) -> None:
    tests = running(current, pid)
    clear(current)  # the run's pytest_unconfigure, which would remove them, does not run
    text = sentence(tests, pid, _image(k32, pid), figure, whole)
    try:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({"test": ", ".join(tests), "pid": pid, "ceiling_mb": figure // _MB, "total": whole, "sentence": text}), encoding="utf-8")
    finally:
        sys.stderr.write("\n" + text + "\n")
        sys.stderr.flush()
        k32.TerminateJobObject(job, EXIT_CODE)


def read_report(path: Path) -> str:
    """The sentence of a run the ceiling stopped, or "" when it stopped none (``tools/gate.py``)."""
    try:
        return str(json.loads(path.read_text(encoding="utf-8"))["sentence"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


# ---------------------------------------------------------------------------- the pytest plugin
def pytest_configure(config) -> None:
    if _owned or sys.platform != "win32":
        return
    if hasattr(config, "workerinput") and os.environ.get(CURRENT_VAR):
        # item M-R25: a worker runs inside its run's ceiling (its processes joined the job as they started) and names its test
        _owned["current"] = worker_current(Path(os.environ[CURRENT_VAR]), os.getpid())
        return
    (figure, how), (total, total_how) = ceiling(), total_ceiling()
    active, active_total = os.environ.get(ACTIVE_VAR, ""), os.environ.get(ACTIVE_TOTAL_VAR, "")
    if active.isdigit() and int(active) <= figure and active_total.isdigit() and int(active_total) <= total:
        return  # a pytest run inside a test: the run's own ceiling holds it, and names the test that started it
    report = Path(os.environ.get(REPORT_VAR) or STATE_DIR / f"{os.getpid()}-report.json")
    try:
        _owned.update(install(figure, total, report))
    except CeilingError as exc:
        import pytest

        raise pytest.UsageError(f"The memory ceiling (decision 442) could not be put on this run: {exc}.") from exc
    _owned["line"] = start_line(figure, how, total, total_how, physical_bytes())


def pytest_sessionstart(session) -> None:
    line = _owned.get("line")
    if line:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        if reporter is not None:
            reporter.write_line(line)
            reporter.flush()  # written now: a run the ceiling stops is ended before pytest's writer would flush it
        else:
            print(line, flush=True)
    elif sys.platform != "win32":
        print("memory ceiling: none on this platform until stage C1 (decision 442 (c))", flush=True)


def pytest_runtest_logstart(nodeid, location) -> None:
    current = _owned.get("current")
    if current is not None:
        try:
            current.write_text(nodeid, encoding="utf-8")
        except OSError:
            pass


def pytest_unconfigure(config) -> None:
    current = _owned.get("current")
    if current is not None:
        clear(current)


if __name__ == "__main__":
    if len(sys.argv) == 8 and sys.argv[1] == "watch":
        sys.exit(watch(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5]), Path(sys.argv[6]), int(sys.argv[7])))
    print(start_line(*ceiling(), *total_ceiling(), physical_bytes()))
