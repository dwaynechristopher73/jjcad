"""Decision 364 (session PP22): a hands-on script that dies takes its app with it.

S134: the ``--all`` run's script process crashed (0xC0000005) and the app it had launched stayed open, holding the
script's output pipe, so the run looked like a hang for 3 h 53 min with a JJ CAD window on Dwayne's screen. The driver
now starts the app inside a Windows job object that ends every process in it when the script's own handle to the job
closes, which Windows does when the script's process ends in any way (``tools/handson/tied.py``).

The made script below launches a stand-in app shaped like the real one (``.venv``'s python.exe is a launcher whose
child owns the window: the stand-in starts a child of its own), then dies of an access violation, as S134's did.
"""

from __future__ import annotations

import ctypes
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

# The made script: it launches the stand-in through the driver's launch, waits until the test has the stand-in's
# processes held, then dies of an access violation with Windows' crash box switched off.
MADE_SCRIPT = """
import ctypes, sys, time
from pathlib import Path
sys.path.insert(0, {tools!r})
from handson import tied
pids, go = Path({pids!r}), Path({go!r})
tied.launch([sys.executable, "-c", {stand_in!r}, str(pids)], cwd={repo!r})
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


def test_a_script_that_dies_takes_the_app_it_launched_with_it(tmp_path):
    kernel32 = _kernel32()
    pids_file, go = tmp_path / "pids.json", tmp_path / "go"
    script = tmp_path / "made_script.py"
    script.write_text(
        MADE_SCRIPT.format(tools=str(REPO / "tools"), pids=str(pids_file), go=str(go), stand_in=STAND_IN, repo=str(REPO)),
        encoding="utf-8",
    )
    # The script's output goes to a file: a pipe would be held open by an app left running (S134's hang).
    log = tmp_path / "made_script.log"
    with log.open("wb") as sink:
        made = subprocess.Popen([sys.executable, str(script)], cwd=str(REPO), stdout=sink, stderr=subprocess.STDOUT)
    handles: dict[int, int] = {}
    try:
        deadline = time.time() + 60
        while time.time() < deadline and made.poll() is None:
            try:
                pids = json.loads(pids_file.read_text(encoding="utf-8"))
                break
            except (OSError, ValueError):
                time.sleep(0.05)
        else:
            if made.poll() is None:
                made.kill()
            made.wait(timeout=10)
            pytest.fail(
                f"the made script's stand-in app never wrote its process ids (the script's exit code {made.poll()}): {log.read_text(encoding='utf-8', errors='replace')[-1500:]}"
            )
        for pid in pids:  # held open, no id can pass to another process before the check
            handle = kernel32.OpenProcess(SYNCHRONIZE | PROCESS_TERMINATE | QUERY_LIMITED, False, int(pid))
            assert handle, f"the stand-in app's process {pid} could not be opened (error {ctypes.get_last_error()})"
            handles[int(pid)] = handle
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
        for handle in handles.values():
            kernel32.TerminateProcess(handle, 1)  # a survivor of a failing run is ended, never left on the PC
            kernel32.CloseHandle(handle)
        if made.poll() is None:
            made.kill()
            made.wait(timeout=10)
