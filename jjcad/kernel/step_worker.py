"""The STEP import's work, run in a worker process: a STEP file is read and
validated and the result written to a directory, so a crash in OCCT's reader
or checker takes down the worker, never the app (rule 10).

It is the job kind ``import.step`` (Phase 2.5 item E11, ``jjcad.core.jobs``),
started by ``core.importers``, never by hand:

    python -m jjcad --job import.step

``run_job(params, report)`` takes ``{"path": <file.step>, "out_dir": <dir>}``,
writes ``<out_dir>/bodies/<n>.brep`` for every valid body and returns the
body labels, the validation notes and the unit; the stages of the read go to
``report`` (``kernel.step``'s note says which give a figure). A file that
cannot be read raises ``StepReadError``, which the job answers as its error;
a crash or a kill leaves no answer, which the parent reports as a crash, and
a crash leaves no dump for Windows Error Reporting (``contain_crashes``).

``JJCAD_STEP_WORKER_FAULT`` (tests only) forces ``crash`` (the process
aborts, as it would on an access violation inside OCCT: nothing is
answered), ``hang`` (never finishes), ``memory`` (asks for memory until refused,
2 GiB at most) or ``slow`` (finishes after a few
seconds) so the parent's handling is tested for real.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

BODIES_DIR = "bodies"


def contain_crashes() -> None:
    """This worker's crash is the import's refusal, told in words (rule 10), so it leaves no dump: with
    SEM_NOGPFAULTERRORBOX in the process error mode and the CRT's report-fault step off, Windows Error Reporting
    writes none. The Actions run's pytest step clears the error mode so a crash nobody expected leaves a dump
    (chunk 5 decision 34); a damaged file that crashes OCCT here is expected, and its dump hid such a crash
    (decision 614 (b): two a run since run 1325, 224 MB)."""
    if sys.platform == "win32":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetErrorMode(kernel32.GetErrorMode() | 0x0002)
        try:
            ctypes.cdll.ucrtbase._set_abort_behavior(0, 0x2)  # _CALL_REPORTFAULT off: an abort() in OCCT or the CRT
        except (AttributeError, OSError):
            pass


def _fault(kind: str) -> None:
    if kind == "crash":
        # Abnormal termination without any Python cleanup, like a native
        # crash: SIGABRT on POSIX, exit status 3 on Windows. (A ctypes read
        # of address 0 is not a crash on Windows: ctypes catches the access
        # violation and raises OSError.) It leaves no dump, as a real crash of
        # this worker does not (run 275's crash-dumps-windows artifact held
        # this worker's two aborts, 269 MB).
        contain_crashes()
        os.abort()
    elif kind == "hang":
        while True:
            time.sleep(1)
    elif kind == "memory":
        # asks for memory until it is refused (the job's cap, item E15) or it holds 2 GiB: with no cap it gives up
        # there and the read goes on, so a PC is never filled by the test of the cap
        held: list[bytearray] = []
        try:
            for _ in range(32):
                held.append(bytearray(64 << 20))
        except MemoryError:
            held.clear()
            raise
    elif kind == "slow":
        time.sleep(float(os.environ.get("JJCAD_STEP_WORKER_SLOW_S", "3")))


def run_job(params: dict[str, Any], report: Callable[[float | None, str], None]) -> dict[str, Any]:
    """The job kind ``import.step``: see the module."""
    from jjcad.core.fileformat import shape_to_brep
    from jjcad.kernel.step import READING, read_step

    contain_crashes()
    step_path, out = str(params["path"]), Path(str(params["out_dir"]))
    (out / BODIES_DIR).mkdir(parents=True, exist_ok=True)
    fault = os.environ.get("JJCAD_STEP_WORKER_FAULT", "")
    if fault:
        report(None, READING)  # a forced fault stands where the read would: the parent sees the stage it would see
        _fault(fault)
    result = read_step(step_path, report)
    bodies: list[dict[str, Any]] = []
    for n, body in enumerate(result.bodies, start=1):
        (out / BODIES_DIR / f"{n}.brep").write_bytes(shape_to_brep(body.shape))
        bodies.append({"index": n, "label": body.label, "healed": body.healed})
    return {"file": step_path, "bodies": bodies, "skipped": result.skipped, "unit": result.unit}
