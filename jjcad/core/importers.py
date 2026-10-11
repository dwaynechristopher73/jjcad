"""Importing geometry from outside files, in a subprocess.

``read_step_validated(path)`` runs the STEP worker (``kernel.step_worker``)
in a separate interpreter, waits for it, and turns whatever happened into
either a list of named ``Body`` objects or one ``ImportError``-like
``StepImportError`` with a message for the user: a bad file, a worker that
crashed (OCCT's reader and checker can), or one that ran past the time
limit. The app process never touches the untrusted file itself (rule 10).

``StepImportJob`` runs the same thing on a background thread so a UI can
keep painting and answering input while a large file loads, and poll
``done``. No Qt here; the shell plugin polls it with a timer.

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
from dataclasses import dataclass, field
from pathlib import Path

from jjcad.core.document import Body
from jjcad.core.fileformat import brep_to_shape
from jjcad.core.naming import name_imported_body
from jjcad.kernel.step_worker import BODIES_DIR, REPORT

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT_S = 30 * 60
WORKER_FLAG = "--step-worker"


class StepImportError(RuntimeError):
    """The file could not be imported; the message is for the user."""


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


def read_step_validated(path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S) -> ImportResult:
    """Read and validate ``path`` in a worker process; return the bodies."""
    path = Path(path)
    if not path.is_file():
        raise StepImportError(f"{path} does not exist")
    started = time.perf_counter()
    out_dir = Path(tempfile.mkdtemp(prefix="jjcad-step-"))
    try:
        command = worker_command(path, out_dir)
        log.info("STEP worker: %s", " ".join(command))
        try:
            proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout, cwd=str(out_dir))
        except subprocess.TimeoutExpired:
            raise StepImportError(
                f"Reading {path.name} did not finish within {timeout / 60:.0f} minutes; the import was stopped"
            ) from None
        report_path = out_dir / REPORT
        if not report_path.is_file():
            # No report at all: the worker died before finishing (a crash in
            # OCCT's reader or checker, or a kill). A clean failure always
            # leaves a report.
            detail = proc.stderr.strip().splitlines()[-1:] if proc.stderr else []
            raise StepImportError(
                f"The import of {path.name} failed: the reader crashed ({_describe_exit(proc.returncode)}"
                + (f": {detail[0]}" if detail else "")
                + "). The file is probably malformed; the application was not affected."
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
    ``result`` or ``error`` is set."""

    def __init__(self, path: str | os.PathLike[str], timeout: float = DEFAULT_TIMEOUT_S) -> None:
        self.path = Path(path)
        self.timeout = timeout
        self.result: ImportResult | None = None
        self.error: StepImportError | None = None
        self._thread = threading.Thread(target=self._run, name="step-import", daemon=True)

    def start(self) -> StepImportJob:
        self._thread.start()
        return self

    def _run(self) -> None:
        try:
            self.result = read_step_validated(self.path, self.timeout)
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
