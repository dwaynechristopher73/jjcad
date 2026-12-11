"""The desktop lock and the run lock (chunk 6 item B5), headless: ``tools/desktop_lock.py`` makes a second holder
wait, naming the first, then give up with a plain message; a process the holder starts runs inside its lock; a
holder that dies leaves no stale lock; ``tools/hooks/edit_guard.py`` blocks an edit to the worktree while a live
gate run holds ``.gate/run.lock`` and ignores a dead one. Each lock here has its own mutex name and record, so a
real holder of the desktop (the gate run this test may be part of) is never touched."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"


def load(name: str, path: Path):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


desktop_lock = load("desktop_lock", TOOLS / "desktop_lock.py")
edit_guard = load("edit_guard", TOOLS / "hooks" / "edit_guard.py")
HOLDER_ENV = desktop_lock.HOLDER_ENV

SECOND = """import pathlib, sys, time
sys.path.insert(0, {tools!r})
from desktop_lock import DesktopLock, DesktopLockTimeout
lock = DesktopLock({purpose!r}, timeout={timeout}, name={name!r}, info=pathlib.Path({info!r}), poll=0.2, announce_every=0.5)
start = time.monotonic()
try:
    state = lock.acquire()
except DesktopLockTimeout as exc:
    print(f"TIMEOUT after {{time.monotonic() - start:.1f}} s: {{exc}}", flush=True)
    sys.exit(3)
print(f"STATE {{state}} after {{time.monotonic() - start:.1f}} s", flush=True)
if {crash}:
    import os
    os._exit(1)
lock.release()
"""


@pytest.fixture
def lock_args(tmp_path, monkeypatch):
    monkeypatch.delenv(HOLDER_ENV, raising=False)
    return {"name": f"Local\\JJCAD_TEST_{uuid.uuid4().hex}", "info": tmp_path / "desktop_lock.json"}


def another_process(lock_args, timeout=2.0, holder=None, purpose="a second holder", crash=False):
    env = {k: v for k, v in os.environ.items() if k != HOLDER_ENV}
    if holder:
        env[HOLDER_ENV] = holder
    code = SECOND.format(tools=str(TOOLS), purpose=purpose, timeout=timeout, name=lock_args["name"], info=str(lock_args["info"]), crash=crash)
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60)


def seconds(text: str, word: str) -> float:
    return float(re.search(rf"{word}\b[^\n]*? after ([\d.]+) s", text).group(1))


@pytest.mark.timing
def test_a_second_process_waits_naming_the_holder_then_gives_up_with_a_plain_message(lock_args):
    with desktop_lock.DesktopLock("the first holder", **lock_args) as first:
        assert first.state == "acquired"
        proc = another_process(lock_args, timeout=2.0)
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert f"The desktop is held by pid {os.getpid()} (the first holder, since" in proc.stderr, proc.stderr
    assert seconds(proc.stdout, "TIMEOUT") >= 1.9
    assert "a second holder waited 2 s for it and gave up" in proc.stdout, proc.stdout
    proc = another_process(lock_args, timeout=2.0)
    assert "STATE acquired" in proc.stdout and seconds(proc.stdout, "STATE") < 1.0, "the lock was not free once the first holder let go"


@pytest.mark.timing
def test_a_process_the_holder_starts_runs_inside_its_lock_without_waiting(lock_args):
    with desktop_lock.DesktopLock("gate.py full", **lock_args):
        proc = another_process(lock_args, timeout=5.0, holder=os.environ[HOLDER_ENV], purpose="its pytest run")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "STATE inherited" in proc.stdout and seconds(proc.stdout, "STATE") < 1.0, proc.stdout


@pytest.mark.timing
def test_a_holder_that_dies_leaves_no_stale_lock_and_its_record_is_ignored(lock_args):
    crashed = another_process(lock_args, timeout=2.0, purpose="a run that crashes", crash=True)
    assert "STATE acquired" in crashed.stdout and crashed.returncode == 1
    record = json.loads(lock_args["info"].read_text(encoding="utf-8"))
    assert not desktop_lock.pid_alive(record["pid"])
    proc = another_process(lock_args, timeout=2.0, holder=f"{record['pid']}|{lock_args['name']}")
    assert "STATE acquired" in proc.stdout and seconds(proc.stdout, "STATE") < 1.0, proc.stdout + proc.stderr


@pytest.mark.timing
def test_a_shell_holds_the_desktop_with_hold_until_release(lock_args):
    """An explore pass runs from a shell, not one process (chunk 6 item T4): ``desktop_lock.py hold`` takes the lock
    in a background process and prints its pid, a second holder waits meanwhile, and ``release`` makes it let go and
    exit, after which the lock is free at once."""
    env = held_env(lock_args)
    holder = subprocess.Popen([sys.executable, str(TOOLS / "desktop_lock.py"), "hold", "explore", "pass"], stdout=subprocess.PIPE, text=True, env=env)
    try:
        first = holder.stdout.readline()
        held = re.fullmatch(r"The desktop is held by pid (\d+) \(explore pass\); release it with: python tools/desktop_lock.py release\n", first)
        assert held, first  # the pid is the interpreter's own (the venv's python.exe is a launcher, so not holder.pid)
        waiting = another_process(lock_args, timeout=1.0)
        assert waiting.returncode == 3 and f"pid {held.group(1)} (explore pass, since" in waiting.stderr, waiting.stdout + waiting.stderr
        released = subprocess.run([sys.executable, str(TOOLS / "desktop_lock.py"), "release"], capture_output=True, text=True, env=env, timeout=30)
        assert f"Release asked of pid {held.group(1)} (explore pass" in released.stdout, released.stdout + released.stderr
        assert holder.wait(timeout=5) == 0
        assert "The desktop is released." in holder.stdout.read()
    finally:
        if holder.poll() is None:
            holder.kill()
    proc = another_process(lock_args, timeout=2.0)
    assert "STATE acquired" in proc.stdout and seconds(proc.stdout, "STATE") < 1.0, proc.stdout + proc.stderr
    assert "Nothing holds the desktop" in subprocess.run([sys.executable, str(TOOLS / "desktop_lock.py"), "release"], capture_output=True, text=True, env=env, timeout=30).stdout


def held_env(lock_args, **extra) -> dict:
    """A child's environment pointed at this test's lock, waiting at most a second."""
    env = {k: v for k, v in os.environ.items() if k != HOLDER_ENV}
    env.update({desktop_lock.NAME_ENV: lock_args["name"], desktop_lock.INFO_ENV: str(lock_args["info"]), desktop_lock.TIMEOUT_ENV: "1"}, **extra)
    return env


def pytest_child(tmp_path, env, *args):
    """A pytest run of its own, with its own temporary folder (the shared ``.pytest_tmp`` holds this run's)."""
    command = [sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider", f"--basetemp={tmp_path / 'child'}"]
    return subprocess.run(command, cwd=REPO, capture_output=True, text=True, env=env, timeout=180)


def test_a_pytest_run_that_collects_a_ui_test_waits_for_the_desktop_unless_its_parent_holds_it(lock_args, tmp_path):
    with desktop_lock.DesktopLock("a hands-on check", **lock_args):
        waited = pytest_child(tmp_path, held_env(lock_args), "tests/ui/test_launch.py", "--setup-plan")
        inside = pytest_child(tmp_path, held_env(lock_args, **{HOLDER_ENV: os.environ[HOLDER_ENV]}), "tests/ui/test_launch.py", "--setup-plan")
        headless = pytest_child(tmp_path, held_env(lock_args), "tests/unit/test_units.py")
    assert waited.returncode == 3, waited.stdout + waited.stderr
    assert f"The desktop is held by pid {os.getpid()} (a hands-on check" in waited.stdout + waited.stderr
    assert inside.returncode == 0, inside.stdout + inside.stderr
    assert headless.returncode == 0 and "passed" in headless.stdout, headless.stdout + headless.stderr


# A made repository whose conftest gives its hooks to this working tree's tests/desktop_run.py, as tests/conftest.py does
# (a gate at an item's base runs the base's conftest, so the item's module is tested through this one: decision 560 (f)).
DESKTOP_CONFTEST = """import pytest
from tests import desktop_run


def pytest_collection_finish(session):
    desktop_run.collected(session, lambda path: path.parent.name == "ui")


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_node_collection_finished(node, ids):
    desktop_run.collected_by_worker(ids)


def pytest_unconfigure(config):
    desktop_run.release()
"""


def test_a_ui_test_across_workers_ends_the_run_in_words_and_headless_ones_run_beside_a_held_desktop(lock_args, tmp_path):
    """Item M-R25: UI tests run one at a time until stage C1. With the desktop held elsewhere, two workers that collected a UI
    test neither wait for it nor run anything; headless tests across workers take no lock; a UI test in one process
    still waits."""
    root = tmp_path / "made"
    for rel, text in {
        "pytest.ini": "[pytest]\n",
        "tests/__init__.py": "",
        "tests/conftest.py": DESKTOP_CONFTEST,
        "tests/desktop_run.py": (REPO / "tests" / "desktop_run.py").read_text(encoding="utf-8"),
        "tools/desktop_lock.py": (TOOLS / "desktop_lock.py").read_text(encoding="utf-8"),
        "tests/ui/test_shown.py": "def test_shown():\n    assert True\n",
        "tests/unit/test_plain.py": "def test_plain():\n    assert True\n\n\ndef test_other():\n    assert True\n",
    }.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")

    def run(*args: str) -> subprocess.CompletedProcess:
        command = [sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider", f"--basetemp={tmp_path / 'child'}"]
        return subprocess.run(command, cwd=root, capture_output=True, text=True, env=held_env(lock_args), timeout=180)

    with desktop_lock.DesktopLock("a hands-on check", **lock_args):
        across = run("tests", "-n", "2")
        headless = run("tests/unit", "-n", "2")
        alone = run("tests/ui")
    out = across.stdout + across.stderr
    assert across.returncode == 3 and "1 UI test(s) in a run across workers" in out and "without -n" in out, out
    assert "The desktop is held by" not in out and "passed" not in out, out
    assert headless.returncode == 0 and "2 passed" in headless.stdout, headless.stdout + headless.stderr
    assert alone.returncode == 3 and "The desktop is held by" in alone.stdout + alone.stderr, alone.stdout + alone.stderr
    free = run("tests/ui")
    assert free.returncode == 0 and "1 passed" in free.stdout, free.stdout + free.stderr


def test_a_worker_that_collected_a_ui_test_never_asks_for_the_desktop(lock_args, monkeypatch):
    """Item M-R25: with the desktop free a worker would take it, and the others wait on that one for half an hour; the run's
    own process, which runs UI tests one at a time, takes it as before."""
    monkeypatch.setenv(desktop_lock.NAME_ENV, lock_args["name"])
    monkeypatch.setenv(desktop_lock.INFO_ENV, str(lock_args["info"]))
    run = load("desktop_run_under_test", REPO / "tests" / "desktop_run.py")
    option = SimpleNamespace(collectonly=False)
    for config, held in ((SimpleNamespace(option=option, workerinput={"workerid": "gw0"}), 0), (SimpleNamespace(option=option), 1)):
        run.collected(SimpleNamespace(items=[SimpleNamespace(path=Path("tests/ui/test_x.py"))], config=config), lambda path: True)
        assert len(run._held) == held and lock_args["info"].exists() == bool(held), config
        run.release()
    assert not run._held and not lock_args["info"].exists()


def test_the_hands_on_check_waits_for_the_desktop(lock_args):
    with desktop_lock.DesktopLock("a full gate run", **lock_args):
        proc = subprocess.run([sys.executable, str(TOOLS / "handson_check.py"), "--help"], cwd=REPO, capture_output=True, text=True, env=held_env(lock_args), timeout=60)
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert f"The desktop is held by pid {os.getpid()} (a full gate run" in proc.stderr and "gave up" in proc.stderr, proc.stderr


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def worktree(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "a.py").write_text("A = 1\n", encoding="utf-8")
    (repo / ".gitignore").write_text(".gate/\n", encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "start")
    (repo / ".gate").mkdir()
    return repo


def run_lock(repo: Path, pid: int) -> None:
    (repo / ".gate" / "run.lock").write_text(json.dumps({"pid": pid, "level": "full", "start": "2026-10-29T10:00:00"}), encoding="utf-8")


def edit_of(path: Path) -> dict:
    return {"tool_name": "Edit", "tool_input": {"file_path": str(path)}}


def test_the_edit_guard_blocks_an_edit_to_the_worktree_while_a_live_gate_run_holds_the_run_lock(worktree, tmp_path):
    run_lock(worktree, os.getpid())
    message = edit_guard.decide(edit_of(worktree / "a.py"), worktree)
    assert message and "full" in message and f"pid {os.getpid()}" in message and "a.py" in message, message
    assert edit_guard.decide(edit_of(worktree / "new_module.py"), worktree), "a new file the gate's tree takes was let through"
    assert edit_guard.decide(edit_of(worktree / ".gate" / "notes.json"), worktree) is None, "an ignored file was blocked"
    assert edit_guard.decide(edit_of(tmp_path / "outside.txt"), worktree) is None, "a file outside the worktree was blocked"


def test_the_edit_guard_ignores_a_run_lock_whose_pid_is_dead(worktree):
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    run_lock(worktree, gone.pid)
    assert edit_guard.decide(edit_of(worktree / "a.py"), worktree) is None
    (worktree / ".gate" / "run.lock").unlink()
    assert edit_guard.decide(edit_of(worktree / "a.py"), worktree) is None
