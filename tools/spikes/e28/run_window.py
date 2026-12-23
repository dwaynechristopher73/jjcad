"""A window measurement of this folder run as a UI test: run_window.py <file beside this> <pytest args>. The file is copied to
``tests/ui/sketch/`` for the run, whose fixtures it uses, and taken away after it."""

import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent.parent.parent
target = root / "tests/ui/sketch" / f"test_tmp_{sys.argv[1]}"
shutil.copyfile(here / sys.argv[1], target)
try:
    code = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-s", "--no-header", "-p", "no:cacheprovider", "--basetemp=.pytest_tmp/e28-window", str(target), *sys.argv[2:]],
        cwd=root,
    ).returncode
finally:
    target.unlink()
sys.exit(code)
