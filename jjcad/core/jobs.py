"""Heavy work as a job in a worker process (Phase 2.5 item E11; architecture rule 12).

A ``Job`` is one piece of heavy work run by a worker process, never on the thread that called it: an ``id``, a
``kind``, a ``state`` (``running``, then ``done``, ``failed`` or ``cancelled``), a ``progress`` figure from 0 to 1
with its ``message`` (``progress`` is None where the work gives no figure), and at its end a ``result`` or an
``error`` (a ``CommandError``). ``Jobs`` is a session's list of them (``Session.jobs``); the commands ``jobs.list``
and ``jobs.cancel`` read and stop them.

The worker is ``python -m jjcad --job <kind>`` (``<app.exe> --job <kind>`` in a frozen build). The two processes talk
in JSON lines, one object a line, UTF-8, the contract's version in the first:

====================  =========  ==============================================================================
message               direction  fields
====================  =========  ==============================================================================
``start``             to worker  ``contract`` (``jjcad.job/1``), ``job`` (the id), ``kind``, ``params`` (an object)
``cancel``            to worker  ``job``
``progress``          to parent  ``job``, ``fraction`` (0 to 1, or null: no figure for this stage), ``message``
``done``              to parent  ``job``, ``result`` (an object)
``error``             to parent  ``job``, ``error`` (an error object: ``code``, ``message``, ``detail``, ...)
====================  =========  ==============================================================================

``start`` goes to the worker's standard input as its first line and ``cancel`` after it; the worker answers on its
standard output, where ``done`` or ``error`` is its last line. Whatever else a library prints goes to the worker's
standard error: ``worker_main`` moves the channel to a handle of its own before any work runs, and a line that is not
a message of this contract is ignored by the parent (and logged).

A cancel ends the job within a second: the worker is told, given ``CANCEL_GRACE_S`` to stop by itself (it then leaves
with ``CANCEL_EXIT``), and killed if it has not (a worker inside one long call of the geometry kernel cannot read its
input). A worker that ends without ``done`` or ``error`` (a crash inside the kernel, a kill from outside) gives the
error ``job.worker_crashed``; one that runs past the job's time limit is stopped and gives ``job.timed_out``.

No worker outlives the app. Every worker joins one Windows job object this process holds, set to end its processes
when its last handle closes: Windows closes the handle when this process ends in any way, a crash included, so a
worker inside a long kernel call, which cannot notice its input closing, ends with it. A worker that can notice (its
input closed: the parent has gone) leaves by itself with ``ORPHAN_EXIT``; a window's close cancels its session's
running jobs (``Jobs.cancel_all``).

No worker takes the PC's memory (Phase 2.5 item E15). Each worker also joins a job object of its own that caps the
memory the process may commit (``memory``, by default ``memory_most()``: half the PC's memory): past it Windows
refuses the worker's next allocation, so its work fails (Python's ``MemoryError``, the kernel's own, or a crash) where
it would have filled the PC. A worker that answers its own ``MemoryError``, or that crashed or failed in no words of
its work's own with its peak at the cap, gives the error ``job.memory``. The worker is started as this process's own
child (``direct``), so the cap is on it before its work is sent to it.

``before`` is the part of a job's work done in this process before its worker is started (a large open sketch written to
the job's folder, item E28): it runs on the job's own thread as ``before(job)``, and a cancel is its to honour as it is
``after``'s: ``JobCancelled`` raised ends the job as cancelled with no worker started, any other exception is its error.

``after`` is the part of a job's work done in this process once the worker has answered ``done`` (a STEP read's
bodies loaded and named): it runs on the job's own thread as ``after(job, report)`` and what it returns is the job's
``outcome``. It is the same job to ``jobs.list`` and ``jobs.cancel``: the job stays ``running`` with ``after``'s own
figures, and a cancel is its to honour (``job.cancel_requested``, read between its pieces; ``JobCancelled`` raised).
An exception it raises is the job's error, kept as ``job.exception``. ``cleanup`` runs last on every path, before the
job's one change of state, which comes after its worker has gone: a job that has ended holds no process.

The kinds are a table of ``kind -> "module:function"``; the function is called in the worker as ``run(params,
report)`` with ``report(fraction, message)`` for its progress, returns the result (a JSON-ready dict) or raises: an
exception that carries a catalogue code keeps its own sentence, any other is ``internal.error``. No Qt here: a window
polls ``Job.snapshot`` from a timer.

The start message passes two audit events (Python's ``sys.audit``, PEP 578), each raised with the message itself:
``jjcad.job.sent`` in the thread that starts the job, before its worker is started, and ``jjcad.job.taken`` in the
worker once it has read the message. JJ CAD hears neither; the gate's reach record (``tools/gate_reach.py``, Phase 2.5
item M-R23) credits what a worker runs to the test file that sent its job by them.
"""

from __future__ import annotations

import importlib
import json
import logging
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from typing import IO, Any

from jjcad.core.errors import CATALOGUE, INTERNAL, INTERNAL_SENTENCE, CommandError, coded, error_of

log = logging.getLogger(__name__)

CONTRACT = "jjcad.job/1"
JOB_FLAG = "--job"
RUNNING, DONE, FAILED, CANCELLED = "running", "done", "failed", "cancelled"
STATES = (RUNNING, DONE, FAILED, CANCELLED)
CANCEL_GRACE_S = 0.3  # what a worker told to cancel gets to stop by itself before it is killed
EXIT_GRACE_S = 5.0  # what a worker that said done or error gets to leave before it is killed
CANCEL_EXIT = 4  # a worker that heard its cancel leaves with this (a killed one's code is Windows' 1)
ORPHAN_EXIT = 5  # a worker whose input closed with no cancel: the parent has gone
KEPT = 50  # finished jobs a session's list keeps, the newest
SENT_EVENT = "jjcad.job.sent"  # the audit event of a start message as its job starts (see the module)
TAKEN_EVENT = "jjcad.job.taken"  # the audit event of a start message as its worker reads it

# kind -> "module:function", the function run in the worker (see the module)
FILE_KINDS = ("import.step", "sketch.insert")  # a file opened or inserted, followed in the status bar to its end
KINDS: dict[str, str] = {
    "import.step": "jjcad.kernel.step_worker:run_job",
    "sketch.count": "jjcad.core.sketch.solve:count_job",  # a large sketch's freedoms counted on the person's ask (item E14)
    "sketch.judge": "jjcad.core.sketch.judgement:judge",  # a new constraint, dimension or Toggle Driving past the bound judged (decision 481)
    "sketch.insert": "jjcad.core.sketch.insert_job:run",  # Insert SVG and Insert DXF of a large drawing, read, placed, solved and built (item E28)
    "sketch.read": "jjcad.core.sketch.read_job:run",  # a large SVG or DXF read and drawn for its Insert dialog (item E28)
}

Report = Callable[[float | None, str], None]


class JobError(RuntimeError):
    """A job could not be started, found or finished; the message is for the user."""

    code = "job.failed"


class JobCancelled(JobError):
    """What a job's ``before`` or ``after`` raises once it has seen ``cancel_requested``: the job ends as cancelled."""

    code = "job.cancelled"


def describe_exit(code: int | None) -> str:
    """How a worker ended, in words for a sentence."""
    if code is None:
        return "still running"
    if code < 0:
        return f"killed by signal {-code}"
    if code >= 0xC0000000:  # Windows NTSTATUS (0xC0000005 is an access violation)
        return f"crashed with status 0x{code:08X}"
    return f"exited with code {code}"


def worker_command(kind: str) -> list[str]:
    """The command line that starts a worker of ``kind``, for this install or a frozen app (``sys.executable`` is
    then the app itself and has no ``-m``; ``jjcad.__main__`` dispatches the flag before any Qt import either way)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, JOB_FLAG, kind]
    return [sys.executable, "-m", "jjcad", JOB_FLAG, kind]


def direct(command: list[str]) -> tuple[list[str], dict[str, str] | None]:
    """``command`` and its environment with the worker started as this process's own child. In a virtual
    environment on Windows ``sys.executable`` is Python's launcher, which starts the real interpreter as a child of
    its own: a worker started through it could begin before it was tied to the app and capped, and the process this
    one holds would be the launcher (item E15, the check's finding). The base interpreter is started instead, told
    its environment as the launcher tells it (``__PYVENV_LAUNCHER__``; ``multiprocessing`` starts its workers so)."""
    base = getattr(sys, "_base_executable", None)
    if sys.platform != "win32" or getattr(sys, "frozen", False) or not command or not base or command[0] != sys.executable:
        return command, None
    if os.path.normcase(os.path.abspath(base)) == os.path.normcase(os.path.abspath(sys.executable)):
        return command, None
    return [base, *command[1:]], {**os.environ, "__PYVENV_LAUNCHER__": sys.executable}


def _message(line: str) -> dict[str, Any] | None:
    """One line as a message of the contract, or None for anything else."""
    try:
        data = json.loads(line)
    except ValueError:
        return None
    return data if isinstance(data, dict) and isinstance(data.get("type"), str) else None


def _error(data: object) -> CommandError:
    """A worker's error object as a ``CommandError``; one that does not read, or carries a code the catalogue does
    not hold, is a fault of JJ CAD's own with what was sent in its detail."""
    if isinstance(data, dict):
        try:
            if data.get("code") in CATALOGUE:
                return CommandError.from_dict(data)
        except (KeyError, TypeError, ValueError):
            pass
    return CommandError(INTERNAL, INTERNAL_SENTENCE, detail=f"the worker's error did not read: {data!r}")


# -- the workers' tie to this process and their memory (Windows) --------------------------------------------------------
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
_EXTENDED_LIMIT_INFORMATION = 9
MEMORY_SHARE = 0.5  # of the PC's memory: the most one worker may commit (item E15)
MEMORY_AT_THE_CAP = 0.8  # a failed worker whose peak reached this share of its cap failed for memory
_tie_lock = threading.Lock()
_tie: int | None = None  # the job object's handle, held for this process's life; 0 when Windows gave none


def _job_object(flags: int, process_memory: int = 0) -> int:
    """A new Windows job object with these limit flags (and the most one of its processes may commit, in bytes); its
    handle, or 0 where Windows gave none."""
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
            ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class Extended(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", Basic),
            ("IoInfo", ctypes.c_ulonglong * 6),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.CreateJobObjectW(None, None)
    limits = Extended()
    limits.BasicLimitInformation.LimitFlags = flags
    limits.ProcessMemoryLimit = process_memory
    if not handle:
        return 0
    if not kernel32.SetInformationJobObject(handle, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits)):
        kernel32.CloseHandle(handle)
        return 0
    return int(handle)


def _tie_handle() -> int:
    """This process's job object for its workers, made at the first worker: ends them when its last handle closes."""
    global _tie
    with _tie_lock:
        if _tie is None:
            import ctypes

            _tie = _job_object(_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
            if not _tie:
                log.warning(
                    "no job object for the workers (Windows error %s): a worker inside a long kernel call may outlive a crash of the app",
                    ctypes.get_last_error(),
                )
        return _tie


def memory_most() -> int:
    """The most one worker may commit, in bytes: ``MEMORY_SHARE`` of the PC's memory (0 where it cannot be read: no
    cap)."""
    if sys.platform != "win32":
        return 0
    import ctypes
    from ctypes import wintypes

    class Status(ctypes.Structure):
        _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), *((name, ctypes.c_ulonglong) for name in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual"))]

    status = Status()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx(ctypes.byref(status)):
        return 0
    return int(status.ullTotalPhys * MEMORY_SHARE)


def cap_memory(proc: subprocess.Popen[str], most: int) -> int:
    """``proc`` held to ``most`` bytes of committed memory, by a job object of its own inside the app's; the object's
    handle, for ``release_cap`` once the process has ended, or 0 where no cap was set (no limit asked, not Windows,
    or Windows refused: logged)."""
    if most <= 0 or sys.platform != "win32":
        return 0
    import ctypes
    from ctypes import wintypes

    handle = _job_object(_JOB_OBJECT_LIMIT_PROCESS_MEMORY | _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, most)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    if not handle or not kernel32.AssignProcessToJobObject(handle, int(proc._handle)):  # type: ignore[attr-defined]  # Popen's own process handle
        log.warning("the worker %s runs with no memory cap (Windows error %s)", proc.pid, ctypes.get_last_error())
        release_cap(handle)
        return 0
    return handle


def release_cap(handle: int) -> None:
    if handle:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle(handle)


def peak_memory(handle: int) -> int:
    """The most any process of the memory job object ``handle`` (``cap_memory``'s) ever had committed, in bytes; 0
    where there is none or it cannot be read. It is read from the job object, not the process: in a virtual
    environment the worker is the child of Python's launcher, and the launcher's own figure is a megabyte."""
    if not handle:
        return 0
    import ctypes
    from ctypes import wintypes

    class Read(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION: its basic part (64 bytes), the I/O counters, then the four figures
        _fields_ = [("Basic", ctypes.c_byte * 64), ("IoInfo", ctypes.c_ulonglong * 6), *((name, ctypes.c_size_t) for name in ("ProcessMemoryLimit", "JobMemoryLimit", "PeakProcessMemoryUsed", "PeakJobMemoryUsed"))]

    read = Read()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p]
    kernel32.QueryInformationJobObject.restype = wintypes.BOOL
    if not kernel32.QueryInformationJobObject(handle, _EXTENDED_LIMIT_INFORMATION, ctypes.byref(read), ctypes.sizeof(read), None):
        return 0
    return int(read.PeakProcessMemoryUsed)


def tie_to_this_process(proc: subprocess.Popen[str]) -> bool:
    """``proc`` made to end when this process does, however it ends (the module's note); True when it is tied. Other
    systems than Windows have no such tie here (JJ CAD's platform is Windows; a worker there still ends when its
    input closes)."""
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    handle = _tie_handle()
    if not handle:
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    tied = bool(kernel32.AssignProcessToJobObject(handle, int(proc._handle)))  # type: ignore[attr-defined]  # Popen's own process handle
    if not tied:
        log.warning("the worker %s could not join the app's job object (Windows error %s)", proc.pid, ctypes.get_last_error())
    return tied


class Job:
    """One piece of work in a worker process: see the module. ``start()`` returns at once; ``snapshot()`` is what a
    window or ``jobs.list`` reads; ``wait()`` blocks until the job has ended."""

    def __init__(
        self,
        job_id: str,
        kind: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
        command: list[str] | None = None,
        cwd: str | os.PathLike[str] | None = None,
        before: Callable[[Job], None] | None = None,
        after: Callable[[Job, Report], Any] | None = None,
        cleanup: Callable[[], None] | None = None,
        memory: int | None = None,
    ) -> None:
        self.id = job_id
        self.kind = kind
        self.params: dict[str, Any] = dict(params or {})
        self.timeout = timeout
        self.command = list(command) if command is not None else worker_command(kind)
        self.cwd = str(cwd) if cwd is not None else None
        self.state = RUNNING
        self.progress: float | None = None
        self.message = ""
        self.result: dict[str, Any] | None = None  # the worker's answer
        self.outcome: Any = None  # what ``after`` made of it
        self.error: CommandError | None = None
        self.exception: BaseException | None = None  # what ``after`` raised, for a caller with words of its own
        self.exit_code: int | None = None
        self.memory = memory_most() if memory is None else int(memory)  # the most the worker may commit, bytes; 0: no cap
        self.peak = 0  # the most the worker had committed, bytes, read at its end
        self.seconds = 0.0
        self.process: subprocess.Popen[str] | None = None
        self._before = before
        self._after = after
        self._cleanup = cleanup
        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._start_sent = threading.Event()
        self._ended = threading.Event()
        self._cancel = threading.Event()
        self._timed_out = False
        self._last: dict[str, Any] | None = None  # the worker's done or error message
        self._stderr_tail = ""
        self._started = 0.0
        self._start_message: dict[str, Any] = {}  # made by start(), sent to the worker as its first line
        self._threads: list[threading.Thread] = []

    # -- the parent's side ---------------------------------------------------------------------------------------
    def start(self) -> Job:
        """Start the worker and hand it the work; the caller has control back at once."""
        if self._threads:
            raise JobError(f"{self.id} was already started")
        self._started = time.perf_counter()
        self._start_message = {"type": "start", "contract": CONTRACT, "job": self.id, "kind": self.kind, "params": self.params}
        sys.audit(SENT_EVENT, self._start_message)
        runner = threading.Thread(target=self._run, name=f"job-{self.id}", daemon=True)
        self._threads.append(runner)
        runner.start()
        return self

    def cancel(self) -> None:
        """Stop the job: it ends as ``cancelled`` within a second. Nothing happens to a job that has ended."""
        if self._ended.is_set() or self._cancel.is_set():
            return
        self._cancel.set()
        stopper = threading.Thread(target=self._stop, args=(CANCEL_GRACE_S,), name=f"job-{self.id}-cancel", daemon=True)
        stopper.start()

    @property
    def cancel_requested(self) -> bool:
        """True once the job was told to stop: what ``after`` reads between its pieces."""
        return self._cancel.is_set()

    @property
    def done(self) -> bool:
        """True once the job has ended, whichever way."""
        return self._ended.is_set()

    @property
    def cancelled(self) -> bool:
        return self.state == CANCELLED

    def wait(self, timeout: float | None = None) -> bool:
        """Block until the job has ended, or ``timeout`` seconds; True when it has ended."""
        return self._ended.wait(timeout)

    def take(self) -> Any:
        """What ``after`` made of the answer, once, the job done with: an ended job stays in the session's list (``KEPT``),
        and a large drawing's build must not stay with it once its design has gone, nor what the worker was given
        (item E28)."""
        outcome, self.outcome = self.outcome, None
        self.params, self._start_message, self._after = {}, {}, None
        return outcome

    def snapshot(self) -> dict[str, Any]:
        """The job as JSON-ready data, read under its lock: what ``jobs.list`` answers with for it."""
        with self._lock:
            out: dict[str, Any] = {"id": self.id, "kind": self.kind, "state": self.state, "message": self.message}
            if self.progress is not None:
                out["progress"] = self.progress
            out["seconds"] = round(self.seconds if self._ended.is_set() else time.perf_counter() - self._started, 3)
            if self.error is not None:
                out["error"] = self.error.to_dict()
            return out

    # -- the threads ---------------------------------------------------------------------------------------------
    def _send(self, proc: subprocess.Popen[str], message: dict[str, Any]) -> None:
        with self._send_lock:  # the start and a cancel come from two threads: one line at a time
            try:
                if proc.stdin is not None and not proc.stdin.closed:
                    proc.stdin.write(json.dumps(message) + "\n")
                    proc.stdin.flush()
            except (OSError, ValueError):  # the worker has gone: its end says how
                pass

    def _stop(self, grace: float) -> None:
        """Tell the worker to stop, wait ``grace`` seconds for it, then kill it. A cancel that comes before the worker
        is up waits for it and for its ``start``: ``cancel`` is never a worker's first line."""
        while not self._start_sent.is_set() and not self._ended.is_set():
            time.sleep(0.005)
        proc = self.process
        if proc is None:
            return
        self._send(proc, {"type": "cancel", "job": self.id})
        try:
            proc.wait(grace)
        except subprocess.TimeoutExpired:
            proc.kill()

    def _drain(self, stream: IO[str]) -> None:
        """The worker's standard error, read so its pipe never fills; the last line is kept for a crash's detail."""
        for line in stream:
            text = line.strip()
            if text:
                self._stderr_tail = text

    def _report(self, fraction: float | None, message: str) -> None:
        """A progress figure and its stage, from the worker's line or from ``after``."""
        with self._lock:
            self.progress = min(1.0, max(0.0, float(fraction))) if isinstance(fraction, (int, float)) and not isinstance(fraction, bool) else None
            self.message = str(message)

    def _run(self) -> None:
        timer: threading.Timer | None = None
        proc: subprocess.Popen[str] | None = None
        cap = 0
        try:
            before, self._before = self._before, None  # what it holds (a large sketch's members) goes with its run
            if before is not None:
                before(self)
                del before
            log.info("job %s (%s): %s", self.id, self.kind, " ".join(self.command))
            command, env = direct(self.command)
            proc = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=self.cwd, env=env
            )
            tie_to_this_process(proc)
            cap = cap_memory(proc, self.memory)
            if not cap:
                self.memory = 0  # no cap was set: no failure is read as one for memory
            self.process = proc
            drain = threading.Thread(target=self._drain, args=(proc.stderr,), name=f"job-{self.id}-stderr", daemon=True)
            self._threads.append(drain)
            drain.start()
            if self.timeout is not None:
                timer = threading.Timer(self.timeout, self._time_out)
                timer.daemon = True
                timer.start()
            self._send(proc, self._start_message)
            self._start_sent.set()
            assert proc.stdout is not None
            for line in proc.stdout:
                self._take(line)
                if self._last is not None:
                    break
            try:  # the last message is in: the worker has nothing more to say and gets a moment to leave
                proc.wait(EXIT_GRACE_S if self._last is not None else None)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            drain.join(2)
            self.exit_code = proc.returncode
            self.peak = peak_memory(cap)
            if timer is not None:
                timer.cancel()  # the limit is the worker's: what is done here afterwards is counted and can be cancelled
            self._finish()
        except JobCancelled:  # ``before``'s: no worker was started
            self._tidy()
            self._end(CANCELLED, error=self._cancelled_error())
        except Exception as exc:  # noqa: BLE001 - a job always ends with an answer
            log.exception("job %s (%s) failed in the parent", self.id, self.kind)
            self._kill(proc)  # a job that has ended holds no process
            self._tidy()
            self._end(FAILED, error=error_of(exc))
        finally:
            self._start_sent.set()
            release_cap(cap)
            if timer is not None:
                timer.cancel()
            for stream in (proc.stdin, proc.stdout, proc.stderr) if proc is not None else ():
                try:
                    if stream is not None:
                        stream.close()
                except OSError:
                    pass

    @staticmethod
    def _kill(proc: subprocess.Popen[str] | None) -> None:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(EXIT_GRACE_S)
            except subprocess.TimeoutExpired:  # pragma: no cover - a kill that does not land
                log.warning("the worker %s did not stop after its kill", proc.pid)

    def _tidy(self) -> None:
        if self._cleanup is not None:
            try:
                self._cleanup()
            except Exception:  # noqa: BLE001 - what is left behind is logged, the job's end stands
                log.exception("job %s (%s): its cleanup failed", self.id, self.kind)

    def _time_out(self) -> None:
        if not self._ended.is_set() and self._last is None:
            self._timed_out = True
            self._stop(0.0)

    def _take(self, line: str) -> None:
        """One line from the worker: a progress figure, its last message, or something that is not the contract's."""
        message = _message(line)
        if message is None or message.get("job") != self.id:
            if line.strip():
                log.debug("job %s: not a message of the contract: %s", self.id, line.strip()[:200])
            return
        kind = message["type"]
        if kind == "progress":
            self._report(message.get("fraction"), str(message.get("message", "")))
        elif kind in ("done", "error"):
            self._last = message

    def _finish(self) -> None:
        """The worker has gone: ``after`` where it answered ``done``, the cleanup, then the job's one change of state."""
        last = self._last
        answered = last is not None and last["type"] == "done"
        state, result, error = FAILED, None, None
        if answered:
            assert last is not None
            given = last.get("result")
            state, result = DONE, given if isinstance(given, dict) else {}
            if self._after is not None:
                self.result = result
                try:
                    self.outcome = self._after(self, self._report)
                    if self._cancel.is_set():  # asked for while the last of the work was done: still a cancel
                        self.outcome, state = None, CANCELLED
                except JobCancelled:
                    state = CANCELLED
                except Exception as exc:  # noqa: BLE001 - whatever the work here raised is the job's error
                    if error_of(exc).code == INTERNAL:
                        log.exception("job %s (%s): its work after the worker failed", self.id, self.kind)
                    state, error, self.exception = FAILED, error_of(exc), exc
        elif self._cancel.is_set():
            state = CANCELLED
        elif last is not None:
            error = _error(last.get("error"))
        elif self._timed_out:
            error = CommandError("job.timed_out", f"The {self.kind} job did not finish within its time limit and was stopped.")
        else:
            words = describe_exit(self.exit_code)
            log.warning("job %s (%s): the worker %s: %s", self.id, self.kind, words, self._stderr_tail or "no output")
            error = CommandError(
                "job.worker_crashed", f"The {self.kind} job stopped: its worker {words}. JJ CAD itself was not affected.", detail=self._stderr_tail
            )
        at_the_cap = bool(self.memory) and self.peak >= MEMORY_AT_THE_CAP * self.memory and error is not None and error.code in (INTERNAL, "job.worker_crashed")
        if error is not None and self.exception is None and (error.code == "job.memory" or at_the_cap):
            # the worker answered its own MemoryError, or crashed or failed in a way of its own with its memory at the
            # cap (the kernel's own out-of-memory): the cause is memory. A time limit or a refusal in the work's own
            # words stays what it is, whatever the peak (item E15)
            log.warning("job %s (%s): its worker reached %d of %d bytes: %s", self.id, self.kind, self.peak, self.memory, error.message)
            most = f"more than {self.memory / 2**30:.1f} GB of memory, the most a job may take" if self.memory else "more memory than this PC could give it"
            error = CommandError("job.memory", f"The {self.kind} job was stopped: its worker needed {most}. JJ CAD itself was not affected.", detail=error.detail or error.message)
        if state == CANCELLED:
            result, error = None, self._cancelled_error()
        elif state == FAILED:
            result = None
        self._tidy()
        self._end(state, result=result, error=error)

    def _cancelled_error(self) -> CommandError:
        return CommandError("job.cancelled", f"The {self.kind} job was cancelled.")

    def _end(self, state: str, result: dict[str, Any] | None = None, error: CommandError | None = None) -> None:
        with self._lock:
            self.state, self.result, self.error = state, result, error
            self.seconds = time.perf_counter() - self._started
            if state == DONE:
                self.progress = 1.0
        self._ended.set()


class Jobs:
    """A session's jobs, newest last: the running ones and the last ``KEPT`` that ended."""

    def __init__(self) -> None:
        self._jobs: list[Job] = []
        self._count = 0
        self._lock = threading.Lock()

    def start(self, kind: str, params: dict[str, Any] | None = None, **options: Any) -> Job:
        """A new job of ``kind`` started with ``params``; ``options`` are ``Job``'s (``timeout``, ``command``, ``cwd``,
        ``before``, ``after``, ``cleanup``, ``memory``)."""
        if kind not in KINDS and "command" not in options:
            raise coded(JobError(f"There is no kind of job called {kind}: {', '.join(sorted(KINDS))}."), "job.unknown")
        with self._lock:
            self._count += 1
            job = Job(f"job{self._count}", kind, params, **options)
            self._jobs.append(job)
            ended = [j for j in self._jobs if j.done]
            for old in ended[: max(0, len(ended) - KEPT)]:
                self._jobs.remove(old)
        return job.start()

    def all(self) -> list[Job]:
        with self._lock:
            return list(self._jobs)

    def running(self) -> list[Job]:
        return [job for job in self.all() if not job.done]

    def bringing_a_file(self) -> bool:
        """Whether a job now running brings a file into the window: its end takes the open design's place or changes
        it, so there is one at a time (item E28)."""
        return any(job.kind in FILE_KINDS for job in self.running())

    def get(self, job_id: str) -> Job:
        for job in self.all():
            if job.id == job_id:
                return job
        raise coded(JobError(f"There is no job called {job_id}."), "job.unknown", params=("job",))

    def cancel(self, job_id: str | None = None) -> list[str]:
        """Cancel one running job, or every running one; the ids told to stop. A job that has ended is left."""
        jobs = self.running() if job_id is None else [job for job in [self.get(job_id)] if not job.done]
        for job in jobs:
            job.cancel()
        return [job.id for job in jobs]

    def cancel_all(self, wait: float = 2.0) -> None:
        """Stop every running job and wait for each (a window's close, a session's end)."""
        jobs = self.running()
        for job in jobs:
            job.cancel()
        for job in jobs:
            job.wait(wait)


# -- the worker's side ----------------------------------------------------------------------------------------------
INPUT_POLL_S = 0.05  # how often a worker looks for its cancel on Windows (``_input_waits``)


def _input_waits(stream: IO[str]) -> bool:
    """Wait until ``stream`` has a line to read, without a read left pending on it; False once it has closed (the
    parent has gone). On Windows a read pending on a pipe holds the pipe's handle, and a library that loads while it
    is pending asks Windows of the process's standard handles and waits behind it: numpy's, which the DXF reader's
    library loads, never came back, so an Insert DXF in a worker hung at its read (item E28, session PP76). The pipe is
    asked how much it holds instead (``PeekNamedPipe``), which never waits. Elsewhere, and for a stream that is not a
    pipe, the read itself waits."""
    if sys.platform != "win32":
        return True
    import ctypes
    import msvcrt
    from ctypes import wintypes

    try:
        handle = msvcrt.get_osfhandle(stream.fileno())
    except (OSError, ValueError):
        return True
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.PeekNamedPipe.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    kernel32.PeekNamedPipe.restype = wintypes.BOOL
    available = wintypes.DWORD(0)
    while True:
        if not kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(available), None):
            return ctypes.get_last_error() not in (109, 232)  # ERROR_BROKEN_PIPE, ERROR_NO_DATA: the parent has gone; not a pipe: read
        if available.value:
            return True
        time.sleep(INPUT_POLL_S)


def _runner(kind: str) -> Callable[[dict[str, Any], Report], dict[str, Any]]:
    module, _, name = KINDS[kind].partition(":")
    return getattr(importlib.import_module(module), name)


def worker_main(argv: list[str]) -> int:
    """``python -m jjcad --job <kind>``: read ``start``, run the kind's function, answer ``done`` or ``error``. A
    ``cancel`` ends this process at once with ``CANCEL_EXIT``; its input closing with none is the parent gone, and
    ends it with ``ORPHAN_EXIT``."""
    if len(argv) != 1 or argv[0] not in KINDS:
        print(f"usage: python -m jjcad {JOB_FLAG} <kind>; the kinds: {', '.join(sorted(KINDS))}", file=sys.stderr)
        return 2
    kind = argv[0]
    # The channel leaves standard output for a handle of its own, and standard output becomes standard error: what
    # the geometry kernel prints from C++ (its transfer statistics) can then never sit between two messages.
    sys.stdout.flush()
    channel = os.fdopen(os.dup(sys.stdout.fileno()), "w", encoding="utf-8", newline="\n")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)  # noqa: SIM115 - held for the process's life
    start = _message(stdin.readline())
    if start is None or start.get("type") != "start" or start.get("contract") != CONTRACT or start.get("kind") != kind:
        print(f"the first line was not a start message of {CONTRACT} for {kind}", file=sys.stderr)
        return 2
    sys.audit(TAKEN_EVENT, start)
    job_id = start.get("job")
    lock = threading.Lock()

    def send(message: dict[str, Any]) -> None:
        with lock:
            channel.write(json.dumps({**message, "job": job_id}) + "\n")
            channel.flush()

    def watch() -> None:
        while _input_waits(stdin):
            line = stdin.readline()
            if not line:
                break
            message = _message(line)
            if message is not None and message["type"] == "cancel":
                os._exit(CANCEL_EXIT)  # nothing is left to answer
        os._exit(ORPHAN_EXIT)  # the input closed: the parent has gone

    threading.Thread(target=watch, name="job-input", daemon=True).start()

    def report(fraction: float | None, message: str) -> None:
        send({"type": "progress", "fraction": fraction, "message": message})

    params = start.get("params")
    try:
        result = _runner(kind)(params if isinstance(params, dict) else {}, report)
    except MemoryError:  # an allocation refused: the job's cap (the parent words it with the cap's size)
        send({"type": "error", "error": CommandError("job.memory", "The job's worker needed more memory than a job may take.").to_dict()})
        return 0
    except Exception as exc:  # noqa: BLE001 - whatever the work raised is the job's error, in the catalogue's terms
        send({"type": "error", "error": error_of(exc).to_dict()})
        return 0
    send({"type": "done", "result": result})
    return 0
