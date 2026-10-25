"""The STEP import worker: a separate process that reads and validates a
STEP file and writes the result to a directory, so a crash in OCCT's reader
or checker takes down the worker, never the app (rule 10).

Usage (started by ``core.importers``, never by hand):

    python -m jjcad --step-worker <file.step> <out_dir>

Output in ``out_dir``: ``report.json`` with the body labels, validation
notes and errors, and ``bodies/<n>.brep`` for every valid body. Exit code 0
with ``"ok": true`` means success; a report with ``"ok": false`` is a
clean failure (bad file); any other exit (a crash, a kill) leaves no
complete report, which the parent reports as a crash.

``JJCAD_STEP_WORKER_FAULT`` (tests only) forces ``crash`` (the process
aborts, as it would on an access violation inside OCCT: no report is
written), ``hang`` (never finishes) or ``slow`` (finishes after a few
seconds) so the parent's handling is tested for real.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

REPORT = "report.json"
BODIES_DIR = "bodies"


def _fault(kind: str) -> None:
    if kind == "crash":
        # Abnormal termination without any Python cleanup, like a native
        # crash: SIGABRT on POSIX, exit status 3 on Windows. (A ctypes read
        # of address 0 is not a crash on Windows: ctypes catches the access
        # violation and raises OSError.)
        if sys.platform == "win32":
            # A deliberate test crash declares itself: with SEM_NOGPFAULTERRORBOX in the
            # process error mode and the CRT's report-fault step off, Windows Error
            # Reporting writes no dump of it. The Actions run's pytest step clears the
            # error mode so a real crash does leave a dump (chunk 5 decision 34; run 275's
            # crash-dumps-windows artifact held this worker's two aborts, 269 MB).
            import ctypes

            ctypes.windll.kernel32.SetErrorMode(0x0002)
            try:
                ctypes.cdll.ucrtbase._set_abort_behavior(0, 0x2)  # _CALL_REPORTFAULT off
            except (AttributeError, OSError):
                pass
        os.abort()
    elif kind == "hang":
        while True:
            time.sleep(1)
    elif kind == "slow":
        time.sleep(float(os.environ.get("JJCAD_STEP_WORKER_SLOW_S", "3")))


def run(step_path: str, out_dir: str) -> int:
    from jjcad.core.fileformat import shape_to_brep
    from jjcad.kernel.step import StepReadError, read_step

    out = Path(out_dir)
    (out / BODIES_DIR).mkdir(parents=True, exist_ok=True)
    report: dict = {"ok": False, "file": step_path, "bodies": [], "skipped": [], "error": "", "detail": ""}
    fault = os.environ.get("JJCAD_STEP_WORKER_FAULT", "")
    if fault:
        _fault(fault)
    try:
        result = read_step(step_path)
    except StepReadError as exc:
        report["error"] = str(exc)
        report["detail"] = exc.detail
    except Exception as exc:  # noqa: BLE001 - anything else is still a clean failure for the parent
        report["error"] = f"{Path(step_path).name} could not be read."
        report["detail"] = f"{type(exc).__name__}: {exc}"
    else:
        for n, body in enumerate(result.bodies, start=1):
            (out / BODIES_DIR / f"{n}.brep").write_bytes(shape_to_brep(body.shape))
            report["bodies"].append({"index": n, "label": body.label, "healed": body.healed})
        report["skipped"] = result.skipped
        report["unit"] = result.unit
        report["ok"] = True
    tmp = out / (REPORT + ".tmp")
    tmp.write_text(json.dumps(report, indent=2))
    os.replace(tmp, out / REPORT)  # the report appears complete or not at all
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m jjcad --step-worker <file.step> <out_dir>", file=sys.stderr)
        return 2
    return run(argv[0], argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
