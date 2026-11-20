"""The app's life tied to the hands-on script's own (decision 364, session PP22).

S134: a hands-on script crashed and the app it had launched stayed open, holding the script's output pipe, so the run
looked like a hang for hours with a JJ CAD window on Dwayne's screen. ``launch`` starts a process inside a Windows job
object set to end every process in it when the job's last handle closes (``JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE``). The
script holds that handle, and Windows closes it when the script's process ends in any way, a crash included, so the app
and every process it started (``.venv``'s python.exe is a launcher whose child owns the window; a STEP worker below it)
end with the script.

The process is started suspended and joins the job before it runs a single instruction, so no child it starts can
escape the job (a child joins its parent's job when it is created). The job's handle is not inherited by any child, so
no process of the app keeps the job alive. ``release`` closes the handle once the app is closed, which ends any process
of the app still running. This module imports nothing but the standard library: the hosted headless job, which has no
pyautogui, imports it in its test.
"""

from __future__ import annotations

import ctypes
import subprocess
import sys
from ctypes import wintypes

CREATE_SUSPENDED = 0x00000004
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS = 9
TH32CS_SNAPTHREAD = 0x00000004
THREAD_SUSPEND_RESUME = 0x0002
PROCESS_SET_QUOTA, PROCESS_TERMINATE = 0x0100, 0x0001
INVALID_HANDLE = wintypes.HANDLE(-1).value

_JOBS: dict[int, int] = {}  # the launched process's id -> its job's handle, held for the script's life


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
        ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _BasicLimits),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _ThreadEntry(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ThreadID", wintypes.DWORD),
        ("th32OwnerProcessID", wintypes.DWORD),
        ("tpBasePri", wintypes.LONG),
        ("tpDeltaPri", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
    ]


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Thread32First.argtypes = kernel32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ThreadEntry)]
    kernel32.Thread32First.restype = kernel32.Thread32Next.restype = wintypes.BOOL
    kernel32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenThread.restype = wintypes.HANDLE
    kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
    kernel32.ResumeThread.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    return kernel32


def _job(kernel32) -> int:
    """A new job object that ends its processes when its last handle closes; its handle is not inheritable."""
    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise OSError(f"Windows made no job object (error {ctypes.get_last_error()})")
    limits = _ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel32.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS, ctypes.byref(limits), ctypes.sizeof(limits)):
        error = ctypes.get_last_error()
        kernel32.CloseHandle(job)
        raise OSError(f"Windows refused the job object's end-on-close limit (error {error})")
    return job


def _resume(kernel32, pid: int) -> int:
    """Resume every thread of a process started suspended (one, its first); the count resumed."""
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if not snapshot or snapshot == INVALID_HANDLE:
        raise OSError(f"Windows gave no list of the running threads (error {ctypes.get_last_error()})")
    resumed = 0
    try:
        entry = _ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        more = kernel32.Thread32First(snapshot, ctypes.byref(entry))
        while more:
            if entry.th32OwnerProcessID == pid:
                thread = kernel32.OpenThread(THREAD_SUSPEND_RESUME, False, entry.th32ThreadID)
                if not thread:
                    raise OSError(f"the thread {entry.th32ThreadID} of process {pid} could not be opened (error {ctypes.get_last_error()})")
                try:
                    if kernel32.ResumeThread(thread) == 0xFFFFFFFF:
                        raise OSError(f"the thread {entry.th32ThreadID} of process {pid} could not be resumed (error {ctypes.get_last_error()})")
                    resumed += 1
                finally:
                    kernel32.CloseHandle(thread)
            more = kernel32.Thread32Next(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return resumed


def launch(command: list[str], cwd: str | None = None, env: dict | None = None) -> subprocess.Popen:
    """Start ``command`` with its life tied to this process's (the module's docstring): suspended, joined to a job
    that ends it and every process it starts when this process ends, then resumed. When any of that fails, the process
    is ended and the failure raised in a sentence: an app not tied is never left to run."""
    if sys.platform != "win32":
        return subprocess.Popen(command, cwd=cwd, env=env)
    kernel32 = _kernel32()
    job = _job(kernel32)
    try:
        proc = subprocess.Popen(command, cwd=cwd, env=env, creationflags=CREATE_SUSPENDED)
    except BaseException:
        kernel32.CloseHandle(job)
        raise
    try:
        handle = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, proc.pid)  # Popen holds the id
        if not handle:
            raise OSError(f"the process {proc.pid} could not be opened to join its job (error {ctypes.get_last_error()})")
        try:
            if not kernel32.AssignProcessToJobObject(job, handle):
                raise OSError(f"the process {proc.pid} could not join its job (error {ctypes.get_last_error()})")
        finally:
            kernel32.CloseHandle(handle)
        if _resume(kernel32, proc.pid) < 1:
            raise OSError(f"the process {proc.pid} had no thread to resume")
    except BaseException as exc:
        kernel32.CloseHandle(job)  # ends the process if it joined the job
        proc.kill()
        said = "so it was ended"
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:  # the sentence still goes up, saying what is left
            said = f"and its process {proc.pid} did not end within 10 s: end it in Task Manager"
        raise RuntimeError(f"The app could not be started with its life tied to the script's, {said}: {exc}") from exc
    _JOBS[proc.pid] = job
    return proc


def release(proc: subprocess.Popen) -> None:
    """Close the job of a process ``launch`` started, once the app is closed: any of its processes still running end
    with it. A process ``launch`` did not start, or one already released, is left as it is."""
    job = _JOBS.pop(proc.pid, None)
    if job is not None:
        _kernel32().CloseHandle(job)
