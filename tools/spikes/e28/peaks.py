"""PP77's plugin: each test's end prints its jobs' peak memory and this process's own."""

import ctypes
from ctypes import wintypes
import pytest


class COUNTERS(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile")
    ]


def own():
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = wintypes.HANDLE
    c = COUNTERS()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.pagefile / 1e9, c.peak_pagefile / 1e9


@pytest.fixture(autouse=True)
def _peaks(request):
    yield
    session = request.node.funcargs.get("session")
    jobs = [(j.kind, round(j.peak / 1e9, 1)) for j in session.jobs.all()] if session is not None else []
    now, peak = own()
    print(f"\nPP77 peaks of {request.node.name[:40]}: jobs {jobs} GB; the app now {now:.1f} GB, at its peak {peak:.1f} GB")
