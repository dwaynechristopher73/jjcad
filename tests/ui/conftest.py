"""UI fixtures: a registry with the built-in solid, shell and viewer
plugins, a session, the host window, and the canvas with a live OpenGL
scene."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QGuiApplication, QImage, QMouseEvent
from PySide6.QtWidgets import QApplication

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.session import Session
from jjcad.ui.main_window import MainWindow
from jjcad.ui.app import apply_theme
from tests.conftest import QT_PLATFORM

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "test-output"  # actual images on failure, uploaded by CI


def pytest_collection_modifyitems(config, items):
    """The golden tests run only where the machine profile matches (chunk 6 item T2, ``tests/ui/golden.py``)."""
    from tests.ui.golden import deselect

    deselect(config, items)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    """Replay parity (Phase 2.5 item E3b, ``tests/replay_parity.py``): once a UI test's body has passed, and while
    its window is still open, the steps its session's record of commands holds since the test began are replayed
    with no window and the two state dumps compared. A test whose record holds a step made outside ``execute`` is
    counted, not compared; the count is printed at the run's end."""
    from tests import replay_parity

    session = item.funcargs.get("session")
    mark = replay_parity.begin(session)
    result = yield  # a test that failed raises here: there is nothing to compare
    try:
        replay_parity.end(session, mark, item.nodeid)
    except replay_parity.ParityError as exc:
        pytest.fail(str(exc), pytrace=False)
    return result


def pytest_terminal_summary(terminalreporter):
    from tests import replay_parity, untyped_steps

    if replay_parity.compared or replay_parity.not_compared:
        terminalreporter.write_line(replay_parity.summary())
    line = untyped_steps.summary()
    if line:
        terminalreporter.write_line(line)


@pytest.fixture(autouse=True)
def steps_go_through_execute(request, monkeypatch):
    """Item E5f: an edit of a design made outside a command's ``execute`` (a step pushed, the design marked changed)
    fails the UI test that makes it, unless the test is on ``tests/ui/untyped_steps.txt``, the list of tests whose
    own setups still make one, which may only shrink (``tests/untyped_steps.py``)."""
    from tests import untyped_steps

    with untyped_steps.watching(request.node.nodeid, monkeypatch):
        yield


@pytest.fixture(autouse=True)
def no_add_judged_at_once():
    """Item E14 (Mr. Hamilton's row 2 of S219 (2), decision 514): an add past the bound judged at once on the window's
    thread, not checked in a worker, fails the UI test that makes it, naming its command (``tests/judged_at_once.py``)."""
    from tests import judged_at_once

    with judged_at_once.watching() as found:
        yield
    judged_at_once.fail_on(found)


@pytest.fixture(autouse=True)
def modal_watchdog(qapp):
    """Every UI test runs under the modal watchdog (chunk 4 item 6): a modal
    box left open 10 s is closed and the test fails naming it, instead of the
    run hanging until someone cancels it (run 117)."""
    from tests.ui.watchdog import ModalWatchdog

    watchdog = ModalWatchdog()
    watchdog.start()
    yield watchdog
    watchdog.stop()
    if watchdog.closed:
        pytest.fail("A modal dialog was left open with nobody to answer it, and the watchdog closed it: " + "; ".join(watchdog.closed), pytrace=False)


@pytest.fixture
def manager():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.shell", "builtin")
    manager.load("jjcad.plugins.viewer", "builtin")
    yield manager
    manager.unload_all()
    global_registry.clear()


@pytest.fixture
def session(manager):
    return Session(global_registry)


def simulated_screen(width: int, height: int) -> QRect:
    """A simulated display for layout tests, clamped to the real screen.

    On the native Windows platform the window manager clamps any window
    larger than the display and Qt warns, so a simulated screen may be
    smaller than the real one but never larger.
    """
    real = QGuiApplication.primaryScreen().availableGeometry()
    return QRect(real.x(), real.y(), min(width, real.width()), min(height, real.height()))


@pytest.fixture
def window(qtbot, qapp, session):
    """The host window sized from the real available screen (no simulation),
    so layout tests never depend on a display size the machine lacks."""
    apply_theme(qapp)
    window = MainWindow(session)
    qtbot.addWidget(window, before_close_func=discard_changes)
    window.show()
    qtbot.waitExposed(window)
    qapp.processEvents()  # deferred frame-aware refit
    activate(window, qtbot)
    return window


def discard_changes(window) -> None:
    """Before pytest-qt closes a test window: a dirty document would raise
    the unsaved-changes prompt and block the teardown. Called in a test's
    body, it tells the replay-parity check the changed mark was cleared by
    hand, so the check leaves the mark out of that test's comparison (item
    E5a's review, note 5); at a window's teardown it comes after the check."""
    window.session.dirty = False
    window.session.parity_mark_cleared = True


def activate(window, qtbot) -> None:
    """Make ``window`` the active window. Qt delivers window-wide shortcuts
    (Esc, Ctrl+S...) only to the active window, as for the user."""
    window.activateWindow()
    window.raise_()
    qtbot.waitUntil(lambda: window.isActiveWindow(), timeout=5000)


def require_scene(window):
    """The canvas with a running OpenGL scene, or a skip where no OpenGL
    window exists. On win32 ``tests/conftest.py`` turns that skip into a
    failure."""
    canvas = window.region("canvas")
    if canvas.scene is None or not canvas.scene.is_attached:
        pytest.skip(f"No OpenGL view on Qt platform {QT_PLATFORM!r}: {canvas.error or 'not attached'}")
    return canvas


@pytest.fixture
def canvas(window, qtbot):
    """The canvas region with its scene attached and the window exposed."""
    canvas = require_scene(window)
    qtbot.waitUntil(lambda: canvas.scene.size() != (0, 0))
    return canvas


def add_box(session, name="Box1", size=(40, 20, 10)):
    """A box through the typed ``solid.box`` (item E5f): a step the replay check follows, named as the test expects."""
    length, width, height = size
    result = session.execute("solid.box", {"length": length, "width": width, "height": height})
    assert result.ok and result.value["feature"] == name, result


def logical_point(canvas, px: int, py: int) -> QPoint:
    """Physical pixel of the native window to a logical widget point."""
    point = canvas.from_device(px, py)
    return QPoint(round(point.x()), round(point.y()))


def png_to_image(data: bytes) -> QImage:
    image = QImage.fromData(data, "PNG")
    assert not image.isNull(), "PNG did not decode"
    return image.convertToFormat(QImage.Format.Format_RGB888)


def save_output(name: str, data: bytes) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_bytes(data)
    return path


def move_mouse(widget, pos: QPoint, buttons=Qt.MouseButton.NoButton, modifiers=Qt.KeyboardModifier.NoModifier) -> None:
    """Deliver a mouse-move event synchronously. ``QTest.mouseMove`` moves
    the real cursor and the event arrives later through the window system,
    so a test cannot read the result right after it."""
    event = QMouseEvent(
        QEvent.Type.MouseMove, QPointF(pos), QPointF(widget.mapToGlobal(pos)),
        Qt.MouseButton.NoButton, buttons, modifiers,
    )
    QApplication.sendEvent(widget, event)
