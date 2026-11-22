"""Importing geometry from outside files, in a worker process.

``StepImport(path)`` is one STEP read on the Job class (``jjcad.core.jobs``,
Phase 2.5 item E11; architecture rule 12): ``start()`` starts the job kind
``import.step`` (``kernel.step_worker``) in a separate interpreter and
returns at once, ``job`` is the ``Job`` behind it, ``readout()`` is the
progress a window polls and ``cancel()`` stops it. Once the worker has
ended, a thread of the read's own turns whatever happened into either a
list of named ``Body`` objects or one ``StepImportError`` with a message for
the user: a bad file, a worker that crashed (OCCT's reader and checker
can), a cancel (``StepImportCancelled``), or one that ran past the time
limit; ``done`` is then True and ``finish()`` hands the bodies back or
raises the error. The app process never touches the untrusted file itself
(rule 10): what it loads are the bodies the worker validated and wrote, off
the caller's thread (800 bodies took 5 s to load and name, measured at item
E11). ``read_step_validated(path)`` is all of it in one blocking call, for
a caller with no window. No Qt here; the shell plugin polls the read with a
timer.

Worker launch: ``sys.executable -m jjcad --job import.step`` in a normal
install, ``<app.exe> --job import.step`` in a frozen one
(``jobs.worker_command``).

Time limit: ``DEFAULT_TIMEOUT_S`` (30 minutes). A STEP read's two OCCT
stages give no progress to watch (``kernel.step``'s note), so the limit
cannot be tight without cutting off a large assembly; 30 minutes only
catches a worker that hung (the NIST test assemblies read in well under a
minute). The limit is a parameter so Phase 4's batch import can choose its
own.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from jjcad.core import jobs
from jjcad.core.document import Body
from jjcad.core.errors import coded, plain_words
from jjcad.core.fileformat import brep_to_shape
from jjcad.core.naming import name_imported_body
from jjcad.kernel.step_worker import BODIES_DIR

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 30 * 60
KIND = "import.step"
LOADING = "loading body {n} of {count}"  # the read's last stage, in this process: the worker's bodies named


class StepImportError(RuntimeError):
    """The file could not be imported; the message is for the user."""

    code = "import.step.failed"


class StepImportCancelled(StepImportError):
    """The user cancelled the read; the worker was stopped."""

    code = "import.step.cancelled"


@dataclass
class ImportResult:
    bodies: list[Body]
    source: str
    notes: list[str] = field(default_factory=list)  # healed bodies, skipped bodies
    seconds: float = 0.0


class StepImport:
    """One STEP read as a job: see the module. ``jobs_list`` is the session's list, so ``jobs.list`` names the read;
    without one the read keeps a list of its own."""

    def __init__(self, path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S, jobs_list: jobs.Jobs | None = None) -> None:
        self.path = Path(path)
        self.timeout = timeout
        self._jobs = jobs_list if jobs_list is not None else jobs.Jobs()
        self.job: jobs.Job | None = None
        self.result: ImportResult | None = None
        self.error: StepImportError | None = None
        self._loading: tuple[float | None, str] | None = None  # the stage after the worker's, while it runs
        self._cancel = threading.Event()
        self._ended = threading.Event()
        self._started = 0.0

    def start(self) -> StepImport:
        if not self.path.is_file():
            raise StepImportError(f"{self.path} does not exist")
        self._started = time.perf_counter()
        out_dir = Path(tempfile.mkdtemp(prefix="jjcad-step-"))
        try:
            self.job = self._jobs.start(KIND, {"path": str(self.path), "out_dir": str(out_dir)}, timeout=self.timeout, cwd=out_dir)
        except BaseException:
            shutil.rmtree(out_dir, ignore_errors=True)
            raise
        threading.Thread(target=self._conclude, args=(self.job, out_dir), name=f"step-import-{self.job.id}", daemon=True).start()
        return self

    def cancel(self) -> None:
        """Stop the read: its worker ends within a second, and a read past its worker stops at its next body."""
        self._cancel.set()
        if self.job is not None:
            self.job.cancel()

    @property
    def done(self) -> bool:
        """True once the read has ended: ``finish()`` then answers at once."""
        return self._ended.is_set()

    @property
    def cancelled(self) -> bool:
        return isinstance(self.error, StepImportCancelled)

    def wait(self, timeout: float | None = None) -> bool:
        return self._ended.wait(timeout)

    def readout(self) -> tuple[float | None, str]:
        """Where the read is: how far through its present stage (None where the stage gives no figure) and the
        stage in words (empty until the worker has said one)."""
        if self._loading is not None:
            return self._loading
        if self.job is None:
            return None, ""
        now = self.job.snapshot()
        return now.get("progress") if now["state"] == jobs.RUNNING else None, now["message"]

    def finish(self) -> ImportResult:
        """The bodies of a read that has ended, or its ``StepImportError``."""
        if not self._ended.is_set():
            raise StepImportError(f"The read of {self.path.name} has not ended")
        if self.error is not None:
            raise self.error
        assert self.result is not None
        return self.result

    def _conclude(self, job: jobs.Job, out_dir: Path) -> None:
        """The read's own thread: the worker waited for, then its bodies loaded, or its failure worded."""
        try:
            job.wait()
            self.result = self._load(job, out_dir)
        except StepImportError as exc:
            self.error = exc
        except Exception as exc:  # noqa: BLE001 - the caller must always get an answer
            log.exception("STEP import failed unexpectedly")
            self.error = StepImportError(f"The import of {self.path.name} failed: {plain_words(exc)}")
        finally:
            shutil.rmtree(out_dir, ignore_errors=True)
            self._ended.set()

    def _load(self, job: jobs.Job, out_dir: Path) -> ImportResult:
        name = self.path.name
        if job.state == jobs.CANCELLED:
            raise StepImportCancelled(f"Import of {name} cancelled")
        if job.error is not None:
            raise self._failure(job)
        report = job.result or {}
        bodies: list[Body] = []
        notes = [str(note) for note in report.get("skipped", [])]
        entries = list(report.get("bodies", []))
        for n, entry in enumerate(entries, start=1):
            if self._cancel.is_set():
                raise StepImportCancelled(f"Import of {name} cancelled")
            self._loading = ((n - 1) / len(entries), LOADING.format(n=n, count=len(entries)))
            shape = brep_to_shape((out_dir / BODIES_DIR / f"{entry['index']}.brep").read_bytes())
            label = entry["label"]
            body_id = f"Body{entry['index']}"
            bodies.append(Body(body_id, shape, name_imported_body(label, shape), created_by=f"import:{name}"))
            if entry.get("healed"):
                notes.append(f"{label} needed healing to pass the geometry check")
        if not bodies:
            raise StepImportError(f"{name} has no valid geometry")
        return ImportResult(bodies, str(self.path), notes, time.perf_counter() - self._started)

    def _failure(self, job: jobs.Job) -> StepImportError:
        """A failed job as the import's own sentence; the job's code stays with it where the job gave the cause."""
        name, error = self.path.name, job.error
        assert error is not None
        if error.code == "job.worker_crashed":
            # No answer at all: the worker died before finishing (a crash in OCCT's reader or checker, or a kill). The
            # reader's last line of output can be the kernel's own text: it stays in the detail and the log (item E6a).
            return coded(
                StepImportError(
                    f"The import of {name} failed: the reader crashed ({jobs.describe_exit(job.exit_code)}). "
                    "The file is probably malformed; the application was not affected."
                ),
                "job.worker_crashed",
                detail=error.detail,
            )
        if error.code == "job.timed_out":
            return coded(StepImportError(f"Reading {name} did not finish within {self.timeout / 60:.0f} minutes; the import was stopped"), "job.timed_out")
        # The message is plain English; the reader's own words go to the log.
        log.warning("STEP import of %s failed: %s (%s: %s)", name, error.message, error.code, error.detail or "no detail")
        if error.code == "import.step.read":
            return StepImportError(error.message)
        return coded(StepImportError(f"{name} could not be read."), "import.step.failed", detail=error.detail)


def read_step_validated(path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S, jobs_list: jobs.Jobs | None = None) -> ImportResult:
    """Read and validate ``path`` in a worker process and wait for it; return the bodies."""
    read = StepImport(path, timeout, jobs_list).start()
    read.wait()
    return read.finish()
