"""The real OS pointer for the end-to-end tests (Phase 1: a hover travels
through the window system, the way it does for the user; ``QTest`` events
never do). The pointer and the foreground are shared with whoever sits at
the PC, so a wait for the canvas to see the pointer that runs out says why
in plain English: the pointer was moved outside the test, another window
took the foreground, another window lies over the canvas, or (none of
those) the canvas did not see a real hover. A silent timeout told nobody
which (the real-cursor fault, sessions 4c and 4d)."""

from __future__ import annotations

import ctypes
from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import QPoint
from PySide6.QtGui import QCursor

GA_ROOT = 2  # GetAncestor: the top-level window a child window belongs to
_user32 = None


def user32():
    global _user32
    if _user32 is None:
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
        _user32.WindowFromPoint.argtypes = [wintypes.POINT]
        _user32.WindowFromPoint.restype = wintypes.HWND
        _user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        _user32.GetAncestor.restype = wintypes.HWND
        _user32.GetForegroundWindow.restype = wintypes.HWND
        _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    return _user32


def _title(hwnd) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    user32().GetWindowTextW(hwnd, buffer, 256)
    return buffer.value or "a window with no title"


def _root(hwnd):
    return user32().GetAncestor(hwnd, GA_ROOT) if hwnd else None


def top_window_at(widget, point: QPoint) -> int:
    """The top-level window the OS has under ``point`` (global), as an HWND number (0 for none)."""
    ratio = widget.screen().devicePixelRatio()
    under = _root(user32().WindowFromPoint(wintypes.POINT(round(point.x() * ratio), round(point.y() * ratio))))
    return int(under) if under else 0


def why_not_seen(canvas, target: QPoint, moved_to: QPoint | None, what: str = "") -> str:
    """The plain-English reason the canvas did not see the pointer at ``target`` (global)."""
    window = canvas.window()
    own = int(window.winId())
    where = (target.x(), target.y())
    if moved_to is not None:
        return f"The pointer was moved outside the test: the test put it on the canvas at {where} and found it at {(moved_to.x(), moved_to.y())}"
    foreground = _root(user32().GetForegroundWindow())
    if foreground and int(foreground) != own:
        return f"Another window took the foreground during the wait: '{_title(foreground)}'"
    under = top_window_at(window, target)
    if under and under != own:
        return f"Another window lies over the canvas at {where}: '{_title(under)}'"
    if what:
        return f"The canvas saw the real pointer at {where} but never showed {what}, though nothing else took the pointer or the window"
    return f"The canvas did not see the real pointer at {where}, though the pointer is there and the window is in front"


def hover_with_real_cursor(canvas, point: QPoint, qtbot, until: Callable[[], bool] | None = None, what: str = "", timeout: int = 3000) -> QPoint:
    """Move the real pointer onto ``point`` (canvas coordinates), wait for
    the canvas to see it, move it one pixel on and then wait, if given, for
    ``until`` (``what`` names it in the failure). A wait that runs out fails
    with the reason. Returns where the pointer was put (global), for
    ``check_still_seen``.

    The pixel comes only once the canvas has the pointer's Enter: Qt's
    Windows plugin keeps the first move into a window for the Enter and
    gives the widget no move for it, and Windows keeps one move in the
    queue, so two placements made before it is taken arrive as one, an
    Enter with no move after it, and nothing is hovered (decision 373's
    fault of 2026-11-23, its trace of 2026-11-24; the two were 50 ms apart)."""
    place = canvas.mapToGlobal(point)
    QCursor.setPos(place)
    _wait(canvas, place, qtbot, lambda: canvas.underMouse() or canvas.hovered is not None, "", timeout)
    target = canvas.mapToGlobal(point + QPoint(1, 0))
    QCursor.setPos(target)
    if until is not None:
        _wait(canvas, target, qtbot, until, what or "what the test waited for", timeout)
    return target


def _wait(canvas, target: QPoint, qtbot, condition: Callable[[], bool], name: str, timeout: int) -> None:
    """Wait for ``condition`` with the pointer at ``target`` (global); a wait that runs out says why (``why_not_seen``)."""
    moved: list[QPoint] = []

    def check() -> bool:
        pos = QCursor.pos()
        if not moved and (pos - target).manhattanLength() > 1:
            moved.append(pos)
        return condition()

    try:
        qtbot.waitUntil(check, timeout=timeout)
    except qtbot.TimeoutError:
        raise AssertionError(why_not_seen(canvas, target, moved[0] if moved else None, name)) from None


def check_still_seen(canvas, target: QPoint, condition: Callable[[], bool], what: str) -> None:
    """Later in a test, ``condition`` (the canvas still showing what the
    hover at ``target`` gave) holds, or the failure says why."""
    if condition():
        return
    pos = QCursor.pos()
    raise AssertionError(why_not_seen(canvas, target, pos if (pos - target).manhattanLength() > 1 else None, what))
