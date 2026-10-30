"""Evidence for an explore pass (Phase 2 chunk 6 item T4): one screenshot of the JJ CAD window and the state dump
beside it, named by the finding.

Usage (from the repo root, inside .venv, with ``pip install -e .[handson]``, the app running)::

    python tools/explore/evidence.py 03-fillet-undo                  # handson_out/p2c6/explore/03-fillet-undo.png
    python tools/explore/evidence.py 03-fillet-undo --chunk p2c5     # another chunk's folder
    python tools/explore/evidence.py 03-fillet-undo --pid 12345      # the app's process, when two JJ CAD windows are open

The name is ``NN-short-name``: two digits, a dash, then lower-case letters, digits and dashes, so the evidence files sort
in the order the findings were made and FINDINGS.md can cite them. The screenshot covers the app's top-level window
only, found by its process and its title the way the input guard owns a window (``tools/handson/driver.py``,
``App.owns``: the process named, or the one JJ CAD window on the screen, and "JJ CAD" in the title); another program's
window is never captured. Beside the PNG the helper copies the state dump the app keeps in the file ``JJCAD_STATE_DUMP``
names (chunk 6 item T1; ``--state`` overrides) as ``NN-short-name.state.json`` and prints one summary line from it, so
the pass reads its numbers from the dump and never opens the image again (the chunk 5 lessons, ``docs/testing/explore-pass.md``).
Standard library only until the capture, which imports the driver (pyautogui) on demand; no product code.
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

REPO = Path(__file__).resolve().parents[2]  # tools/explore/evidence.py -> the repo root
OUT_ROOT = REPO / "handson_out"
NAME = re.compile(r"^\d\d-[a-z0-9][a-z0-9-]*$")
DEFAULT_CHUNK = "p2c6"
TITLE_MARK = "JJ CAD"


class Refused(SystemExit):
    """The helper stops with a plain-English sentence and exit code 2."""

    def __init__(self, sentence: str) -> None:
        super().__init__(2)
        self.sentence = sentence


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


def check_state(state_path: Path | None) -> Path:
    """The dump's path, which must exist before anything is captured, so no PNG is ever left without its dump."""
    if state_path is None:
        raise Refused("No state dump named: set JJCAD_STATE_DUMP when starting the app, or pass --state.")
    if not state_path.is_file():
        raise Refused(f"No state dump at {state_path}: start the app with JJCAD_STATE_DUMP set to that path (chunk 6 item T1), or name the dump with --state.")
    return state_path


def save_state(state_path: Path, dest: Path) -> dict:
    """Copy the dump beside the evidence and return what it holds ({} when it is not JSON yet)."""
    shutil.copyfile(state_path, dest)
    try:
        return json.loads(dest.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def app_windows(pid: int | None = None) -> list[tuple[int, int, str, tuple[int, int, int, int]]]:
    """Every visible top-level window whose title has "JJ CAD" in it (and whose process is ``pid`` when given): (hwnd,
    pid, title, (left, top, width, height)); the driver's ``window_owner`` reads the process and the title."""
    sys.path.insert(0, str(REPO / "tools"))
    from handson.driver import window_owner  # noqa: PLC0415 - pyautogui and numpy only when a capture is asked for

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    found: list[tuple[int, int, str, tuple[int, int, int, int]]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            owner, title = window_owner(hwnd)
            if TITLE_MARK in title and (pid is None or owner == pid):
                rect = wintypes.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                found.append((int(hwnd), owner, title, (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)))
        return True

    user32.EnumWindows(each, 0)
    return found


def capture_window(dest: Path, pid: int | None = None) -> tuple[int, str]:
    """Screenshot the one JJ CAD window (``--pid`` picks it when two are open) into ``dest``; (pid, title)."""
    windows = app_windows(pid)
    if len(windows) != 1:
        seen = "; ".join(f"'{title}' (process {owner})" for _, owner, title, _ in windows) or "none"
        raise Refused(
            f"Expected one JJ CAD window{f' of process {pid}' if pid else ''} and found {len(windows)}: {seen}. Start the app, or name its process with --pid."
        )
    _, owner, title, (x, y, w, h) = windows[0]
    import pyautogui  # noqa: PLC0415 - the handson extra, only for the capture

    pyautogui.screenshot(region=(x, y, w, h)).save(dest)
    return owner, title


def main(argv: list[str] | None = None, grab: Callable[[Path, int | None], tuple[int, str]] = capture_window) -> int:
    parser = argparse.ArgumentParser(description="one screenshot of the JJ CAD window and the state dump beside it, named by the finding")
    parser.add_argument("name", help="NN-short-name, for example 03-fillet-undo")
    parser.add_argument("--chunk", default=DEFAULT_CHUNK, help=f"the pass's chunk folder under handson_out (default {DEFAULT_CHUNK})")
    parser.add_argument("--state", type=Path, default=None, help="the state dump (default: the file JJCAD_STATE_DUMP names)")
    parser.add_argument("--pid", type=int, default=None, help="the app's process, when more than one JJ CAD window is open")
    args = parser.parse_args(argv)
    try:
        name = check_name(args.name)
        state_path = check_state(args.state or (Path(os.environ["JJCAD_STATE_DUMP"]) if os.environ.get("JJCAD_STATE_DUMP") else None))
        folder = OUT_ROOT / args.chunk / "explore"
        folder.mkdir(parents=True, exist_ok=True)
        png, dump = folder / f"{name}.png", folder / f"{name}.state.json"
        grab(png, args.pid)
        state = save_state(state_path, dump)
    except Refused as refused:
        print(refused.sentence, file=sys.stderr)
        return 2
    print(png)
    print(dump)
    print(summary(state))
    return 0


if __name__ == "__main__":
    sys.exit(main())
