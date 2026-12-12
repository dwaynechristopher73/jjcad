"""The gate's own modules judged at the base (item M-R20, ``tools/gate_judged.py``): a gate run by ``tools/base_judge.py``
loads each base version of the modules its processes load by name, while the item's tests of those modules, in the same
pytest run, run the item's code.

The scratch repository's ``gate.py``, ``gate_judged.py`` and ``base_judge.py`` are this working tree's; its other gate
modules are stubs whose hooks write which version ran (``base`` or ``item``) to ``.gate/marks.txt``, so only the base's
hook can write ``... base``.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # KB B14
    spec.loader.exec_module(module)
    return module


bj = _load("base_judge_for_gate_judged", ROOT / "tools" / "base_judge.py")
gate_judged = _load("gate_judged_under_test", ROOT / "tools" / "gate_judged.py")

MARK = """WHO = "{who}"
from pathlib import Path
REPO = Path(__file__).resolve().parents[{up}]
def _mark(what):
    with open(REPO / ".gate" / "marks.txt", "a", encoding="utf-8") as stream:
        stream.write(f"{{what}} {{WHO}}\\n")
"""
FAKE_MODULES = {
    "tools/gate_reach.py": """
def narrowed(repo, base, changed, select, record=None, read_new=None, **_more):
    return ["tests/test_judged.py"], ["quick: the stub's cut"]
def pending_path(repo, level):  # item M-R23: a level's recording, kept as a renewal (the gate's own calls)
    return Path(repo) / ".gate" / "reach-pending" / f"{level}.json"
def keep(path, tree, level, whole):
    return []
def drop(path):
    pass
def adopt(repo):
    return []
def pytest_configure(config):
    _mark("gate_reach plugin")
""",
    "tools/gate_durations.py": """
def pytest_sessionfinish(session, exitstatus):
    _mark("gate_durations plugin")
""",
    "tools/idle_input.py": """
def wait_for_quiet(quiet_s=0, *, path=None, say=print, **kwargs):
    return 0.0
def pytest_runtest_setup(item):
    _mark("idle_input plugin")
""",
    "tools/memory_ceiling.py": """
def read_report(path):
    return ""
def pytest_configure(config):
    _mark("memory_ceiling plugin")
""",
    "tools/gate_counts.py": """
import os, subprocess, sys
COUNTS_FILE = "tests/rising_counts.txt"
class CountError(Exception):
    pass
def base_text(repo, base):
    return "unit 2\\n"
def measure(repo):
    env = dict(os.environ)  # as the real measure builds its collection's environment
    command = [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-p", "tools.gate_counts", "tests"]
    proc = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True)
    if proc.returncode not in (0, 5):
        raise CountError(proc.stdout[-800:] + proc.stderr[-800:])
    return {"unit": 2}
def check(repo, base, measured):
    return True, ["counts: the stub's comparison"]
def pytest_collection_finish(session):
    _mark("gate_counts plugin")
""",
    "tools/static_checks.py": """
import sys
def main(argv=None):
    _mark("static_checks")
    print("static checks: passed: the stub's")
    return 0
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
""",
    "tools/spikes/canvas_grab/trace_diag.py": """
def pytest_runtest_call(item):
    _mark("trace_diag plugin")
""",
}
SAME = {
    ".gitignore": ".gate/\n.pytest_tmp/\n__pycache__/\n",
    # as the real one: a run across workers asks for its temporary folder at once, and %TEMP%'s can be another user's
    "pyproject.toml": '[tool.pytest.ini_options]\ntestpaths = ["tests"]\naddopts = "--basetemp=.pytest_tmp"\n',
    "tools/gate_smoke.txt": "",
    "tools/gate_tree_readers.txt": "",
    "tools/gate_map.py": "class ImportMap:\n    def __init__(self, repo):\n        pass\ndef reachable(repo, changed, imports=None):\n    return []\n",
    "tools/desktop_lock.py": (
        "class DesktopLock:\n    def __init__(self, purpose):\n        pass\n    def __enter__(self):\n        return self\n"
        "    def __exit__(self, *exc):\n        return False\n"
    ),
    "tools/kb_gen.py": "import sys\nprint('1 file(s) checked, every generated block is fresh.')\nsys.exit(0)\n",
    "tests/rising_counts.txt": "unit 2\n",
    # the conftest's judging role: it registers the memory ceiling it imports by the package's name, as the real one does
    "tests/conftest.py": (
        "from tools import memory_ceiling\n\ndef pytest_configure(config):\n"
        "    if not config.pluginmanager.is_registered(memory_ceiling):\n        config.pluginmanager.register(memory_ceiling, 'memory_ceiling')\n"
    ),
    # the item's own tests of its modules, loaded from their files under names of their own, as every test of a tool is
    "tests/test_judged.py": """import importlib.util, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
FILES = {"gate_reach": "tools/gate_reach.py", "gate_durations": "tools/gate_durations.py", "idle_input": "tools/idle_input.py",
         "gate_counts": "tools/gate_counts.py", "memory_ceiling": "tools/memory_ceiling.py", "static_checks": "tools/static_checks.py",
         "trace_diag": "tools/spikes/canvas_grab/trace_diag.py"}
def test_the_items_own_code():
    for name, rel in FILES.items():
        spec = importlib.util.spec_from_file_location(name + "_under_test", REPO / rel)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        module._mark(name + " test")
        assert module.WHO == "item", name
def test_a_process_a_test_starts_loads_the_items_own():
    out = subprocess.run([sys.executable, "-c", "from tools import idle_input; print(idle_input.WHO)"], cwd=REPO, capture_output=True, text=True)
    assert out.stdout.strip() == "item", out.stdout + out.stderr
""",
}
OWN = ("tools/gate.py", "tools/gate_tier.py", "tools/gate_phase.py", "tools/gate_judged.py", "tools/base_judge.py")  # this working tree's, the same at the base and the item


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def write(repo: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))


def stubs(who: str) -> dict[str, str]:
    return {path: MARK.format(who=who, up=len(Path(path).parts) - 1) + body for path, body in FAKE_MODULES.items()}


def scratch(tmp_path: Path, base_files: dict[str, str] | None = None, drop: tuple[str, ...] = ()) -> tuple[Path, str]:
    """A repository whose base holds the base's stubs (with ``base_files`` over them) and whose HEAD, item I1's, the
    item's; the files in ``drop`` in neither."""
    repo = tmp_path / "scratch"
    repo.mkdir()
    git(repo, "init", "-q")
    for key, value in (("user.name", "Scratch"), ("user.email", "scratch@example.invalid"), ("core.autocrlf", "false")):
        git(repo, "config", key, value)
    own = {path: (ROOT / path).read_text(encoding="utf-8") for path in OWN}
    same = {path: text for path, text in SAME.items() if path not in drop}
    write(repo, {**same, **own, **stubs("base"), **(base_files or {}), "docs/progress/items.json": json.dumps({"items": []}) + "\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    item = {"id": "I1", "chunk": "c", "title": "the gate's modules changed", "spec": "s", "status": "in-progress", "base": base}
    write(repo, {**stubs("item"), "docs/progress/items.json": json.dumps({"items": [item]}) + "\n"})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the item's modules")
    return repo, base


def marks(repo: Path) -> set[str]:
    path = repo / ".gate" / "marks.txt"
    return set(path.read_text(encoding="utf-8").splitlines()) if path.is_file() else set()


@pytest.mark.parametrize("workers", ["0", "2"])
def test_the_gate_at_the_base_loads_the_bases_modules_while_the_items_tests_run_its_own(tmp_path, capfd, monkeypatch, workers):
    """In one process, and (item M-R25) across two of pytest-xdist's workers: each is a process of its own that runs the tests,
    so each takes the base's modules from the hook too, with a marker of its own."""
    monkeypatch.setenv("JJCAD_GATE_WORKERS", workers)
    repo, base = scratch(tmp_path)
    j = bj.judgement(repo, "I1", bj.load_item(repo, "I1"))
    assert set(FAKE_MODULES) <= set(j.changed)
    assert bj.run_gate(repo, "I1", "full") == 0
    # item-check row 3 of M-R20: a judged run the gate means for one process stays one, whatever PYTEST_ADDOPTS asks
    out = capfd.readouterr().out
    assert "$ python -m pytest -p no:xdist " in out
    if workers == "2":
        assert "$ python -m pytest -p jjcad_gate_judged tests --ignore=tests/ui " in out and "2 headless test(s) across 2 workers" in out, out[-3000:]
    seen = marks(repo)
    plugins = {"gate_reach", "gate_durations", "idle_input", "memory_ceiling", "trace_diag", "gate_counts"}
    # each base version's hook ran (the count check's collection, the conftest's ceiling, each -p plugin), no item's hook
    assert {f"{name} plugin base" for name in plugins} <= seen, sorted(seen)
    assert not {line for line in seen if line.endswith("plugin item")}, sorted(seen)
    # while the item's tests of each module, in the same pytest run, ran the item's code
    assert {f"{name} test item" for name in (*plugins, "static_checks")} <= seen, sorted(seen)
    record = json.loads((repo / ".gate" / "records" / f"{j.gate_tree}.json").read_text(encoding="utf-8"))
    loaded = record["levels"]["full"]["judge"]["loaded"]
    assert {path: loaded.get(path) for path in FAKE_MODULES} == {path: bj.checker_ids(repo, base)[path] for path in FAKE_MODULES}
    # the quick gate runs the base's static checks; with both records the pass's gate refusal has nothing to say
    (repo / ".gate" / "marks.txt").unlink()
    assert bj.run_gate(repo, "I1", "quick") == 0
    assert "static_checks base" in marks(repo) and "static_checks item" not in marks(repo), sorted(marks(repo))
    assert bj.gate_refusal(repo, "I1", j) is None
    assert git(repo, "status", "--porcelain") == ""


@pytest.mark.parametrize("where", ["the pytest run", "the count check's collection"])
def test_a_level_whose_judged_process_did_not_load_the_bases_modules_fails_with_no_record(tmp_path, capfd, where):
    """item-check rows 2 and 4: the base's reach plugin cannot be loaded, so the start-up hook fails in each process the
    gate starts; the level fails in words and writes no record. With no counts file the count check starts no
    collection, so the pytest run's own marker is the one read."""
    broken = {
        "tools/gate_reach.py": MARK.format(who="base", up=1) + 'raise ImportError("the base reach plugin cannot load")\n' + FAKE_MODULES["tools/gate_reach.py"]
    }
    counts = "tests/rising_counts.txt"
    if where == "the pytest run":
        broken["tools/gate_counts.py"] = stubs("base")["tools/gate_counts.py"].replace('return "unit 2\\n"', "return None")
    repo, _base = scratch(tmp_path, broken, drop=(counts,) if where == "the pytest run" else ())
    if where == "the pytest run":  # the item's gate_counts too: no counts file here or at the base, nothing measured
        write(repo, {"tools/gate_counts.py": stubs("item")["tools/gate_counts.py"].replace('return "unit 2\\n"', "return None")})
        git(repo, "commit", "-q", "-am", "nothing to count")
    j = bj.judgement(repo, "I1", bj.load_item(repo, "I1"))
    assert bj.run_gate(repo, "I1", "full") == 1
    out = capfd.readouterr().out
    assert f"{where} did not load the base copy's gate modules: its start-up hook failed: ImportError" in out, out[-3000:]
    record = repo / ".gate" / "records" / f"{j.gate_tree}.json"
    assert not record.exists() or "full" not in json.loads(record.read_text(encoding="utf-8")).get("levels", {})


def test_a_judged_run_whose_worker_did_not_load_the_bases_modules_fails_the_level_in_words(tmp_path, capfd, monkeypatch):
    """Item M-R25 (S271 row 3): the base's reach plugin loads in the run's main process and not in a worker, whose hook then
    stops and leaves it the working tree's versions: every test passes, so only the worker's own marker shows it."""
    monkeypatch.setenv("JJCAD_GATE_WORKERS", "2")
    in_a_worker = "import sys\nif 'exec(eval(' in ' '.join(sys.orig_argv):\n    raise ImportError('the base reach plugin cannot load in a worker')\n"
    repo, _base = scratch(tmp_path, {"tools/gate_reach.py": MARK.format(who="base", up=1) + in_a_worker + FAKE_MODULES["tools/gate_reach.py"]})
    j = bj.judgement(repo, "I1", bj.load_item(repo, "I1"))
    assert bj.run_gate(repo, "I1", "full") == 1
    out = capfd.readouterr().out
    assert "2 passed" in out, out[-3000:]
    assert "worker gw0 of the pytest run did not load the base copy's gate modules: its start-up hook failed: ImportError" in out, out[-3000:]
    record = repo / ".gate" / "records" / f"{j.gate_tree}.json"
    assert not record.exists() or "full" not in json.loads(record.read_text(encoding="utf-8")).get("levels", {})


def test_each_worker_gets_the_hooks_settings_as_it_starts_and_nothing_else_does(tmp_path, monkeypatch):
    """The main process hands its settings to one worker after another, each with a marker of its own, and takes them out
    again after the last: a process a test starts later loads the item's code (item M-R20's rule)."""
    marker = tmp_path / "run.json"
    monkeypatch.setattr(gate_judged, "_SETTINGS", {"boot": "b", "root": "r", "repo": "p", "marker": str(marker)})
    monkeypatch.delenv(gate_judged.ENV_VAR, raising=False)
    gate_judged.pytest_xdist_setupnodes(None, [SimpleNamespace(id="gw0"), SimpleNamespace(id="gw1")])
    for worker in ("gw0", "gw1"):
        settings = json.loads(os.environ[gate_judged.ENV_VAR])
        assert settings == {"boot": "b", "root": "r", "repo": "p", "marker": str(tmp_path / f"run-{worker}.json")}
        gate_judged.pytest_xdist_newgateway(SimpleNamespace(id=worker))
    assert gate_judged.ENV_VAR not in os.environ
    gate_judged.pytest_xdist_newgateway(SimpleNamespace(id="gw2"))  # in a crashed worker's place
    assert gate_judged.ENV_VAR not in os.environ


def test_every_plugin_name_the_gate_uses_is_one_the_hook_loads():
    """item-check row 8: the marker names what the hook loaded under the names the gate's processes import; a `-p` name
    the gate or the count check used that the hook does not load would run the working tree's version unseen."""
    names = set(gate_judged.modules(ROOT))
    used = set()
    for rel in ("tools/gate.py", "tools/gate_counts.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        used |= {name for name in re.findall(r'"-p",\s*"([\w.]+)"', text) if not name.startswith("no:")}
    gate = (ROOT / "tools" / "gate.py").read_text(encoding="utf-8")
    used |= set(re.findall(r'^IDLE_PLUGIN = "([\w.]+)"', gate, re.MULTILINE))
    used |= {"tools.memory_ceiling", "tools.static_checks"}  # tests/conftest.py's import, STATIC_RUN's
    assert {"tools.gate_reach", "tools.gate_durations", "tools.gate_counts", "tools.idle_input", "trace_diag"} <= used
    assert used <= names, sorted(used - names)


def test_a_judged_process_whose_hook_did_not_run_fails_the_level_in_words(tmp_path):
    root = tmp_path / "copy"
    (root / "tools").mkdir(parents=True)
    marker = gate_judged.marker_path(root)
    env = gate_judged.env_for(root, tmp_path, {"PYTHONPATH": "elsewhere"}, marker)
    assert env["PYTHONPATH"].split(os.pathsep) == [str(root / gate_judged.BOOT_FOLDER), "elsewhere"]
    assert json.loads(env[gate_judged.ENV_VAR])["marker"] == str(marker)
    assert gate_judged.read_marker(marker) == ({}, "it wrote no marker: its start-up hook did not run")
    marker.write_text(json.dumps({"pid": 1, "error": "ImportError('x')"}), encoding="utf-8")
    assert "its start-up hook failed: ImportError('x')" in gate_judged.read_marker(marker)[1]


def test_the_base_modules_paths_into_the_copy_are_read_in_the_working_tree(tmp_path):
    root, repo = tmp_path / "copy", tmp_path / "repo"
    path = root / "tools" / "held.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "from pathlib import Path\nREPO = Path(__file__).resolve().parents[1]\nHERE = REPO / '.gate' / 'dwayne-here'\nRELATIVE = Path('.gate')\n"
        "def check(base, repo=REPO, *, baseline=REPO / 'tools' / 'b.json'):\n    return repo, baseline\n",
        encoding="utf-8",
    )
    module = gate_judged.load("held_under_test", path, root.resolve(), repo)
    assert (module.REPO, module.HERE, module.RELATIVE) == (repo, repo / ".gate" / "dwayne-here", Path(".gate"))
    assert module.check("b") == (repo, repo / "tools" / "b.json")
    assert Path(module.__file__).resolve() == path.resolve() and gate_judged.NO_REWRITE in module.__doc__


def test_no_test_imports_a_judged_module_by_its_package_name():
    """A test that imported one of them by the name the hook loads it under would test the base's version in a judged
    gate: each test loads a tool from its file under a name of its own (KB B14). tests/conftest.py's memory ceiling is
    the judging role itself."""
    judged = {name.split(".", 1)[1] for name in gate_judged.MODULES if name.startswith("tools.")} | {"trace_diag"}

    def is_judged(name: str) -> bool:
        return name in judged or name.startswith("gate_") or name == "gate"

    found = []
    for path in sorted((ROOT / "tests").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module == "tools":
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("tools."):
                names = [node.module.split(".", 1)[1]]
            elif isinstance(node, ast.ImportFrom) and node.module == "trace_diag":
                names = ["trace_diag"]
            elif isinstance(node, ast.Import):
                names = [a.name.split(".", 1)[1] for a in node.names if a.name.startswith("tools.")] + [a.name for a in node.names if a.name == "trace_diag"]
            elif (
                isinstance(node, ast.Call)
                and (getattr(node.func, "attr", "") == "import_module" or getattr(node.func, "id", "") == "__import__")
                and node.args
                and isinstance(node.args[0], ast.Constant)
            ):
                value = str(node.args[0].value)  # item-check row 15 (a): importlib's and the builtin's dynamic forms
                names = [value.split(".", 1)[1]] if value.startswith("tools.") else ["trace_diag"] if value == "trace_diag" else []
            found += [f"{rel}: tools.{n}" for n in names if is_judged(n) and not (rel == "tests/conftest.py" and n == "memory_ceiling")]
    assert not found, found
