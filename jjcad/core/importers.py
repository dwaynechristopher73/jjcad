"""Importing geometry from outside files, in a subprocess.

``read_step_validated(path)`` runs the STEP worker (``kernel.step_worker``)
in a separate interpreter, waits for it, and turns whatever happened into
either a list of named ``Body`` objects or one ``ImportError``-like
``StepImportError`` with a message for the user: a bad file, a worker that
crashed (OCCT's reader and checker can), or one that ran past the time
limit. The app process never touches the untrusted file itself (rule 10).

``StepImportJob`` runs the same thing on a background thread so a UI can
keep painting and answering input while a large file loads, and poll
``done``. ``cancel()`` kills the worker and ends the job with
``StepImportCancelled``. No Qt here; the shell plugin polls it with a timer.

Worker launch: ``sys.executable -m jjcad --step-worker`` in a normal
install. When the app is frozen into a Windows executable (Phase 14),
``sys.executable`` is that executable and ``-m`` does not exist, so the
command becomes ``<app.exe> --step-worker ...``; ``jjcad.__main__``
dispatches that flag before any Qt import either way.

Time limit: ``DEFAULT_TIMEOUT_S`` (30 minutes). A STEP read is one blocking
OCCT call with no progress to watch, so the limit cannot be tight without
cutting off a large assembly; 30 minutes only catches a worker that hung
(the NIST test assemblies read in well under a minute). The limit is a
parameter so Phase 4's batch import can choose its own.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from jjcad.core.document import Body
from jjcad.core.errors import coded
from jjcad.core.fileformat import brep_to_shape
from jjcad.core.naming import name_imported_body
from jjcad.kernel.step_worker import BODIES_DIR, REPORT

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 30 * 60
WORKER_FLAG = "--step-worker"


class StepImportError(RuntimeError):
    """The file could not be imported; the message is for the user."""

    code = "import.step.failed"


class StepImportCancelled(StepImportError):
    """The user cancelled the read; the worker was stopped."""

    code = "import.step.cancelled"


POLL_S = 0.1  # how often a running worker is checked for completion, cancel and the time limit


@dataclass
class ImportResult:
    bodies: list[Body]
    source: str
    notes: list[str] = field(default_factory=list)  # healed bodies, skipped bodies
    seconds: float = 0.0


def worker_command(step_path: str | Path, out_dir: str | Path) -> list[str]:
    """The command line that starts the worker, for this install or a frozen app."""
    if getattr(sys, "frozen", False):
        return [sys.executable, WORKER_FLAG, str(step_path), str(out_dir)]
    return [sys.executable, "-m", "jjcad", WORKER_FLAG, str(step_path), str(out_dir)]


def _describe_exit(code: int) -> str:
    if code < 0:
        return f"killed by signal {-code}"
    if code >= 0xC0000000:  # Windows NTSTATUS (0xC0000005 is an access violation)
        return f"crashed with status 0x{code:08X}"
    return f"exited with code {code}"


def _stop(proc: subprocess.Popen) -> None:
    proc.kill()
    try:
        proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:  # pragma: no cover - a kill that does not land
        log.warning("STEP worker %s did not stop after kill", proc.pid)


def read_step_validated(
    path: str | os.PathLike[str],
    timeout: float = DEFAULT_TIMEOUT_S,
    cancel: threading.Event | None = None,
    on_process: Callable[[subprocess.Popen], None] | None = None,
) -> ImportResult:
    """Read and validate ``path`` in a worker process; return the bodies.
    Setting ``cancel`` stops the worker and raises ``StepImportCancelled``;
    ``on_process`` receives the worker's ``Popen`` once started."""
    path = Path(path)
    if not path.is_file():
        raise StepImportError(f"{path} does not exist")
    started = time.perf_counter()
    out_dir = Path(tempfile.mkdtemp(prefix="jjcad-step-"))
    try:
        command = worker_command(path, out_dir)
        log.info("STEP worker: %s", " ".join(command))
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=str(out_dir))
        if on_process is not None:
            on_process(proc)
        while True:
            try:
                _stdout, stderr = proc.communicate(timeout=POLL_S)  # retrying loses no output
                break
            except subprocess.TimeoutExpired:
                if cancel is not None and cancel.is_set():
                    _stop(proc)
                    raise StepImportCancelled(f"Import of {path.name} cancelled") from None
                if time.perf_counter() - started > timeout:
                    _stop(proc)
                    raise StepImportError(
                        f"Reading {path.name} did not finish within {timeout / 60:.0f} minutes; the import was stopped"
                    ) from None
        report_path = out_dir / REPORT
        if not report_path.is_file():
            # No report at all: the worker died before finishing (a crash in
            # OCCT's reader or checker, or a kill). A clean failure always
            # leaves a report.
            detail = stderr.strip().splitlines()[-1:] if stderr else []
            # the reader's last line of output can be the kernel's own text: it goes to the log and the detail (item E6a)
            log.warning("STEP import of %s: the reader crashed (%s): %s", path.name, _describe_exit(proc.returncode), detail[0] if detail else "no output")
            raise coded(
                StepImportError(
                    f"The import of {path.name} failed: the reader crashed ({_describe_exit(proc.returncode)}). "
                    "The file is probably malformed; the application was not affected."
                ),
                "import.step.failed",
                detail=detail[0] if detail else "",
            )
        report = json.loads(report_path.read_text())
        if not report.get("ok"):
            # The message is plain English; the reader's own words go to the log.
            log.warning("STEP import of %s failed: %s (%s)", path.name, report.get("error"), report.get("detail") or "no detail")
            raise StepImportError(report.get("error") or f"{path.name} could not be read.")
        bodies: list[Body] = []
        notes = list(report.get("skipped", []))
        for entry in report["bodies"]:
            shape = brep_to_shape((out_dir / BODIES_DIR / f"{entry['index']}.brep").read_bytes())
            label = entry["label"]
            body_id = f"Body{entry['index']}"
            bodies.append(Body(body_id, shape, name_imported_body(label, shape), created_by=f"import:{path.name}"))
            if entry.get("healed"):
                notes.append(f"{label} needed healing to pass the geometry check")
        if not bodies:
            raise StepImportError(f"{path.name} has no valid geometry")
        return ImportResult(bodies, str(path), notes, time.perf_counter() - started)
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


class StepImportJob:
    """``read_step_validated`` on a background thread. Poll ``done``; then
    ``result`` or ``error`` is set. ``cancel()`` stops the worker; the job
    then ends with ``cancelled`` True and ``error`` a ``StepImportCancelled``."""

    def __init__(self, path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S) -> None:
        self.path = Path(path)
        self.timeout = timeout
        self.result: ImportResult | None = None
        self.error: StepImportError | None = None
        self.process: subprocess.Popen | None = None  # the worker, once started
        self._cancel = threading.Event()
        self._thread = threading.Thread(target=self._run, name="step-import", daemon=True)

    def start(self) -> StepImportJob:
        self._thread.start()
        return self

    def cancel(self) -> None:
        """Stop the worker; ``done`` becomes True shortly after."""
        self._cancel.set()

    @property
    def cancelled(self) -> bool:
        return isinstance(self.error, StepImportCancelled)

    def _set_process(self, proc: subprocess.Popen) -> None:
        self.process = proc

    def _run(self) -> None:
        try:
            self.result = read_step_validated(self.path, self.timeout, cancel=self._cancel, on_process=self._set_process)
        except StepImportError as exc:
            self.error = exc
        except Exception as exc:  # noqa: BLE001 - the UI must always get an answer
            log.exception("STEP import failed unexpectedly")
            self.error = StepImportError(f"The import of {self.path.name} failed: {exc}")

    @property
    def done(self) -> bool:
        return not self._thread.is_alive() and (self.result is not None or self.error is not None)

    def wait(self, timeout: float | None = None) -> bool:
        self._thread.join(timeout)
        return self.done
