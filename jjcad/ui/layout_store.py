"""Saved window and dock layout: ``<app data>/layout.json``.

What is saved: the window's frame and client rectangles, whether it was
maximized, the screen it was on (name and geometry), Qt's dock state (dock
sides, widths, floating positions, hidden docks), the list of hidden
docks and the list of docks minimized to their title bar (the Sketch
Palette, remembered across restarts as the other panels are: session 4f
fix 5; a file without the list has none). ``MainWindow`` writes it shortly after every change and on close, and
restores it on the next launch.

Writing is atomic: the file is written to a temporary name beside the
target and then replaced, so a crash during the write cannot leave a
half-written file. Reading validates every field; anything wrong raises
``LayoutError`` and the window falls back to the default layout, with a
status bar message, rather than opening somewhere odd.

Screens: ``ScreenInfo`` describes a monitor (name and available area, that
is the screen minus the taskbar). ``choose_screen`` picks the monitor a
saved rectangle belongs to, by name first, then by the rectangle's centre,
then the primary screen, so a layout saved on a monitor that is gone comes
back on one that exists. ``fit_rect`` shrinks and moves a rectangle so it
lies fully inside an area: the window never opens off screen.
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QRect
from PySide6.QtGui import QGuiApplication

from jjcad.core.logging_setup import app_data_dir

log = logging.getLogger(__name__)

LAYOUT_FILE = "layout.json"
SCHEMA_VERSION = 1
FALLBACK_MESSAGE = "Saved window layout could not be read, default layout used"


class LayoutError(ValueError):
    """The saved layout file is missing fields, malformed or of another version."""

    code = "ui.layout.invalid"


@dataclass(frozen=True)
class ScreenInfo:
    name: str
    available: QRect  # usable area: the screen minus the taskbar

    def contains_centre(self, rect: QRect) -> bool:
        return self.available.contains(rect.center())


def current_screens() -> list[ScreenInfo]:
    """Every connected monitor, primary first."""
    primary = QGuiApplication.primaryScreen()
    screens = list(QGuiApplication.screens())
    if primary in screens:
        screens.remove(primary)
        screens.insert(0, primary)
    return [ScreenInfo(s.name(), QRect(s.availableGeometry())) for s in screens]


def layout_path() -> Path:
    return app_data_dir() / LAYOUT_FILE


# -- file ---------------------------------------------------------------------


def write_json(path: Path, data: dict[str, Any]) -> None:
    """Write ``data`` so that ``path`` is either the old file or the complete
    new one, never a partial write (temporary file, flush, then replace)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _rect(value: Any, name: str, allow_empty: bool = False) -> list[int]:
    if not (isinstance(value, list) and len(value) == 4 and all(isinstance(v, int) and not isinstance(v, bool) for v in value)):
        raise LayoutError(f"{name} is not a list of four integers")
    if not allow_empty and (value[2] <= 0 or value[3] <= 0):
        raise LayoutError(f"{name} has no size")
    return list(value)


def validate(data: Any) -> dict[str, Any]:
    """Check a loaded layout dictionary; raise ``LayoutError`` on anything off."""
    if not isinstance(data, dict):
        raise LayoutError("the layout file does not hold an object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise LayoutError(f"layout schema {data.get('schema_version')!r} is not {SCHEMA_VERSION}")
    out: dict[str, Any] = {"schema_version": SCHEMA_VERSION}
    out["frame"] = _rect(data.get("frame"), "frame")
    out["client"] = _rect(data.get("client"), "client")
    if not isinstance(data.get("maximized"), bool):
        raise LayoutError("maximized is not true or false")
    out["maximized"] = data["maximized"]
    screen = data.get("screen")
    if not isinstance(screen, dict) or not isinstance(screen.get("name"), str):
        raise LayoutError("screen is missing or has no name")
    out["screen"] = {"name": screen["name"], "geometry": _rect(screen.get("geometry"), "screen geometry")}
    state = data.get("dock_state", "")
    if not isinstance(state, str):
        raise LayoutError("dock_state is not a string")
    try:
        out["dock_state"] = base64.b64decode(state, validate=True) if state else b""
    except (binascii.Error, ValueError) as exc:
        raise LayoutError(f"dock_state is not base64: {exc}") from None
    hidden = data.get("hidden_docks", [])
    if not (isinstance(hidden, list) and all(isinstance(h, str) for h in hidden)):
        raise LayoutError("hidden_docks is not a list of names")
    out["hidden_docks"] = list(hidden)
    floating = data.get("floating_docks", {})
    if not isinstance(floating, dict):
        raise LayoutError("floating_docks is not an object")
    out["floating_docks"] = {str(k): _rect(v, f"floating dock {k}") for k, v in floating.items()}
    minimized = data.get("minimized_docks", [])
    if not (isinstance(minimized, list) and all(isinstance(m, str) for m in minimized)):
        raise LayoutError("minimized_docks is not a list of names")
    out["minimized_docks"] = list(minimized)
    return out


def read_layout(path: Path) -> dict[str, Any] | None:
    """The saved layout, None when there is none yet; ``LayoutError`` when
    the file cannot be used."""
    path = Path(path)
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise LayoutError(f"{path.name} could not be read: {exc}") from None
    return validate(data)


def encode_state(state: bytes) -> str:
    return base64.b64encode(bytes(state)).decode("ascii")


# -- geometry -------------------------------------------------------------------


def choose_screen(screens: list[ScreenInfo], name: str, rect: QRect) -> ScreenInfo:
    """The monitor a saved rectangle belongs to: the one with the saved
    name, else the one holding the rectangle's centre, else the primary."""
    if not screens:
        raise ValueError("no screens")
    for screen in screens:
        if name and screen.name == name:
            return screen
    for screen in screens:
        if screen.contains_centre(rect):
            return screen
    return screens[0]


def fit_rect(rect: QRect, area: QRect) -> QRect:
    """``rect`` shrunk to ``area``'s size where it is larger, then moved so
    it lies fully inside ``area``."""
    width = min(rect.width(), area.width())
    height = min(rect.height(), area.height())
    x = min(max(rect.x(), area.left()), area.left() + area.width() - width)
    y = min(max(rect.y(), area.top()), area.top() + area.height() - height)
    return QRect(x, y, width, height)


def rect_list(rect: QRect) -> list[int]:
    return [rect.x(), rect.y(), rect.width(), rect.height()]
