"""``ViewerWidget``: the canvas region. A native child window that OCCT
draws into directly; Qt never paints it.

Embedding: ``WA_NativeWindow`` gives the widget its own HWND, ``WA_PaintOnScreen``
and ``WA_NoSystemBackground`` keep Qt's backing store away from it, and
``paintEngine()`` returns None so Qt does not try to paint it either. The
HWND is handed to the ``Scene`` once the widget is shown. Sibling overlay
widgets (the navigation bar) become native windows too and stack above.

Input, as in Fusion 360: middle drag pans, Shift + middle drag orbits, the
wheel zooms about the cursor, a left click goes to the ViewCube when it is
under the cursor, and the left button is otherwise reserved for selection
(chunk 3). The navigation bar can arm an orbit, pan or zoom *mode* that the
left button then performs; Esc clears it.

Every mouse position is converted from Qt's logical coordinates to physical
pixels with the widget's device pixel ratio, so picking stays exact at 125
and 150 percent display scale.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget

from jjcad.core.session import Session
from jjcad.ui.region import Region
from jjcad.ui.viewer.scene import WHEEL_ZOOM_STEP, Scene, SceneError

log = logging.getLogger(__name__)

MODES = ("orbit", "pan", "zoom")
MODE_CURSORS = {
    None: Qt.CursorShape.ArrowCursor,
    "orbit": Qt.CursorShape.CrossCursor,
    "pan": Qt.CursorShape.OpenHandCursor,
    "zoom": Qt.CursorShape.SizeVerCursor,
}


class ViewerWidget(Region):
    region_id = "canvas"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.scene: Scene | None = None
        self.error: str = ""
        self.mode: str | None = None
        self.hovered: str | None = None
        self._drag: tuple[str, int, int] | None = None  # kind, last px, last py
        self._decorations_built = False
        self.setMinimumSize(120, 90)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        try:
            self.scene = Scene()
        except SceneError as exc:
            self._fail(str(exc))
        else:
            self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
            self.setAttribute(Qt.WidgetAttribute.WA_PaintOnScreen)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        session.view = self

    # -- Qt plumbing --------------------------------------------------------
    def paintEngine(self):  # noqa: N802 - Qt override; OCCT paints, not Qt
        return None if self.scene is not None else super().paintEngine()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.scene is not None and not self.scene.is_attached:
            self._attach()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self.scene is not None and self.scene.is_attached:
            self.scene.resized()
            self.scene.redraw()

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.scene is not None and self.scene.is_attached:
            self.scene.redraw()
        else:
            super().paintEvent(event)

    def _attach(self) -> None:
        assert self.scene is not None
        try:
            self.scene.attach(int(self.winId()))
        except SceneError as exc:
            self.scene = None
            self._fail(str(exc))
            return
        for spec in self.session.registry.view_decorations():
            try:
                self.scene.add_decoration(spec.id, spec.factory, self.session, self.scene)
            except Exception:  # noqa: BLE001 - one bad decoration must not take the view down
                log.exception("Could not build view decoration %s", spec.id)
        self.scene.show_document(self.session.document, fit=True)
        renderer = self.scene.renderer
        self._permanent_status("renderer", f"{renderer.get('renderer') or 'OpenGL'}")
        self.session.notify("view")

    def _fail(self, message: str) -> None:
        self.error = message
        log.error("3D view unavailable: %s", message)
        self.setAttribute(Qt.WidgetAttribute.WA_PaintOnScreen, False)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, False)
        if self.layout() is None:
            layout = QVBoxLayout(self)
            label = QLabel(f"3D view unavailable\n{message}")
            label.setObjectName("canvas_error")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            layout.addWidget(label)

    def teardown(self) -> None:
        if self.scene is not None:
            self.scene.release()
            self.scene = None
        if self.session.view is self:
            self.session.view = None
        super().teardown()

    def on_session_event(self, event: str) -> None:
        if event in ("document", "history") and self.scene is not None and self.scene.is_attached:
            was_empty = self.scene.body_count() == 0
            self.scene.show_document(self.session.document, fit=(event == "document" or was_empty))

    # -- status -------------------------------------------------------------
    def _main_window(self) -> QMainWindow | None:
        window = self.window()
        return window if isinstance(window, QMainWindow) else None

    def _status(self, text: str) -> None:
        window = self._main_window()
        if window is not None:
            window.statusBar().showMessage(text)

    def _permanent_status(self, key: str, text: str) -> None:
        window = self._main_window()
        setter = getattr(window, "set_permanent_status", None)
        if callable(setter):
            setter(key, text)

    # -- coordinates --------------------------------------------------------
    def to_device(self, pos: QPointF) -> tuple[int, int]:
        """Logical widget position to physical pixels of the native window."""
        ratio = self.devicePixelRatioF()
        return (round(pos.x() * ratio), round(pos.y() * ratio))

    def from_device(self, px: int, py: int) -> QPointF:
        ratio = self.devicePixelRatioF()
        return QPointF(px / ratio, py / ratio)

    # -- input --------------------------------------------------------------
    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.scene is None or not self.scene.is_attached:
            return
        px, py = self.to_device(event.position())
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        kind: str | None = None
        if event.button() == Qt.MouseButton.MiddleButton:
            kind = "orbit" if shift else "pan"
        elif event.button() == Qt.MouseButton.LeftButton:
            if self.mode is not None:
                kind = self.mode
            else:
                self.scene.click(px, py)  # ViewCube and other decorations
        if kind is not None:
            self._drag = (kind, px, py)
            if kind == "orbit":
                self.scene.start_orbit(px, py)
            self.setCursor(Qt.CursorShape.ClosedHandCursor if kind == "pan" else MODE_CURSORS[kind])
        self.setFocus()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.scene is None or not self.scene.is_attached:
            return
        px, py = self.to_device(event.position())
        if self._drag is not None:
            kind, last_x, last_y = self._drag
            if kind == "orbit":
                self.scene.orbit(px, py)
            elif kind == "pan":
                self.scene.pan(px - last_x, py - last_y)
            elif kind == "zoom":
                self.scene.zoom_drag(py - last_y)
            self._drag = (kind, px, py)
        else:
            element_id = self.scene.pick(px, py)
            if element_id != self.hovered:
                self.hovered = element_id
                self._status(element_id or "")
            self.scene.redraw()  # hover highlight of decorations
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag is not None:
            self._drag = None
            self.setCursor(MODE_CURSORS[self.mode])
        event.accept()

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        if self.scene is None or not self.scene.is_attached:
            return
        notches = event.angleDelta().y() / 120.0
        if notches:
            px, py = self.to_device(event.position())
            self.scene.zoom_at(px, py, WHEEL_ZOOM_STEP**notches)
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape and self.mode is not None:
            self.set_mode(None)
            event.accept()
            return
        super().keyPressEvent(event)

    # -- commands (used by the viewer plugin through session.view) ----------
    def set_mode(self, mode: str | None) -> None:
        """Arm a left-button navigation mode; the same mode again disarms it."""
        if mode is not None and mode not in MODES:
            raise ValueError(f"Unknown navigation mode {mode!r}")
        self.mode = None if mode == self.mode else mode
        self.setCursor(MODE_CURSORS[self.mode])
        self.session.notify("view")

    def fit(self) -> None:
        if self.scene is not None:
            self.scene.fit()

    def home(self) -> None:
        if self.scene is not None:
            self.scene.home()

    def set_view(self, name: str) -> None:
        if self.scene is not None:
            self.scene.set_view(name)

    def renderer_info(self) -> dict[str, str]:
        return dict(self.scene.renderer) if self.scene is not None else {}
