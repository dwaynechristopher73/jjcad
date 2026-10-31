"""Evidence for an explore pass (Phase 2 chunk 6 item T4): one screenshot of the JJ CAD window and the state dump
beside it, named by the finding.

Usage (from the repo root, inside .venv, with ``pip install -e .[handson]``, the app running and in front)::

    python tools/explore/evidence.py 03-fillet-undo                  # handson_out/p2c6/explore/03-fillet-undo.png
    python tools/explore/evidence.py 03-fillet-undo --chunk p2c5     # another chunk's folder
    python tools/explore/evidence.py 03-fillet-undo --pid 12345      # the app's process, when two JJ CADs are open

The name is ``NN-short-name``: two digits, a dash, then lower-case letters, digits and dashes, so the evidence files sort
in the order the findings were made and FINDINGS.md can cite them. The screenshot covers the app's windows only, found
the way the input guard owns a window (``tools/handson/driver.py``, ``App.owns``): every visible top-level window with
"JJ CAD" in its title, all of one process (``--pid`` names it when two apps are open; a crash box and the main window
of one process are captured together, as the union of their frames), none minimized, and that process in front
(the driver's ``foreground_owner``), so whatever covers the app is never saved as its evidence. The frame is the DWM
extended frame (no invisible resize border) clipped to the virtual screen, grabbed with PIL over every monitor. Beside
the PNG the helper copies the state dump the app keeps in the file ``JJCAD_STATE_DUMP`` names (chunk 6 item T1;
``--state`` overrides; without either, ``handson_out/<chunk>/explore/state.json``, where the template starts the app)
as ``NN-short-name.state.json``, before the grab so no PNG is ever left without its dump, and prints one summary line
from it, so the pass reads its numbers from the dump and never opens the image again (the chunk 5 lessons,
``docs/testing/explore-pass.md``). Standard library only until the capture, which imports the driver (pyautogui) and
PIL on demand; a refusal is one plain sentence and exit code 2. No product code.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import shutil
import sys
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[2]  # tools/explore/evidence.py -> the repo root
OUT_ROOT = REPO / "handson_out"
NAME = re.compile(r"^\d\d-[a-z0-9][a-z0-9-]*$")
DEFAULT_CHUNK = "p2c6"
TITLE_MARK = "JJ CAD"
DWMWA_EXTENDED_FRAME_BOUNDS = 9
SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN = 76, 77, 78, 79


class Refused(SystemExit):
    """The helper stops with a plain-English sentence and exit code 2."""

    def __init__(self, sentence: str) -> None:
        super().__init__(2)
        self.sentence = sentence


class Window(NamedTuple):
    """A visible top-level JJ CAD window: its handle, process, title, frame (left, top, width, height) and whether it
    is minimized."""

    hwnd: int
    pid: int
    title: str
    rect: tuple[int, int, int, int]
    minimized: bool = False


def check_name(name: str) -> str:
    """The finding's name, ``NN-short-name``; anything else is refused with the reason."""
    if not NAME.match(name):
        raise Refused(
            f"The name '{name}' is not NN-short-name: two digits, a dash, then lower-case letters, digits and dashes "
            "(for example 03-fillet-undo), so the evidence sorts in the order of the findings."
        )
    return name


def summary(state: dict) -> str:
    """One line from the state dump: the mode, the sketch and its running tool, the entity count and the degrees-of-freedom
    label (``jjcad/core/state.py``'s schema); outside a sketch, the 3D selection instead."""
    mode = state.get("mode") or "model"
    sketch = state.get("sketch")
    if not sketch:
        selected = state.get("selection") or []
        return f"{mode}: no sketch open, {len(selected)} selected"
    tool = sketch.get("tool") or "no tool"
    entities = len(sketch.get("entities") or {})
    label = (sketch.get("solve") or {}).get("label") or "no solve label"
    return f"{mode}: {sketch.get('name') or 'sketch'}, {tool}, {entities} entities, {label}"


def default_state(chunk: str) -> Path:
    """Where the template starts the app's dump when ``JJCAD_STATE_DUMP`` is not set in the helper's own shell."""
    return OUT_ROOT / chunk / "explore" / "state.json"


def check_state(state_path: Path) -> Path:
    """The dump's path, which must exist before anything is captured, so no PNG is ever left without its dump."""
    if not state_path.is_file():
        raise Refused(
            f"No state dump at {state_path}: start the app with JJCAD_STATE_DUMP set to that path (chunk 6 item T1), "
            "with its folder created first, or name the dump with --state."
        )
    return state_path


def save_state(state_path: Path, dest: Path) -> dict:
    """Copy the dump beside the evidence and return what it holds; a dump that is not JSON is refused, not read as empty."""
    shutil.copyfile(state_path, dest)
    try:
        return json.loads(dest.read_text(encoding="utf-8"))
    except ValueError:
        dest.unlink(missing_ok=True)
        raise Refused(f"The state dump at {state_path} could not be read as JSON; wait a moment for the app to rewrite it and try again.") from None


def choose(windows: list[Window], pid: int | None, front: int) -> tuple[int, str, tuple[int, int, int, int]]:
    """The one app to capture: its process, its title and the union of its windows' frames. Refused when no JJ CAD window
    is open, when two apps are open and ``--pid`` names neither, when a window is minimized, or when the process in front
    (``front``) is another program's, whose window would be saved as the app's evidence."""
    if pid is not None:
        windows = [w for w in windows if w.pid == pid]
    if not windows:
        raise Refused(f"No JJ CAD window is open{f' for process {pid}' if pid else ''}: start the app (and keep it in front), or check --pid.")
    owners = sorted({w.pid for w in windows})
    if len(owners) > 1:
        seen = "; ".join(f"'{w.title}' (process {w.pid})" for w in windows)
        raise Refused(f"{len(owners)} JJ CAD apps are open: {seen}. Name the one to capture with --pid.")
    owner = owners[0]
    if any(w.minimized for w in windows):
        raise Refused(f"The JJ CAD window of process {owner} is minimized: restore it and bring it to the front, then try again.")
    if front != owner:
        raise Refused(
            f"The window in front belongs to process {front}, not to JJ CAD (process {owner}): bring the app to the front, then try again, so nothing else is saved as its evidence."
        )
    left = min(w.rect[0] for w in windows)
    top = min(w.rect[1] for w in windows)
    right = max(w.rect[0] + w.rect[2] for w in windows)
    bottom = max(w.rect[1] + w.rect[3] for w in windows)
    title = " + ".join(w.title for w in windows)
    return owner, title, (left, top, right - left, bottom - top)


def clip(rect: tuple[int, int, int, int], screen: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """The frame clipped to the (virtual) screen; a frame wholly off it is refused."""
    x, y, w, h = rect
    sx, sy, sw, sh = screen
    left, top = max(x, sx), max(y, sy)
    right, bottom = min(x + w, sx + sw), min(y + h, sy + sh)
    if right <= left or bottom <= top:
        raise Refused(f"The JJ CAD window at {rect} is off the screen {screen}: move it onto a monitor, then try again.")
    return left, top, right - left, bottom - top


def _frame(user32, hwnd) -> tuple[int, int, int, int]:
    """The window's frame without the invisible resize border (DWM's extended frame), GetWindowRect as the fallback."""
    rect = wintypes.RECT()
    try:
        dwmapi = ctypes.WinDLL("dwmapi")
        got = dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), wintypes.DWORD(DWMWA_EXTENDED_FRAME_BOUNDS), ctypes.byref(rect), ctypes.sizeof(rect)) == 0
    except OSError:
        got = False
    if not got:
        user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def app_windows(pid: int | None = None) -> list[Window]:
    """Every visible top-level window whose title has "JJ CAD" in it (and whose process is ``pid`` when given); the
    driver's ``window_owner`` reads the process and the title."""
    sys.path.insert(0, str(REPO / "tools"))
    from handson.driver import window_owner  # noqa: PLC0415 - pyautogui and numpy only when a capture is asked for

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    found: list[Window] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            owner, title = window_owner(hwnd)
            if TITLE_MARK in title and (pid is None or owner == pid):
                found.append(Window(int(hwnd), owner, title, _frame(user32, hwnd), bool(user32.IsIconic(hwnd))))
        return True

    user32.EnumWindows(each, 0)
    return found


def front_pid() -> int:
    """The process of the window in front (the driver's ``foreground_owner``)."""
    sys.path.insert(0, str(REPO / "tools"))
    from handson.driver import foreground_owner  # noqa: PLC0415

    return foreground_owner()[0]


def virtual_screen() -> tuple[int, int, int, int]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    return tuple(user32.GetSystemMetrics(m) for m in (SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN))  # type: ignore[return-value]


def capture_window(dest: Path, pid: int | None = None) -> tuple[int, str]:
    """Screenshot the app's windows (``choose``) into ``dest`` over every monitor; (pid, title)."""
    try:
        owner, title, rect = choose(app_windows(pid), pid, front_pid())
        from PIL import ImageGrab  # noqa: PLC0415 - Pillow, the dev extra

        x, y, w, h = clip(rect, virtual_screen())
        ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True).save(dest)
    except ImportError as exc:
        raise Refused(f"The capture needs the handson extra and Pillow ({exc.name} is missing): pip install -e .[handson] inside .venv.") from None
    except OSError as exc:
        raise Refused(f"The capture failed: {exc}") from None
    return owner, title


def main(argv: list[str] | None = None, grab: Callable[[Path, int | None], tuple[int, str]] = capture_window) -> int:
    parser = argparse.ArgumentParser(description="one screenshot of the JJ CAD window and the state dump beside it, named by the finding")
    parser.add_argument("name", help="NN-short-name, for example 03-fillet-undo")
    parser.add_argument("--chunk", default=DEFAULT_CHUNK, help=f"the pass's chunk folder under handson_out (default {DEFAULT_CHUNK})")
    parser.add_argument(
        "--state", type=Path, default=None, help="the state dump (default: the file JJCAD_STATE_DUMP names, else handson_out/<chunk>/explore/state.json)"
    )
    parser.add_argument("--pid", type=int, default=None, help="the app's process, when two JJ CAD apps are open")
    args = parser.parse_args(argv)
    folder = OUT_ROOT / args.chunk / "explore"
    png, dump = folder / f"{args.name}.png", folder / f"{args.name}.state.json"
    try:
        name = check_name(args.name)
        state_path = check_state(args.state or (Path(os.environ["JJCAD_STATE_DUMP"]) if os.environ.get("JJCAD_STATE_DUMP") else default_state(args.chunk)))
        folder.mkdir(parents=True, exist_ok=True)
        png, dump = folder / f"{name}.png", folder / f"{name}.state.json"
        state = save_state(state_path, dump)
        try:
            grab(png, args.pid)
        except Refused:
            dump.unlink(missing_ok=True)  # the pair rule: no dump without its picture either
            raise
    except Refused as refused:
        print(refused.sentence, file=sys.stderr)
        return 2
    print(png)
    print(dump)
    print(summary(state))
    return 0


if __name__ == "__main__":
    sys.exit(main())
