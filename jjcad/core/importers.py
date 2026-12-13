"""Importing geometry from outside files, in a worker process.

``StepImport(path)`` is one STEP read on the Job class (``jjcad.core.jobs``,
Phase 2.5 item E11; architecture rule 12): ``start()`` starts the job kind
``import.step`` (``kernel.step_worker``) in a separate interpreter and
returns at once, ``job`` is the ``Job`` behind it, ``readout()`` is the
progress a window polls and ``cancel()`` stops it. The job has two parts:
the worker reads and checks the file, then, on the job's own thread in this
process, the bodies the worker wrote are loaded and named (the job's
``after``; 800 bodies took 5 s, measured at item E11, so it is never the
caller's thread). Both are the one job to ``jobs.list`` and ``jobs.cancel``:
it is running, with its stage and figure, until the bodies are ready. Once
it has ended, ``finish()`` hands back the named ``Body`` objects or raises
one ``StepImportError`` with a message for the user: a bad file, a worker
that crashed (OCCT's reader and checker can), a cancel
(``StepImportCancelled``), a worker that ran past the time limit, a file
larger than ``MOST_BYTES`` (refused before any worker starts) or a worker
that needed more memory than a job may take (``jobs.memory_most``; Phase 2.5
item E15). The app
process never touches the untrusted file itself (rule 10).
``read_step_validated(path)`` is all of it in one blocking call, for a
caller with no window. No Qt here; the shell plugin polls the read with a
timer.

Worker launch: ``sys.executable -m jjcad --job import.step`` in a normal
install, ``<app.exe> --job import.step`` in a frozen one
(``jobs.worker_command``).

Time limit: ``DEFAULT_TIMEOUT_S`` (30 minutes), the worker's. A STEP read's
two OCCT stages give no progress to watch (``kernel.step``'s note), so the
limit cannot be tight without cutting off a large assembly; 30 minutes only
catches a worker that hung (the NIST test assemblies read in well under a
minute). The limit is a parameter so Phase 4's batch import can choose its
own.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from jjcad.core import jobs
from jjcad.core.document import Body
from jjcad.core.errors import coded
from jjcad.core.fileformat import brep_to_shape
from jjcad.core.naming import name_imported_body
from jjcad.core.units import Unit, file_unit
from jjcad.kernel.step_worker import BODIES_DIR

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 30 * 60
# The largest STEP file read (Phase 2.5 item E15): past it the file is refused whole before its worker starts. Set
# from what the import handles inside its time limit and a worker's memory, measured at the item on a 38.5 MB file of
# 4,000 solids (``tests/data/make_many_solids_step.py``): 49.9 s and a peak of 437 MB, so 1.3 s and 8.2 MB a megabyte
# over the worker's own 121 MB; 512 MB is then some 11 minutes of the 30 and 4.3 GB, half the memory of an 8 GB PC.
MOST_BYTES = 512 * 2**20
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
    unit: Unit | None = None  # the file's own length unit, when it states one JJ CAD offers for a design (item E19)


def too_large(name: str, size: int) -> str:
    """The one sentence of a STEP file past ``MOST_BYTES``, its size and the most in megabytes."""
    return f"{name} was not imported: it is {size / 2**20:,.2f} MB, more than the {MOST_BYTES / 2**20:,.0f} MB JJ CAD reads from one STEP file."


class StepImport:
    """One STEP read as a job: see the module. ``jobs_list`` is the session's list, so ``jobs.list`` names the read
    and ``jobs.cancel`` stops it; without one the read keeps a list of its own."""

    def __init__(self, path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S, jobs_list: jobs.Jobs | None = None, memory: int | None = None) -> None:
        self.path = Path(path)
        self.timeout = timeout
        self.memory = memory  # the most the worker may commit, bytes; None: the jobs' own (``jobs.memory_most``)
        self._jobs = jobs_list if jobs_list is not None else jobs.Jobs()
        self.job: jobs.Job | None = None
        self._started = 0.0

    def start(self) -> StepImport:
        if not self.path.is_file():
            raise StepImportError(f"{self.path} does not exist")
        size = self.path.stat().st_size
        if size > MOST_BYTES:  # refused whole, never read part-way (item E15)
            raise coded(StepImportError(too_large(self.path.name, size)), "import.file.too_much")
        self._started = time.perf_counter()
        out_dir = Path(tempfile.mkdtemp(prefix="jjcad-step-"))

        def tidy() -> None:
            shutil.rmtree(out_dir, ignore_errors=True)

        def load(job: jobs.Job, report: jobs.Report) -> ImportResult:
            return self._load(job, report, out_dir)

        try:
            self.job = self._jobs.start(KIND, {"path": str(self.path), "out_dir": str(out_dir)}, timeout=self.timeout, cwd=out_dir, after=load, cleanup=tidy, memory=self.memory)
        except BaseException:
            tidy()
            raise
        return self

    def cancel(self) -> None:
        """Stop the read: its worker ends within a second, and a read past its worker stops at its next body."""
        if self.job is not None:
            self.job.cancel()

    @property
    def done(self) -> bool:
        """True once the read has ended: ``finish()`` then answers at once."""
        return self.job is not None and self.job.done

    @property
    def cancelled(self) -> bool:
        return self.job is not None and self.job.cancelled

    def wait(self, timeout: float | None = None) -> bool:
        return self.job is not None and self.job.wait(timeout)

    def readout(self) -> tuple[float | None, str]:
        """Where the read is: how far through its present stage (None where the stage gives no figure) and the
        stage in words (empty until the worker has said one). The job's own, whichever part of it is at work."""
        if self.job is None:
            return None, ""
        now = self.job.snapshot()
        return now.get("progress"), now["message"]

    def finish(self) -> ImportResult:
        """The bodies of a read that has ended, or its ``StepImportError``."""
        job, name = self.job, self.path.name
        if job is None or not job.done:
            raise StepImportError(f"The read of {name} has not ended")
        if job.state == jobs.CANCELLED:
            raise StepImportCancelled(f"Import of {name} cancelled")
        if job.error is not None:
            raise self._failure(job)
        assert isinstance(job.outcome, ImportResult)
        return job.outcome

    def _load(self, job: jobs.Job, report: jobs.Report, out_dir: Path) -> ImportResult:
        """The job's part in this process (its ``after``): the bodies the worker checked and wrote, loaded and named."""
        name = self.path.name
        answer = job.result or {}
        bodies: list[Body] = []
        notes = [str(note) for note in answer.get("skipped", [])]
        entries = list(answer.get("bodies", []))
        for n, entry in enumerate(entries, start=1):
            if job.cancel_requested:
                raise jobs.JobCancelled  # the job ends as cancelled; the import's own words for it are finish()'s
            report((n - 1) / len(entries), LOADING.format(n=n, count=len(entries)))
            data = (out_dir / BODIES_DIR / f"{entry['index']}.brep").read_bytes()
            shape = brep_to_shape(data)
            label = entry["label"]
            body_id = f"Body{entry['index']}"
            bodies.append(Body(body_id, shape, name_imported_body(label, shape), created_by=f"import:{name}", label=label, healed=bool(entry.get("healed")), brep=data))
            if entry.get("healed"):
                notes.append(f"{label} needed healing to pass the geometry check")
        if not bodies:
            raise StepImportError(f"{name} has no valid geometry")
        return ImportResult(bodies, str(self.path), notes, time.perf_counter() - self._started, file_unit(str(answer.get("unit", ""))))

    def _failure(self, job: jobs.Job) -> StepImportError:
        """A failed job as the import's own sentence; the job's code stays with it where the job gave the cause."""
        name, error = self.path.name, job.error
        assert error is not None
        if isinstance(job.exception, StepImportError):  # the loading's own refusal, in its own words
            return job.exception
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
        if error.code == "job.memory":
            most = f"more than {job.memory / 2**30:.1f} GB of memory, the most JJ CAD gives one import on this PC" if job.memory else "more memory than this PC could give it"
            words = f"{name} was not imported: reading it needed {most}."
            return coded(StepImportError(words), "job.memory", detail=error.detail)
        if error.code == "job.timed_out":
            return coded(StepImportError(f"Reading {name} did not finish within {self.timeout / 60:.0f} minutes; the import was stopped"), "job.timed_out")
        # The message is plain English; the reader's own words, or a fault's, go to the log and the detail.
        log.warning("STEP import of %s failed: %s (%s: %s)", name, error.message, error.code, error.detail or "no detail")
        if error.code == "import.step.read":
            return StepImportError(error.message)
        return coded(StepImportError(f"{name} could not be read."), "import.step.failed", detail=error.detail)


def read_step_validated(
    path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S, jobs_list: jobs.Jobs | None = None, memory: int | None = None
) -> ImportResult:
    """Read and validate ``path`` in a worker process and wait for it; return the bodies."""
    read = StepImport(path, timeout, jobs_list, memory).start()
    read.wait()
    return read.finish()
