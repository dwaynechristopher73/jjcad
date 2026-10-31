"""The desktop lock: one holder at a time for anything that shows windows on the desktop (chunk 6 item B5).

A Windows named mutex, ``Local\\JJCAD_DESKTOP``, held by a pytest run that collects a ``tests/ui`` test
(``tests/conftest.py``), by ``tools/gate.py full`` and ``screen``, by every hands-on script
(``tools/handson_check.py``) and by an explore pass. A second holder waits, printing who holds it (pid, purpose and
start time, from a small JSON file beside it), up to a timeout, then fails with a plain message. The mutex dies
with its process, so a crash leaves no stale lock. A process started by the holder (the pytest run ``gate.py full``
starts) runs inside its parent's lock instead of waiting on it: the holder names itself and the lock in
``JJCAD_DESKTOP_LOCK_HOLDER``, which its children inherit, and a child whose named holder is alive and is the one
the JSON file records takes no lock of its own. On a platform other than Windows the lock does nothing.

    python tools/desktop_lock.py                      who holds the desktop now
    python tools/desktop_lock.py hold "explore pass"  hold the desktop from a shell, in the background, until released
    python tools/desktop_lock.py release              release a held desktop (the holder exits)

``hold`` is for an explore pass, which runs from a shell and not from one process (chunk 6 item T4): the holder takes
the lock, prints its pid and waits; ``release`` writes a release file beside the lock's record and the holder lets go
and exits (so does ending the holder's process). The hold uses the same mutex, so ``gate.py full`` and the hands-on
scripts wait for the pass as they wait for each other.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

NAME = "Local\\JJCAD_DESKTOP"
HOLDER_ENV = "JJCAD_DESKTOP_LOCK_HOLDER"
TIMEOUT_ENV = "JJCAD_DESKTOP_LOCK_TIMEOUT"
NAME_ENV = "JJCAD_DESKTOP_LOCK_NAME"  # a test's own mutex and record, so it never touches the real holder
INFO_ENV = "JJCAD_DESKTOP_LOCK_INFO"
DEFAULT_TIMEOUT = 1800.0
_WAIT_OBJECT_0, _WAIT_ABANDONED, _WAIT_TIMEOUT = 0x0, 0x80, 0x102
_STILL_ACTIVE = 259


class DesktopLockTimeout(RuntimeError):
    """The desktop stayed held for the whole timeout."""


def default_info_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "JJCAD" / "desktop_lock.json"


def pid_alive(pid: int) -> bool:
    """Whether a process with this id is running (Windows: it opens and has not exited)."""
    if pid <= 0:
        return False
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ctypes.get_last_error() == 5  # access denied: it exists
    try:
        code = wintypes.DWORD()
        return bool(kernel32.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == _STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def read_info(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def describe(info: dict) -> str:
    if not info:
        return "another process (no record of who)"
    return f"pid {info.get('pid')} ({info.get('purpose', '?')}, since {info.get('since', '?')})"


class DesktopLock:
    """``with DesktopLock("gate.py full"):`` holds the desktop for the block. ``state`` says how it was got:
    ``"acquired"``, ``"inherited"`` (inside the parent's lock) or ``"no-op"`` (not Windows)."""

    def __init__(self, purpose: str, timeout: float | None = None, name: str | None = None, info: Path | None = None, out=None, poll: float = 1.0, announce_every: float = 60.0):
        self.purpose = purpose
        self.timeout = float(os.environ.get(TIMEOUT_ENV, DEFAULT_TIMEOUT)) if timeout is None else timeout
        self.name = name or os.environ.get(NAME_ENV) or NAME
        self.info = info or (Path(os.environ[INFO_ENV]) if os.environ.get(INFO_ENV) else default_info_path())
        self.out = out or sys.stderr
        self.poll = poll
        self.announce_every = announce_every
        self.state = "free"
        self._handle = None
        self._previous_env: str | None = None

    def inside_parents_lock(self) -> bool:
        """Whether this process runs inside a lock its parent holds: the inherited variable names this lock and a
        live pid, and the lock's record names the same pid."""
        value = os.environ.get(HOLDER_ENV, "")
        pid, _, name = value.partition("|")
        if name != self.name or not pid.isdigit():
            return False
        return read_info(self.info).get("pid") == int(pid) and pid_alive(int(pid))

    def acquire(self) -> str:
        if sys.platform != "win32":
            self.state = "no-op"
            return self.state
        if self.inside_parents_lock():
            self.state = "inherited"
            return self.state
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.ReleaseMutex.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel32.CreateMutexW(None, False, self.name)
        if not handle:
            raise OSError(ctypes.get_last_error(), f"cannot open the desktop lock {self.name}")
        start = time.monotonic()
        announced = None
        while True:
            result = kernel32.WaitForSingleObject(handle, int(self.poll * 1000))
            if result in (_WAIT_OBJECT_0, _WAIT_ABANDONED):
                break
            if result != _WAIT_TIMEOUT:
                kernel32.CloseHandle(handle)
                raise OSError(ctypes.get_last_error(), f"waiting for the desktop lock {self.name} failed")
            waited = time.monotonic() - start
            holder = describe(read_info(self.info))
            if waited >= self.timeout:
                kernel32.CloseHandle(handle)
                raise DesktopLockTimeout(f"The desktop is held by {holder}; {self.purpose} waited {waited:.0f} s for it and gave up. Let that run finish, or end it, then start this again.")
            if announced is None or waited - announced >= self.announce_every:
                print(f"The desktop is held by {holder}: {self.purpose} waits for it (up to {self.timeout:.0f} s).", file=self.out, flush=True)
                announced = waited
        self._kernel32, self._handle = kernel32, handle
        self.info.parent.mkdir(parents=True, exist_ok=True)
        self.info.write_text(json.dumps({"pid": os.getpid(), "purpose": self.purpose, "since": datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
        self._previous_env = os.environ.get(HOLDER_ENV)
        os.environ[HOLDER_ENV] = f"{os.getpid()}|{self.name}"
        self.state = "acquired"
        return self.state

    def release(self) -> None:
        if self.state != "acquired":
            self.state = "free"
            return
        if read_info(self.info).get("pid") == os.getpid():
            try:
                self.info.unlink()
            except OSError:
                pass
        if self._previous_env is None:
            os.environ.pop(HOLDER_ENV, None)
        else:
            os.environ[HOLDER_ENV] = self._previous_env
        self._kernel32.ReleaseMutex(self._handle)
        self._kernel32.CloseHandle(self._handle)
        self._handle = None
        self.state = "free"

    def __enter__(self) -> "DesktopLock":
        self.acquire()
        return self

    def __exit__(self, *exc) -> None:
        self.release()


def info_path() -> Path:
    return Path(os.environ[INFO_ENV]) if os.environ.get(INFO_ENV) else default_info_path()


def release_path(info: Path) -> Path:
    """The file ``release`` writes beside the lock's record for ``hold`` to see."""
    return info.with_suffix(".release")


def hold(purpose: str, poll: float = 0.2, out=None) -> int:
    """Take the desktop and keep it until the release file appears (``release``) or this process ends."""
    out = out or sys.stdout
    lock = DesktopLock(purpose)
    release = release_path(lock.info)
    release.unlink(missing_ok=True)
    lock.acquire()
    print(f"The desktop is held by pid {os.getpid()} ({purpose}); release it with: python tools/desktop_lock.py release", file=out, flush=True)
    try:
        while not release.exists():
            time.sleep(poll)
        release.unlink(missing_ok=True)
    finally:
        lock.release()
    print("The desktop is released.", file=out, flush=True)
    return 0


def release(out=None) -> int:
    """Ask a live ``hold`` to let go; nothing to do when no live holder is recorded."""
    out = out or sys.stdout
    info = info_path()
    record = read_info(info)
    if not (record and pid_alive(int(record.get("pid", 0)))):
        print("Nothing holds the desktop (no live holder recorded).", file=out)
        return 0
    release_path(info).write_text(str(record["pid"]), encoding="utf-8")
    print(f"Release asked of {describe(record)}.", file=out)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] == "hold":
        return hold(" ".join(args[1:]) or "a hold from the shell")
    if args and args[0] == "release":
        return release()
    info = read_info(info_path())
    if info and pid_alive(int(info.get("pid", 0))):
        print(f"The desktop is held by {describe(info)}.")
    else:
        print("Nothing holds the desktop (no live holder recorded).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
