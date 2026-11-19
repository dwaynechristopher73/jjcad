"""A record of commands replayed on a new design with no window, in a process of its own (session PP21, S134).

The hands-on script's own process reads painted text with Windows OCR through the ``winrt`` packages, which bring
their own older ``MSVCP140.dll`` (``.venv\\Lib\\site-packages\\winrt``, 14.29); once it is loaded, JJ CAD's core
crashes in it with an access violation (0xC0000005: p25c1 step 1 in session PP21's ``--all`` run, after the earlier
chunks had used the OCR). So the replay never runs in that process: ``replay`` hands the steps to a fresh Python that
loads the core alone and answers with the state dump. A child that crashes, fails or overruns is a sentence with its
exit code, never a hang or a crash of the caller.

    python tools/handson/no_window.py <steps.json> <answer.json>     the child's form
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
TIMEOUT_S = 300.0  # a replay of a hands-on step's record takes seconds; past this the child is stopped and said
os.environ.setdefault("JJCAD_DATA_DIR", str(REPO / ".gate" / "appdata" / "handson"))  # as the hands-on package sets it


def run_child(steps: list[dict[str, Any]], timeout: float = TIMEOUT_S) -> dict[str, Any]:
    """The child's answer, ``{"pid": its process id, "state": the replayed design's state dump}``; a child that
    crashes, fails or does not end within ``timeout`` seconds raises ``RuntimeError`` saying so."""
    with tempfile.TemporaryDirectory(prefix="jjcad_replay_") as folder:
        given, answer = Path(folder) / "steps.json", Path(folder) / "answer.json"
        given.write_text(json.dumps(steps), encoding="utf-8")
        command = [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), str(given), str(answer)]
        try:
            done = subprocess.run(command, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"the replay with no window did not end within {timeout:g} s and was stopped") from None
        if done.returncode != 0 or not answer.is_file():
            tail = " / ".join((done.stderr or done.stdout or "").strip().splitlines()[-3:]) or "no output"
            raise RuntimeError(f"the replay with no window ended with exit code {done.returncode} (0x{done.returncode & 0xFFFFFFFF:08X}): {tail}")
        return json.loads(answer.read_text(encoding="utf-8"))


def replay(steps: list[dict[str, Any]]) -> dict[str, Any]:
    """The record's steps replayed on a new design in a session with no window, in a process of its own (the
    built-in plugins loaded as the headless tests load them, ``jjcad.core.journal.replay``): its state dump."""
    return run_child(steps)["state"]


def replay_here(steps: list[dict[str, Any]]) -> dict[str, Any]:
    """The replay itself, in this process: the child's work. Never called in the hands-on script's own process."""
    from jjcad.core import journal
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.core.state import state_dump

    if not registry.has_command("sketch.create"):
        manager = PluginManager(registry)
        for name in ("solid", "sketch", "query", "design"):
            manager.load(f"jjcad.plugins.{name}", "builtin")
    replica = Session(registry)
    journal.replay(replica, steps)
    return state_dump(replica)


def main(argv: list[str]) -> int:
    given, answer = Path(argv[0]), Path(argv[1])
    state = replay_here(json.loads(given.read_text(encoding="utf-8")))
    answer.write_text(json.dumps({"pid": os.getpid(), "state": state}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
