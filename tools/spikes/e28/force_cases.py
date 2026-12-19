"""force_cases.py <chars> <name:T|M|-> ...: the window tests with one collection forced where it says."""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

here = Path(__file__).parent
for case in sys.argv[2:]:
    name, where = case.split(":")
    env = dict(os.environ, PYTHONPATH=str(here), E28_CHARACTERS=sys.argv[1], PP77_FORCE=where)
    t = time.time()
    try:
        run = subprocess.run(
            [
                sys.executable,
                "-X",
                "faulthandler",
                "-m",
                "pytest",
                "-p",
                "no:randomly",
                "-p",
                "no_worker",
                "-p",
                "gc_force",
                "-q",
                "-s",
                "-o",
                "faulthandler_timeout=30",
                "tests/ui/sketch/test_insert_large.py",
            ],
            cwd=here.parent.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
            timeout=45,
        )
        code, text = hex(run.returncode & 0xFFFFFFFF), run.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as late:
        code, text = "HUNG", (late.stdout or b"").decode("utf-8", "replace")
    (here / f"{name}.log").write_text(text, encoding="utf-8")
    words = [l[:200] for l in text.splitlines() if "fatal exception" in l or "forced" in l or "QObject" in l or re.search(r"\d (passed|failed)", l)]  # noqa: E741
    print(f"{name}: forced on {where} exit {code} {time.time() - t:.1f} s {words}")
