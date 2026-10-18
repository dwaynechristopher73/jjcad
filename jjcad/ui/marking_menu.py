"""The marking menu: Fusion 360's right-click radial menu.

Eight items sit around the point where the right button was pressed, one
per compass direction, each a command a plugin registered with
``register_marking_menu_item`` (API 1.5). It works two ways, as in Fusion:

* **Click**: right-click, the menu appears; move to an item and left-click
  it. Esc, or a click anywhere outside, closes it without running anything.
* **Gesture**: right-press, drag towards an item past the small dead zone
  in the centre, release; the item under the pointer runs without a second
  click. The canvas forwards the right button's moves and release here
  (``track``, ``release``).

An item is chosen by *direction* from the centre, not by hitting its box
exactly, which is what makes the gesture quick. Items whose command does
not apply right now (``CommandSpec.enabled``) are drawn dim and do not run;
clicking one shows the reason in the status bar.

Contexts (API 1.6): the wedges come from the registry for the session's
active contexts (``Session.contexts()``: ``"sketch"`` while a sketch is
open, plus ``"sketch_command"`` while a tool runs), so inside a sketch the
S wedge reads Finish Sketch and, during a tool, W and E read Cancel and
OK, as in Fusion (plan 1.2). Commands registered for the *list* appear in a
vertical context list under the ring (Delete inside a sketch); a list row
is chosen by hitting its box.

The menu is an ordinary child widget of the canvas host, painted with
QPainter, kept inside the host when opened near an edge. It is not a popup
window, so nothing native is created over the OpenGL canvas.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QKeyEvent, QPainter, QPen
from PySide6.QtWidgets import QApplication, QToolTip, QWidget

from jjcad.api.ui import run_safely
from jjcad.core.registry import CommandSpec
from jjcad.core.session import Session
from jjcad.ui import theme
from jjcad.ui.icons import pixmap

log = logging.getLogger(__name__)

# Screen angles (degrees, y down) of the eight directions; sectors are 45 degrees wide.
ANGLES = {"e": 0, "se": 45, "s": 90, "sw": 135, "w": 180, "nw": -135, "n": -90, "ne": -45}
SECTOR_ORDER = ("e", "se", "s", "sw", "w", "nw", "n", "ne")  # index = round(angle / 45) % 8
DEAD_ZONE = 24  # pixels around the centre where nothing is chosen
# Items are boxes with the icon above the label, as in Fusion. The ring is
# an ellipse sized from the box so that a diagonal item clears the box
# beside it: at 45 degrees an item sits at (0.707 Rx, 0.707 Ry), so
# Rx >= 1.42 (width + gap) keeps it clear of N and S, and Ry >= 1.42
# (height + gap) keeps it clear of E and W.
ITEM_WIDTH_MIN = 64
ITEM_WIDTH_MAX = 96  # longer labels are elided
ITEM_WIDTH_NARROW = 40  # the least an item shrinks to on a narrow canvas
ITEM_HEIGHT = 44
ITEM_GAP = 6
ICON_SIZE = 20
MARGIN = 4
CENTRE_RADIUS = 7
BG_ALPHA = 235


@dataclass
class MenuItem:
    direction: str
    spec: CommandSpec
    label: str
    enabled: bool
    reason: str
    rect: QRect


class _MenuGuard(QObject):
    """Application event filter while the menu is open: a mouse press
    outside the menu closes it (and goes no further); Esc closes it before
    the window-wide Esc shortcut can run."""

    def __init__(self, menu: MarkingMenu) -> None:
        super().__init__(menu)
        self.menu = menu

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if not isinstance(watched, QWidget):
            return False
        if event.type() == QEvent.Type.MouseButtonPress:
            if watched is self.menu or self.menu.isAncestorOf(watched):
                return False
            self.menu.close_menu()
            return True
        if event.type() in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            key_event: QKeyEvent = event  # type: ignore[assignment]
            if key_event.key() == Qt.Key.Key_Escape:
                if event.type() == QEvent.Type.KeyPress:
                    self.menu.close_menu()
                event.accept()
                return True
        return False


LIST_ROW_HEIGHT = 24
LIST_GAP = 8  # between the ring and the context list


class MarkingMenu(QWidget):
    closed = Signal()

    def __init__(self, session: Session, parent: QWidget, window: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self._window = window
        self.setObjectName("marking_menu")
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setMouseTracking(True)
        self.hovered: str | None = None
        self._closed = False
        self._anchor: QPoint | None = None  # where the right button was pressed (global)
        self.items: dict[str, MenuItem] = {}
        self.list_items: list[MenuItem] = []  # the context list under the ring (API 1.6)
        registry = session.registry
        contexts = session.contexts()
        metrics = QFontMetrics(self.font())
        entries: list[tuple[str, CommandSpec, str, bool, str]] = []
        for item_spec in registry.marking_menu_items(contexts):
            if not registry.has_command(item_spec.command_id):
                continue
            spec = registry.command(item_spec.command_id)
            enabled, reason = spec.availability(session)
            entries.append((item_spec.direction, spec, spec.label_for(session), enabled, reason))
        list_entries: list[tuple[CommandSpec, str, bool, str]] = []
        for item_spec in registry.marking_menu_list(contexts, session):
            if registry.has_command(item_spec.command_id):
                spec = registry.command(item_spec.command_id)
                enabled, reason = spec.availability(session)
                list_entries.append((spec, spec.label_for(session), enabled, reason))
        text_width = max((metrics.horizontalAdvance(e[2]) for e in entries), default=0)
        self.item_width = max(ITEM_WIDTH_MIN, min(ITEM_WIDTH_MAX, text_width + 10))
        # The whole ring stays inside the canvas (Phase 1 rule): on a canvas narrower than
        # the ring's natural width (3.84 item widths plus gaps) the items get narrower, labels elided.
        if parent is not None and parent.width() > 0:
            limit = int((parent.width() - 2 * MARGIN - 2.84 * ITEM_GAP) / 3.84)
            self.item_width = max(ITEM_WIDTH_NARROW, min(self.item_width, limit))
        self.radius_x = math.ceil(1.42 * (self.item_width + ITEM_GAP))
        self.radius_y = math.ceil(1.42 * (ITEM_HEIGHT + ITEM_GAP))
        self.ring_height = 2 * self.radius_y + ITEM_HEIGHT + 2 * MARGIN
        list_height = (LIST_GAP + len(list_entries) * LIST_ROW_HEIGHT) if list_entries else 0
        self.resize(2 * self.radius_x + self.item_width + 2 * MARGIN, self.ring_height + list_height)
        centre = self.centre()
        for direction, spec, label, enabled, reason in entries:
            angle = math.radians(ANGLES[direction])
            cx = centre.x() + round(self.radius_x * math.cos(angle))
            cy = centre.y() + round(self.radius_y * math.sin(angle))
            rect = QRect(cx - self.item_width // 2, cy - ITEM_HEIGHT // 2, self.item_width, ITEM_HEIGHT)
            self.items[direction] = MenuItem(direction, spec, label, enabled, reason, rect)
        list_width = max(self.item_width, max((metrics.horizontalAdvance(e[1]) for e in list_entries), default=0) + 2 * ICON_SIZE)
        for n, (spec, label, enabled, reason) in enumerate(list_entries):
            top = self.ring_height + LIST_GAP + n * LIST_ROW_HEIGHT
            rect = QRect(centre.x() - list_width // 2, top, list_width, LIST_ROW_HEIGHT - 2)
            self.list_items.append(MenuItem(f"list:{spec.id}", spec, label, enabled, reason, rect))
        self._guard = _MenuGuard(self)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self._guard)
        self.hide()

    # -- geometry -----------------------------------------------------------
    def centre(self) -> QPoint:
        return QPoint(self.width() // 2, self.ring_height // 2)

    def open_at(self, parent_pos: QPoint) -> None:
        """Show the menu centred on ``parent_pos`` (parent coordinates), moved
        inside the parent when the centre is near an edge."""
        parent = self.parentWidget()
        top_left = parent_pos - self.centre()
        if parent is not None:
            area = parent.rect()
            top_left.setX(max(area.left(), min(top_left.x(), area.right() - self.width() + 1)))
            top_left.setY(max(area.top(), min(top_left.y(), area.bottom() - self.height() + 1)))
            self._anchor = parent.mapToGlobal(parent_pos)
        self.move(top_left)
        self.show()
        self.raise_()

    def direction_at(self, pos: QPoint) -> str | None:
        """The compass direction of ``pos`` (widget coordinates) from the
        centre, or None inside the dead zone, over the context list or
        outside the menu."""
        delta = pos - self.centre()
        if math.hypot(delta.x(), delta.y()) < DEAD_ZONE or not self.rect().contains(pos) or pos.y() >= self.ring_height:
            return None
        angle = math.degrees(math.atan2(delta.y(), delta.x()))
        return SECTOR_ORDER[round(angle / 45) % 8]

    def item_at(self, pos: QPoint) -> MenuItem | None:
        for item in self.list_items:
            if item.rect.contains(pos):
                return item
        direction = self.direction_at(pos)
        return self.items.get(direction) if direction else None

    def list_item(self, command_id: str) -> MenuItem | None:
        for item in self.list_items:
            if item.spec.id == command_id:
                return item
        return None

    def item_rect(self, direction: str) -> QRect:
        return QRect(self.items[direction].rect)

    # -- gesture (forwarded by the canvas while the right button is down) --
    def track(self, global_pos: QPoint) -> None:
        self._set_hovered(self.item_at(self.mapFromGlobal(global_pos)))

    def release(self, global_pos: QPoint) -> None:
        """The right button that opened the menu was released. A release
        within the dead zone of the *press point* (the menu may have been
        moved inside the canvas, so that is not always its centre) keeps the
        menu open for a click. Past it, the item in that direction from the
        menu's centre runs, or the menu closes when there is none or the
        pointer is outside."""
        anchor = self._anchor if self._anchor is not None else self.mapToGlobal(self.centre())
        moved = global_pos - anchor
        if math.hypot(moved.x(), moved.y()) < DEAD_ZONE:
            return
        local = self.mapFromGlobal(global_pos)
        item = self.item_at(local)
        if item is None:
            self.close_menu()
        else:
            self.activate(item)

    # -- running ------------------------------------------------------------
    def activate(self, item: MenuItem) -> None:
        if not item.enabled:
            self._status(item.reason)
            return
        self.close_menu()
        run_safely(self.session, item.spec.id, self._window)

    def _status(self, text: str) -> None:
        status_bar = getattr(self._window, "statusBar", None)
        if callable(status_bar):
            status_bar().showMessage(text, 4000)

    def close_menu(self) -> None:
        if self._closed:
            return
        self._closed = True
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self._guard)
        self.hide()
        self.closed.emit()
        self.deleteLater()

    @property
    def is_open(self) -> bool:
        return not self._closed

    # -- events -------------------------------------------------------------
    def _set_hovered(self, item: MenuItem | None) -> None:
        direction = item.direction if item is not None else None
        if direction != self.hovered:
            self.hovered = direction
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._set_hovered(self.item_at(event.position().toPoint()))
        event.accept()

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt override
        pos = event.position().toPoint()
        item = self.item_at(pos)
        if item is not None:
            self.activate(item)
        else:
            self.close_menu()  # the dead zone or an empty sector
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt override
        event.accept()

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._set_hovered(None)
        super().leaveEvent(event)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            item = self.item_at(event.pos())
            if item is not None:
                text = item.reason if not item.enabled else (item.spec.tooltip or item.label)
                QToolTip.showText(event.globalPos(), text, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    # -- painting -----------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        metrics = QFontMetrics(self.font())
        border = QColor(theme.BORDER)
        centre = self.centre()
        # the centre marker (the dead zone's middle)
        painter.setPen(QPen(border, 1))
        painter.setBrush(QColor(theme.BG_RAISED))
        painter.drawEllipse(centre, CENTRE_RADIUS, CENTRE_RADIUS)
        for item in self.items.values():
            active = item.enabled and item.direction == self.hovered
            background = QColor(theme.ACCENT) if active else QColor(theme.BG_RAISED)
            background.setAlpha(BG_ALPHA)
            painter.setPen(QPen(QColor(theme.ACCENT) if active else border, 1))
            painter.setBrush(background)
            painter.drawRoundedRect(item.rect, 5, 5)
            colour = "white" if active else (theme.TEXT if item.enabled else theme.TEXT_DIM)
            icon_rect = QRect(item.rect.center().x() - ICON_SIZE // 2, item.rect.top() + 4, ICON_SIZE, ICON_SIZE)
            painter.drawPixmap(icon_rect, pixmap(item.spec.icon or "square-rotated", ICON_SIZE, colour))
            text_rect = QRect(item.rect.left() + 3, icon_rect.bottom() + 1, item.rect.width() - 6, item.rect.bottom() - icon_rect.bottom() - 2)
            painter.setPen(QColor(colour))
            label = metrics.elidedText(item.label, Qt.TextElideMode.ElideRight, text_rect.width())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter, label)
        for item in self.list_items:  # the context list under the ring: icon, then label
            active = item.enabled and item.direction == self.hovered
            background = QColor(theme.ACCENT) if active else QColor(theme.BG_RAISED)
            background.setAlpha(BG_ALPHA)
            painter.setPen(QPen(QColor(theme.ACCENT) if active else border, 1))
            painter.setBrush(background)
            painter.drawRoundedRect(item.rect, 4, 4)
            colour = "white" if active else (theme.TEXT if item.enabled else theme.TEXT_DIM)
            icon_rect = QRect(item.rect.left() + 4, item.rect.top() + (item.rect.height() - 16) // 2, 16, 16)
            painter.drawPixmap(icon_rect, pixmap(item.spec.icon or "square-rotated", 16, colour))
            painter.setPen(QColor(colour))
            text_rect = QRect(icon_rect.right() + 6, item.rect.top(), item.rect.width() - 26, item.rect.height())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, item.label)
        painter.end()
