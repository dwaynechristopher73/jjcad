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

A cancel ends the job within a second: the worker is told, given ``CANCEL_GRACE_S`` to stop by itself, and killed if
it has not (a worker inside one long call of the geometry kernel cannot read its input). A worker that ends without
``done`` or ``error`` (a crash inside the kernel, a kill from outside) gives the error ``job.worker_crashed``; one
that runs past the job's time limit is stopped and gives ``job.timed_out``. The job's state changes once, after its
worker has gone, so a job that is ``done`` holds no process.

The kinds are a table of ``kind -> "module:function"``; the function is called in the worker as ``run(params,
report)`` with ``report(fraction, message)`` for its progress, returns the result (a JSON-ready dict) or raises: an
exception that carries a catalogue code keeps its own sentence, any other is ``internal.error``. No Qt here: a window
polls ``Job.snapshot`` from a timer.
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
KEPT = 50  # finished jobs a session's list keeps, the newest

# kind -> "module:function", the function run in the worker (see the module)
KINDS: dict[str, str] = {
    "import.step": "jjcad.kernel.step_worker:run_job",
}

Report = Callable[[float | None, str], None]


class JobError(RuntimeError):
    """A job could not be started, found or finished; the message is for the user."""

    code = "job.failed"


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
        self.result: dict[str, Any] | None = None
        self.error: CommandError | None = None
        self.exit_code: int | None = None
        self.seconds = 0.0
        self.process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self._ended = threading.Event()
        self._cancel = threading.Event()
        self._timed_out = False
        self._last: dict[str, Any] | None = None  # the worker's done or error message
        self._stderr_tail = ""
        self._started = 0.0
        self._threads: list[threading.Thread] = []

    # -- the parent's side ---------------------------------------------------------------------------------------
    def start(self) -> Job:
        """Start the worker and hand it the work; the caller has control back at once."""
        if self._threads:
            raise JobError(f"{self.id} was already started")
        self._started = time.perf_counter()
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
    def done(self) -> bool:
        """True once the job has ended, whichever way."""
        return self._ended.is_set()

    @property
    def cancelled(self) -> bool:
        return self.state == CANCELLED

    def wait(self, timeout: float | None = None) -> bool:
        """Block until the job has ended, or ``timeout`` seconds; True when it has ended."""
        return self._ended.wait(timeout)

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
        try:
            if proc.stdin is not None and not proc.stdin.closed:
                proc.stdin.write(json.dumps(message) + "\n")
                proc.stdin.flush()
        except (OSError, ValueError):  # the worker has gone: its end says how
            pass

    def _stop(self, grace: float) -> None:
        """Tell the worker to stop, wait ``grace`` seconds for it, then kill it."""
        while self.process is None and not self._ended.is_set():  # a cancel before the worker is up waits for it
            time.sleep(0.01)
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

    def _run(self) -> None:
        timer: threading.Timer | None = None
        try:
            log.info("job %s (%s): %s", self.id, self.kind, " ".join(self.command))
            proc = subprocess.Popen(
                self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=self.cwd
            )
            self.process = proc
            drain = threading.Thread(target=self._drain, args=(proc.stderr,), name=f"job-{self.id}-stderr", daemon=True)
            self._threads.append(drain)
            drain.start()
            if self.timeout is not None:
                timer = threading.Timer(self.timeout, self._time_out)
                timer.daemon = True
                timer.start()
            self._send(proc, {"type": "start", "contract": CONTRACT, "job": self.id, "kind": self.kind, "params": self.params})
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
            self._finish()
        except Exception as exc:  # noqa: BLE001 - a job always ends with an answer
            log.exception("job %s (%s) failed in the parent", self.id, self.kind)
            self._end(FAILED, error=error_of(exc))
        finally:
            if timer is not None:
                timer.cancel()
            for stream in (self.process.stdin, self.process.stdout, self.process.stderr) if self.process is not None else ():
                try:
                    if stream is not None:
                        stream.close()
                except OSError:
                    pass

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
            fraction = message.get("fraction")
            with self._lock:
                self.progress = min(1.0, max(0.0, float(fraction))) if isinstance(fraction, (int, float)) and not isinstance(fraction, bool) else None
                self.message = str(message.get("message", ""))
        elif kind in ("done", "error"):
            self._last = message

    def _finish(self) -> None:
        """The worker has gone: the job's one change of state."""
        last = self._last
        if self._cancel.is_set() and not (last is not None and last["type"] == "done"):
            self._end(CANCELLED, error=CommandError("job.cancelled", f"The {self.kind} job was cancelled."))
        elif last is not None and last["type"] == "done":
            result = last.get("result")
            self._end(DONE, result=result if isinstance(result, dict) else {})
        elif last is not None:
            self._end(FAILED, error=_error(last.get("error")))
        elif self._timed_out:
            self._end(FAILED, error=CommandError("job.timed_out", f"The {self.kind} job did not finish within its time limit and was stopped."))
        else:
            words = describe_exit(self.exit_code)
            log.warning("job %s (%s): the worker %s: %s", self.id, self.kind, words, self._stderr_tail or "no output")
            self._end(
                FAILED,
                error=CommandError(
                    "job.worker_crashed",
                    f"The {self.kind} job stopped: its worker {words}. JJ CAD itself was not affected.",
                    detail=self._stderr_tail,
                ),
            )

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
        """A new job of ``kind`` started with ``params``; ``options`` are ``Job``'s (``timeout``, ``command``, ``cwd``)."""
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
        """Stop every running job and wait for each (a session's end)."""
        jobs = self.running()
        for job in jobs:
            job.cancel()
        for job in jobs:
            job.wait(wait)


# -- the worker's side ----------------------------------------------------------------------------------------------
def _runner(kind: str) -> Callable[[dict[str, Any], Report], dict[str, Any]]:
    module, _, name = KINDS[kind].partition(":")
    return getattr(importlib.import_module(module), name)


def worker_main(argv: list[str]) -> int:
    """``python -m jjcad --job <kind>``: read ``start``, run the kind's function, answer ``done`` or ``error``. A
    ``cancel``, or the parent's end of the input closing, ends this process at once."""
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
    job_id = start.get("job")
    lock = threading.Lock()

    def send(message: dict[str, Any]) -> None:
        with lock:
            channel.write(json.dumps({**message, "job": job_id}) + "\n")
            channel.flush()

    def watch() -> None:
        for line in stdin:
            message = _message(line)
            if message is not None and message["type"] == "cancel":
                break
        os._exit(1)  # a cancel, or the parent has gone: nothing is left to answer

    threading.Thread(target=watch, name="job-input", daemon=True).start()

    def report(fraction: float | None, message: str) -> None:
        send({"type": "progress", "fraction": fraction, "message": message})

    params = start.get("params")
    try:
        result = _runner(kind)(params if isinstance(params, dict) else {}, report)
    except Exception as exc:  # noqa: BLE001 - whatever the work raised is the job's error, in the catalogue's terms
        send({"type": "error", "error": error_of(exc).to_dict()})
        return 0
    send({"type": "done", "result": result})
    return 0
