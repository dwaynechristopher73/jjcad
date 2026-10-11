"""The main window: a host of named slots, with no content of its own.

Every region (app bar, workspace selector, toolbar, browser, canvas,
ViewCube, navigation bar, timeline, command dialogs) is registered by a
plugin through the public API. The host reads the registry, calls each
region factory, and places the widget in its slot. When the registry changes
(a plugin loads or unloads) the window rebuilds.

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
from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from jjcad import __version__
from jjcad.core.registry import RegionSpec, Registry
from jjcad.core.session import Session

log = logging.getLogger(__name__)

DOCK_AREAS = {
    "left_dock": Qt.DockWidgetArea.LeftDockWidgetArea,
    "right_dock": Qt.DockWidgetArea.RightDockWidgetArea,
    "bottom_dock": Qt.DockWidgetArea.BottomDockWidgetArea,
}
OVERLAY_SLOTS = ("overlay_top_right", "overlay_bottom")
OVERLAY_MARGIN = 12
DOCK_WIDTH = 280


class MainWindow(QMainWindow):
    def __init__(self, session: Session, registry: Registry | None = None) -> None:
        super().__init__()
        self.session = session
        self.registry = registry or session.registry
        self.regions: dict[str, QWidget] = {}
        self.docks: dict[str, QDockWidget] = {}
        self._slots: dict[str, list[str]] = {}
        self._rebuild_pending = False
        self.setDockOptions(
            QMainWindow.DockOption.AnimatedDocks | QMainWindow.DockOption.AllowNestedDocks
        )
        self.resize(1440, 900)

        central = QWidget()
        central.setObjectName("central")
        self._column = QVBoxLayout(central)
        self._column.setContentsMargins(0, 0, 0, 0)
        self._column.setSpacing(0)

        self._app_bar_row = self._row("app_bar")
        self._toolbar_row = self._row("toolbar_row")
        self._canvas_host = QWidget()
        self._canvas_host.setObjectName("canvas_host")
        self._canvas_host.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._canvas_layout = QVBoxLayout(self._canvas_host)
        self._canvas_layout.setContentsMargins(0, 0, 0, 0)
        self._canvas_host.installEventFilter(self)

        self._column.addWidget(self._app_bar_row)
        self._column.addWidget(self._toolbar_row)
        self._column.addWidget(self._canvas_host, 1)
        self.setCentralWidget(central)
        self.statusBar().showMessage(f"JJ CAD {__version__}")

        session.ui = self
        session.subscribe(self._on_session_event)
        self.registry.subscribe(self._schedule_rebuild)
        self.destroyed.connect(self._make_unsubscriber())
        self.rebuild()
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
        layout = QHBoxLayout(row)
        layout.setContentsMargins(6, 2, 6, 2)
        layout.setSpacing(4)
        return row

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
            dock.setFeatures(
                QDockWidget.DockWidgetFeature.DockWidgetMovable
                | QDockWidget.DockWidgetFeature.DockWidgetFloatable
                | QDockWidget.DockWidgetFeature.DockWidgetClosable
            )
            dock.setWidget(widget)
            self.addDockWidget(DOCK_AREAS[spec.slot], dock)
            self.docks[spec.id] = dock
            if spec.slot in ("left_dock", "right_dock"):
                self.resizeDocks([dock], [DOCK_WIDTH], Qt.Orientation.Horizontal)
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
        for region_id in self._slots.get("overlay_top_right", []):
            widget = self.regions[region_id]
            size = widget.sizeHint()
            widget.move(host.width() - size.width() - OVERLAY_MARGIN, OVERLAY_MARGIN)
        for region_id in self._slots.get("overlay_bottom", []):
            widget = self.regions[region_id]
            size = widget.sizeHint()
            widget.move((host.width() - size.width()) // 2, host.height() - size.height() - OVERLAY_MARGIN)

    # -- session hooks ------------------------------------------------------
    def region(self, region_id: str) -> QWidget:
        return self.regions[region_id]

    def canvas_host(self) -> QWidget:
        return self._canvas_host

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

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._make_unsubscriber()()
        super().closeEvent(event)
