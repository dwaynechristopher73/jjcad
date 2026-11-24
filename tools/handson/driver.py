"""Driver for the automated hands-on checks: launching the real app with the
rectangle probe on, OS-level input through pyautogui, Windows OCR, pixel
helpers, the step results and the report. One module of steps per chunk
(``chunk5.py`` for Phase 1, ``p2c1.py`` for Phase 2 chunk 1, ...) uses
these; ``tools/handson_check.py`` is the launcher.

Every verdict is judged from what is on the screen: screenshot pixels (colours
at known places, silhouettes), the text of Qt controls as UI Automation reports
it (``uia.py``, read only; chunk 6 item T3) and OCR only for text painted on the
canvas; every view is also compared with its hands-on golden (``views.py``).
The probe file written by the app (``JJCAD_HANDSON_RECTS``) only says where to
click and what to crop.
pyautogui's fail-safe stays on: the mouse in the top-left corner aborts.
A run starts only once 5 minutes pass with no mouse or keyboard input and pauses
the same way for ``.gate/dwayne-here`` or input from outside it (decision 215's
idle-input check, ``tools/idle_input.py``).
"""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pyautogui
from PIL import Image, ImageChops

import idle_input  # tools/idle_input.py: tools/ is on the path, as for the handson package
from handson import report, state_file, tied

REPO = Path(__file__).resolve().parents[2]  # tools/handson/driver.py -> the repo root
OUT_ROOT = REPO / "handson_out"
VIEWS: dict[str, dict[str, dict]] = {}  # chunk -> view -> its comparison with its hands-on golden (Run.compare_view)
NOT_COMPARED: dict[str, dict[str, str]] = {}  # chunk -> view -> why no golden can hold it (a native file dialog), listed in the report
ALL_CHUNKS = ("p2c1", "p2c2", "p2c3", "p2c4", "p2c5", "p2c6", "p2c6b", "p25c1")
TWO_BOXES = REPO / "tests" / "data" / "two_boxes.step"
DEFAULT_BIG = Path(r"C:\Users\dwayn\Downloads\M100.step")
PYTHON = sys.executable

pyautogui.FAILSAFE = True  # mouse in the top-left corner aborts (pyautogui.FailSafeException)
pyautogui.PAUSE = 0.05

# ---------------------------------------------------------------------------
# The input guard (session 8: in p2c5's first rebuilt run, step 19's clicks and
# keys reached Windows Settings and opened its Rename your PC dialog; nothing
# was renamed). Once on, every pyautogui click, drag, scroll and key first
# checks that the app's process owns the foreground window and, for a pointer
# action, the window under the point; else it raises OutsideApp, a fail-safe
# exception, so every script stops its whole run there and says where.
# ---------------------------------------------------------------------------

GA_ROOT = 2
_GUARDED: dict[str, int] = {}  # "pid": the app's process, once the guard is on; "handle": held on it until unguard_input
_CAPS_CHECKED: list[bool] = []  # Caps Lock read (and switched off if on) by the first start_input of this process


class OutsideApp(pyautogui.FailSafeException):
    """Input that would go to a window of another program: the run stops before it is sent."""


def _user32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    return user32


def window_owner(hwnd) -> tuple[int, str]:
    """The process ID and the title of a window (0 and "" for none)."""
    if not hwnd:
        return 0, ""
    user32 = _user32()
    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, title, 256)
    return int(pid.value), title.value


def foreground_owner() -> tuple[int, str]:
    return window_owner(_user32().GetForegroundWindow())


def window_at(point) -> tuple[int, str]:
    """The process ID and the title of the top-level window under a screen point."""
    user32 = _user32()
    return window_owner(user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(int(point[0]), int(point[1]))), GA_ROOT))


class _ProcessEntry(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260),
    ]  # fmt: skip


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcessEntry)]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE, *[ctypes.POINTER(wintypes.FILETIME)] * 4]
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel32


def child_pids(parent: int) -> list[int]:
    """The processes whose recorded parent is ``parent`` (a Toolhelp snapshot): ``.venv``'s python.exe is a launcher
    whose child owns the app's window. Windows never clears a dead parent's id and reuses ids, so a caller keeps only
    the children started after the parent (``process_started``, T3's review of S51, finding 1)."""
    kernel32 = _kernel32()
    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == wintypes.HANDLE(-1).value:
        raise RuntimeError(f"Windows gave no list of the running processes (error {ctypes.get_last_error()}): the app's own processes cannot be told apart")
    entry, out = _ProcessEntry(), []
    entry.dwSize = ctypes.sizeof(entry)
    try:
        more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            if entry.th32ParentProcessID == parent:
                out.append(int(entry.th32ProcessID))
            more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return out


def open_process(pid: int):
    """A handle that can wait on the process (SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION), or None. While it is
    open, Windows gives the process's id to no other process, even after the process ends."""
    return _kernel32().OpenProcess(0x00100000 | 0x1000, False, int(pid)) or None


def close_handle(handle) -> None:
    _kernel32().CloseHandle(handle)


def process_ended(handle) -> bool:
    """Whether the process a handle holds has ended (WAIT_OBJECT_0 at once)."""
    return _kernel32().WaitForSingleObject(handle, 0) == 0


def process_started(pid: int) -> int:
    """When a process started (its creation time in 100 ns units), or -1 when it cannot be read (gone, or denied)."""
    kernel32 = _kernel32()
    handle = kernel32.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return -1
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return -1
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        kernel32.CloseHandle(handle)


def caps_lock_on() -> bool:
    """The keyboard's Caps Lock state: with it on, pyautogui types paths and names in the other case."""
    return bool(ctypes.windll.user32.GetKeyState(0x14) & 1)


def kill_pid(pid: int) -> None:
    """End one process (``taskkill /F``, no ``/T``: a tree built from recorded parent ids could take in an older
    process naming a dead parent's reused id; the focused review of S52, finding 2)."""
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)


def work_area() -> tuple[int, int, int, int] | None:
    """The primary screen's work area (left, top, right, bottom): the screen without the taskbar's band, read from
    Windows and never typed as a figure; None where it cannot be read."""
    if sys.platform != "win32":
        return None
    rect = wintypes.RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):  # SPI_GETWORKAREA
        return None
    return (rect.left, rect.top, rect.right, rect.bottom)


def save_path(chunk: str, tag: str = "", parent: Path | None = None) -> Path:
    """Where a script saves its document: the same file name on every run (``<chunk>[_<tag>].jjcad``) in a fresh
    folder, since the name shows in the title bar, the Browser, the status bar and the unsaved-changes prompt, all in
    compared views (T3's second review, finding 1: a time in the name made those views differ on every run). The
    scripts give ``parent`` as the app's data folder, which ``App.close`` removes (T3's third review, finding 6)."""
    return Path(tempfile.mkdtemp(prefix="jjcad_handson_", dir=parent)) / f"{chunk}{'_' + tag if tag else ''}.jjcad"


def fresh_out_dir(out_dir: Path) -> None:
    """A chunk's run starts clean: its report folder emptied, and its hands-on candidates from an earlier run removed,
    so ``promote --handson --all`` never takes a view this run did not take (T3's second review, finding 7)."""
    from handson import views

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    for folder in views.PENDING.glob(f"{out_dir.name}.*"):
        if folder.is_dir():
            shutil.rmtree(folder)
    VIEWS.pop(out_dir.name, None)
    NOT_COMPARED.pop(out_dir.name, None)


def _caller() -> str:
    """The script line that made the call: the first frame outside this module and pyautogui."""
    import traceback

    for frame in reversed(traceback.extract_stack()[:-2]):
        name = frame.filename.replace("\\", "/")
        if not name.endswith("handson/driver.py") and "/pyautogui/" not in name:
            return f"{Path(frame.filename).name}:{frame.lineno} ({frame.name})"
    return "unknown"


def check_input(what: str, point=None) -> None:
    """Raise OutsideApp unless the app's process owns the foreground window and the window under ``point``, and is
    still running: the guard holds a handle on it, so its id is not given to another process while the guard is on,
    and an app that has exited stops the run here (the focused review of S52, finding 1)."""
    pid = _GUARDED.get("pid")
    if not pid:
        return
    handle = _GUARDED.get("handle")
    if handle and process_ended(handle):
        raise OutsideApp(f"{what} from {_caller()} refused: the app (process {pid}) has exited; the run stops here")
    owner, title = foreground_owner()
    if owner != pid:
        raise OutsideApp(f"{what} from {_caller()} refused: the window in front is '{title}' (process {owner}), not the app's (process {pid}); the run stops here")
    if point is not None:
        user32 = _user32()
        under = user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(int(point[0]), int(point[1]))), GA_ROOT)
        owner, title = window_owner(under)
        if owner != pid:
            raise OutsideApp(f"{what} at {tuple(int(v) for v in point)} from {_caller()} refused: the window there is '{title}' (process {owner}), not the app's (process {pid}); the run stops here")


_POINTER = {"click", "doubleClick", "tripleClick", "rightClick", "middleClick", "mouseDown", "mouseUp", "dragTo", "drag", "scroll", "hscroll", "vscroll"}
_KEYS = {"press", "hotkey", "write", "typewrite", "keyDown", "keyUp"}


def _target(name: str, args, kwargs) -> list:
    """Where a pointer call acts: its x, y (or the pointer's place), and for a drag its end too."""
    here = tuple(pyautogui.position())
    x, y = kwargs.get("x"), kwargs.get("y")
    if args and isinstance(args[0], (tuple, list)):
        x, y = args[0][0], args[0][1]
    elif len(args) >= 2 and isinstance(args[0], (int, float)) and isinstance(args[1], (int, float)):
        x, y = args[0], args[1]
    if name in ("scroll", "hscroll", "vscroll"):  # scroll(clicks, x, y)
        x, y = (args[1], args[2]) if len(args) >= 3 else (kwargs.get("x"), kwargs.get("y"))
    if name == "drag" and x is not None:  # relative
        return [here, (here[0] + x, here[1] + y)]
    if name == "dragTo" and x is not None:
        return [here, (x, y)]
    return [(x, y) if x is not None and y is not None else here]


def guard_input(app_pid: int) -> None:
    """From now on every pyautogui click, drag, scroll and key is checked against the app's process first (the
    wrappers ``_wrap`` put on pyautogui at import); a handle on that process is held until ``unguard_input``. The run's
    notes stay where ``start_input`` put them (``unguard_input``, at the run's end, takes them off)."""
    handle = _GUARDED.get("handle")
    if handle:
        close_handle(handle)
    _GUARDED.clear()
    _GUARDED["pid"] = int(app_pid)
    handle = open_process(int(app_pid))
    if handle:
        _GUARDED["handle"] = handle


def guarded() -> bool:
    """Whether the input guard is on: with it off nothing checks where a key or a click goes."""
    return bool(_GUARDED)


def unguard_input() -> None:
    handle = _GUARDED.get("handle")
    if handle:
        close_handle(handle)
    _GUARDED.clear()
    _RUN["notes"] = None  # a wait from here on goes to the next guarded run's notes (PAUSES)


# ---------------------------------------------------------------------------
# Decision 215's idle-input check (chunk 6b item M-H, tools/idle_input.py), in place of the five-second countdown. The
# run's first app launch waits until 5 minutes pass with no mouse or keyboard input. From then on, before every input
# the run sends (a pointer move too) and before each later launch, .gate/dwayne-here or input from outside the run
# (stamped after the run's own last input) pauses it the same way, and the guarded app is then brought back to the
# front through its title bar. Every button and key the run holds down is let go before a wait (M-H's review).
# ---------------------------------------------------------------------------

_MOVES = {"moveTo", "moveRel", "move"}  # no window check (a move clicks nothing), but the pause and the run's own time
# own: Windows' tick after the run's own last input (None until the run's start wait); held: the buttons ("mouse", b)
# and keys ("key", k) the run holds down; at: the pointer after the run's last pointer input (the guard checked it);
# depth: inside a wrapped call (pyautogui's own nested calls are part of it); raw: a title-bar click that App.activate's
# own check covers after a wait, no guard check; app: the guarded app; notes: the guarded run's notes, its report's
_RUN: dict = {"own": None, "held": {}, "at": None, "depth": 0, "raw": False, "app": None, "notes": None}
PAUSES: list[str] = []  # waits with no guarded run's notes to go to: into the next start_input's notes (or write_report's)


def _sent() -> None:
    """The run's own input has gone out: input stamped later than now is someone else's."""
    if _RUN["own"] is not None:
        _RUN["own"] = idle_input.tick()


def _held_after(name: str, args, kwargs) -> None:
    """The buttons and keys the run holds, after its own ``name`` call (pyautogui's defaults: the primary button)."""
    if name in ("mouseDown", "mouseUp"):
        key = ("mouse", kwargs.get("button", args[2] if len(args) > 2 else "primary"))
    elif name in ("keyDown", "keyUp"):
        key = ("key", kwargs.get("key", args[0] if args else ""))
    else:
        return
    if name.endswith("Down"):
        _RUN["held"][key] = True
    else:
        _RUN["held"].pop(key, None)


def release_held() -> list[str]:
    """Let go of every button and key the run holds, through pyautogui's own functions (no pause, no guard check): a
    button at the run's last pointer place, which the guard checked as the app's, so its release goes to the app as
    its press did (a step that raised between a press and its release left it held; M-H's review). Returns what it let go."""
    released = []
    for kind, which in list(_RUN["held"]):
        if kind == "mouse":
            if _RUN["at"] is not None:
                pyautogui.moveTo._original(*_RUN["at"])
            pyautogui.mouseUp._original(button=which)
        else:
            pyautogui.keyUp._original(which)
        released.append(f"{which} {'button' if kind == 'mouse' else 'key'}")
    _RUN["held"].clear()
    _sent()
    return released


def _note(line: str) -> None:
    """A wait's line: into the guarded run's notes, which every chunk's report writes, else kept for the next."""
    (_RUN["notes"] if _RUN["notes"] is not None else PAUSES).append(line)


START = "the run's start"


def pause_for_dwayne(what: str, refront: bool = True) -> str:
    """Wait before ``what`` until ``.gate/dwayne-here`` is absent and 5 minutes pass with no mouse or keyboard input,
    when the run has not waited yet (``START``), the file is there or input came from outside the run; returns why it
    waited, "" when it did not. Every button and key the run holds is let go first (``release_held``). After a wait
    mid-run the guarded app is brought back to the front (``_refront``) unless ``refront`` is False: ``App.activate``
    makes that click itself, so a second would follow within the double-click time (M-H's review)."""
    if _RUN["raw"]:
        return ""
    own = _RUN["own"]
    if own is None:
        why = START
    elif idle_input.here():
        why = ".gate/dwayne-here"
    elif idle_input.input_after(own):
        why = "input from outside the run"
    else:
        return ""
    released = release_held() if _RUN["held"] else []
    began = time.strftime("%H:%M:%S")
    waited = idle_input.wait_for_quiet()
    _RUN["own"] = idle_input.tick()
    let_go = f"; {' and '.join(released)} let go first" if released else ""
    _note(f"Idle-input check at {began} ({why}, before {what}{let_go}): real input went on after {waited / 60:.1f} min, once 5 minutes had passed with no mouse or keyboard input (decision 215).")
    if own is not None and refront:
        _refront()
    return why


def _refront() -> None:
    """After a wait mid-run: the guarded app back in front with a click on its title bar, after ``App.activate``'s own
    check that the window there is the app's (another window over it stops the run, nothing sent)."""
    app, pid = _RUN["app"], _GUARDED.get("pid")
    if app is None or not pid or foreground_owner()[0] == pid:
        return
    _RUN["raw"] = True
    try:
        app.activate()
    finally:
        _RUN["raw"] = False


def _wrap(name: str, original):
    """pyautogui's ``name`` with the idle-input pause and the run's own-input time around it, and for a click, drag,
    scroll or key the input guard's check (``check_input``) after the pause. A pause mid-run before an input sent with
    the guard off stops the run: that input's caller checked the window before the pause (``App.activate``, which
    waits before its check, so only a race reaches this)."""

    def wrapped(*args, **kwargs):
        outer = _RUN["depth"] == 0
        why = pause_for_dwayne(f"pyautogui.{name}") if outer else ""
        if why and why != START and not _GUARDED.get("pid"):
            raise OutsideApp(f"pyautogui.{name} from {_caller()} refused: the run paused just before it ({why}) while the input guard was off; the run stops here")
        if not _RUN["raw"]:
            if name in _POINTER:
                for point in _target(name, args, kwargs):
                    check_input(f"pyautogui.{name}", point)
            elif name in _KEYS:
                check_input(f"pyautogui.{name}{args!r}")
        _RUN["depth"] += 1
        try:
            return original(*args, **kwargs)
        finally:
            _RUN["depth"] -= 1
            if outer:
                _held_after(name, args, kwargs)
                if name in _POINTER or name in _MOVES:
                    _RUN["at"] = tuple(pyautogui.position())
                _sent()

    wrapped._original = original
    return wrapped


for _name in sorted(_POINTER | _KEYS | _MOVES):
    _current = getattr(pyautogui, _name)
    setattr(pyautogui, _name, _wrap(_name, getattr(_current, "_original", _current)))  # once: a re-import wraps the original

# Theme colours (jjcad/ui/theme.py and the scene background), as they land on screen.
CANVAS_BG = (40, 40, 40)
PANEL_BG = (51, 51, 51)
RAISED_BG = (60, 60, 60)
ACCENT = (47, 143, 216)
TEXT = (216, 216, 216)
TEXT_DIM = (140, 140, 140)

# ---------------------------------------------------------------------------
# OCR (Windows.Media.Ocr, pixels in, text out)
# ---------------------------------------------------------------------------

_engine = None


def _ocr_engine():
    global _engine
    if _engine is None:
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine

        _engine = OcrEngine.try_create_from_language(Language("en-US"))
        if _engine is None:
            raise RuntimeError("Windows OCR has no en-US language pack")
    return _engine


def ocr(image: Image.Image, scale: int = 2) -> str:
    """Text read from an image by Windows' OCR (upscaled; dark theme is fine)."""
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter

    if image.width == 0 or image.height == 0:
        return ""
    big = image.convert("RGBA").resize((image.width * scale, image.height * scale), Image.LANCZOS)
    writer = DataWriter()
    writer.write_bytes(big.tobytes())
    bitmap = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.RGBA8, big.width, big.height)

    async def run():
        result = await _ocr_engine().recognize_async(bitmap)
        return result.text

    return asyncio.run(run())


def ocr_best(image: Image.Image, expected: str, scales=(2, 3, 4), threshold: float = 0.7) -> str:
    """OCR at several scales; the first reading that matches ``expected``
    wins, else the longest reading (short words such as 'Fit' read at one
    scale and not another)."""
    readings = []
    for scale in scales:
        text = ocr(image, scale)
        if text_matches(text, expected, threshold):
            return text
        readings.append(text)
    return max(readings, key=len) if readings else ""


def _alnum(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def text_matches(seen: str, expected: str, threshold: float = 0.8) -> bool:
    """Does OCR output contain ``expected``, allowing OCR slips (l for 1,
    missing colons)? Compares alphanumerics with a sliding window."""
    a, b = _alnum(seen), _alnum(expected)
    if not b:
        return not a
    if b in a:
        return True
    best = 0.0
    for start in range(0, max(1, len(a) - len(b) + 3)):
        window = a[start : start + len(b) + 2]
        best = max(best, difflib.SequenceMatcher(None, window, b).ratio())
    return best >= threshold


# ---------------------------------------------------------------------------
# Pixel helpers
# ---------------------------------------------------------------------------


def near(colour, target, tol=18) -> bool:
    return all(abs(int(c) - t) <= tol for c, t in zip(colour[:3], target))


def is_blue(colour) -> bool:
    r, g, b = colour[:3]
    return b > r + 60 and b > g


def crop(shot: Image.Image, origin: tuple[int, int], rect: list[int], pad: int = 0) -> Image.Image:
    """Crop a screen rectangle [x, y, w, h] out of a screenshot taken at ``origin``."""
    x, y, w, h = rect
    ox, oy = origin
    return shot.crop((x - ox - pad, y - oy - pad, x - ox + w + pad, y - oy + h + pad))


def _pixels(image: Image.Image):
    return np.asarray(image.convert("RGB"), dtype=np.int16).reshape(-1, 3)


def fraction(image: Image.Image, predicate) -> float:
    pixels = _pixels(image)
    if len(pixels) == 0:
        return 0.0
    return sum(1 for p in pixels if predicate(p)) / len(pixels)


def fraction_near(image: Image.Image, target, tol: int) -> float:
    pixels = _pixels(image)
    if len(pixels) == 0:
        return 0.0
    close = np.all(np.abs(pixels - np.array(target, dtype=np.int16)) <= tol, axis=1)
    return float(close.mean())


def part_mask_bbox(image: Image.Image):
    """Bounding box and fill ratio of the pixels that are not the canvas
    background (the part, in grey or selection blue), ignoring the ViewCube
    corner and the navigation bar strip. Returns (bbox, fill_ratio, count)."""
    arr = np.asarray(image.convert("RGB"), dtype=np.int16)
    h, w = arr.shape[:2]
    mask = np.any(np.abs(arr - np.array(CANVAS_BG, dtype=np.int16)) > 14, axis=2)
    mask[h - 54 :, :] = False  # the navigation bar strip (its top is about 54 px above the bottom)
    mask[:130, w - 130 :] = False  # ViewCube corner
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None, 0.0, 0
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    area = (bbox[2] - bbox[0] + 1) * (bbox[3] - bbox[1] + 1)
    count = int(mask.sum())
    return bbox, count / area, count


def region_diff(a: Image.Image, b: Image.Image) -> float:
    """Mean absolute per-channel difference between two same-size images."""
    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    arr = np.asarray(diff, dtype=np.float64)
    return float(arr.mean()) if arr.size else 0.0


# ---------------------------------------------------------------------------
# The app under test
# ---------------------------------------------------------------------------


DATA_PREFIX = "jjcad_handson_"  # a launch's data folder, in the user's temporary folder: never JJ CAD's own
PREFERENCES_SCHEMA = 1  # jjcad/core/preferences.py SCHEMA_VERSION: a file of another schema is ignored (the defaults used)


class App:
    """One launch of the real app with the rectangle probe on."""

    def __init__(
        self, args: list[str], tag: str, preferences: dict | None = None, addons: tuple[Path, ...] = (), data_dir: Path | None = None, recovery_minute_s: float | None = None
    ) -> None:
        """``preferences`` (``p2c5``): written as ``preferences.json`` into the fresh data folder before the launch,
        so the app starts with them; ``{"show_command_line": True}`` shows the command line strip, as on Dwayne's PC.
        A key left out takes the app's default (``jjcad/core/preferences.py``, ``DEFAULTS``). None, as every other
        script has it: no file is written and the app starts with its defaults. ``addons`` (``p25c1``, item E12): add-on
        folders copied into the fresh data folder's ``plugins`` before the launch, so the app loads them as it loads
        the user's own (the copy is the run's; the source folder in the repository is only read). ``data_dir``
        (``p25c1`` step 9, item E13): the data folder a killed app of this run left (``kill``), for the launch after a
        crash; only a folder an ``App`` made is taken. ``recovery_minute_s``: the seconds a minute of the recovery timer
        takes in this launch (``jjcad/ui/handson_probe.py``)."""
        self.tag = tag
        if data_dir is not None and not (data_dir.name.startswith(DATA_PREFIX) and data_dir.parent == Path(tempfile.gettempdir()) and data_dir.is_dir()):
            raise RuntimeError(f"{data_dir} is not a data folder a hands-on launch made, so no app is launched on it")
        self.data_dir = data_dir if data_dir is not None else Path(tempfile.mkdtemp(prefix=DATA_PREFIX))
        self.rects_path = self.data_dir / "rects.json"
        self.state_path = self.data_dir / "state.json"  # the state dump (T1), kept current by jjcad/ui/state_writer.py
        for stale in (self.rects_path, self.state_path):  # a killed app's: never read as this one's
            stale.unlink(missing_ok=True)
        self.preferences = dict(preferences) if preferences is not None else None
        if self.preferences is not None:
            prefs = {"schema_version": PREFERENCES_SCHEMA, **self.preferences}
            (self.data_dir / "preferences.json").write_text(json.dumps(prefs, indent=2), encoding="utf-8")
        for addon in addons:
            shutil.copytree(addon, self.data_dir / "plugins" / Path(addon).name, ignore=shutil.ignore_patterns("__pycache__"))
        env = dict(os.environ, JJCAD_HANDSON_RECTS=str(self.rects_path), JJCAD_STATE_DUMP=str(self.state_path), JJCAD_DATA_DIR=str(self.data_dir))
        env.pop("JJCAD_HANDSON_RECOVERY_MINUTE_S", None)
        if recovery_minute_s is not None:
            env["JJCAD_HANDSON_RECOVERY_MINUTE_S"] = str(recovery_minute_s)
        pause_for_dwayne(f"the {tag} app's launch")  # its window takes the front: the run's start wait comes first (decision 215)
        # Its life tied to the script's (decision 364): a script that dies takes the app and its processes with it.
        try:
            self.proc = tied.launch([PYTHON, "-m", "jjcad", *args], cwd=str(REPO), env=env)
        except BaseException:
            if data_dir is None:
                shutil.rmtree(self.data_dir, ignore_errors=True)  # a refused launch leaves no data folder behind; one it was given is the killed app's to clear
            raise
        self.rects: dict = {}
        self.guarded_pid = 0  # the app's window process once start_input has switched the input guard on

    def state(self) -> dict:
        """The app's state dump as it is now (``jjcad/core/state.py``'s schema; {} until the app has written one)."""
        return state_file.read(self.state_path)

    def wait_state(self, predicate, timeout: float = 5.0) -> dict:
        """The first state dump for which ``predicate(state)`` holds; ``TimeoutError`` after ``timeout`` seconds."""
        return state_file.wait(self.state_path, predicate, timeout=timeout)

    def read(self) -> dict:
        for _ in range(20):
            try:
                self.rects = json.loads(self.rects_path.read_text(encoding="utf-8"))
                return self.rects
            except (OSError, ValueError):
                time.sleep(0.05)
        return self.rects

    def wait_ready(self, timeout: float = 60.0) -> dict:
        """Until the window and its canvas are on screen and the scene projects the document."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"the app exited early with code {self.proc.returncode}")
            rects = self.read()
            if rects.get("canvas") and rects.get("window_frame"):
                return rects
            time.sleep(0.2)
        raise RuntimeError("the app window did not appear in time")

    def wait_for(self, key: str, present: bool = True, timeout: float = 5.0) -> dict | None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            rects = self.read()
            value = rects.get(key)
            if (value is not None) == present:
                return value
            time.sleep(0.05)
        return None

    def wait_bodies(self, count: int, timeout: float = 120.0) -> dict:
        deadline = time.time() + timeout
        while time.time() < deadline:
            rects = self.read()
            if len(rects.get("projected") or {}) >= count:
                return rects["projected"]
            time.sleep(0.2)
        raise RuntimeError(f"the document did not show {count} bodies in time")

    def window_pid(self) -> int:
        """The process that owns the app's window: ``self.proc`` is ``.venv``'s python.exe, a launcher that starts the
        interpreter as a child (spike T3a found no window under the launcher's id), so it is read off the window: the
        guard's process once ``start_input`` has run, else the window in front when it is this app's (``owns``). Never
        the window under a point, which another window may cover (T3's first review, finding 10)."""
        if self.guarded_pid:
            return self.guarded_pid
        pid, title = foreground_owner()
        if not self.owns(pid, title):
            raise RuntimeError(f"the window in front is '{title}' (process {pid}), not this app's: its window process is not known yet")
        return pid

    def pids(self) -> set[int]:
        """This app's processes: the one launched and every process below it (``descendants``)."""
        return {int(self.proc.pid), *self.descendants()}

    def descendants(self, held: list | None = None) -> list[int]:
        """The processes below the launcher, deepest first: level by level, each process's children started at or after
        it (a dead parent's id is reused and never cleared, so an older process can name it as its parent; T3's review of
        S51, finding 1), so the interpreter's own children (a STEP worker, the launcher's grandchild) are reached too
        (decision 131, Q11). Each child is opened before its start time is read, and kept only if the parent's children
        listed again after the open still name it (an id held open cannot pass to another process, so a child that ended
        and gave its id away between the first list and the open is dropped), so from its open until the caller is done
        no id can stand for another process; a child already gone is left out. Every handle of a process kept is held
        until the walk returns (Q13 (3): so a deeper level's second list is held for ``pids`` too) and then goes into
        ``held`` for the caller to close (``end``), else it is closed then; a child left out is closed at once; and when a
        list, an open or a start time raises, every handle the walk opened is closed before the error goes on (Q13 (1))."""
        kept_handles: list = []
        levels, parents, seen = [], [int(self.proc.pid)], {int(self.proc.pid)}
        try:
            while parents:
                level = []
                for parent in parents:
                    started = process_started(parent)
                    opened: list = []
                    try:
                        for child in child_pids(parent):
                            handle = None if child in seen else open_process(child)
                            if handle:
                                opened.append([child, handle, False])
                                opened[-1][2] = started >= 0 and process_started(child) >= started
                        still = set(child_pids(parent)) if opened else set()
                    except BaseException:
                        for _child, handle, _later in opened:
                            close_handle(handle)
                        raise
                    for child, handle, later in opened:
                        if later and child in still:
                            level.append(child)
                            kept_handles.append(handle)
                        else:
                            close_handle(handle)
                seen.update(level)
                levels.append(level)
                parents = level
        except BaseException:
            for handle in kept_handles:
                close_handle(handle)
            raise
        if held is not None:
            held.extend(kept_handles)
        else:
            for handle in kept_handles:
                close_handle(handle)
        return [pid for level in reversed(levels) for pid in level]

    def owns(self, pid: int, title: str) -> bool:
        """A window is this app's: its process one of the app's (``pids``), so another JJ CAD on the PC (Dwayne's own)
        is never clicked or driven (T3's third review, finding 1), and its title JJ CAD's, so no other program's window
        passes even if its process were taken for the app's."""
        return pid in self.pids() and "JJ CAD" in title

    def activate(self) -> None:
        """Bring the window to the front with a click on its title bar, once the window under that point is this app's
        (``owns``): the click comes before the input guard is on, and another window over the title bar would take it
        (T3's second and third reviews); else ``OutsideApp``, nothing sent. The idle-input pause comes before that check,
        and the frame is read afresh (after a pause Dwayne may have moved the window; M-H). After a wait mid-run this
        click is the one that brings the app back to the front, so the guard's check that the app is already in front
        does not apply to it, and no second click follows (M-H's review: two within the double-click time)."""
        why = pause_for_dwayne("the title-bar click", refront=False)
        x, y, w, h = self.read()["window_frame"]
        point = (x + w // 2, y + 12)
        pid, title = window_at(point)
        if not self.owns(pid, title):
            raise OutsideApp(f"the window under the app's title bar at {point} is '{title}' (process {pid}), not this app's; no click was sent")
        raw = _RUN["raw"]
        _RUN["raw"] = raw or bool(why and why != START)
        try:
            pyautogui.click(*point)
        finally:
            _RUN["raw"] = raw
        time.sleep(0.4)
        self.read()

    def screenshot(self) -> tuple[Image.Image, tuple[int, int]]:
        """The window's screen area (frame included) and its origin."""
        x, y, w, h = self.read()["window_frame"]
        sw, sh = pyautogui.size()
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(sw, x + w), min(sh, y + h)
        return pyautogui.screenshot(region=(x0, y0, x1 - x0, y1 - y0)), (x0, y0)

    def close(self) -> None:
        """Alt+F4 to the app, only once the window in front is this app's (``owns``; the guard's process when it is on);
        else, or when that fails, the app's processes are ended. A refused start leaves another window in front, which
        must never get the Alt+F4 (T3's second review, finding 2)."""
        if self.proc.poll() is None:
            try:
                self.activate()
                pid, title = foreground_owner()
                if not self.owns(pid, title) or (self.guarded_pid and pid != self.guarded_pid):
                    raise OutsideApp(f"the window in front is '{title}' (process {pid}), not this app's: no Alt+F4 sent")
                pyautogui.hotkey("alt", "f4")
                self.proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                self.end()
        tied.release(self.proc)  # the app is closed: any process of it still running ends with its job (decision 364)
        shutil.rmtree(self.data_dir, ignore_errors=True)

    def kill(self) -> Path:
        """The app ended as a crash or the power ends it: nothing in it runs again (``end``), and its data folder is kept
        for the launch after it (``App(data_dir=...)``), whose own ``close`` removes it."""
        self.end()
        tied.release(self.proc)
        return self.data_dir

    def end(self) -> None:
        """End exactly this app's processes, never a tree Windows builds from recorded parent ids (the focused review of
        S52, finding 2): ``descendants`` deepest first, then the launcher through its own Popen handle in a ``finally``,
        so it ends even when Windows gives no process list. It never raises: the script's ``unguard_input`` comes after
        the close (decision 131, Q11). Each process stays open from its open in the walk until after every kill, so no id
        can pass to another process in between, and one kill that fails does not skip the rest (decision 131's review,
        finding 5)."""
        held: list = []
        try:
            for pid in self.descendants(held):
                try:
                    kill_pid(pid)
                except Exception as exc:  # noqa: BLE001 - said, and the next process is still ended
                    print(f"The app's process {pid} could not be ended ({exc}); end it in Task Manager before the next run.", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001 - said, and the launcher is still ended below
            print(f"The app's processes could not all be ended ({exc}); its launcher is ended through its own handle.", file=sys.stderr)
        finally:
            for handle in held:
                close_handle(handle)
            try:
                self.proc.kill()
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                print(f"The app's launcher (process {self.proc.pid}) did not end within 10 s; end it in Task Manager before the next run.", file=sys.stderr)
            except Exception as exc:  # noqa: BLE001 - Popen.kill returns quietly for an exited process, so it still runs
                print(f"The app's launcher (process {self.proc.pid}) could not be ended ({exc}); end it in Task Manager before the next run.", file=sys.stderr)


def start_input(app: App, notes: list[str]) -> int:
    """The start of every chunk's run (T3's first review, findings 2 and 3; KB B10): the app brought to the front with
    one click on its title bar (a second straight after it would be a double-click, which maximizes or restores the
    window), then the input guard on, so every click, drag, scroll and key from here checks that the app's process owns
    the window in front and the window under the pointer, and stops the run if not. The run's idle-input wait came
    before the app's launch (``App``, decision 215; the five-second countdown and its second click before M-H).
    Returns the app's window process (``App.window_pid``); the caller switches the guard off with ``unguard_input`` in
    its ``finally``."""
    if _RUN["held"]:
        notes.append(f"Let go at the start: {' and '.join(release_held())}, held since an earlier app's run (M-H's review).")
    _RUN["app"], _RUN["notes"] = app, notes  # each wait from here on is a line of this run's notes, whichever writer reports
    notes.extend(PAUSES)  # the waits before this start (the app's launch)
    PAUSES.clear()
    app.activate()
    time.sleep(0.6)
    pid, title = foreground_owner()
    if not app.owns(pid, title):
        raise OutsideApp(f"the window in front after the start is '{title}' (process {pid}), not this app's; the run did not start")
    guard_input(pid)
    app.guarded_pid = pid
    notes.append(f"The input guard is on: every click, drag, scroll and key first checks that JJ CAD (process {pid}) owns the window in front and the window under the pointer, and stops the run if not.")
    if not _CAPS_CHECKED and caps_lock_on():  # every chunk types paths and names in lower case; switched inside the guard
        pyautogui.press("capslock")
        time.sleep(0.2)
        notes.append("Caps Lock was on at the start and was switched off for the run.")
    _CAPS_CHECKED.append(True)  # once per process: this thread's key state need not follow the app's press (the focused review of S52, finding 3)
    return pid


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------


@dataclass
class Result:
    step: str
    action: str
    expected: str
    observed: list[str] = field(default_factory=list)
    verdict: str = "PASS"
    screenshots: list[str] = field(default_factory=list)

    def check(self, ok: bool, text: str) -> None:
        self.observed.append(("ok: " if ok else "FAIL: ") + text)
        if not ok and self.verdict != "NEEDS-HUMAN":
            self.verdict = "FAIL"

    def human(self, text: str) -> None:
        self.observed.append("needs a human: " + text)
        if self.verdict == "PASS":
            self.verdict = "NEEDS-HUMAN"

    def note(self, text: str) -> None:
        self.observed.append(text)


def _digits(text: str) -> str:
    """OCR reads 1 as I or l and 0 as O in a count; put the digits back in
    the tokens that stand before vertices, edges and faces."""

    def fix(match: re.Match) -> str:
        token = match.group(1).translate(str.maketrans("IlO|", "1101"))
        return token + match.group(2)

    return re.sub(r"\b([0-9IlO|]+)(\s+(?:vert|edge|face))", fix, text)


def _counts_total(text: str) -> int:
    return sum(int(n) for n in re.findall(r"\d+", _digits(text)))



class Run:
    def __init__(self, app: App, results: list[Result], out_dir: Path | None = None) -> None:
        self.app = app
        self.results = results
        self.out_dir = Path(out_dir) if out_dir is not None else OUT_ROOT / "chunk5"
        self.shots = 0
        self.current: Result | None = None
        self._uia = None  # handson.uia.Uia for the app's window, made at the first control read

    # -- Qt controls by name (chunk 6 item T3: UI Automation, read only) ------
    def uia(self):
        if getattr(self, "_uia", None) is None:
            from handson.uia import Uia

            self._uia = Uia(self.app.window_pid())
        return self._uia

    def control(self, name: str, within: str | None = None, text: str | None = None, timeout: float = 3.0):
        """The Qt control whose objectName is ``name`` (inside the widget named ``within``; showing ``text``) as UI
        Automation reports it, or None after ``timeout`` seconds. It only reads: a click on it is pyautogui's, at its
        rectangle, through the input guard."""
        return self.uia().wait(name, within=within, text=text, timeout=timeout)

    def control_text(self, name: str, within: str | None = None, timeout: float = 1.0) -> str:
        """What the named control shows as text (a field's or a combo box's value, else its Name); "" if it is absent."""
        control = self.control(name, within=within, timeout=timeout)
        return control.text if control is not None else ""

    def controls_named(self, name: str, within: str | None = None, kind: str | None = None) -> list:
        """Every control named ``name`` on the screen, of UI Automation type ``kind`` when given: the items of a list, a
        tree, a table or a tab bar share their view's name (``toolbar_tabs``' TabItems, ``browser_tree``'s TreeItems)."""
        return [c for c in self.uia().all(name, within) if (kind is None or c.type == kind) and not c.offscreen and c.rect[2] > 0]

    def control_at(self, name: str, rect, within: str | None = None, kind: str | None = None):
        """Of the controls named ``name`` (several share a name: the value boxes, a tree's cells), the one whose rectangle
        overlaps the probe's ``rect`` [x, y, w, h] the most; None if none overlaps it."""
        best, most = None, 0
        for control in self.controls_named(name, within, kind):
            cx, cy, cw, ch = control.rect
            x, y, w, h = rect
            area = max(0, min(cx + cw, x + w) - max(cx, x)) * max(0, min(cy + ch, y + h) - max(cy, y))
            if area > most:
                best, most = control, area
        return best

    def tab_names(self) -> list[str]:
        """The toolbar's tabs as they read, left to right (``toolbar_tabs``' TabItems)."""
        return [c.name for c in sorted(self.controls_named("toolbar_tabs", kind="TabItem"), key=lambda c: c.rect[0])]

    def box_message(self, box: str, timeout: float = 3.0) -> str:
        """The text of the message box whose objectName is ``box`` (``unsaved_changes``, ``over_constrained``): Qt's own
        label ``qt_msgbox_label`` inside it; "" if the box is not on the screen."""
        control = self.control("qt_msgbox_label", within=box, timeout=timeout)
        return control.text if control is not None else ""

    def click_control(self, control, double: bool = False) -> None:
        """A click at the centre of a control found through UI Automation: pyautogui's, so the input guard checks it."""
        x, y = control.centre
        pyautogui.moveTo(x, y, duration=0.2)
        if double:
            pyautogui.click(clicks=2, interval=0.12)  # a zero-interval double-click is not seen as one by Windows (KB B10)
        else:
            pyautogui.click()

    def shot_region(
        self, name: str, region=None, settle: float = 0.0, not_compared: str = "", mask_status_message: bool = False
    ) -> tuple[Image.Image, tuple[int, int], str]:
        """A screenshot of a screen region [x, y, w, h] (a dialog, a dropdown menu) or of the whole screen (None), saved
        as ``name``.png and compared with its hands-on golden like a window shot (T3's first review, finding 12); the
        taskbar's band, outside the work area, is masked whole wherever the shot reaches it (its clock and date, its
        weather and its buttons change; ``views.off_work_area_masks``, item M-P). A view no
        golden can hold (a native file dialog: its path holds a new folder each run, its list that folder's files) gives the reason in
        ``not_compared`` and is listed as such in the report's Views section instead of being compared;
        ``mask_status_message`` masks the status bar's message area (``status_message_mask``). What shows behind the app
        is left out: round the window in a whole-screen shot, a region's outer ring and corners in a region shot."""
        from handson import views

        time.sleep(settle)
        if region is None:
            image, origin = pyautogui.screenshot(), (0, 0)
            masks = views.off_work_area_masks(image.size, origin, work_area())  # the taskbar's band, whole (M-P)
            frame = self.app.read().get("window_frame")
            if frame:
                masks += views.outside_window_masks(image.size, frame)
        else:
            x, y, w, h = region
            image, origin = pyautogui.screenshot(region=(int(x), int(y), int(w), int(h))), (int(x), int(y))
            masks = views.window_edge_masks(image.size) + views.off_work_area_masks(image.size, origin, work_area())  # and where it reaches into the taskbar
        if mask_status_message:
            masks += self.status_message_mask(origin)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        path = self.out_dir / f"{name}.png"
        image.save(path)
        if not_compared:
            NOT_COMPARED.setdefault(self.out_dir.name, {})[name] = not_compared
        else:
            self.compare_view(name, image, origin, extra_masks=masks)
        return image, origin, str(path.relative_to(REPO))

    def begin(self, step: str, action: str, expected: str) -> Result:
        """Register a step's result before it runs, so partial observations
        survive an exception in the middle of the step."""
        result = Result(step, action, expected)
        self.results.append(result)
        self.current = result
        return result

    def shot(self, name: str, settle: float = 0.45, mask_status_message: bool = False, words: str | None = None) -> tuple[Image.Image, tuple[int, int], str]:
        """A view of the window, saved as ``name``.png and compared with its hands-on golden; with
        ``mask_status_message`` the status bar's message area is left out of the comparison (``status_message_mask``).
        Since M-G (decision 216) the view is the region its ``words`` are about (the step's expected words when none
        are given): the widgets they name, found through UI Automation and stacked (``regions.py``); a chunk's
        sentinels stay whole-window views. The window shot and its origin are returned whatever the view."""
        from handson import regions, views

        time.sleep(settle)
        image, origin = self.app.screenshot()
        self.out_dir.mkdir(parents=True, exist_ok=True)
        path = self.out_dir / f"{name}.png"
        if words is None:
            words = self.current.expected if self.current is not None else ""
        chosen = ("window",) if regions.is_sentinel(self.out_dir.name, name) else regions.regions_for(words)
        layout = []
        if chosen != ("window",):
            edges = [(x + origin[0], y + origin[1], w, h) for x, y, w, h in views.window_edge_masks(image.size)]  # the status bar meets the corners
            screen_masks = self.edit_field_rects() + (self.status_message_mask((0, 0)) if mask_status_message else []) + edges
            view, masks, layout = regions.compose(image, origin, self.region_rects(chosen), screen_masks)
        if not layout or layout[0][0] == "window":
            view, layout = image, [("window", (0, 0) + image.size)]
            masks = views.window_edge_masks(image.size) + (self.status_message_mask(origin) if mask_status_message else [])
            masks += [(x - origin[0], y - origin[1], w, h) for x, y, w, h in self.edit_field_rects()]
        view.save(path)
        self.compare_view(name, view, (0, 0), extra_masks=masks, layout=layout, fields=False)
        return image, origin, str(path.relative_to(REPO))

    def edit_field_rects(self) -> list:
        """The edit fields on the screen (a caret blinks in them) of the main window and of a region dialog (the Parameters
        dialog, F10), through UI Automation; none on a failure."""
        from handson import regions

        out = []
        for scope in ("MainWindow", *(name for name in regions.REGIONS.values() if name.startswith("dialog:"))):
            try:
                out += [c.rect for c in self.uia().controls(within=scope) if c.type == "Edit" and not c.offscreen]
            except Exception:  # noqa: BLE001 - no mask is better than no comparison
                continue
        return out

    def region_rects(self, chosen) -> list:
        """The rectangles (screen pixels) of the ``chosen`` regions (``regions.REGIONS``) on the screen now, found through
        UI Automation by their objectNames, in ``chosen``'s order; a region not on the screen (a closed dock) is left out."""
        from handson import regions
        from handson.uia import named

        try:
            controls = self.uia().controls(within="MainWindow")
        except Exception:  # noqa: BLE001 - no region found: the view falls back to the whole window
            return []
        out = []
        for region in chosen:
            found = [c for c in controls if named(c.automation_id, regions.REGIONS[region]) and not c.offscreen and c.rect[2] > 0 and c.rect[3] > 0]
            if not found and regions.REGIONS[region].startswith("dialog:"):
                # a region dialog is a window of its own (F10), outside the main window's tree: its own window, frame included
                try:
                    name = regions.REGIONS[region]
                    found = [c for c in self.uia().controls(within=name) if named(c.automation_id, name) and not c.offscreen and c.rect[2] > 0 and c.rect[3] > 0]
                except Exception:  # noqa: BLE001 - not on the screen
                    found = []
            if found:
                out.append((region, found[0].rect))
        return out

    def view_state(self) -> dict | None:
        """The state dump's digest at a view (``regions.digest``): read once the file has been quiet for a quarter second
        (the writer polls every 100 ms), at most 1.5 s on; None when there is none."""
        from handson import regions

        path = getattr(self.app, "state_path", None)
        if path is None:
            return None
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            try:
                if time.time() - Path(path).stat().st_mtime >= 0.25:
                    break
            except OSError:
                return None
            time.sleep(0.05)
        try:
            return regions.digest(self.app.state())
        except Exception:  # noqa: BLE001 - a dump half written or gone: no state check for this view
            return None

    def status_message_mask(self, origin) -> list[tuple[int, int, int, int]]:
        """The status bar's message area, from the bar's left end to its first permanent widget (the probe's
        ``status_message``; the selection label, the renderer and the sketch label stay compared), as a mask (x, y,
        width, height) in a shot taken at ``origin``; none when the probe lists none. A message that times out
        (``SAVED_MESSAGE_MS``, 4 s, in ``jjcad/plugins/shell/file_commands.py``) is on screen in one run and gone in the
        next when a view comes at the edge of its time (T3D: p2c5's ``step_12_file_new_document`` failed its golden on
        the "Saved p2c5.jjcad" message alone)."""
        area = self.app.read().get("status_message")
        if not area or area[2] <= 0:
            return []
        x, y, w, h = area
        return [(x - origin[0], y - origin[1], w, h)]

    def toolbar(self) -> dict:
        """The toolbar as the probe gives it: the current tab, the rectangle of each icon the row shows (``buttons``,
        ``visible``), each panel's name (``panel_menus``, the button that opens its drop-down) and where each
        command's entry is (``menu_of``: its panel and, for a family's variant, the group's entry)."""
        return self.app.read().get("toolbar") or {}

    # -- the hands-on goldens (chunk 6 item T3, D4) ---------------------------
    def profile(self) -> dict:
        """The machine profile a hands-on golden is made on: the renderer (the status bar's), the real screen's size and
        its pixel ratio (the window is maximized on it)."""
        if getattr(self, "_profile", None) is None:
            try:
                renderer = self.control_text("status:renderer")
            except Exception:  # noqa: BLE001 - UI Automation failed: no renderer, so the view is NEW-VIEW, not an error (finding 10)
                renderer = ""
            dpi = ctypes.windll.user32.GetDpiForSystem()
            profile = {"renderer": renderer, "screen": list(pyautogui.size()), "device_pixel_ratio": round(dpi / 96, 2)}
            if not renderer:
                return profile  # read again at the next view
            self._profile = profile
        return self._profile

    def compare_view(self, name: str, image: Image.Image, origin, extra_masks=(), layout=(), fields: bool = True) -> dict:
        """The view against its hands-on golden and its state against the approved state (``views.py``): PASS, FAIL or
        NEW-VIEW, kept for the report's Views section; with ``fields`` the edit fields of the main window are masked (a
        caret blinks), found through UI Automation, and so are ``extra_masks`` (x, y, width, height in the image's own
        pixels); ``layout`` is a region view's regions."""
        from handson import views

        rects = self.edit_field_rects() if fields else []
        masks = [(x - origin[0], y - origin[1], w, h) for x, y, w, h in rects] + [tuple(m) for m in extra_masks]
        result = views.check_view(self.out_dir.name, name, image, self.profile(), masks, state=self.view_state(), layout=layout).to_dict()
        VIEWS.setdefault(self.out_dir.name, {})[name] = result
        return result

    # -- positions (from the probe) --------------------------------------
    def canvas(self) -> list[int]:
        return self.app.read()["canvas"]

    def empty_point(self, shot: Image.Image | None = None, origin=None, margin: int = 170, prefer: str = "right", block: int = 20) -> tuple[int, int]:
        """A canvas point whose ``block``-px neighbourhood is plain background
        in the screenshot, at least ``margin`` px from the canvas edges."""
        if shot is None:
            shot, origin = self.app.screenshot()
        cx, cy, cw, ch = self.canvas()
        ox, oy = origin
        xs = list(range(cx + cw - margin, cx + margin, -12))
        if prefer == "left":
            xs = list(range(cx + margin, cx + cw - margin, 12))
        ys = [cy + ch // 2, cy + 140, cy + ch - 150, cy + 100] + list(range(cy + margin, cy + ch - 60, 24))
        rgb = shot.convert("RGB")
        for y in ys:
            for x in xs:
                patch = rgb.crop((x - ox - block, y - oy - block, x - ox + block, y - oy + block))
                if fraction_near(patch, CANVAS_BG, 12) > 0.995:
                    return (x, y)
        raise RuntimeError("no empty canvas point found")

    def body_top_centre(self, body: str = "Body1") -> tuple[int, int]:
        p = self.app.read()["projected"][body]["top_centre"]
        return (p[0], p[1])

    def part_box(self, body: str | None = None, pad: int = 10) -> tuple[int, int, int, int]:
        """Screen rectangle around the projected bounding-box corners of one body (or all)."""
        projected = self.app.read()["projected"]
        corners = []
        for bid, info in projected.items():
            if body is None or bid == body:
                corners.extend(info["corners"])
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    # -- input ----------------------------------------------------------
    def wheel(self, notches: int, at=None) -> None:
        """Turn the wheel by whole notches. pyautogui's Windows backend hands
        its argument to mouse_event as the raw delta, so one notch is 120."""
        if at is not None:
            pyautogui.moveTo(*at, duration=0.2)
        pyautogui.scroll(notches * 120)
        time.sleep(0.3)

    def right_click(self, point) -> dict | None:
        pyautogui.moveTo(*point, duration=0.2)
        pyautogui.click(button="right")
        return self.app.wait_for("marking_menu", True, timeout=4.0)

    def click_item(self, direction: str) -> None:
        menu = self.app.read()["marking_menu"]
        x, y, w, h = menu["items"][direction]
        pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.25)
        time.sleep(0.15)
        pyautogui.click()

    def drag(self, start, end, button: str = "left", steps: int = 8, hold: tuple[str, ...] = (), mid_shot: str | None = None):
        """Press at ``start``, move in steps to ``end`` and release; with
        ``mid_shot`` a screenshot is taken while the button is still down."""
        for key in hold:
            pyautogui.keyDown(key)
        pyautogui.moveTo(*start, duration=0.2)
        pyautogui.mouseDown(button=button)
        mid = None
        for i in range(1, steps + 1):
            x = start[0] + (end[0] - start[0]) * i / steps
            y = start[1] + (end[1] - start[1]) * i / steps
            pyautogui.moveTo(round(x), round(y), duration=0.04)
        if mid_shot is not None:
            mid = self.shot(mid_shot, settle=0.35)
        pyautogui.mouseUp(button=button)
        for key in hold:
            pyautogui.keyUp(key)
        return mid

    # -- readings -------------------------------------------------------
    def status_text(self, shot: Image.Image, origin) -> str:
        """The status bar's message through UI Automation: QStatusBar's Name is its current message, the text it shows
        (shortened as on the screen, KB B15; S43 corrects S40, which had it unreadable); ``shot`` and ``origin`` stay for
        the callers, whose views the hands-on goldens check."""
        return self.control_text("StatusBar", within="MainWindow")

    def selection_text(self, shot: Image.Image, origin) -> str:
        """The selection label's text through UI Automation (chunk 6 item T3: a Qt label's text is read as Windows
        reports it, not by OCR); ``shot`` and ``origin`` stay for the callers, whose views the hands-on goldens check."""
        return self.control_text("status:selection")

    def canvas_crop(self, shot: Image.Image, origin) -> Image.Image:
        return crop(shot, origin, self.canvas())

    def menu_item_report(self, shot: Image.Image, origin, menu: dict) -> dict[str, dict]:
        """Per item: is the box drawn, is its label bright or dim, is it accent (hovered)?"""
        report = {}
        expected_labels = {"n": "Repeat", "ne": "Fit", "e": "Redo", "se": "Look At", "s": "Delete", "sw": "Isolate", "w": "Undo", "nw": "Home"}
        for direction, rect in menu["items"].items():
            box = crop(shot, origin, rect).convert("RGB")
            w, h = box.size
            inner = box.crop((2, 2, w - 2, h - 2))
            bg_raised = fraction_near(inner, RAISED_BG, 10)
            accent = fraction_near(inner, ACCENT, 30)
            text_zone = box.crop((3, h // 2, w - 3, h - 3))
            brightest = int(_pixels(text_zone).max()) if w > 6 and h > 6 else 0
            padded = crop(shot, origin, rect, pad=10)
            report[direction] = {
                "drawn": bg_raised > 0.5 or accent > 0.5,
                "hovered": accent > 0.5,
                "bright": brightest >= 190,
                "label": ocr_best(padded, expected_labels.get(direction, "")),
            }
        return report



# ---------------------------------------------------------------------------
# The toolbar row (moved from p2c5 by T3D; chunk 6b item N22: Fusion's panels. The
# row carries Fusion's default icons alone and never scrolls; every tool of a
# panel is in the drop-down its name opens, a family's variants in a submenu)
# ---------------------------------------------------------------------------


def show_button(run: Run, r: Result, command_id: str) -> list[int] | None:
    """The on-screen rectangle of the command's icon on the current tab's row. None, with the step's FAIL line, when the
    row shows no icon for it: a tool reached from its panel's drop-down has none (``run_from_toolbar`` takes either
    way), and a window too narrow for the row hides icons, which a 1366 px screen never does."""
    toolbar = run.toolbar()
    rect = (toolbar.get("visible") or {}).get(command_id)
    if rect is None:
        r.check(False, f"{command_id} has no icon on the {toolbar.get('tab') or 'current'} tab's toolbar row (the probe lists none in view)")
    return rect


def _click_rect(rect: list[int]) -> None:
    x, y, w, h = rect
    pyautogui.moveTo(x + w // 2, y + h // 2, duration=0.2)
    pyautogui.click()
    time.sleep(0.3)


def open_panel_menu(run: Run, r: Result, command_id: str) -> tuple[dict, str] | None:
    """Open the drop-down that lists ``command_id`` with real clicks: the panel's name on the row, then, for a variant
    of a family, the family's entry, which opens its submenu (Create > Arc). Returns the open menu as the probe gives
    it (the submenu for a variant) and its objectName; None, with the step's FAIL line, when a click opens nothing."""
    toolbar = run.toolbar()
    where = (toolbar.get("menu_of") or {}).get(command_id)
    name = (toolbar.get("panel_menus") or {}).get((where or {}).get("panel"))
    if not where or not name:
        r.check(False, f"{command_id} is in no panel's drop-down on the {toolbar.get('tab') or 'current'} tab")
        return None
    _click_rect(name)
    menu = run.app.wait_for("popup_menu", True, timeout=3.0)
    if not menu or menu.get("name") != f"menu:{where['panel']}":
        r.check(False, f"a click on the {where['panel']} panel's name did not open its drop-down (the probe's popup: {(menu or {}).get('name')})")
        return None
    time.sleep(0.35)
    if not where.get("group"):
        return menu, menu["name"]
    group = (menu.get("actions") or {}).get(where["group"])
    if not group:
        r.check(False, f"the {where['panel']} drop-down has no {where['group']} entry ({list(menu.get('actions') or {})})")
        pyautogui.press("esc")
        return None
    _click_rect(group["rect"])
    submenu_name = f"menu:{where['panel']}:{where['group'][len('group:'):]}"
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        menu = run.app.read().get("popup_menu")
        if menu and menu.get("name") == submenu_name:
            time.sleep(0.35)
            return run.app.read().get("popup_menu") or menu, submenu_name
        time.sleep(0.1)
    r.check(False, f"a click on {group.get('text')} did not open its submenu (the probe's popup: {(menu or {}).get('name')})")
    pyautogui.press("esc", presses=2, interval=0.15)
    return None


def run_from_menu(run: Run, r: Result, command_id: str, label: str = "", shot: str = "") -> bool:
    """A command run from its panel's drop-down by real clicks (``open_panel_menu``), its entry read through UI
    Automation and clicked. With ``label`` the entry's reading is checked against it; with ``shot`` the open menu (the
    submenu for a variant) is grabbed and compared with its hands-on golden (``Run.shot_region``)."""
    opened = open_panel_menu(run, r, command_id)
    if opened is None:
        return False
    menu, menu_name = opened
    item = (menu.get("actions") or {}).get(f"action:{command_id}")
    if not item:
        r.check(False, f"{label or command_id} is not in the drop-down ({list(menu.get('actions') or {})})")
        pyautogui.press("esc", presses=2, interval=0.15)
        return False
    if shot:
        _image, _origin, path = run.shot_region(shot, menu["rect"])
        r.screenshots.append(path)
    control = run.control(f"action:{command_id}", within=menu_name)
    if control is not None:
        if label:
            r.check(text_matches(control.name, label, 0.7), f"the drop-down lists {label} ('{control.name}')")
        run.click_control(control)
    else:
        r.check(False, f"the drop-down lists {label or command_id}: UI Automation found no {command_id} entry in {menu_name} (the probe's rectangle clicked instead)")
        _click_rect(item["rect"])
    run.app.wait_for("popup_menu", False, timeout=3.0)
    time.sleep(0.35)
    return True


def run_from_toolbar(run: Run, r: Result, command_id: str) -> bool:
    """A command run from the toolbar the way the user reaches it: a click on its icon where the row shows one, else
    its panel's name and its entry in the drop-down. False, with the step's FAIL line, when neither is there."""
    rect = (run.toolbar().get("visible") or {}).get(command_id)
    if rect is not None:
        _click_rect(rect)
        return True
    return run_from_menu(run, r, command_id)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def write_report(results: list[Result], notes: list[str], out_dir: Path, title: str) -> Path:
    notes = [*notes, *PAUSES]  # the idle-input waits since the last report (decision 215)
    PAUSES.clear()
    lines = [f"# {title} hands-on check (automated)", "", f"Run on {time.strftime('%Y-%m-%d %H:%M')} with real mouse and keyboard input (pyautogui); every verdict is judged from the screenshots in this folder.", ""]
    for note in notes:
        lines.append(f"- {note}")
    lines += ["", "| Step | Action | Expected | Observed | Verdict | Screenshots |", "|---|---|---|---|---|---|"]
    for r in results:
        observed = "<br>".join(o.replace("|", "\\|") for o in r.observed)
        shots = "<br>".join(f"[{Path(p).name}]({Path(p).name})" for p in r.screenshots)
        lines.append(f"| {r.step} | {r.action} | {r.expected.replace('|', '\\|')} | {observed} | **{r.verdict}** | {shots} |")
    counts = {v: sum(1 for r in results if r.verdict == v) for v in ("PASS", "FAIL", "NEEDS-HUMAN")}
    lines += ["", f"Totals: {counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NEEDS-HUMAN']} NEEDS-HUMAN.", ""]
    views = list(VIEWS.get(out_dir.name, {}).values())
    lines += report.views_section(views, not_compared=NOT_COMPARED.get(out_dir.name, {}))  # only the FAIL and NEW-VIEW images (D4)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "REPORT.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report.write_summary(out_dir, out_dir.name, [r.verdict for r in results], views, stopped_by(notes))
    return path


def stopped_by(notes: list[str]) -> str:
    """Why a run stopped early: the input guard's or the fail-safe's note, one for an app that did not start, or ""."""
    return next((n for n in notes if n.startswith(("STOPPED by the input guard", "STOPPED: ", "ABORTED by the mouse fail-safe"))), "")


def ocr_words(image: Image.Image, scale: int = 2) -> list[tuple[str, tuple[int, int, int, int]]]:
    """Every word OCR finds with its box in the image's own pixels."""
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter

    if image.width == 0 or image.height == 0:
        return []
    big = image.convert("RGBA").resize((image.width * scale, image.height * scale), Image.LANCZOS)
    writer = DataWriter()
    writer.write_bytes(big.tobytes())
    bitmap = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.RGBA8, big.width, big.height)

    async def run():
        return await _ocr_engine().recognize_async(bitmap)

    result = asyncio.run(run())
    words = []
    for line in result.lines:
        for word in line.words:
            r = word.bounding_rect
            words.append((word.text, (int(r.x / scale), int(r.y / scale), int(r.width / scale), int(r.height / scale))))
    return words


def _blank_summary(chunk: str, **why) -> dict:
    return {"chunk": chunk, "steps": dict.fromkeys(report.VERDICTS, 0), "views": dict.fromkeys(report.STATES, 0), "shown": [], "stopped": "", **why}


def run_all(start: str, with_phase1: bool, rest: list[str]) -> int:
    """Every chunk's script in one go (D6, chunk 6 item T3): p2c1 to p2c6b in order, Phase 1's chunk5 first with
    ``with_phase1``, each with a fresh app and its own report, one idle-input wait at the start (the first app's
    launch; no option skips it, M-H's review), later launches and inputs pausing only for ``.gate/dwayne-here`` or
    input from outside the run (decision 215). ``start`` resumes at a
    chunk: the chunks before it are not run (chunk5 runs only from the beginning) and their summaries from the earlier
    run go into the table, marked so. A chunk the input guard or the fail-safe stops ends the whole run; a script that
    raises (an app that never started) is recorded as failed and the run goes on with the next chunk, each having its
    own app. ``handson_out/all/REPORT.md`` is written in every case, from what ran (T3's first review, findings 4
    and 5). Returns 1 when a chunk stopped or failed, else 0."""
    import importlib

    if any(a.startswith("--steps") for a in rest):
        raise SystemExit("--all runs every step of every chunk: --steps is not taken")
    if "--no-countdown" in rest:
        raise SystemExit("--no-countdown is gone: a run starts only once 5 minutes pass with no mouse or keyboard input (decision 215)")
    ordered = (["chunk5"] if with_phase1 else []) + list(ALL_CHUNKS)
    first = 0 if start == ALL_CHUNKS[0] else ordered.index(start)
    summaries, notes = [], []
    for chunk in ordered[:first]:
        path = OUT_ROOT / chunk / "summary.json"
        if path.is_file():
            summaries.append({**json.loads(path.read_text(encoding="utf-8")), "earlier": True})
        else:
            notes.append(f"{chunk}: not run (the run resumed at {start}) and no summary of it from an earlier run.")
    chunks = ordered[first:]
    began, ran, ended = time.time(), 0, False
    try:
        for chunk in chunks:
            started = time.time()
            summary_path = OUT_ROOT / chunk / "summary.json"
            summary_path.unlink(missing_ok=True)
            summary = None
            try:
                importlib.import_module(f"handson.{chunk}").main(rest)  # the run's one start wait is the first launch's (M-H)
            except pyautogui.FailSafeException as exc:  # a guard's or the fail-safe's stop outside the script's own handler
                summary = _blank_summary(chunk, stopped=f"{type(exc).__name__}: {exc}")
            except Exception as exc:  # noqa: BLE001 - one chunk's failure is recorded; the next chunk has its own app
                summary = _blank_summary(chunk, failed=f"the script raised {exc!r}")
            if summary is None:
                if summary_path.is_file():
                    summary = json.loads(summary_path.read_text(encoding="utf-8"))
                else:
                    summary = _blank_summary(chunk, failed="the script wrote no summary")
            summaries.append(summary)
            ran += 1
            notes.append(f"{chunk}: {(time.time() - started) / 60:.1f} min")
            if summary.get("stopped"):


                notes.append(f"The run stopped at {chunk}: {summary['stopped']}")
                break
        ended = True
    finally:
        if not ended:
            notes.append("The run was interrupted (the report holds the chunks that finished).")
        notes.append(f"In all: {(time.time() - began) / 60:.1f} min for {ran} of {len(chunks)} chunk(s) run this time.")
        out = OUT_ROOT / "all"
        out.mkdir(parents=True, exist_ok=True)
        path = out / "REPORT.md"
        path.write_text(report.combined(summaries, time.strftime("%Y-%m-%d %H:%M"), notes), encoding="utf-8")
        print(f"report: {path}")
    return 0 if all(not (s.get("stopped") or s.get("failed")) for s in summaries if not s.get("earlier")) else 1


def main() -> int:
    """Launcher: ``--chunk p2c5`` (default), ``p2c6``, ``p2c4``, ``p2c3``, ``p2c2``, ``p2c1``
    or ``chunk5``, or ``--all`` (``--from``, ``--with-phase1``); the rest of the
    arguments go to the chunk's own parser."""
    parser = argparse.ArgumentParser(description="Automated hands-on check (real OS input, verdicts from pixels)")
    parser.add_argument("--chunk", default="p2c5", choices=("chunk5", *ALL_CHUNKS), help="which chunk's checklist to run")
    parser.add_argument("--all", action="store_true", help="every Phase 2 chunk's script in order (D6): handson_out/all/REPORT.md")
    parser.add_argument("--from", dest="start", default=ALL_CHUNKS[0], choices=ALL_CHUNKS, help="with --all: resume at this chunk")
    parser.add_argument("--with-phase1", action="store_true", help="with --all: Phase 1's chunk5 first")
    args, rest = parser.parse_known_args()
    if args.all:
        return run_all(args.start, args.with_phase1, rest)
    if args.chunk == "chunk5":
        from handson import chunk5

        return chunk5.main(rest)
    if args.chunk == "p2c1":
        from handson import p2c1

        return p2c1.main(rest)
    if args.chunk == "p2c2":
        from handson import p2c2

        return p2c2.main(rest)
    if args.chunk == "p2c3":
        from handson import p2c3

        return p2c3.main(rest)
    if args.chunk == "p2c4":
        from handson import p2c4

        return p2c4.main(rest)
    if args.chunk == "p2c6b":
        from handson import p2c6b

        return p2c6b.main(rest)
    if args.chunk == "p25c1":
        from handson import p25c1

        return p25c1.main(rest)
    if args.chunk == "p2c6":
        from handson import p2c6

        return p2c6.main(rest)
    from handson import p2c5

    return p2c5.main(rest)
