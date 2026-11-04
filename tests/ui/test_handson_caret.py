"""The text caret stays out of the hands-on views (chunk 6b item N1, S151): two views flipped with the caret's blink, so
a run with the probe on has no caret to catch; a run without it keeps the caret that blinks.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from jjcad.ui.handson_probe import ENV_VAR

SCRIPT = Path(__file__).with_name("_caret_app.py")


def pictures_of_a_blink(tmp_path, **extra: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k != ENV_VAR}
    proc = subprocess.run([sys.executable, str(SCRIPT)], env={**env, **extra}, capture_output=True, text=True, timeout=240, cwd=SCRIPT.parents[2])
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_a_field_with_the_keyboard_blinks_only_without_the_probe(tmp_path):
    assert pictures_of_a_blink(tmp_path) == {"line": 2, "plain": 2}  # the caret, on and off: the launch the user gets
    assert pictures_of_a_blink(tmp_path, **{ENV_VAR: str(tmp_path / "rects.json")}) == {"line": 1, "plain": 1}  # no caret to catch in a view
