# Draft for tests/ui/real_pointer.py (session 4c, the real-cursor fault)
"""The real OS pointer for the end-to-end tests (Phase 1: the hover travels
through the window system). The pointer and the foreground are shared with
whoever sits at the PC, so a wait for the canvas to see the pointer that
runs out says why in plain English: the pointer was moved outside the test,
another window took the foreground, another window lies over the canvas,
or (none of those) the canvas did not see a real hover."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from PySide6.QtCore import QPoint
from PySide6.QtGui import QCursor
from PySide6.QtTest import QTest

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.WindowFromPoint.argtypes = [wintypes.POINT]
_user32.WindowFromPoint.restype = wintypes.HWND
_user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
_user32.GetAncestor.restype = wintypes.HWND
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
GA_ROOT = 2


def _title(hwnd) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    _user32.GetWindowTextW(hwnd, buffer, 256)
    return buffer.value or "a window with no title"


def _root(hwnd):
    return _user32.GetAncestor(hwnd, GA_ROOT) if hwnd else None


def why_no_hover(canvas, target: QPoint, moved_to: QPoint | None) -> str:
    window = canvas.window()
    own = int(window.winId())
    if moved_to is not None:
        return (f"The pointer was moved outside the test: it was put on the canvas at {target.toTuple()} "
                f"and went to {moved_to.toTuple()} during the wait")
    foreground = _root(_user32.GetForegroundWindow())
    if foreground and int(foreground) != own:
        return f"Another window took the foreground during the wait: '{_title(foreground)}'"
    ratio = window.screen().devicePixelRatio()
    under = _root(_user32.WindowFromPoint(wintypes.POINT(round(target.x() * ratio), round(target.y() * ratio))))
    if under and int(under) != own:
        return f"Another window lies over the canvas at {target.toTuple()}: '{_title(under)}'"
    return (f"The canvas did not see the real pointer at {target.toTuple()}, though the pointer is there "
            f"and the window is in front")


def hover_with_real_cursor(canvas, point: QPoint, qtbot, timeout: int = 3000) -> None:
    """Move the real pointer onto ``point`` and wait for the canvas to see it."""
    QCursor.setPos(canvas.mapToGlobal(point))
    QTest.qWait(50)
    target = canvas.mapToGlobal(point + QPoint(1, 0))
    QCursor.setPos(target)
    moved: list[QPoint] = []

    def seen() -> bool:
        pos = QCursor.pos()
        if pos != target and not moved:
            moved.append(pos)
        return canvas.underMouse() or canvas.hovered is not None

    try:
        qtbot.waitUntil(seen, timeout=timeout)
    except qtbot.TimeoutError:
        raise AssertionError(why_no_hover(canvas, target, moved[0] if moved else None)) from None
