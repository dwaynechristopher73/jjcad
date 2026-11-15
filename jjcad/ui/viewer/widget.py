"""``ViewerWidget``: the canvas region, a ``QOpenGLWidget`` that OCCT renders
into.

Embedding: Qt owns the OpenGL context and a framebuffer object for the
widget; OCCT's view is bound to that context (``Scene.attach_external``)
and draws into whatever framebuffer Qt has bound when ``paintGL`` runs.
Qt then composites the result with every other widget. Nothing here is a
native child window, so overlays (the navigation bar), docks and the status
bar repaint like ordinary widgets and may be translucent.

Why not a native child window: the first build gave OCCT its own HWND. On
Windows the Qt overlay above it had to be a native sibling too, and Qt does
not reliably repaint native children over a surface it does not own; after
a dock drag the navigation bar smeared and the status bar vanished.

Input, as in Fusion 360: middle drag pans, Shift + middle drag orbits, the
wheel zooms about the cursor. A left click selects the face, edge or vertex
under the cursor (the most specific one within ``PICK_TOLERANCE``), Ctrl +
click adds it to or removes it from the selection, a click on empty space
clears it. Selection happens on release when the pointer moved less than
``CLICK_SLOP`` since the press; a longer left drag is a *box selection*: a
rectangle (``RubberBand``) follows the pointer and on release everything
fully inside it is selected (left-to-right drag) or everything it touches
(right-to-left drag, dashed frame), Ctrl adding to the selection. A click
on the ViewCube goes to the ViewCube. The navigation bar can arm an orbit,
pan or zoom *mode* that the left button then performs. A right click opens
the marking menu (``ui.marking_menu``) at the cursor, selecting the element
under it first if it was not selected, and the right button's drag and
release are forwarded to the menu for the gesture (press, drag towards an
item, release). Esc is the ``select.clear`` command's window-wide shortcut
(it disarms a mode first, then clears the selection), so the canvas has no
key handling of its own.

Isolate (``view.isolate``) hides every body but the selected ones through
``Scene.set_hidden_bodies``; the state lives in the view, not the document,
and is dropped when another document opens.

Interaction (API 1.6, sketch mode): ``set_interaction(handler)`` installs a
pluggable handler that sees left-button presses, moves, releases and
double-clicks *before* the Phase 1 selection code, as ``InteractionEvent``
objects (logical position, modifiers, and the point under the cursor on
the handler's ``plane`` when it has one). A handler method returning True
consumes the event; middle-button pan and orbit, the wheel, the navigation
modes and the right-click marking menu keep working underneath, as they do
in Fusion mid-command. A handler's ``right_press`` returning True replaces
the right click's "select the element under the cursor first" with its own
pick (inside a sketch: sketch items only, never a body element, plan 1.2
departure); a consumed ``move`` also skips the body hover highlight.
``show_band`` and ``hide_band`` lend the Phase 1 rubber band to a handler
that runs its own box selection. ``plane_point_under_cursor`` and
``project_to_screen`` convert between logical pixels and a sketch plane,
and ``frame_painted`` fires after every painted frame so overlays repaint
in step with the 3D view.

The view's selection and ``Session.selection`` stay in step both ways: a
pick writes stable element IDs to the session, and a selection made
elsewhere (the browser, a command) is highlighted in the view.

Every mouse position is converted from Qt's logical coordinates to physical
pixels with the widget's device pixel ratio, so picking stays exact at 125
and 150 percent display scale.
"""

from __future__ import annotations

import logging
import time
from collections import deque
from typing import Any

import shiboken6
from PySide6.QtCore import QPoint, QPointF, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QMouseEvent, QWheelEvent
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget

from jjcad.core import selection
from jjcad.core.errors import plain_words
from jjcad.core.session import Session
from jjcad.core.thumbnail import THUMBNAIL_SIZE
from jjcad.kernel.meshes import benchmark_terrain
from jjcad.ui.viewer.interaction import InteractionEvent
from jjcad.ui.viewer.rubber_band import RubberBand
from jjcad.ui.viewer.scene import PICK_TOLERANCE, WHEEL_ZOOM_STEP, Scene, SceneError

log = logging.getLogger(__name__)

MODES = ("orbit", "pan", "zoom")
CLICK_SLOP = 3  # logical pixels a left press may move and still count as a click
FPS_WINDOW_S = 1.0  # frames painted in the last second give the rate
FPS_LABEL_MS = 250  # how often the status label is refreshed while shown
BENCHMARK_MESH = "benchmark"
MODE_CURSORS = {
    None: Qt.CursorShape.ArrowCursor,
    "orbit": Qt.CursorShape.CrossCursor,
    "pan": Qt.CursorShape.OpenHandCursor,
    "zoom": Qt.CursorShape.SizeVerCursor,
}


class ViewerWidget(QOpenGLWidget):
    region_id = "canvas"
    frame_painted = Signal()  # after every painted frame (API 1.6): overlays repaint on it
    double_clicked = Signal(QPointF)  # a left double-click no interaction handler consumed (API 1.8): dimension text outside a sketch

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.scene: Scene | None = None
        self.interaction: Any = None  # the installed handler (API 1.6), or None
        self.error: str = ""
        self.mode: str | None = None
        self.hovered: str | None = None
        self.reserved_bottom: int = 0  # logical pixels kept clear by fit (the navigation bar)
        self._drag: tuple[str, int, int] | None = None  # kind, last px, last py
        self._press: tuple[QPointF, bool] | None = None  # pending left click: logical position, Ctrl held
        self._box: tuple[QPointF, bool] | None = None  # box selection in progress: start position, Ctrl held
        self._band: RubberBand | None = None
        self._menu: Any = None  # the marking menu opened by the current right press (gesture forwarding)
        self._syncing_selection = False
        self._shown: Any = None  # the document the scene currently shows
        # Frame timing: every painted frame is stamped; ``fps()`` reads the
        # last second. The label is shown in benchmark mode or by view.fps.
        self.frame_count = 0
        self._frame_times: deque[float] = deque(maxlen=600)
        self.fps_visible = False
        self._fps_timer = QTimer(self)
        self._fps_timer.setInterval(FPS_LABEL_MS)
        self._fps_timer.timeout.connect(self._refresh_fps_label)
        self._pending_benchmark = False
        self.setMinimumSize(120, 90)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)  # the right button is handled here
        try:
            self.scene = Scene()
        except SceneError as exc:
            self._fail(plain_words(exc))  # the kernel's own words go to the log, never the label (item E6a)
        else:
            self.scene.request_redraw = self._request_redraw
            self.scene.make_current = self._make_current
            self.scene.done_current = self._done_current
        session.subscribe(self.on_session_event)
        session.view = self

    # -- GL plumbing (Qt calls these with the context current) --------------
    def initializeGL(self) -> None:  # noqa: N802 - Qt override
        if self.scene is None or self.scene.is_attached:
            return
        ratio = self.devicePixelRatioF()
        try:
            self.scene.attach_external(int(self.window().winId()), round(self.width() * ratio), round(self.height() * ratio))
        except SceneError as exc:
            self.scene = None
            self._fail(plain_words(exc))  # the kernel's own words go to the log, never the label (item E6a)
            return
        self.scene.set_pick_tolerance(round(PICK_TOLERANCE * ratio))
        for spec in self.session.registry.view_decorations():
            try:
                self.scene.add_decoration(spec.id, spec.factory, self.session, self.scene)
            except Exception:  # noqa: BLE001 - one bad decoration must not take the view down
                log.exception("Could not build view decoration %s", spec.id)
        self.scene.show_document(self.session.document, fit=False)
        self._shown = self.session.document
        self.scene.set_selection(self.session.selection)
        self.scene.home(self._reserve_px())
        renderer = self.scene.renderer
        # Permanent status labels, left to right: selection, fps (hidden unless asked), renderer.
        self._permanent_status("selection", selection.describe(self.session.selection))
        self._permanent_status("fps", "")
        self._show_permanent_status("fps", self.fps_visible)
        self._permanent_status("renderer", f"{renderer.get('renderer') or 'OpenGL'}")
        self.context().aboutToBeDestroyed.connect(self._release_scene)
        if self._pending_benchmark:
            self._pending_benchmark = False
            self.show_benchmark()
        self.session.notify("view")

    def paintGL(self) -> None:  # noqa: N802
        if self.scene is None or not self.scene.is_attached:
            return
        animating = self.scene.render_frame()
        self.frame_count += 1
        self._frame_times.append(time.perf_counter())
        self.frame_painted.emit()
        if animating:
            self.update()  # a decoration animation wants the next frame

    def resizeGL(self, width: int, height: int) -> None:  # noqa: N802
        pass  # render_frame reads the framebuffer size on every paint

    def _request_redraw(self) -> None:
        if shiboken6.isValid(self):
            self.update()

    def _make_current(self) -> None:
        if shiboken6.isValid(self) and self.context() is not None:
            self.makeCurrent()

    def _done_current(self) -> None:
        if shiboken6.isValid(self) and self.context() is not None:
            self.doneCurrent()

    def _release_scene(self) -> None:
        if self.scene is not None:
            self.scene.release()
            self.scene = None

    def _fail(self, message: str) -> None:
        self.error = message
        log.error("3D view unavailable: %s", message)
        if self.layout() is None:
            layout = QVBoxLayout(self)
            label = QLabel(f"3D view unavailable\n{message}")
            label.setObjectName("canvas_error")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            layout.addWidget(label)

    # -- region behaviour -------------------------------------------------------
    def teardown(self) -> None:
        """Called by the host before the widget is destroyed."""
        self._release_scene()
        self.session.unsubscribe(self.on_session_event)
        if self.session.view is self:
            self.session.view = None

    def on_session_event(self, event: str) -> None:
        if event in ("document", "history") and self._live():
            was_empty = self.scene.body_count() == 0
            new_document = self.session.document is not self._shown
            if new_document:
                self.scene.hidden_bodies.clear()  # Isolate is a view state of one document
                self._permanent_status("selection", selection.describe(self.session.selection))  # emptied with no "selection" event (decision 150)
            self.scene.show_document(self.session.document, fit=False)
            self._shown = self.session.document
            self.scene.set_selection(self.session.selection)
            first_body = was_empty and self.scene.body_count() > 0  # not every edit of a document with no body yet: a sketch commit there keeps the view
            if (new_document or first_body) and not self.scene.fit(self._reserve_px()):  # a different document, or the first body: frame it
                self.scene.default_home(self._reserve_px())  # a new design with nothing to frame: the default home view, never the last one's (N24)
        elif event == "selection":
            if self._live() and not self._syncing_selection:
                self.scene.set_selection(self.session.selection)
            self._permanent_status("selection", selection.describe(self.session.selection))

    # -- selection ----------------------------------------------------------
    def _apply_selection(self, ids: list[str]) -> None:
        """The view picked ``ids``: publish them without echoing back into the scene."""
        self._syncing_selection = True
        try:
            self.session.set_selection(ids)
        finally:
            self._syncing_selection = False
        self._permanent_status("selection", selection.describe(self.session.selection))

    # -- isolate (view.isolate) ------------------------------------------------
    @property
    def isolated(self) -> bool:
        return bool(self.scene is not None and self.scene.hidden_bodies)

    def bodies_in_selection(self) -> list[str]:
        """Body IDs the current selection belongs to (bodies, or the bodies
        of the selected faces, edges and vertices), in order."""
        if not self._live():
            return []
        out: list[str] = []
        for element_id in self.session.selection:
            body_id = self.scene.body_of(element_id)
            if body_id is not None and body_id not in out:
                out.append(body_id)
        return out

    def isolate(self) -> list[str]:
        """Hide every body except those in the selection; returns the kept IDs."""
        keep = self.bodies_in_selection()
        if not keep:
            raise ValueError("Isolate needs a body, or a face, edge or vertex of one, selected")
        self.scene.set_hidden_bodies(set(self.scene.body_ids()) - set(keep))
        self.session.notify("view")
        return keep

    def unisolate(self) -> None:
        if self._live():
            self.scene.set_hidden_bodies(set())
        self.session.notify("view")

    def look_at(self, centre, normal) -> None:
        """Face a planar face square on, centred, zoom unchanged (Fusion's Look At)."""
        if self._live():
            self.scene.look_at(centre, normal)

    def set_selection_filter(self, kinds) -> None:
        """Restrict picking to a subset of ``face``, ``edge``, ``vertex``, ``body``
        (API for commands; see ``core.selection``). Clears the selection."""
        if self._live():
            self.scene.set_selection_filter(kinds)
            self._apply_selection([])

    def selection_filter(self) -> frozenset[str]:
        return self.scene.selection_filter if self.scene is not None else selection.DEFAULT_FILTER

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

    def _show_permanent_status(self, key: str, visible: bool) -> None:
        window = self._main_window()
        shower = getattr(window, "show_permanent_status", None)
        if callable(shower):
            shower(key, visible)

    # -- frame rate and benchmark ------------------------------------------------
    def fps(self, window_s: float = FPS_WINDOW_S) -> float:
        """Frames per second over the last ``window_s`` seconds of painted
        frames (0 when fewer than two frames were painted in that time)."""
        now = time.perf_counter()
        recent = [t for t in self._frame_times if now - t <= window_s]
        if len(recent) < 2:
            return 0.0
        span = recent[-1] - recent[0]
        return (len(recent) - 1) / span if span > 0 else 0.0

    def fps_text(self) -> str:
        triangles = self.scene.triangle_count() if self._live() else 0
        return f"{triangles:,} tris \u00b7 {self.fps():.0f} fps"

    def set_fps_visible(self, visible: bool) -> None:
        self.fps_visible = bool(visible)
        self._show_permanent_status("fps", self.fps_visible)
        if self.fps_visible:
            self._refresh_fps_label()
            self._fps_timer.start()
        else:
            self._fps_timer.stop()
        self.session.notify("view")

    def toggle_fps(self) -> None:
        self.set_fps_visible(not self.fps_visible)

    def _refresh_fps_label(self) -> None:
        if shiboken6.isValid(self) and self.fps_visible:
            self._permanent_status("fps", self.fps_text())

    def show_benchmark(self) -> int:
        """Load the one-million-triangle benchmark mesh into the view, fit it
        and show the frame-rate label. Returns the triangle count (0 when
        the view is not up yet; the mesh is then loaded when it comes up)."""
        if not self._live():
            self._pending_benchmark = True
            return 0
        mesh = benchmark_terrain()
        self.scene.show_mesh(BENCHMARK_MESH, mesh, fit=False)
        self.scene.fit(self._reserve_px())
        self.set_fps_visible(True)
        count = self.scene.triangle_count()
        self._status(f"Benchmark: {count:,} triangles")
        log.info("Benchmark mesh loaded: %s triangles", f"{count:,}")
        return count

    def clear_benchmark(self) -> None:
        if self._live():
            self.scene.remove_mesh(BENCHMARK_MESH)

    # -- interaction (API 1.6) -------------------------------------------------
    def set_interaction(self, handler: Any) -> None:
        """Install (or with None remove) the handler that gets left-button
        input before the selection code. The handler may offer ``press``,
        ``move``, ``release``, ``double_click`` (each taking an
        ``InteractionEvent`` and returning True to consume it), ``plane``
        (a ``SketchPlane`` for ``InteractionEvent.plane_point``),
        ``stop()``, called when it is replaced, and (API 1.16)
        ``take_plane(plane)``, which a handler that waits for a plane
        offers: the Browser calls it with ``{"kind": "origin", "name":
        "XY"}`` when an origin plane's row is clicked."""
        if self.interaction is not None and self.interaction is not handler:
            stop = getattr(self.interaction, "stop", None)
            if callable(stop):
                stop()
        self.interaction = handler
        self._press = None
        self._box = None
        self.hovered = None
        if self._band is not None and shiboken6.isValid(self._band):
            self._band.hide()
        self.session.notify("view")

    def show_band(self, start: QPointF, end: QPointF, crossing: bool) -> None:
        """Draw the box-selection rectangle between two logical canvas points (for a handler's own box)."""
        self._band_widget().show_rect(self._band_rect(start, end), crossing=crossing)

    def hide_band(self) -> None:
        if self._band is not None and shiboken6.isValid(self._band):
            self._band.hide()

    def band_visible(self) -> bool:
        return self._band is not None and shiboken6.isValid(self._band) and self._band.isVisible()

    def band_crossing(self) -> bool:
        return bool(self._band is not None and shiboken6.isValid(self._band) and self._band.crossing)

    def _interaction_event(self, event: QMouseEvent) -> InteractionEvent:
        plane = getattr(self.interaction, "plane", None)
        pos = event.position()
        point = self.plane_point_under_cursor(pos, plane) if plane is not None else None
        return InteractionEvent(pos, event.globalPosition(), event.buttons(), event.modifiers(), point)

    def _dispatch(self, name: str, event: QMouseEvent) -> bool:
        if self.interaction is None or not self._live():
            return False
        method = getattr(self.interaction, name, None)
        if not callable(method):
            return False
        try:
            return bool(method(self._interaction_event(event)))
        except Exception:  # noqa: BLE001 - a broken tool must not take the canvas down
            log.exception("Interaction handler %s failed in %s", type(self.interaction).__name__, name)
            return False

    def plane_point_under_cursor(self, pos: QPointF, plane) -> tuple[float, float] | None:
        """Where the eye ray through a logical canvas position meets a
        ``SketchPlane``, in sketch coordinates (None when parallel or the view is down)."""
        if not self._live():
            return None
        px, py = self.to_device(pos)
        eye, direction = self.scene.eye_ray(px, py)  # the place itself: plane_to_screen of the answer is ``pos`` again
        return plane.ray_hit(eye, direction)

    def project_to_screen(self, x: float, y: float, z: float) -> QPointF:
        """A model point to a logical canvas position, not rounded (``Scene.project``)."""
        px, py = self.scene.project(x, y, z)
        return self.from_device(px, py)

    def plane_to_screen(self, plane, x: float, y: float) -> QPointF:
        """A sketch point's place on the canvas, on the pixel grid: the nearest pixel corner, which is where OCCT
        centres the two-pixel stroke it draws through the point (a level line whose place is row 156.995 is drawn on
        rows 156 and 157). The overlay's strokes, the hit tests and a click's own place all meet there; before chunk
        6b item N22 it came from ``V3d_View.Convert``, a row and a half above on average (S39, decision 209)."""
        px, py = self.scene.project(*plane.to_3d(x, y))
        return self.from_device(round(px), round(py))

    # -- coordinates --------------------------------------------------------
    def to_device(self, pos: QPointF) -> tuple[int, int]:
        """Logical widget position to physical pixels of the render target."""
        ratio = self.devicePixelRatioF()
        return (round(pos.x() * ratio), round(pos.y() * ratio))

    def from_device(self, px: float, py: float) -> QPointF:
        ratio = self.devicePixelRatioF()
        return QPointF(px / ratio, py / ratio)

    def _reserve_px(self) -> int:
        return round(self.reserved_bottom * self.devicePixelRatioF())

    def set_reserved_bottom(self, logical_px: int) -> None:
        """The host tells the canvas how much of its bottom edge an overlay covers."""
        self.reserved_bottom = max(0, int(logical_px))

    # -- input --------------------------------------------------------------
    def _live(self) -> bool:
        return self.scene is not None and self.scene.is_attached

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._live():
            return
        px, py = self.to_device(event.position())
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        kind: str | None = None
        if event.button() == Qt.MouseButton.MiddleButton:
            kind = "orbit" if shift else "pan"
        elif event.button() == Qt.MouseButton.LeftButton:
            if self.mode is not None:
                kind = self.mode
            elif self._dispatch("press", event):
                pass  # the interaction handler took the press (a sketch tool)
            else:
                ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
                self._press = (event.position(), ctrl)  # a click selects on release; a longer drag is a box
        elif event.button() == Qt.MouseButton.RightButton and self._drag is None and self._box is None:
            # The marking menu applies to the selection: an unselected element
            # under the cursor is selected first, as in Fusion 360. An interaction
            # handler (a sketch) may take that pick over.
            if not self._dispatch("right_press", event):
                element_id, _detected = self.scene.detect(px, py)
                if element_id is not None and element_id not in self.session.selection:
                    self._apply_selection(self.scene.select(px, py))
            self._menu = self._open_marking_menu(event.globalPosition().toPoint())
        if kind is not None:
            self._drag = (kind, px, py)
            if kind == "orbit":
                self.scene.start_orbit(px, py)
            self.setCursor(Qt.CursorShape.ClosedHandCursor if kind == "pan" else MODE_CURSORS[kind])
        self.setFocus()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if not self._live():
            return
        px, py = self.to_device(event.position())
        if self._drag is None and self._menu is None and self._box is None and self._dispatch("move", event):
            event.accept()
            return
        if self._press is not None and (event.position() - self._press[0]).manhattanLength() > CLICK_SLOP:
            self._box = self._press  # a left drag is a box selection, not a click
            self._press = None
        if self._box is not None:
            start = self._box[0]
            self._band_widget().show_rect(self._band_rect(start, event.position()), crossing=event.position().x() < start.x())
            event.accept()
            return
        if self._menu is not None and event.buttons() & Qt.MouseButton.RightButton:
            if shiboken6.isValid(self._menu):
                self._menu.track(event.globalPosition().toPoint())  # the marking gesture
            event.accept()
            return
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
            # the highlight is the hover's feedback, as in Fusion: the status bar is not written, so no element's own name
            # (F:Box1:top) reaches it and a tool's prompt stays (chunk 6b item F7's review, decision 208)
            self.hovered = self.scene.pick(px, py)
            self.scene.redraw()  # hover highlight of decorations
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag is not None:
            self._drag = None
            self.setCursor(MODE_CURSORS[self.mode])
        if event.button() == Qt.MouseButton.LeftButton and self._press is None and self._box is None and self._dispatch("release", event):
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton and self._press is not None:
            _start, ctrl = self._press
            self._press = None
            if self._live():
                px, py = self.to_device(event.position())
                self._apply_selection(self.scene.select(px, py, add=ctrl))
        elif event.button() == Qt.MouseButton.LeftButton and self._box is not None:
            start, ctrl = self._box
            self._box = None
            if self._band is not None:
                self._band.hide()
            if self._live():
                x0, y0 = self.to_device(start)
                x1, y1 = self.to_device(event.position())
                crossing = event.position().x() < start.x()
                self._apply_selection(self.scene.select_rectangle(x0, y0, x1, y1, add=ctrl, crossing=crossing))
        elif event.button() == Qt.MouseButton.RightButton and self._menu is not None:
            menu, self._menu = self._menu, None
            if shiboken6.isValid(menu):
                menu.release(event.globalPosition().toPoint())
        event.accept()

    # -- box selection and marking menu plumbing -----------------------------
    def _band_widget(self) -> RubberBand:
        """The rubber band, a sibling above the canvas (the canvas host is
        the parent of every overlay) or a child when there is no host."""
        if self._band is None or not shiboken6.isValid(self._band):
            self._band = RubberBand(self.parentWidget() or self)
        return self._band

    def _band_rect(self, start: QPointF, end: QPointF) -> QRect:
        parent = self._band_widget().parentWidget()
        a = start.toPoint()
        b = end.toPoint()
        if parent is not self:
            a = self.mapTo(parent, a)
            b = self.mapTo(parent, b)
        return QRect(a, b)

    def box_in_progress(self) -> bool:
        return self._box is not None

    def _open_marking_menu(self, global_pos: QPoint) -> Any:
        window = self._main_window()
        opener = getattr(window, "show_marking_menu", None)
        return opener(global_pos) if callable(opener) else None

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._dispatch("double_click", event):
            self._press = None
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            # Qt's default would run mousePressEvent again (and take the focus from a value
            # box the double-click just opened); the press already did its work.
            if self._live():
                self.double_clicked.emit(event.position())
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self.hovered = None  # the hover writes nothing on the status bar, so its leaving clears nothing there (F7's review)
        super().leaveEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        if not self._live():
            return
        notches = event.angleDelta().y() / 120.0
        if notches:
            px, py = self.to_device(event.position())
            self.scene.zoom_at(px, py, WHEEL_ZOOM_STEP**notches)
        event.accept()

    # -- commands (used by the viewer plugin through session.view) ----------
    def set_mode(self, mode: str | None) -> None:
        """Arm a left-button navigation mode; the same mode again disarms it."""
        if mode is not None and mode not in MODES:
            raise ValueError(f"Unknown navigation mode {mode!r}")
        self.mode = None if mode == self.mode else mode
        self.setCursor(MODE_CURSORS[self.mode])
        self.session.notify("view")

    def fit(self) -> None:
        if self._live():
            self.scene.fit(self._reserve_px())

    def fit_points(self, points) -> bool:
        """Frame the box that holds ``points`` (model coordinates), clear of the navigation bar: a drawing shown over
        the canvas before it is inserted (F22). False when the view is down or the points frame nothing."""
        return bool(self._live() and self.scene.fit_box(list(points), self._reserve_px()))

    def home(self) -> None:
        if self._live():
            self.scene.home(self._reserve_px())

    def set_view(self, name: str) -> None:
        if self._live():
            self.scene.set_view(name, reserve_bottom=self._reserve_px())

    def renderer_info(self) -> dict[str, str]:
        return dict(self.scene.renderer) if self.scene is not None else {}

    def thumbnail(self) -> bytes | None:
        """A ``THUMBNAIL_SIZE`` square PNG of the model in the current
        orientation, fitted, without the ViewCube and without selection or
        hover highlights; None when the view is down. Rendered offscreen: the
        camera, the selection and the frame on screen are unchanged
        afterwards (see ``Scene.dump``)."""
        if not self._live() or self.scene.body_count() == 0:
            return None
        try:
            return self.scene.dump(THUMBNAIL_SIZE, THUMBNAIL_SIZE, decorations=False, fit=True, highlights=False)
        except SceneError:
            log.exception("Thumbnail render failed; the placeholder is saved instead")
            return None
