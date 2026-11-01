"""Run the Redraw fault's local reproduction (``tests/ui/sketch/repro_redraw_fault.py``, session M4, 2026-11-01).

    .venv\\Scripts\\python.exe tools/spikes/redraw_fault/repro_m4.py [--times N]

Runs the module's three tests in one pytest process N times (default 3) and prints each exit code: 0xc0000005 is the
access violation in ``Scene.render_frame``; 1 is the two deliberate failures with the victim painted. Nobody need
leave the mouse: no test here moves the real pointer, but the windows are shown for a few seconds each run.
Fault session R1 (2026-11-01) rooted and fixed the fault (S125, ``tests/ui/test_redraw_fault.py``): 1 of 1 died
before the fix, 0 of 3 after.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MODULE = "tests/ui/sketch/repro_redraw_fault.py"
TESTS = ("test_a_insert_in_sketch_left_failing", "test_b_insert_on_plane_left_failing", "test_c_victim")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--times", type=int, default=3)
    args = parser.parse_args(argv)
    crashed = 0
    for i in range(args.times):
        out = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *(f"{MODULE}::{t}" for t in TESTS)], cwd=REPO, capture_output=True, text=True
        )
        code = out.returncode & 0xFFFFFFFF
        fault = code == 0xC0000005 and "render_frame" in out.stderr
        crashed += fault
        print(f"run {i + 1}: exit {hex(code) if code > 1 else code}{' (access violation in render_frame)' if fault else ''}")
    print(f"{crashed} of {args.times} runs died in render_frame")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
