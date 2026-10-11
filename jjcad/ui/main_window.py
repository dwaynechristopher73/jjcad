"""The main window: a host of named slots, with no content of its own.

Every region (app bar, workspace selector, toolbar, browser, canvas,
ViewCube, navigation bar, timeline, command dialogs) is registered by a
plugin through the public API. The host reads the registry, calls each
region factory, and places the widget in its slot. When the registry changes
(a plugin loads or unloads) the window rebuilds.

Layout, as in Fusion 360: the application bar and the toolbar row are
fixed QToolBars that span the full window width at the top; the left and
right docks sit below them; the timeline dock spans the full width at the
bottom, below the side docks (both bottom corners belong to the bottom dock
area).

Slots (see ``core.registry.SLOTS``):

    app_bar              top strip
    workspace_selector   left end of the toolbar row
    toolbar              rest of the toolbar row
    left_dock            QDockWidget, left
    center               the canvas
    overlay_top_right    child of the canvas, top right (ViewCube)
    overlay_bottom       child of the canvas, bottom centre (navigation bar)
    bottom_dock          QDockWidget, bottom
    right_dock           QDockWidget, right
"""

from __future__ import annotations

import logging

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSizePolicy,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from jjcad import __version__
from jjcad.core.registry import RegionSpec, Registry
from jjcad.core.session import Session
from jjcad.ui.shortcuts import ShortcutBinder

log = logging.getLogger(__name__)

DOCK_AREAS = {
    "left_dock": Qt.DockWidgetArea.LeftDockWidgetArea,
    "right_dock": Qt.DockWidgetArea.RightDockWidgetArea,
    "bottom_dock": Qt.DockWidgetArea.BottomDockWidgetArea,
}
# Where a dock may be dropped. Side docks swap sides; the timeline stays a
# full-width strip at the bottom (dropping it under the browser broke the
# Fusion layout in the chunk 2 hands-on check).
DOCK_ALLOWED = {
    "left_dock": Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea,
    "right_dock": Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea,
    "bottom_dock": Qt.DockWidgetArea.BottomDockWidgetArea,
}
# What the user may do with a dock. The timeline is locked in place, as in
# Fusion 360: it cannot be moved, floated or closed. Side docks move and
# float; none closes (there is no way back until layout management lands
# in chunk 4).
DOCK_FEATURES = {
    "left_dock": QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable,
    "right_dock": QDockWidget.DockWidgetFeature.DockWidgetMovable | QDockWidget.DockWidgetFeature.DockWidgetFloatable,
    "bottom_dock": QDockWidget.DockWidgetFeature.NoDockWidgetFeatures,
}
DOCK_TITLE_HEIGHT = 22
STATUS_LABEL_MARGIN = 10  # keeps permanent status text off the window edge


class DockTitleBar(QWidget):
    """Dark title bar for every dock, drawn by Qt on all platforms.

    Without a title bar widget, Qt gives a *floating* dock the platform's
    native frame on Windows (a white title bar outside the theme) and
    drives its drag through the native window move, where re-docking by
    drag did not work in the chunk 2 hands-on check. With this widget the
    dock stays a frameless Qt window when floating, the drag and the drop
    back into a dock area go through Qt's own logic, and the look is the
    theme's. Mouse events are left to the QDockWidget so dragging and
    double-click to float keep working for docks that allow them.
    """

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dock_title")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedHeight(DOCK_TITLE_HEIGHT)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        self.label = QLabel(title)
        self.label.setObjectName("dock_title_label")
        layout.addWidget(self.label)
        layout.addStretch(1)

    # QDockWidget lays the title bar out from its size hint, not its fixed
    # height, so both must agree or the content slides under the title.
    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(super().sizeHint().width(), DOCK_TITLE_HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(super().minimumSizeHint().width(), DOCK_TITLE_HEIGHT)
OVERLAY_SLOTS = ("overlay_top_right", "overlay_bottom")
OVERLAY_MARGIN = 12
DOCK_WIDTH = 280
PREFERRED_SIZE = QSize(1440, 900)  # used when the screen has room for it
SCREEN_MARGIN = 8  # gap kept between the window frame and the screen edge
FRAME_ALLOWANCE = QSize(16, 48)  # frame width and title bar height before the real frame is known
BOTTOM_DOCK_HEIGHT = 72


class MainWindow(QMainWindow):
    def __init__(
        self,
        session: Session,
        registry: Registry | None = None,
        available_geometry: QRect | None = None,
    ) -> None:
        """``available_geometry`` overrides the screen's available area (tests
        simulate a small display with it); the default is the primary screen
        minus the taskbar."""
        super().__init__()
        self.session = session
        self.registry = registry or session.registry
        self._available_override = available_geometry
        self._fitted_with_frame = False
        self.regions: dict[str, QWidget] = {}
        self.docks: dict[str, QDockWidget] = {}
        self._slots: dict[str, list[str]] = {}
        self._rebuild_pending = False
        self.setDockOptions(
            QMainWindow.DockOption.AnimatedDocks | QMainWindow.DockOption.AllowNestedDocks
        )
        # Bottom dock area (timeline) owns both bottom corners: it spans the
        # full width under the side docks, as in Fusion.
        self.setCorner(Qt.Corner.BottomLeftCorner, Qt.DockWidgetArea.BottomDockWidgetArea)
        self.setCorner(Qt.Corner.BottomRightCorner, Qt.DockWidgetArea.BottomDockWidgetArea)
        self.setCorner(Qt.Corner.TopLeftCorner, Qt.DockWidgetArea.LeftDockWidgetArea)
        self.setCorner(Qt.Corner.TopRightCorner, Qt.DockWidgetArea.RightDockWidgetArea)
        self.fit_to_screen()

        # The two top rows are fixed toolbars: QMainWindow lays toolbars out
        # above the dock areas, so they span the full width.
        self._app_bar_row = self._row("app_bar")
        self._toolbar_row = self._row("toolbar_row")
        self._app_bar_toolbar = self._fixed_toolbar("app_bar_toolbar", self._app_bar_row)
        self.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self._toolbar_toolbar = self._fixed_toolbar("toolbar_row_toolbar", self._toolbar_row)

        self._canvas_host = QWidget()
        self._canvas_host.setObjectName("canvas_host")
        self._canvas_host.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._canvas_layout = QVBoxLayout(self._canvas_host)
        self._canvas_layout.setContentsMargins(0, 0, 0, 0)
        self._canvas_host.installEventFilter(self)
        self.setCentralWidget(self._canvas_host)
        self.statusBar().showMessage(f"JJ CAD {__version__}")
        self._status_labels: dict[str, QLabel] = {}

        session.ui = self
        session.subscribe(self._on_session_event)
        self.registry.subscribe(self._schedule_rebuild)
        self.destroyed.connect(self._make_unsubscriber())
        self.shortcuts: ShortcutBinder | None = None
        self.rebuild()
        # Every command's shortcut, bound window-wide; rebuilt with the regions.
        self.shortcuts = ShortcutBinder(self, session)
        self._update_title()

    def _make_unsubscriber(self):
        """Detach from registry and session when the C++ window dies, whatever the route."""
        registry, session = self.registry, self.session
        rebuild, on_event = self._schedule_rebuild, self._on_session_event

        def unsubscribe(*_args) -> None:
            registry.unsubscribe(rebuild)
            session.unsubscribe(on_event)
            if session.ui is self:
                session.ui = None

        return unsubscribe

    # -- building ---------------------------------------------------------
    @staticmethod
    def _row(name: str) -> QWidget:
        row = QWidget()
        row.setObjectName(name)
        row.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(6, 2, 6, 2)
        layout.setSpacing(4)
        return row

    def _fixed_toolbar(self, name: str, content: QWidget) -> QToolBar:
        bar = QToolBar(name, self)
        bar.setObjectName(name)
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.setAllowedAreas(Qt.ToolBarArea.TopToolBarArea)
        bar.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        bar.addWidget(content)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        return bar

    def _schedule_rebuild(self) -> None:
        if not self._rebuild_pending and shiboken6.isValid(self):
            self._rebuild_pending = True
            QTimer.singleShot(0, self._deferred_rebuild)

    def _deferred_rebuild(self) -> None:
        if shiboken6.isValid(self):
            self.rebuild()

    def rebuild(self) -> None:
        """Tear down every region and build them again from the registry."""
        self._rebuild_pending = False
        self._teardown()
        for spec in self.registry.regions():
            try:
                self._place(spec)
            except Exception:  # noqa: BLE001 - one bad region must not take the window down
                log.exception("Could not build region %s", spec.id)
        if "center" not in self._slot_ids():
            self._place_center(self._placeholder("No canvas region registered"))
        self._layout_overlays()
        if self.shortcuts is not None:
            self.shortcuts.rebuild()

    def _teardown(self) -> None:
        for widget in list(self.regions.values()):
            if not shiboken6.isValid(widget):
                continue
            teardown = getattr(widget, "teardown", None)
            if callable(teardown):
                teardown()
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()
        for dock in self.docks.values():
            if shiboken6.isValid(dock):
                self.removeDockWidget(dock)
                dock.deleteLater()
        self.regions.clear()
        self.docks.clear()
        self._slots = {}
        for row in (self._app_bar_row, self._toolbar_row):
            layout = row.layout()
            while layout.count():
                item = layout.takeAt(0)
                if item.widget() is not None:
                    item.widget().deleteLater()
        while self._canvas_layout.count():
            item = self._canvas_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

    def _place(self, spec: RegionSpec) -> None:
        widget = spec.factory(self.session, self)
        widget.setObjectName(spec.id)
        self.regions[spec.id] = widget
        self._slots.setdefault(spec.slot, []).append(spec.id)
        if spec.slot == "app_bar":
            self._app_bar_row.layout().addWidget(widget, 1)
        elif spec.slot == "workspace_selector":
            self._toolbar_row.layout().insertWidget(len(self._slots.get("workspace_selector", [])) - 1, widget, 0)
        elif spec.slot == "toolbar":
            self._toolbar_row.layout().addWidget(widget, 1)
        elif spec.slot == "center":
            self._place_center(widget)
        elif spec.slot in OVERLAY_SLOTS:
            widget.setParent(self._canvas_host)
            widget.raise_()
            widget.show()
        elif spec.slot in DOCK_AREAS:
            dock = QDockWidget(spec.label or spec.id, self)
            dock.setObjectName(f"dock:{spec.id}")
            dock.setTitleBarWidget(DockTitleBar(spec.label or spec.id, dock))
            dock.setFeatures(DOCK_FEATURES[spec.slot])
            dock.setAllowedAreas(DOCK_ALLOWED[spec.slot])
            dock.setWidget(widget)
            self.addDockWidget(DOCK_AREAS[spec.slot], dock)
            self.docks[spec.id] = dock
            if spec.slot in ("left_dock", "right_dock"):
                self.resizeDocks([dock], [DOCK_WIDTH], Qt.Orientation.Horizontal)
            else:
                self.resizeDocks([dock], [BOTTOM_DOCK_HEIGHT], Qt.Orientation.Vertical)
        else:
            raise ValueError(f"Unknown slot {spec.slot!r}")

    def _place_center(self, widget: QWidget) -> None:
        self._canvas_layout.addWidget(widget)
        for region_id in self._slots.get("overlay_top_right", []) + self._slots.get("overlay_bottom", []):
            self.regions[region_id].raise_()

    def _placeholder(self, text: str) -> QWidget:
        label = QLabel(text)
        label.setObjectName("canvas_placeholder")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    def _slot_ids(self) -> dict[str, list[str]]:
        return self._slots

    # -- overlays ---------------------------------------------------------
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._canvas_host and event.type() == QEvent.Type.Resize:
            self._layout_overlays()
        return super().eventFilter(watched, event)

    def _layout_overlays(self) -> None:
        host = self._canvas_host.size()
        # Overlays sit outside any layout, so the host gives them their size.
        for region_id in self._slots.get("overlay_top_right", []):
            widget = self.regions[region_id]
            size = widget.sizeHint()
            widget.resize(size)
            widget.move(host.width() - size.width() - OVERLAY_MARGIN, OVERLAY_MARGIN)
        reserve = 0
        for region_id in self._slots.get("overlay_bottom", []):
            widget = self.regions[region_id]
            size = widget.sizeHint()
            widget.resize(size)
            widget.move((host.width() - size.width()) // 2, host.height() - size.height() - OVERLAY_MARGIN)
            reserve = max(reserve, size.height() + 2 * OVERLAY_MARGIN)
        # The canvas keeps the bottom strip under the overlay clear when it fits.
        for region_id in self._slots.get("center", []):
            setter = getattr(self.regions[region_id], "set_reserved_bottom", None)
            if callable(setter):
                setter(reserve)

    # -- session hooks ------------------------------------------------------
    def region(self, region_id: str) -> QWidget:
        return self.regions[region_id]

    def canvas_host(self) -> QWidget:
        return self._canvas_host

    def set_permanent_status(self, key: str, text: str) -> None:
        """Show ``text`` at the right end of the status bar under ``key``
        (the renderer name, for example); the same key replaces the text."""
        label = self._status_labels.get(key)
        if label is None or not shiboken6.isValid(label):
            label = QLabel()
            label.setObjectName(f"status:{key}")
            label.setContentsMargins(STATUS_LABEL_MARGIN, 0, STATUS_LABEL_MARGIN, 0)
            self._status_labels[key] = label
            self.statusBar().addPermanentWidget(label)
        label.setText(text)

    def show_permanent_status(self, key: str, visible: bool) -> None:
        """Show or hide a permanent status label (created empty if needed)."""
        if key not in self._status_labels:
            self.set_permanent_status(key, "")
        self._status_labels[key].setVisible(visible)

    def open_command_dialog(self, command_id: str) -> QWidget | None:
        """Route a command with a registered dialog to the right-docked dialog region."""
        for region_id in self._slots.get("right_dock", []):
            widget = self.regions[region_id]
            opener = getattr(widget, "open_command", None)
            if callable(opener):
                self.docks[region_id].show()
                self.docks[region_id].raise_()
                return opener(command_id)
        log.warning("No command dialog region to show %s", command_id)
        return None

    def _on_session_event(self, event: str) -> None:
        if event in ("document", "dirty"):
            self._update_title()

    def _update_title(self) -> None:
        self.setWindowTitle(f"{self.session.title} - JJ CAD {__version__}")

    # -- screen fit ---------------------------------------------------------
    def available_geometry(self) -> QRect:
        if self._available_override is not None:
            return QRect(self._available_override)
        screen = self.screen() or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def fit_to_screen(self) -> None:
        """Size and centre the window inside the available screen area.

        Before the window is shown the frame size is a guess
        (``FRAME_ALLOWANCE``); ``showEvent`` calls this again with the real
        frame so the window never ends up larger than the screen.
        """
        avail = self.available_geometry()
        if self.isVisible() and self.frameGeometry().isValid():
            frame = self.frameGeometry().size() - self.geometry().size()
            if frame.width() < 0 or frame.height() < 0:
                frame = FRAME_ALLOWANCE
        else:
            frame = FRAME_ALLOWANCE
        room = avail.size() - frame - QSize(2 * SCREEN_MARGIN, 2 * SCREEN_MARGIN)
        target = PREFERRED_SIZE.boundedTo(room).expandedTo(self.minimumSizeHint())
        self.resize(target)
        outer = QRect(0, 0, target.width() + frame.width(), target.height() + frame.height())
        outer.moveCenter(avail.center())
        outer.moveTop(max(outer.top(), avail.top() + SCREEN_MARGIN))
        outer.moveLeft(max(outer.left(), avail.left() + SCREEN_MARGIN))
        self.move(outer.topLeft())

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        if not self._fitted_with_frame:
            self._fitted_with_frame = True
            QTimer.singleShot(0, self._refit_with_frame)

    def _refit_with_frame(self) -> None:
        if shiboken6.isValid(self) and self.isVisible() and not self.isMaximized():
            self.fit_to_screen()

    def may_close(self) -> bool:
        """Ask every registered close check (the unsaved-changes prompt)."""
        for spec in self.registry.close_checks():
            try:
                if not spec.callback(self.session):
                    return False
            except Exception:  # noqa: BLE001 - a broken check must not trap the user in the app
                log.exception("Close check of %s failed; closing anyway", spec.owner)
        return True

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if not self.may_close():
            event.ignore()
            return
        # Regions release what they hold (the viewer its OpenGL view) while
        # the native windows still exist; letting Qt destroy them later
        # leaves GL contexts bound to dead windows.
        self._teardown()
        if self.shortcuts is not None:
            self.shortcuts.teardown()
        self._make_unsubscriber()()
        super().closeEvent(event)
