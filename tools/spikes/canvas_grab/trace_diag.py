"""pytest plugin (session 4c diagnosis; loaded by every ``gate.py full``): a per-test trace of
the canvas: resizes, painted frames, the projection (where the origin and
a 100 mm X point land) at every ``at()`` call, mouse event and grab, and the
view-size staleness; and, at a failure, who held the keyboard (an open pop-up,
the focus, the active window, Windows' foreground window: ``_keyboard_state``).
The trace is written only for a test that fails; one that fails in a pytest-xdist worker (item M-R25) is
written to the worker's own log beside the run's (``trace-gw0.log``), so two workers never write one file."""

from __future__ import annotations

import os
import sys
import time

import pytest
from PySide6.QtCore import QEvent, QObject

LOG = os.environ.get("TRACE_DIAG_LOG", "trace_diag.log")
_trace: list[str] = []
_t0 = [time.perf_counter()]
_last_grab: list = []
_current: list = [None]  # the canvas of the test now running


def _blue(image) -> int:
    n = 0
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            c = image.pixelColor(x, y)
            n += c.blue() >= 120 and c.blue() > c.red() + 40 and c.green() > c.red()
    return n


def _note(canvas, what: str) -> None:
    import shiboken6

    if not shiboken6.isValid(canvas):  # the canvas of a window the test closed: its C++ side is gone (a pick by the next window's)
        return
    sig = "-"
    scene = getattr(canvas, "scene", None)
    if scene is not None and scene.is_attached:
        try:
            sig = f"{scene.project(0, 0, 0)} {scene.project(100, 0, 0)} view {scene.size()}"
        except Exception as exc:  # noqa: BLE001
            sig = f"? {exc}"
    ratio = canvas.devicePixelRatioF()
    _trace.append(f"{(time.perf_counter() - _t0[0]) * 1000:8.1f} ms f{canvas.frame_count:<4} widget {round(canvas.width() * ratio)}x{round(canvas.height() * ratio)} proj {sig}: {what}")


class _Watch(QObject):
    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        canvas.frame_painted.connect(lambda: _note(canvas, "frame painted"))

    def eventFilter(self, obj, event):  # noqa: N802
        kind = event.type()
        if kind == QEvent.Type.Resize:
            _note(self.canvas, f"resize event {event.oldSize().toTuple()} -> {event.size().toTuple()}")
        elif kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            _note(self.canvas, f"{kind.name} at {event.position().toPoint().toTuple()}")
        elif kind == QEvent.Type.MouseMove:  # decision 373: a hover lost leaves its moves, before the canvas handles each
            _note(self.canvas, f"{kind.name} at {event.position().toPoint().toTuple()} (hovered {getattr(self.canvas, 'hovered', None)!r})")
        elif kind in (QEvent.Type.Enter, QEvent.Type.Leave):
            _note(self.canvas, f"{kind.name} (hovered {getattr(self.canvas, 'hovered', None)!r})")
        return False


def _wrap_pick() -> None:
    """The scene's picks noted with their answer (once; the canvas of the running test is ``_current``)."""
    module = sys.modules.get("jjcad.ui.viewer.scene")
    if module is None or getattr(module.Scene.pick, "_trace", False):
        return
    original = module.Scene.pick

    def pick(self, px, py):
        found = original(self, px, py)
        if _current[0] is not None:
            _note(_current[0], f"pick({px}, {py}) -> {found!r}")
        return found

    pick._trace = True
    module.Scene.pick = pick


def _wrap_module(module) -> None:
    at = getattr(module, "at", None)
    if at is not None and not getattr(at, "_trace", False):
        def at_trace(canvas, session, x, y, _at=at):
            p = _at(canvas, session, x, y)
            _note(canvas, f"at({x:.2f}, {y:.2f}) -> {p.toTuple()}")
            return p
        at_trace._trace = True
        module.at = at_trace
    grab = getattr(module, "grab_canvas", None)
    if grab is not None and not getattr(grab, "_trace", False):
        def grab_trace(window, canvas, _grab=grab):
            _note(canvas, "grab")
            out = _grab(window, canvas)
            _last_grab[:] = [window, canvas, _grab, out[0]]
            return out
        grab_trace._trace = True
        module.grab_canvas = grab_trace


def pytest_runtest_setup(item):
    _trace.clear()
    _last_grab.clear()
    _current[0] = None
    _t0[0] = time.perf_counter()
    for name, module in list(sys.modules.items()):
        if name.startswith("tests.ui") and module is not None:
            _wrap_module(module)


class _OverlayWatch(QObject):
    def __init__(self, overlay, canvas):
        super().__init__(overlay)
        self.overlay, self.canvas = overlay, canvas

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() in (QEvent.Type.Paint, QEvent.Type.Resize, QEvent.Type.Move):
            _note(self.canvas, f"overlay {event.type().name} geometry {self.overlay.geometry().getRect()} canvas at {self.canvas.mapTo(self.overlay.parentWidget(), self.canvas.rect().topLeft()).toTuple()}")
        return False


def pytest_runtest_call(item):
    canvas = item.funcargs.get("canvas") if hasattr(item, "funcargs") else None
    if canvas is not None:
        _current[0] = canvas
        _wrap_pick()
        watch = _Watch(canvas)
        canvas.installEventFilter(watch)
        overlay = getattr(canvas.window(), "canvas_overlay", None)
        if overlay is not None:
            overlay.installEventFilter(_OverlayWatch(overlay, canvas))
        _note(canvas, "test body starts")


def _widget(widget) -> str:
    return "none" if widget is None else f"{type(widget).__name__} {widget.objectName()!r}"


def _keyboard_state(item) -> str:
    """Who held the keyboard when the test failed: an open pop-up (it takes the window's keys), the focus, the active
    window, whether the test's own window is the active one, and the operating system's foreground window. Read only
    once a test has failed (chunk 6b, S183: the full gate's fault of 2026-11-13 was a combo box's list left open)."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return "at the failure: no QApplication"
    popup = app.activePopupWidget()
    owner = popup.parentWidget() if popup is not None else None
    window = item.funcargs.get("window") if hasattr(item, "funcargs") else None
    parts = [
        f"pop-up {_widget(popup)}" + (f" of {_widget(owner)}" if owner is not None else ""),
        f"focus {_widget(app.focusWidget())}",
        f"active window {_widget(app.activeWindow())}",
        "the test's window " + ("not a fixture of this test" if window is None else "active" if window.isActiveWindow() else "NOT active"),
    ]
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        hwnd = user32.GetForegroundWindow()
        title = ctypes.create_unicode_buffer(200)
        user32.GetWindowTextW(hwnd, title, 200)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        parts.append(f"Windows' foreground window {title.value!r} of " + ("this test run" if pid.value == os.getpid() else f"another process (pid {pid.value})"))
    return "at the failure: " + "; ".join(parts)


def log_of(config) -> str:
    """The log a failed test's trace goes to: the run's, or the worker's own beside it."""
    worker = getattr(config, "workerinput", {}).get("workerid", "")
    stem, suffix = os.path.splitext(LOG)
    return f"{stem}-{worker}{suffix}" if worker else LOG


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        log = log_of(item.config)
        try:  # first, before the half-second regrab below lets anything change
            _trace.append(_keyboard_state(item))
        except Exception as exc:  # noqa: BLE001
            _trace.append(f"at the failure: the keyboard's state could not be read: {exc}")
        if _last_grab:
            from PySide6.QtWidgets import QApplication

            window, canvas, grab, before = _last_grab
            try:
                end = time.perf_counter() + 0.5
                while time.perf_counter() < end:
                    QApplication.processEvents()
                    time.sleep(0.01)
                after = grab(window, canvas)[0]
                same = before.size() == after.size()
                diff = sum(1 for y in range(0, after.height(), 2) for x in range(0, after.width(), 2) if same and before.pixel(x, y) != after.pixel(x, y)) if same else -1
                _note(canvas, f"a grab 500 ms after the failure: {diff} of {(after.width() // 2) * (after.height() // 2)} sampled pixels differ from the test's last grab (blue {_blue(before)} then {_blue(after)})")
                before.save(log + f".{item.name}.last.png")
                after.save(log + f".{item.name}.later.png")
            except Exception as exc:  # noqa: BLE001
                _trace.append(f"regrab failed: {exc}")
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"===== {item.nodeid}\n" + "\n".join(_trace) + f"\n--- {str(call.excinfo.value)[:300]}\n")
