"""S134 (session PP21): the hands-on script's replay with no window runs in a process of its own.

p25c1 step 1 replays the window's record of commands in a session with no window. It ran in the hands-on script's own
process, which by then had loaded Windows OCR's ``winrt`` packages and their older ``MSVCP140.dll``; JJ CAD's core
crashed in it (0xC0000005) and took the whole ``--all`` run with it, its app left open. Now the replay is a child
process that loads the core alone (``tools/handson/no_window.py``): the caller never loads the core, and a child that
fails or overruns is said in words, never a hang.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "tools" / "handson" / "no_window.py"


def load():
    spec = importlib.util.spec_from_file_location("handson_no_window", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def record():
    """A record of commands as the window writes it: a sketch on XY and two lines, the file's lines in order."""
    global_registry.clear()
    manager = PluginManager(global_registry)
    for name in ("solid", "sketch", "query", "design"):
        manager.load(f"jjcad.plugins.{name}", "builtin")
    session = Session(global_registry)
    for command, params in [
        ("sketch.create", {"plane": "XY"}),
        ("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}),
        ("sketch.line", {"points": [{"at": [20.0, 0.0]}, {"at": [20.0, 10.0]}]}),
    ]:
        assert session.execute(command, params).ok, command
    lines = [json.loads(text) for text in Path(session.journal.path).read_text(encoding="utf-8").splitlines() if text.strip()]
    yield lines
    manager.unload_all()
    global_registry.clear()


def test_the_replay_runs_in_a_child_process_and_gives_the_state_the_replay_gives_here(record):
    no_window = load()
    answer = no_window.run_child(record)
    assert answer["pid"] != __import__("os").getpid(), "the replay ran in the calling process"
    here = no_window.replay_here(record)
    assert answer["state"] == json.loads(json.dumps(here)), "the child's state dump differs from the same replay made here"
    assert set(answer["state"]["sketch"]["entities"]) >= {"L1", "L2"}, answer["state"]["sketch"]


def test_the_process_that_asks_for_the_replay_never_loads_jj_cads_core(record, tmp_path):
    """The hands-on script's process may have loaded the OCR's older runtime, so it must load none of the core: a
    fresh process asks for the replay and reports what it loaded."""
    steps = tmp_path / "steps.json"
    steps.write_text(json.dumps(record), encoding="utf-8")
    program = (
        "import importlib.util, json, sys; "
        f"spec = importlib.util.spec_from_file_location('nw', r'{MODULE}'); nw = importlib.util.module_from_spec(spec); spec.loader.exec_module(nw); "
        f"state = nw.replay(json.loads(open(r'{steps}', encoding='utf-8').read())); "
        "print(json.dumps({'lines': sorted(state['sketch']['entities']), 'core': sorted(m for m in sys.modules if m.startswith(('jjcad.core.session', 'OCP')))}))"
    )
    done = subprocess.run([sys.executable, "-c", program], cwd=str(REPO), capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-1500:]
    told = json.loads(done.stdout.strip().splitlines()[-1])
    assert {"L1", "L2"} <= set(told["lines"]), told
    assert told["core"] == [], f"the process that asked for the replay loaded JJ CAD's core itself: {told['core'][:5]}"


def test_a_child_that_fails_or_overruns_is_said_in_words_and_never_hangs_the_caller(record):
    no_window = load()
    broken = [*record, {"seq": 99, "command": "no.such.command", "params": {}}]
    with pytest.raises(RuntimeError, match=r"the replay with no window ended with exit code 1 \(0x00000001\): "):
        no_window.run_child(broken)
    with pytest.raises(RuntimeError, match=r"did not end within 0\.01 s and was stopped"):
        no_window.run_child(record, timeout=0.01)
