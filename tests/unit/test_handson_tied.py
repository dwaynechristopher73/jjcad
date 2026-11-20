"""Decision 364 (session PP22): a hands-on script that dies takes its app with it.

S134: the ``--all`` run's script process crashed (0xC0000005) and the app it had launched stayed open, holding the
script's output pipe, so the run looked like a hang for 3 h 53 min with a JJ CAD window on Dwayne's screen. The driver
now starts the app inside a Windows job object that ends every process in it when the script's own handle to the job
closes, which Windows does when the script's process ends in any way (``tools/handson/tied.py``).

The stand-in app is shaped like the real one (``.venv``'s python.exe is a launcher whose child owns the window: the
stand-in starts a child of its own). The made script launches it, then dies of an access violation, as S134's did. The
close's ``release`` ends what is left of an app, and only of one ``launch`` started; a launch that cannot be tied ends
the process it started and says so (the review of decision 364, majors 1 and 2).
"""

from __future__ import annotations

import ctypes
import importlib.util
import json
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="a job object is Windows' own (JJ CAD runs on Windows only)")

SYNCHRONIZE, PROCESS_TERMINATE, QUERY_LIMITED = 0x00100000, 0x0001, 0x1000

# The stand-in app: it starts a child (as .venv's launcher starts the interpreter that owns the window), writes both
# process ids, and waits far longer than the test.
STAND_IN = (
    "import json, subprocess, sys, time; "
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)']); "
    "open(sys.argv[1], 'w').write(json.dumps([__import__('os').getpid(), child.pid])); "
    "time.sleep(120)"
)

# The made script: it launches the stand-in through the driver's launch, writes the launched process's own id, waits
# until the test has the stand-in's processes held, then dies of an access violation with Windows' crash box off.
MADE_SCRIPT = """
import ctypes, sys, time
from pathlib import Path
sys.path.insert(0, {tools!r})
from handson import tied
pids, go = Path({pids!r}), Path({go!r})
proc = tied.launch([sys.executable, "-c", {stand_in!r}, str(pids)], cwd={repo!r})
Path({launched!r}).write_text(str([proc.pid]))
deadline = time.time() + 60
while not go.exists() and time.time() < deadline:
    time.sleep(0.05)
ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)  # no crash box: SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX
ctypes.c_int.from_address(0).value  # an access violation, as S134's crash was
"""


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel32


def _tied():
    """``tools/handson/tied.py`` loaded from its file (the hosted headless job has no pyautogui, so not the driver)."""
    spec = importlib.util.spec_from_file_location("handson_tied", REPO / "tools" / "handson" / "tied.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_ids(path: Path, alive, timeout: float = 60) -> list[int]:
    deadline = time.time() + timeout
    while time.time() < deadline and alive():
        try:
            return [int(pid) for pid in json.loads(path.read_text(encoding="utf-8"))]
        except (OSError, ValueError):
            time.sleep(0.05)
    return []


def _hold(kernel32, pids) -> dict[int, int]:
    """Each process opened and held, so no id can pass to another process before the check."""
    handles = {}
    for pid in pids:
        handle = kernel32.OpenProcess(SYNCHRONIZE | PROCESS_TERMINATE | QUERY_LIMITED, False, int(pid))
        assert handle, f"the stand-in app's process {pid} could not be opened (error {ctypes.get_last_error()})"
        handles[int(pid)] = handle
    return handles


def _end(kernel32, handles: dict[int, int]) -> None:
    for handle in handles.values():
        kernel32.TerminateProcess(handle, 1)  # a survivor of a failing run is ended, never left on the PC
        kernel32.CloseHandle(handle)


def test_a_script_that_dies_takes_the_app_it_launched_with_it(tmp_path):
    kernel32 = _kernel32()
    pids_file, go, launched = tmp_path / "pids.json", tmp_path / "go", tmp_path / "launched.json"
    script = tmp_path / "made_script.py"
    script.write_text(
        MADE_SCRIPT.format(tools=str(REPO / "tools"), pids=str(pids_file), go=str(go), stand_in=STAND_IN, repo=str(REPO), launched=str(launched)),
        encoding="utf-8",
    )
    # The script's output goes to a file: a pipe would be held open by an app left running (S134's hang).
    log = tmp_path / "made_script.log"
    with log.open("wb") as sink:
        made = subprocess.Popen([sys.executable, str(script)], cwd=str(REPO), stdout=sink, stderr=subprocess.STDOUT)
    handles: dict[int, int] = {}
    try:
        pids = _read_ids(pids_file, lambda: made.poll() is None)
        launcher = _read_ids(launched, lambda: made.poll() is None, timeout=10)
        if not pids or not launcher:
            if made.poll() is None:
                made.kill()
            made.wait(timeout=10)
            pytest.fail(
                f"the made script's stand-in app never wrote its process ids (the script's exit code {made.poll()}): {log.read_text(encoding='utf-8', errors='replace')[-1500:]}"
            )
        handles = _hold(kernel32, [*launcher, *pids])  # the launched process, its interpreter and the child it started
        go.write_text("die", encoding="utf-8")
        made.wait(timeout=60)
        output = log.read_text(encoding="utf-8", errors="replace")
        assert made.returncode == 0xC0000005, f"the made script did not die of an access violation (exit code {made.returncode}): {output[-1500:]}"
        left = [pid for pid, handle in handles.items() if kernel32.WaitForSingleObject(handle, 10_000) != 0]
        assert not left, (
            f"the script died (exit code 0x{made.returncode:08X}) and the app it launched was still running 10 s later "
            f"(processes {left} of {sorted(handles)}): the driver does not tie the app's life to its own"
        )
    finally:
        _end(kernel32, handles)
        if made.poll() is None:
            made.kill()
            made.wait(timeout=10)


def test_the_close_s_release_ends_what_is_left_of_the_app_and_only_of_one_launch_started(tmp_path):
    """The review of decision 364, major 1: ``App.close`` releases the app's job, which ends any of its processes
    still running (an interpreter whose launcher has gone, a STEP worker); a process ``launch`` did not start is left."""
    kernel32, tied = _kernel32(), _tied()
    tied_ids, plain_ids = tmp_path / "tied.json", tmp_path / "plain.json"
    proc = tied.launch([sys.executable, "-c", STAND_IN, str(tied_ids)], cwd=str(REPO))
    plain = subprocess.Popen([sys.executable, "-c", STAND_IN, str(plain_ids)], cwd=str(REPO))
    handles: dict[int, int] = {}
    others: dict[int, int] = {}
    try:
        pids = _read_ids(tied_ids, lambda: proc.poll() is None)
        assert pids, "the tied stand-in never wrote its process ids"
        handles = _hold(kernel32, [proc.pid, *pids])
        plain_pids = _read_ids(plain_ids, lambda: plain.poll() is None)
        assert plain_pids, "the plain stand-in never wrote its process ids"
        others = _hold(kernel32, [plain.pid, *plain_pids])
        tied.release(plain)  # not launched through launch: nothing of it is ended
        tied.release(proc)
        left = [pid for pid, handle in handles.items() if kernel32.WaitForSingleObject(handle, 10_000) != 0]
        assert not left, f"the app's job was released and its processes {left} of {sorted(handles)} were still running 10 s later"
        ended = [pid for pid, handle in others.items() if kernel32.WaitForSingleObject(handle, 0) == 0]
        assert not ended, f"release ended processes {ended} of a process launch did not start"
        assert proc.pid not in tied._JOBS, "the released job is still held"
    finally:
        _end(kernel32, {**handles, **others})
        for started in (proc, plain):
            if started.poll() is None:
                started.kill()
            started.wait(timeout=10)


class _Refusing:
    """kernel32 with one call made to fail, the rest as Windows answers them."""

    def __init__(self, real, name: str, answer) -> None:
        self._real, self._name, self._answer = real, name, answer

    def __getattr__(self, name: str):
        return (lambda *args: self._answer) if name == self._name else getattr(self._real, name)


@pytest.mark.parametrize(("call", "answer"), [("AssignProcessToJobObject", 0), ("OpenProcess", None)])
def test_a_launch_that_cannot_be_tied_ends_the_process_it_started_and_says_so(tmp_path, monkeypatch, call, answer):
    """The review of decision 364, major 2: a process that cannot join its job is never left running, suspended or
    untied; the launch raises its sentence and holds no job for it."""
    tied = _tied()
    real = tied._kernel32
    monkeypatch.setattr(tied, "_kernel32", lambda: _Refusing(real(), call, answer))
    started: list[subprocess.Popen] = []
    popen = tied.subprocess.Popen

    def keep(*args, **kwargs):
        started.append(popen(*args, **kwargs))
        return started[-1]

    monkeypatch.setattr(tied.subprocess, "Popen", keep)
    ran = tmp_path / "ran.txt"
    try:
        with pytest.raises(RuntimeError, match=r"^The app could not be started with its life tied to the script's, so it was ended: "):
            tied.launch([sys.executable, "-c", f"open({str(ran)!r}, 'w').write('ran')"], cwd=str(REPO))
        assert len(started) == 1, started
        assert started[0].poll() is not None, f"the process {started[0].pid} that could not be tied is still running"
        time.sleep(0.5)
        assert not ran.exists(), "the process that could not be tied ran"
        assert started[0].pid not in tied._JOBS, "a job is held for a process that could not be tied"
    finally:
        for proc in started:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
