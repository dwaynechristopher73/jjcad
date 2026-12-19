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
    dialog               a window of its own over the canvas, hidden until
                         shown, modal while shown (``RegionDialog``)

Two transient widgets live over the canvas as children of the canvas host
and are opened through ``session.ui``: the marking menu (right click,
``show_marking_menu``) and the command search (S key,
``show_command_search``). Only one is open at a time; both are ordinary
widgets, not popup windows.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

import shiboken6
from PySide6.QtCore import QByteArray, QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDockWidget,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSizePolicy,
    QStatusBar,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from jjcad import __version__
from jjcad.core.registry import RegionSpec, Registry
from jjcad.core.session import Session
from jjcad.ui import collector, layout_store
from jjcad.ui.command_search import WIDTH as command_search_width, CommandSearch
from jjcad.ui.elided_label import ELLIPSIS, shorten
from jjcad.ui.help_card import HelpCards
from jjcad.ui.theme import ACCENT, TEXT
from jjcad.ui.icons import icon
from jjcad.ui.marking_menu import MarkingMenu
from jjcad.ui.layout_store import FALLBACK_MESSAGE, LayoutError, ScreenInfo
from jjcad.ui.shortcuts import ShortcutBinder
from jjcad.ui.viewer.sketch_overlay import CanvasOverlay

if TYPE_CHECKING:
    from jjcad.ui.recovery_timer import RecoveryTimer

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
# Fusion 360: it cannot be moved, floated or closed. Side docks move, float
# and close (the x on their title bar); the View menu brings them back and
# the saved layout remembers them hidden.
SIDE_DOCK_FEATURES = (
    QDockWidget.DockWidgetFeature.DockWidgetMovable
    | QDockWidget.DockWidgetFeature.DockWidgetFloatable
    | QDockWidget.DockWidgetFeature.DockWidgetClosable
)
DOCK_FEATURES = {
    "left_dock": SIDE_DOCK_FEATURES,
    "right_dock": SIDE_DOCK_FEATURES,
    "bottom_dock": QDockWidget.DockWidgetFeature.NoDockWidgetFeatures,
}
LAYOUT_SAVE_DELAY_MS = 750  # a drag changes the layout many times a second; one write after it settles
DOCK_TITLE_HEIGHT = 22
DOCK_BODY_MIN_HEIGHT = 40  # a side dock's least height under its title bar; its region scrolls below that
QWIDGETSIZE_MAX = (1 << 24) - 1  # Qt's QWIDGETSIZE_MAX (PySide6 does not export it): no maximum
STATUS_LABEL_MARGIN = 10  # keeps permanent status text off the window edge
OFFER_LEFT = 2  # where QStatusBar paints its message from (rect().adjusted(2, ...)); the offered fix stands after it
OFFER_GAP = 8  # between the sentence and its offered fix (item E6b)


class StatusBar(QStatusBar):
    """The window's status bar. A message that does not fit the message area
    (the part left of the permanent labels) is shortened to its first
    sentence and, if that is still too long, cut at a word with an ellipsis,
    never mid-word; the full text is the bar's tooltip (Dwayne's chunk 3
    finding 4: at 1366 px the long sketch messages ended "...Delete or change
    one"). A message that fits is shown whole and the tooltip is cleared."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.messageChanged.connect(self._cleared)

    def _cleared(self, text: str) -> None:
        """Qt clears a message past ``showMessage`` (``clearMessage`` as a command starts, a message's own timer): the
        whole text and its tooltip go with it, so nothing reads a message no longer shown (session PP39's review round 3,
        blocker 1: ``said()`` read a cleared one, and a later report showed it again)."""
        if not text and not getattr(self, "_showing", False):
            self._full = ""
            self.setToolTip("")

    def message_room(self) -> int:
        """Pixels available for the message: up to the leftmost permanent widget, less the margins, and less the
        offered fix's button when there is one (it stands right after the sentence)."""
        left = self.width()
        for child in self.findChildren(QWidget):
            name = child.objectName()
            if child.isVisible() and child.parentWidget() is self and (name.startswith("status:") or name.startswith("status_button:")):
                left = min(left, child.mapTo(self, QPoint(0, 0)).x())
        offer = getattr(self, "_offer", None)
        if offer is not None and getattr(self, "_offer_run", None) is not None:
            left -= offer.sizeHint().width() + OFFER_GAP
        return max(0, left - 2 * STATUS_LABEL_MARGIN)

    def shortened(self, text: str) -> str:
        return shorten(self.fontMetrics(), text, self.message_room())

    def showMessage(self, text: str, timeout: int = 0) -> None:  # noqa: N802 - Qt override
        if not getattr(self, "_keeping_offer", False):
            self._drop_offer()  # a new message: the last one's fix goes with it
        self._full, self._timeout = text, timeout
        shown = self.shortened(text) if text and self.isVisible() else text  # before the bar is on screen its width is not real
        self.setToolTip(text if shown != text else "")
        self._showing = True  # the bar's own message, shortened to nothing where it has no room: its whole text kept
        try:
            super().showMessage(shown, timeout)
        finally:
            self._showing = False
        self._shown = getattr(self, "_shown", 0) + 1  # this showing's number: a timer clears its own showing alone
        if text and not shown and timeout > 0:
            # Qt's timer clears an empty message without a word, so a timed message shown as nothing goes on its own timer
            # (session PP40's review round 4, major 1: its whole text and tooltip stayed for good)
            showing = self._shown
            QTimer.singleShot(timeout, self, lambda: self._expired(showing))
        self._place_offer()

    def _expired(self, showing: int) -> None:
        if getattr(self, "_shown", 0) == showing and not self.currentMessage():
            self._full = ""
            self.setToolTip("")

    def offer(self, label: str, run: Callable[[], None]) -> None:
        """A refusal's fix offered beside its sentence (Phase 2.5 item E6b): a small button, ``label`` on it, right after
        the message; a click runs ``run`` (the fix, one undo step) and the button goes. Any new message, or the message
        cleared, takes it away. The sentence is fitted again to leave the button its room."""
        if self._offer_button() is None:
            return
        button = self._offer
        button.setText(label)
        button.adjustSize()
        self._offer_run = run
        self._keeping_offer = True
        try:
            self.showMessage(getattr(self, "_full", ""), getattr(self, "_timeout", 0))
        finally:
            self._keeping_offer = False

    def offered(self) -> str:
        """The offered fix's label, or "" (the state dump and the tests read it)."""
        return self._offer.text() if getattr(self, "_offer_run", None) is not None and getattr(self, "_offer", None) is not None else ""

    def _offer_button(self) -> QToolButton | None:
        if getattr(self, "_offer", None) is None:
            self._offer = QToolButton(self)
            self._offer.setObjectName("status_offer")  # not "status:", which marks a permanent widget's room
            self._offer.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            # drawn as a button, framed in the accent blue (a bare tool button read as plain text after the sentence)
            self._offer.setStyleSheet(
                f"QToolButton#status_offer {{ color: {TEXT}; background: transparent; border: 1px solid {ACCENT}; border-radius: 3px; padding: 1px 8px; }}"
                f" QToolButton#status_offer:hover {{ background: {ACCENT}; color: #ffffff; }}"
            )
            self._offer.clicked.connect(lambda _checked=False: self._take_offer())
            self._offer.hide()
            self._offer_run: Callable[[], None] | None = None
            self.messageChanged.connect(lambda text: self._drop_offer() if not text else None)
        return self._offer

    def _drop_offer(self) -> None:
        if getattr(self, "_offer", None) is not None and self._offer_run is not None:
            self._offer_run = None
            self._offer.hide()

    def _take_offer(self) -> None:
        run = getattr(self, "_offer_run", None)
        self._drop_offer()
        if run is not None:
            run()

    def _place_offer(self) -> None:
        """The button right after the sentence as the bar paints it, centred on the bar's height."""
        if getattr(self, "_offer", None) is None or self._offer_run is None:
            return
        shown = self.currentMessage()
        if not shown:
            self._drop_offer()
            return
        x = OFFER_LEFT + self.fontMetrics().horizontalAdvance(shown) + OFFER_GAP
        self._offer.setFixedHeight(max(1, min(self._offer.sizeHint().height(), self.height() - 4)))  # its frame whole inside the bar
        self._offer.move(x, max(0, (self.height() - self._offer.height()) // 2))
        self._offer.show()
        self._offer.raise_()

    def show_until_next_command(self, text: str) -> None:
        """A message no timer clears (decision 57, Dwayne's finding F5: Rotate's 37 words were gone in 4 s): it stays
        until the next message replaces it or the next command starts (``command_started``)."""
        self.showMessage(text, 0)
        self._until_command = text

    def said(self) -> str:
        """The message the bar holds in full (shortened to fit, even to nothing where it has no room), or "" once it is
        cleared (item E14: a later report finds its sentence already said)."""
        return getattr(self, "_full", "")

    def command_started(self) -> None:
        """A command started: a message shown until then goes, its whole text and tooltip with it (a message shortened to
        nothing is not cleared by Qt's ``clearMessage``, which says nothing then: session PP40's review round 4, major 1)."""
        if getattr(self, "_until_command", ""):
            self._until_command = ""
            self.showMessage("", 0)

    def show_window_note(self, text: str, timeout: int) -> None:
        """A message about the window, not the document (the saved layout could not be used): a document opened at
        launch, just after it, leaves it shown (F7's review)."""
        self.showMessage(text, timeout)
        self._window_note = text

    def document_opened(self) -> None:
        """Another document opened (New, Open, a STEP or a DXF opened): what the bar said was about the one before, a
        file's "Saved name.jjcad" on its timer too, so it goes (chunk 6b item F7, decision 208). What the opening
        itself says is shown after the document changes, so it stays, and so does a note about the window."""
        note = getattr(self, "_window_note", "")
        if note and getattr(self, "_full", "") == note and self.currentMessage():
            return
        self._until_command = ""
        self.showMessage("", 0)

    def command_ended(self, words: str) -> None:
        """A command ended: ``words``, its own last prompt or refusal, go if they are still the bar's last message (P38, U88)."""
        if getattr(self, "_full", "") == words:
            self._until_command = ""
            self.showMessage("", 0)

    def _refit(self, only_if_changed: bool = False) -> None:
        """The room changed: shorten (or lengthen) the message to fit again."""
        full = getattr(self, "_full", "")
        if full and self.currentMessage() and (self.currentMessage() == full or full.startswith(self.currentMessage().rstrip(ELLIPSIS).rstrip())):
            if only_if_changed and self.shortened(full) == self.currentMessage():
                return
            self._keeping_offer = True  # the same message fitted again: its offered fix stays
            try:
                self.showMessage(full, getattr(self, "_timeout", 0))
            finally:
                self._keeping_offer = False

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self._refit()

    def event(self, event) -> bool:
        """A permanent label shown, hidden or reworded moves the others, and with them the message's room, with no
        resize: a message spoken while a sketch's label was still on the bar stayed cut to its first sentence beside
        the room the label left (Insert DXF's OK on a picked plane, chunk 6b item N30, p2c6 step 10). The bar lays its
        labels out on a layout request; the message is fitted again after it."""
        handled = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest and self.isVisible() and not getattr(self, "_refitting", False):
            self._refitting = True
            try:
                self._refit(only_if_changed=True)
            finally:
                self._refitting = False
        return handled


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

    A ``minimizable`` dock (the Sketch Palette, as Fusion's: session 4e,
    departure 36 as changed) has a minimize control in place of the close
    X, and ``clicked`` reports a click on the title bar (a press and release
    without a drag), which expands it when minimized.
    """

    clicked = Signal()

    def __init__(self, title: str, parent: QWidget | None = None, closable: bool = False, minimizable: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("dock_title")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedHeight(DOCK_TITLE_HEIGHT)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 4, 0)
        self.title = title
        self.label = QLabel(title)
        self.label.setObjectName("dock_title_label")
        layout.addWidget(self.label)
        layout.addStretch(1)
        self.close_button: QToolButton | None = None
        self.minimize_button: QToolButton | None = None
        self._press: QPoint | None = None
        if minimizable:
            self.minimize_button = QToolButton(self)
            self.minimize_button.setObjectName("dock_minimize")
            self.minimize_button.setIconSize(QSize(12, 12))
            self.minimize_button.setFixedSize(DOCK_TITLE_HEIGHT - 4, DOCK_TITLE_HEIGHT - 4)
            self.minimize_button.setAutoRaise(True)
            layout.addWidget(self.minimize_button)
            self.show_minimized(False)
            if parent is not None:
                parent.installEventFilter(self)  # the dock takes the title bar's mouse events (its drag): a click is seen there
        elif closable:
            self.close_button = QToolButton(self)
            self.close_button.setObjectName("dock_close")
            self.close_button.setIcon(icon("x"))
            self.close_button.setIconSize(QSize(12, 12))
            self.close_button.setFixedSize(DOCK_TITLE_HEIGHT - 4, DOCK_TITLE_HEIGHT - 4)
            self.close_button.setAutoRaise(True)
            self.close_button.setToolTip(f"Hide {title} (the View menu brings it back)")
            layout.addWidget(self.close_button)

    def show_dialog_title(self, text: str) -> None:
        """A command dialog's name in place of the dock's title while it is open, the close button then its Cancel
        (decision 62); "" gives the dock its own title back."""
        self.label.setText(text or self.title)
        if self.close_button is not None:
            self.close_button.setToolTip("Cancel" if text else f"Hide {self.title} (the View menu brings it back)")

    def show_minimized(self, minimized: bool) -> None:
        """The minimize control's look: a chevron up to minimize, down to expand."""
        if self.minimize_button is None:
            return
        self.minimize_button.setIcon(icon("chevron-down" if minimized else "chevron-up"))
        self.minimize_button.setToolTip(f"Expand {self.title}" if minimized else f"Minimize {self.title} (a click on its title bar expands it)")

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if watched is self.parent() and event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            if event.button() == Qt.MouseButton.LeftButton:
                global_pos = event.globalPosition().toPoint()
                if event.type() == QEvent.Type.MouseButtonPress:
                    self._press = global_pos if self.rect().contains(self.mapFromGlobal(global_pos)) else None
                elif self._press is not None:
                    if (global_pos - self._press).manhattanLength() < QApplication.startDragDistance():
                        self.clicked.emit()
                    self._press = None
        return False

    # QDockWidget lays the title bar out from its size hint, not its fixed
    # height, so both must agree or the content slides under the title.
    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(super().sizeHint().width(), DOCK_TITLE_HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(super().minimumSizeHint().width(), DOCK_TITLE_HEIGHT)


class _NoHeightForWidthLayout(QVBoxLayout):
    """A resizable scroll area makes its widget as tall as a height-for-width
    layout asks (a word-wrapped label's whole text), not its minimum: the
    Parameters panel came out 284 px tall in a 219 px dock and its table's
    lower rows went under the scroll. Held in this layout, a region is
    sized by its own minimum, as it was straight in its dock."""

    def hasHeightForWidth(self) -> bool:  # noqa: N802 - Qt override
        return False


class DockBody(QScrollArea):
    """A side dock's region in a frameless scroll area (vertical only), so a
    dock column's minimum is never the sum of its panels' minimums: a panel
    the column cannot fit scrolls instead of growing the window past the
    screen (session 4d Fix B root 3: with the command line and Parameters
    shown, the right column's minimums made the window ask 706 px of the
    689 a 1366 x 768 screen gives it). The region asks for its own width
    and height as before; only the least height is ``DOCK_BODY_MIN_HEIGHT``,
    or the region's own minimum when it declares ``dock_keeps_minimum``
    (the Command panel: its header and a dialog's OK and Cancel never
    scroll away, session 4f fix 1)."""

    def __init__(self, region: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.region = region
        self.setObjectName("dock_body")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.viewport().setObjectName("dock_body")
        holder = QWidget()
        holder.setObjectName("dock_body")
        layout = _NoHeightForWidthLayout(holder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(region)
        self.setWidget(holder)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        # The scroll area filters its widget's events (``setWidget``) but does not pass the widget's new hints up: a region
        # that keeps its least height and whose least height grows while shown (the message line beside a dialog's OK,
        # decision 63) would push OK under the dock's own scroll
        if watched is self.widget() and event.type() == QEvent.Type.LayoutRequest and getattr(self.region, "dock_keeps_minimum", False):
            self.updateGeometry()  # the dock takes the region's new least height from the docks beside it
        return super().eventFilter(watched, event)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.region.sizeHint().expandedTo(self.minimumSizeHint())

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        width = max(self.region.minimumWidth(), self.region.minimumSizeHint().width())
        height = DOCK_BODY_MIN_HEIGHT
        if getattr(self.region, "dock_keeps_minimum", False):
            height = max(height, self.region.minimumSizeHint().height())
        return QSize(width + self.verticalScrollBar().sizeHint().width(), height)


class RegionDialog(QDialog):
    """A region placed in the ``dialog`` slot (chunk 6b item F10, decision 230): its own window over the canvas, as
    Fusion's Parameters dialog is ("The Parameters dialog displays.", Autodesk's "Create or edit parameters"), hidden at
    placement and modal to the main window while shown, so it is closed before other design work goes on (Autodesk
    Support: "Since it's a dialog box and because you are essentially modifying the parametric timeline it cannot be up
    at the same time"; nothing reaches the main window meanwhile, the view included: U96). The first time it is shown it
    stands over the middle of the canvas (``MainWindow.set_dialog_visible``), then where the user left it; Esc and its
    title bar's close button hide it, as the region's own buttons may."""

    def __init__(self, title: str, region: QWidget, parent: QWidget) -> None:
        super().__init__(parent)
        self.region = region
        self.placed = False  # given its first place over the canvas
        self.setWindowTitle(title)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(region)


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
        collector.install()  # Python's cycles are collected on this thread alone from here on (item E28)
        self.session = session
        self.registry = registry or session.registry
        self._available_override = available_geometry
        self._fitted_with_frame = False
        self.regions: dict[str, QWidget] = {}
        self.docks: dict[str, QDockWidget] = {}
        self.dialogs: dict[str, RegionDialog] = {}
        self._minimized: set[str] = set()  # docks minimized to their title bar (the Sketch Palette; departure 36 as changed)
        self._open_heights: dict[str, dict[QDockWidget, int]] = {}  # a minimized dock's column as it was open, given back on expanding
        self._dialog_column: dict[QDockWidget, int] | None = None  # the Command panel's column before a dialog took its room, given back on close
        self._dialog_hidden: dict[QDockWidget, int] | None = None  # that column's hidden docks' heights then, given back too (F20)
        # Each dock the window hid: its height when it hid, which Qt keeps for its next show; set again when a dialog's
        # close gives it back, dropped when it shows. A hidden dock's own height() is its widget's last geometry, which a
        # give-back while hidden does not change, so it is not read (F20's review, S170)
        self._hidden_at: dict[QDockWidget, int] = {}
        self._minimized_for_dialog: set[str] = set()  # minimized while a dialog needs their room (decision 43), expanded again when it closes
        # the keyboard (decision 53, Dwayne's finding F2): where the command being started came from ("strip" while the
        # command line runs one, else the canvas), and where the keyboard goes back to when the open dialog closes
        self._command_from = ""
        self._dialog_home = "canvas"
        self.recovery_timer: RecoveryTimer | None = None  # set by the launch (``recovery_timer.install``, item E13)
        self._close_unasked = False  # a close check failed at the last close, so nobody was asked
        self._keyboard_placed = False
        self._slots: dict[str, list[str]] = {}
        self._rebuild_pending = False
        # Layout persistence (see enable_layout_persistence): the file, the
        # monitors to place things on (tests simulate them), the default
        # dock state captured after the first build, and a short timer that
        # writes the file once a change has settled.
        self.layout_path: Path | None = None
        self._screens_override: list[ScreenInfo] | None = None
        self._default_state: QByteArray | None = None
        self._layout_restored = False
        self._applying_layout = False
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(LAYOUT_SAVE_DELAY_MS)
        self._layout_timer.timeout.connect(self.save_layout)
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
        self.setStatusBar(StatusBar(self))
        self.statusBar().showMessage(f"JJ CAD {__version__}")
        self._status_labels: dict[str, QLabel] = {}
        self._status_buttons: dict[str, QToolButton] = {}
        self.marking_menu: MarkingMenu | None = None
        self.command_search: CommandSearch | None = None
        self.canvas_overlay: CanvasOverlay | None = None  # hosts the registered canvas overlay painters (API 1.6)

        session.ui = self
        session.subscribe(self._on_session_event)
        self.registry.subscribe(self._schedule_rebuild)
        self.destroyed.connect(self._make_unsubscriber())
        self.shortcuts: ShortcutBinder | None = None
        self.rebuild()
        self._default_state = self.saveState()  # what Reset layout returns to
        # Every command's shortcut, bound window-wide; rebuilt with the regions.
        self.shortcuts = ShortcutBinder(self, session)
        self.help_cards = HelpCards(self, session)  # the two-stage tooltip card (Phase 2.5 item E17, decision 239)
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
        """Tear down every region and build them again from the registry.
        The dock arrangement (sides, widths, hidden, floating) survives: a
        plugin loading mid-session must not reset the layout."""
        self._rebuild_pending = False
        self.close_popups()  # their items come from the registry that just changed
        kept_state = self.saveState() if self.docks else None
        hidden = [rid for rid, dock in self.docks.items() if shiboken6.isValid(dock) and dock.isHidden()]
        self._applying_layout = True
        try:
            self._teardown()
            for spec in self.registry.regions():
                try:
                    self._place(spec)
                except Exception:  # noqa: BLE001 - one bad region must not take the window down
                    log.exception("Could not build region %s", spec.id)
            if "center" not in self._slot_ids():
                self._place_center(self._placeholder("No canvas region registered"))
            self._build_canvas_overlay()
            if kept_state is not None:
                self.restoreState(kept_state)
                for rid in hidden:
                    if rid in self.docks:
                        self.docks[rid].hide()
        finally:
            self._applying_layout = False
        self._layout_overlays()
        if self.shortcuts is not None:
            self.shortcuts.rebuild()

    def _build_canvas_overlay(self) -> None:
        centre = self._slots.get("center", [])
        if not centre:
            return
        canvas = self.regions[centre[0]]
        overlay = CanvasOverlay(self._canvas_host, canvas)
        for spec in self.registry.canvas_overlays():
            try:
                overlay.add_painter(spec.id, spec.painter_factory(self.session, canvas))
            except Exception:  # noqa: BLE001 - one bad painter must not take the window down
                log.exception("Could not build canvas overlay %s", spec.id)
        self.canvas_overlay = overlay

    def _teardown(self) -> None:
        if self.canvas_overlay is not None and shiboken6.isValid(self.canvas_overlay):
            self.canvas_overlay.teardown()
            self.canvas_overlay.hide()
            self.canvas_overlay.setParent(None)
            self.canvas_overlay.deleteLater()
        self.canvas_overlay = None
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
                if dock.isFloating():
                    # A floating dock is a native window owned by the main
                    # window's; Windows destroys it with the owner and Qt warns
                    # ("External WM_DESTROY"). Re-dock it first, so it dies
                    # as an ordinary child widget.
                    dock.setFloating(False)
                self.removeDockWidget(dock)
                dock.setParent(None)  # restoreState matches docks by object name: no stale twins
                dock.deleteLater()
        for dialog in self.dialogs.values():
            if shiboken6.isValid(dialog):
                dialog.hide()
                dialog.deleteLater()  # still the window's child: it never outlives the window it is owned by
        self.regions.clear()
        self.docks.clear()
        self.dialogs.clear()
        self._minimized.clear()
        self._open_heights.clear()
        self._dialog_column = None
        self._dialog_hidden = None
        self._hidden_at.clear()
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
            features = DOCK_FEATURES[spec.slot]
            minimizable = bool(getattr(widget, "dock_minimizes", False))  # a region that minimizes rather than closes (the Sketch Palette)
            title = DockTitleBar(spec.label or spec.id, dock, closable=bool(features & QDockWidget.DockWidgetFeature.DockWidgetClosable), minimizable=minimizable)
            if title.close_button is not None:
                title.close_button.clicked.connect(lambda _checked=False, rid=spec.id: self._dock_close_clicked(rid))
            retitle = getattr(widget, "dock_title_changed", None)
            if retitle is not None:  # the Command panel's dialog name in the dock's own title bar (decision 62)
                retitle.connect(title.show_dialog_title)
            if title.minimize_button is not None:
                title.minimize_button.clicked.connect(lambda _checked=False, rid=spec.id: self.set_dock_minimized(rid, not self.dock_minimized(rid)))
                title.clicked.connect(lambda rid=spec.id: self.set_dock_minimized(rid, False))
            dock.setTitleBarWidget(title)
            dock.setFeatures(features)
            dock.setAllowedAreas(DOCK_ALLOWED[spec.slot])
            dock.setWidget(DockBody(widget) if spec.slot in ("left_dock", "right_dock") else widget)
            if spec.slot == "bottom_dock":
                self.addDockWidget(DOCK_AREAS[spec.slot], dock, Qt.Orientation.Vertical)  # stacked: the command line above the timeline
            else:
                self.addDockWidget(DOCK_AREAS[spec.slot], dock)
            self.docks[spec.id] = dock
            dock.dockLocationChanged.connect(self._schedule_layout_save)
            dock.topLevelChanged.connect(self._schedule_layout_save)
            dock.visibilityChanged.connect(self._schedule_layout_save)
            dock.installEventFilter(self)
            if spec.slot in ("left_dock", "right_dock"):
                self.resizeDocks([dock], [DOCK_WIDTH], Qt.Orientation.Horizontal)
            else:
                self.resizeDocks([dock], [min(BOTTOM_DOCK_HEIGHT, widget.maximumHeight() + DOCK_TITLE_HEIGHT)], Qt.Orientation.Vertical)
            if not self._dock_wanted(widget):
                dock.hide()  # a region shown only in a mode (the Sketch Palette) starts hidden, so it never sizes the window
        elif spec.slot == "dialog":
            dialog = RegionDialog(spec.label or spec.id, widget, self)
            dialog.setObjectName(f"dialog:{spec.id}")
            self.dialogs[spec.id] = dialog
        else:
            raise ValueError(f"Unknown slot {spec.slot!r}")

    @staticmethod
    def _dock_wanted(widget: QWidget) -> bool:
        """A dock region may say when it wants to be shown (``dock_wanted()``,
        the Sketch Palette while a sketch is open); others always do."""
        wanted = getattr(widget, "dock_wanted", None)
        if not callable(wanted):
            return True
        try:
            return bool(wanted())
        except Exception:  # noqa: BLE001 - a broken region must not break the layout
            log.exception("dock_wanted() of %s failed", widget.objectName())
            return True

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
        elif isinstance(watched, QDockWidget) and event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self._schedule_layout_save()
        return super().eventFilter(watched, event)

    def _layout_overlays(self) -> None:
        host = self._canvas_host.size()
        if self.canvas_overlay is not None and shiboken6.isValid(self.canvas_overlay):
            self.canvas_overlay.follow_canvas()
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

    def add_status_button(self, key: str, text: str, callback) -> QToolButton:
        """A button at the left of the permanent status labels (Cancel for a
        running import); the same key replaces it."""
        self.remove_status_button(key)
        button = QToolButton()
        button.setObjectName(f"status_button:{key}")
        button.setText(text)
        button.setAutoRaise(True)
        button.clicked.connect(lambda _checked=False: callback())
        self._status_buttons[key] = button
        self.statusBar().insertPermanentWidget(0, button)
        return button

    def remove_status_button(self, key: str) -> None:
        button = self._status_buttons.pop(key, None)
        if button is not None and shiboken6.isValid(button):
            self.statusBar().removeWidget(button)
            button.deleteLater()

    def set_status(self, key: str, text: str) -> None:
        """API 1.6 (``Session.ui.set_status``): a permanent label at the right
        of the status bar under ``key``; empty text hides it."""
        self.set_permanent_status(key, text)
        self.show_permanent_status(key, bool(text))

    def show_permanent_status(self, key: str, visible: bool) -> None:
        """Show or hide a permanent status label (created empty if needed)."""
        if key not in self._status_labels:
            self.set_permanent_status(key, "")
        self._status_labels[key].setVisible(visible)

    def open_command_dialog(self, command_id: str) -> QWidget | None:
        """Route a command with a registered dialog to the right-docked dialog
        region, and give that dock the dialog's whole height from its column
        (the docks beside it give way down to their least height; the window
        never grows), so the dialog shows whole where the screen allows, as
        Fusion's command dialogs do (session 4f fix 1, backlog P19). The
        column is given back as it was when the dialog closes."""
        for region_id in self._slots.get("right_dock", []):
            widget = self.regions[region_id]
            opener = getattr(widget, "open_command", None)
            if callable(opener):
                dock = self.docks[region_id]
                if getattr(widget, "active_widget", None) is None:  # a dialog replacing another keeps the column the first one found
                    self._dialog_column = self._column_heights(dock) if not dock.isHidden() else None
                    self._dialog_hidden = self._hidden_heights(dock)
                    self._dialog_home = "strip" if self._command_from == "strip" else "canvas"  # and the keyboard's way back
                dock.show()
                dock.raise_()
                column_total = sum(self._column_heights(dock).values())
                dialog = opener(command_id)
                if dialog is not None:
                    self._give_dialog_room(region_id, column_total)
                    dialog.destroyed.connect(lambda *_args, rid=region_id: self._dialog_closed(rid))
                    self._dialog_takes_keyboard(dialog)
                return dialog
        log.warning("No command dialog region to show %s", command_id)
        return None

    def refit_command_dialog(self) -> None:
        """The open command dialog grew (Insert DXF's layers and units warning once a file is chosen, chunk 6 item X4):
        give it room again as on opening, the Sketch Palette collapsing to its title bar if the column needs it."""
        for region_id in self._slots.get("right_dock", []):
            widget = self.regions[region_id]
            if getattr(widget, "active_widget", None) is not None and callable(getattr(widget, "open_command", None)):
                widget.updateGeometry()
                self._give_dialog_room(region_id, sum(self._column_heights(self.docks[region_id]).values()))
                return

    def _dock_close_clicked(self, region_id: str) -> None:
        """A dock title's close button: Cancel for the dialog the region shows (decision 62), else the dock hides."""
        closer = getattr(self.regions.get(region_id), "close_from_dock", None)
        if callable(closer) and closer():
            return
        self.hide_dock(region_id)

    def _give_dialog_room(self, region_id: str, column_total: int) -> None:
        dock, widget = self.docks[region_id], self.regions[region_id]
        if dock.isFloating() or self.dockWidgetArea(dock) not in (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea):
            return
        dock.widget().updateGeometry()  # the body's least height follows the dialog's buttons
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        # Qt shares out a single dock's resize its own way (the palette kept half); asking the others
        # for their least height gives this one all the column can spare, up to the dialog's whole height
        others = [d for d in self._column_heights(dock) if d is not dock]
        wanted = widget.sizeHint().height() + DOCK_TITLE_HEIGHT
        # Decision 43 (P19 as extended, U71): a dialog the column cannot hold beside the others' least heights takes a
        # minimizable dock's body too (the Sketch Palette down to its title bar), expanded again when the dialog closes.
        # The column's height is the one before the dialog opened: just after, its dock reports its new least height
        # while the docks beside it still report their old heights
        if wanted > column_total - sum(self._least_height(d) for d in others):
            for rid, other in self.docks.items():
                if other in others and getattr(self.regions.get(rid), "dock_minimizes", False):
                    self.set_dock_minimized(rid, True, for_dialog=True)  # one the user minimized stays the user's
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        self.resizeDocks([dock, *others], [wanted, *(self._least_height(d) for d in others)], Qt.Orientation.Vertical)

    @staticmethod
    def _least_height(dock: QDockWidget) -> int:
        return min(dock.minimumSizeHint().height(), dock.maximumHeight())  # a minimized dock: its title bar

    def _dialog_closed(self, region_id: str) -> None:
        """The dialog is gone: give its column back as it was, unless another dialog took its place."""
        if not shiboken6.isValid(self):
            return
        widget = self.regions.get(region_id)
        heights, self._dialog_column = self._dialog_column, None
        hidden, self._dialog_hidden = self._dialog_hidden, None
        if widget is None or getattr(widget, "active_widget", None) is not None:
            self._dialog_column, self._dialog_hidden = heights, hidden
            return
        for rid in list(self._minimized_for_dialog):  # the docks it minimized come back expanded (decision 43)
            if rid in self.docks and shiboken6.isValid(self.docks[rid]):
                self.set_dock_minimized(rid, False)
        # A dock hidden when the dialog opened, shown beside it and hidden again (the Sketch Palette of Insert DXF's or
        # Insert SVG's display sketch, squeezed for the dialog's room) gets the height it had back while hidden, so the
        # next sketch shows the column as if no dialog had been there (F20; S152): Qt keeps a hidden dock's size and a
        # shown dock's fit starts from it
        for other, height in (hidden or {}).items():
            if shiboken6.isValid(other) and other.isHidden() and not other.isFloating():
                self.resizeDocks([other], [height], Qt.Orientation.Vertical)
                self._hidden_at[other] = height
        dock = self.docks.get(region_id)
        if dock is None or not shiboken6.isValid(dock):
            return
        dock.widget().updateGeometry()
        if heights and dock in heights and self._column_heights(dock).keys() == heights.keys():  # the same docks as before
            QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
            self.resizeDocks(list(heights), list(heights.values()), Qt.Orientation.Vertical)

    def command_starting(self, command_id: str) -> None:
        """``Session.invoke`` says a command starts (a toolbar button, a key, the S search, the strip, the marking
        menu or a double-click on the canvas): a message shown until the next command goes (decision 57)."""
        bar = self.statusBar()
        if isinstance(bar, StatusBar):
            bar.command_started()

    moves_machines = False  # JJ CAD moves no machine: a command of class machine is refused here too (item E4)

    def confirm_command(self, spec, risk: str, who: str) -> bool:
        """The question before a command runs that Undo cannot bring back (item E4; ``jjcad.core.permission``): what
        would be lost and, when it is not the person at the window, who asks. Cancel is the default and the Esc
        answer; True only for Go Ahead."""
        box = QMessageBox(self)
        box.setObjectName("confirm_command")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(spec.label)
        box.setText(f"{who} asks to run {spec.label}." if who else f"Run {spec.label}?")
        box.setInformativeText(f"{risk[:1].upper()}{risk[1:]}.")
        go = box.addButton("Go Ahead", QMessageBox.ButtonRole.AcceptRole)
        cancel = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        go.setObjectName("confirm_command_go")  # found by name by the hands-on scripts
        cancel.setObjectName("confirm_command_cancel")
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() is go

    # -- the keyboard (decision 53, Dwayne's finding F2) -------------------------------------------
    def command_started_from(self, place: str) -> None:
        """The command line says it is running a command (``"strip"``) and that it is done (``""``): a dialog the
        command opens gives the keyboard back to the strip when it closes, as a dialog started anywhere else gives it
        back to the canvas."""
        self._command_from = place

    def command_dialog_open(self) -> bool:
        return any(getattr(self.regions.get(rid), "active_widget", None) is not None for rid in self._slots.get("right_dock", []))

    def design_dialog_open(self) -> bool:
        """Whether the dialog open in the Command panel is of a command that works on the design or a sketch, so that
        something may be half done; the Preferences, the shortcut list or the recovery list hold nothing."""
        for region_id in self._slots.get("right_dock", []):
            command_id = getattr(self.regions.get(region_id), "active_command", None)
            if isinstance(command_id, str) and self.registry.has_command(command_id):
                return any(need in ("design", "sketch") for need in self.registry.command(command_id).needs)
        return False

    def cancel_command_dialog(self) -> bool:
        """Esc with a command's dialog open (X17): the dialog's Cancel, as the panel's close button gives it (decision
        62); False with no dialog open."""
        for region_id in self._slots.get("right_dock", []):
            closer = getattr(self.regions.get(region_id), "close_from_dock", None)
            if callable(closer) and closer():
                return True
        return False

    def _dialog_takes_keyboard(self, dialog: QWidget) -> None:
        """A dialog that opens takes the keyboard, its first control in the Tab order, unless one of its own controls
        has it already; a field the dialog focuses itself later (Offset's distance, the Text string) takes it then."""
        focus = QApplication.focusWidget()
        if focus is not None and (focus is dialog or dialog.isAncestorOf(focus)):
            return
        widget = dialog.nextInFocusChain()
        while widget is not None and widget is not dialog:
            if dialog.isAncestorOf(widget) and widget.isEnabled() and widget.isVisibleTo(dialog) and widget.focusPolicy() & Qt.FocusPolicy.TabFocus:
                widget.setFocus(Qt.FocusReason.OtherFocusReason)
                return
            widget = widget.nextInFocusChain()

    def command_dialog_closed(self) -> None:
        """The Command panel closed its dialog (OK, Cancel, Esc or the panel's x), in the same call: the keyboard goes
        back where the command was started, the command line strip if it was typed there, else the canvas. Qt alone
        passes it down the Tab order from the hidden OK to the strip; the dialog's own deletion comes later."""
        self._keyboard_home()

    def _keyboard_home(self) -> None:
        home = self._dialog_home
        strip = self.regions.get("command_line")
        if home == "strip" and strip is not None and shiboken6.isValid(strip) and strip.isVisible() and callable(getattr(strip, "take_keyboard", None)):
            strip.take_keyboard()
            return
        self._canvas_takes_keyboard()

    def _canvas_takes_keyboard(self) -> None:
        view = self.session.view
        if isinstance(view, QWidget) and shiboken6.isValid(view) and view.isVisible():
            view.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_session_event(self, event: str) -> None:
        if event == "document":
            bar = self.statusBar()
            if isinstance(bar, StatusBar):
                bar.document_opened()
        if event in ("document", "dirty"):
            self._update_title()
        elif event == "mode":
            self.close_popups()  # a mode change closes transient widgets (plan 2.4)

    # -- marking menu and command search --------------------------------------
    def show_marking_menu(self, global_pos: QPoint) -> MarkingMenu:
        """Open the right-click marking menu centred on ``global_pos``
        (kept inside the canvas host). The canvas calls this on a right press."""
        self.close_popups()
        menu = MarkingMenu(self.session, self._canvas_host, self)
        menu.closed.connect(self._popup_closed)
        menu.open_at(self._canvas_host.mapFromGlobal(global_pos))
        self.marking_menu = menu
        return menu

    def show_command_search(self, global_pos: QPoint | None = None) -> CommandSearch:
        """Open the S-key command search near the pointer (or ``global_pos``),
        inside the canvas host; in the middle of it when the pointer is elsewhere."""
        self.close_popups()
        local = self._canvas_host.mapFromGlobal(QCursor.pos() if global_pos is None else global_pos)
        if not self._canvas_host.rect().contains(local):
            local = self._canvas_host.rect().center() - QPoint(command_search_width // 2, 0)
        back = QApplication.focusWidget()  # where the keyboard goes back when the box closes by its own keys
        search = CommandSearch(self.session, self._canvas_host, self)
        search.closed.connect(self._popup_closed)
        search.closed.connect(lambda s=search, w=back: self._search_closed(s, w))
        search.open_at(local)
        self.command_search = search
        return search

    def close_popups(self) -> None:
        for popup in (self.marking_menu, self.command_search):
            if popup is not None and shiboken6.isValid(popup) and popup.is_open:
                closer = getattr(popup, "close_menu", None) or getattr(popup, "close_search", None)
                closer()
        self.marking_menu = None
        self.command_search = None

    def _search_closed(self, search: CommandSearch, back: QWidget | None) -> None:
        """The S box closed by Esc or by running a row: the keyboard goes back to the widget that held it when S was
        pressed (the canvas), not down the Tab order to the command line strip (decision 53, Dwayne's finding F2); a
        command the row ran that opens a dialog then gives the dialog the keyboard."""
        if not getattr(search, "had_keyboard", False):
            return
        if isinstance(back, QWidget) and shiboken6.isValid(back) and back.isVisible() and back.window() is self:
            back.setFocus(Qt.FocusReason.PopupFocusReason)
        else:
            self._canvas_takes_keyboard()

    def _popup_closed(self) -> None:
        for name in ("marking_menu", "command_search"):
            popup = getattr(self, name)
            if popup is not None and (not shiboken6.isValid(popup) or not popup.is_open):
                setattr(self, name, None)

    def _update_title(self) -> None:
        self.setWindowTitle(f"{self.session.title} - JJ CAD {__version__}")

    # -- docks ---------------------------------------------------------------
    def dock_visible(self, region_id: str) -> bool:
        dock = self.docks.get(region_id)
        return dock is not None and shiboken6.isValid(dock) and not dock.isHidden()

    def set_dock_visible(self, region_id: str, visible: bool, announce: bool = False) -> None:
        """Show or hide a side dock (the View menu's entries, a panel showing
        or hiding itself). ``announce``: the user hid it (its X, the View
        menu), so the status bar says where it comes back from (the View
        menu, or the region's ``dock_hidden_hint`` for one the View menu
        does not list); a panel that hides itself (the
        Sketch Palette on Finish Sketch) says nothing (session 4d Fix D)."""
        dock = self.docks[region_id]
        if visible == (not dock.isHidden()):
            return  # already so: a repeated show must not resize the column again (the Sketch Palette asks on every mode event)
        if visible:
            self._hidden_at.pop(dock, None)
            dock.show()
            dock.raise_()
            if self._dialog_hidden is not None and dock not in self._dialog_hidden and self.command_dialog_open() and not dock.isFloating():
                # Hidden with no recorded height when the open dialog opened (from the launch on, after a Reset layout):
                # the height Qt kept for it is the one its show lays it out at, read before the fit below, and given
                # back when the dialog closes (F20's review round two, S171)
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
                self._dialog_hidden[dock] = dock.height()
            # A dock shown on demand (the Sketch Palette) asks for its rows' height, so it does
            # not get half the column by default and hide most of them behind a scroll bar.
            if region_id not in self._minimized:  # a minimized dock comes back minimized (its title bar only)
                self._fit_to_region(region_id)
            # A dock shown in an open command dialog's column took its own height out of it after the dialog was given
            # its room (the Sketch Palette when Insert SVG's plane pick enters the sketch it makes, X19): the dialog
            # gets its room again, the palette down to its title bar only if the column cannot hold both
            command = self.docks.get("command_dialogs")
            if self.command_dialog_open() and command is not None and self.dockWidgetArea(dock) == self.dockWidgetArea(command):
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
                self.refit_command_dialog()
        else:
            if not dock.isFloating():
                QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)  # a resize asked for this turn laid out first
                self._hidden_at[dock] = dock.height()  # laid out and shown until now: the height Qt keeps for its next show
            dock.hide()
            if announce:
                hint = getattr(self.regions.get(region_id), "dock_hidden_hint", "Show it again from the View menu.")
                self.statusBar().showMessage(f"{dock.windowTitle()} hidden. {hint}", 6000)
        self._schedule_layout_save()

    def dialog_visible(self, region_id: str) -> bool:
        dialog = self.dialogs.get(region_id)
        return dialog is not None and shiboken6.isValid(dialog) and dialog.isVisible()

    def set_dialog_visible(self, region_id: str, visible: bool) -> None:
        """Show or hide a ``dialog`` region's window (``RegionDialog``). Shown the first time, it takes the region's own
        size and stands over the middle of the canvas, inside the window (so inside the screen the window was fitted
        to), its title bar on the window's; afterwards it opens where it was left."""
        dialog = self.dialogs[region_id]
        if not visible:
            dialog.hide()
            return
        if dialog.placed and not any(screen.availableGeometry().contains(dialog.frameGeometry().center()) for screen in QGuiApplication.screens()):
            dialog.placed = False  # left on a screen that is gone: over the canvas again
        if not dialog.placed:
            dialog.placed = True
            area = self.geometry()  # the window's client area on the screen
            frame = QSize(self.frameGeometry().width() - area.width(), self.frameGeometry().height() - area.height())  # the dialog's frame is the window's kind
            size = dialog.sizeHint().expandedTo(dialog.minimumSizeHint()).boundedTo(area.size() - frame)
            centre = self._canvas_host.mapToGlobal(self._canvas_host.rect().center())
            x = min(max(centre.x() - (size.width() + frame.width()) // 2, area.left()), area.right() + 1 - size.width() - frame.width())
            y = min(max(centre.y() - (size.height() + frame.height()) // 2, area.top()), area.bottom() + 1 - size.height() - frame.height())
            dialog.resize(size)
            dialog.move(x, y)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _fit_to_region(self, region_id: str) -> None:
        """A docked side dock asks for its region's own height."""
        dock, widget = self.docks[region_id], self.regions.get(region_id)
        if widget is not None and self.dockWidgetArea(dock) in (Qt.DockWidgetArea.LeftDockWidgetArea, Qt.DockWidgetArea.RightDockWidgetArea) and not dock.isFloating():
            self.resizeDocks([dock], [widget.sizeHint().height()], Qt.Orientation.Vertical)

    def _column_heights(self, dock: QDockWidget) -> dict[QDockWidget, int]:
        """The heights of the docked, shown docks in ``dock``'s area (its column)."""
        area = self.dockWidgetArea(dock)
        return {d: d.height() for d in self.docks.values() if shiboken6.isValid(d) and d.isVisible() and not d.isFloating() and self.dockWidgetArea(d) == area}

    def _hidden_heights(self, dock: QDockWidget) -> dict[QDockWidget, int]:
        """The docked, hidden docks in ``dock``'s area but ``dock`` that the window hid, each with the height Qt keeps
        for its next show (``_hidden_at``). A dock hidden some other way (from the launch on, by a Reset layout) has
        its kept height read when the open dialog first shows it (``set_dock_visible``); one it never shows keeps it."""
        area = self.dockWidgetArea(dock)
        return {
            d: self._hidden_at[d]
            for d in self.docks.values()
            if d is not dock and d in self._hidden_at and shiboken6.isValid(d) and d.isHidden() and not d.isFloating() and self.dockWidgetArea(d) == area
        }

    def dock_minimized(self, region_id: str) -> bool:
        return region_id in self._minimized

    def set_dock_minimized(self, region_id: str, minimized: bool, for_dialog: bool = False) -> None:
        """Minimize a dock to its title bar, or expand it again (the Sketch
        Palette, as Fusion's: minimized rather than closed, back by expanding
        it or with Reset layout; session 4e, departure 36 as changed). A
        minimized dock keeps its place and gives its height to the docks
        beside it; it stays minimized while hidden and shown again, and
        across a restart (the layout file; session 4f fix 5, departure 37
        dropped). ``for_dialog``: minimized for a command dialog's room
        (decision 43), so expanded again when the dialog closes and never
        saved as minimized; the user's own click makes it the user's."""
        dock = self.docks[region_id]
        if not for_dialog:
            self._minimized_for_dialog.discard(region_id)
        if minimized == (region_id in self._minimized):
            return
        if for_dialog:
            self._minimized_for_dialog.add(region_id)
        # The body is squeezed to no height, not hidden: a hidden body leaves the dock only as wide as
        # its title's text (Qt takes a dock's widest from its content) and the column narrows
        body = dock.widget()
        if minimized:
            self._minimized.add(region_id)
            self._open_heights[region_id] = self._column_heights(dock)
            body.setMaximumHeight(0)
            dock.setMaximumHeight(DOCK_TITLE_HEIGHT)
        else:
            self._minimized.discard(region_id)
            dock.setMaximumHeight(QWIDGETSIZE_MAX)
            body.setMaximumHeight(QWIDGETSIZE_MAX)
            heights = {d: h for d, h in self._open_heights.pop(region_id, {}).items() if shiboken6.isValid(d) and d.isVisible() and not d.isFloating()}
            if not dock.isHidden():
                if dock in heights and self._column_heights(dock).keys() == heights.keys():  # the column as it was: its docks as they were
                    QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)  # the title-bar limit gone first
                    self.resizeDocks(list(heights), list(heights.values()), Qt.Orientation.Vertical)
                else:
                    self._fit_to_region(region_id)
        title = dock.titleBarWidget()
        if isinstance(title, DockTitleBar):
            title.show_minimized(minimized)
        self._schedule_layout_save()

    def hide_dock(self, region_id: str) -> None:
        self.set_dock_visible(region_id, False, announce=True)

    def toggle_dock(self, region_id: str) -> None:
        self.set_dock_visible(region_id, not self.dock_visible(region_id), announce=True)

    # -- screens -------------------------------------------------------------
    def screens(self) -> list[ScreenInfo]:
        """The monitors the window may use: a simulated list (tests), the
        simulated single screen of ``available_geometry``, or the real ones."""
        if self._screens_override:
            return list(self._screens_override)
        if self._available_override is not None:
            return [ScreenInfo("simulated", QRect(self._available_override))]
        return layout_store.current_screens()

    def available_geometry(self) -> QRect:
        if self._screens_override:
            return QRect(self._screens_override[0].available)
        if self._available_override is not None:
            return QRect(self._available_override)
        screen = self.screen() or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _area_for(self, frame: QRect, name: str = "") -> QRect:
        """The available area of the monitor a frame belongs to (see ``choose_screen``)."""
        return QRect(layout_store.choose_screen(self.screens(), name, frame).available)

    # -- saved layout --------------------------------------------------------
    def enable_layout_persistence(self, path: Path, screens: list[ScreenInfo] | None = None) -> list[str]:
        """Restore the layout saved at ``path`` (if any) and keep ``path``
        up to date from now on. Returns the problems found, already shown
        in the status bar: an unreadable file or dock state means the
        default layout is used."""
        self.layout_path = Path(path)
        self._screens_override = list(screens) if screens else None
        notes: list[str] = []
        try:
            data = layout_store.read_layout(self.layout_path)
        except LayoutError as exc:
            log.warning("Saved layout %s not used: %s", self.layout_path, exc)
            data = None
            notes.append(FALLBACK_MESSAGE)
        if data is not None:
            notes.extend(self.apply_layout(data))
        if notes:
            bar = self.statusBar()
            if isinstance(bar, StatusBar):
                bar.show_window_note(notes[0], 8000)
            else:
                bar.showMessage(notes[0], 8000)
        return notes

    def apply_layout(self, data: dict[str, Any]) -> list[str]:
        """Place the window and the docks as saved, on a monitor that exists
        and fully inside it. Returns problems (a dock state Qt rejected)."""
        notes: list[str] = []
        self._applying_layout = True
        try:
            saved_frame = QRect(*data["frame"])
            saved_client = QRect(*data["client"])
            margins = saved_frame.size() - saved_client.size()
            if margins.width() < 0 or margins.height() < 0 or margins.width() > 200 or margins.height() > 200:
                margins = FRAME_ALLOWANCE
            area = self._area_for(saved_frame, data["screen"]["name"])
            frame = layout_store.fit_rect(saved_frame, area)
            client = (frame.size() - margins).expandedTo(self.minimumSizeHint())
            self.resize(client)
            self.move(frame.topLeft())
            self._layout_restored = True
            if data["maximized"]:
                self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)
            state = data["dock_state"]
            self._hidden_at.clear()  # the saved state's sizes are Qt's now, not the ones recorded (S171)
            if state and not self.restoreState(QByteArray(state)):
                log.warning("Saved dock state was rejected; default dock layout used")
                notes.append(FALLBACK_MESSAGE)
                if self._default_state is not None:
                    self.restoreState(self._default_state)
            for region_id in data["hidden_docks"]:
                if region_id in self.docks:
                    self.docks[region_id].hide()
            for region_id in data.get("minimized_docks", []):  # minimized as it was left (the Sketch Palette; session 4f fix 5)
                if region_id in self.docks:
                    self.set_dock_minimized(region_id, True)
            self._fit_floating_docks()
        finally:
            self._applying_layout = False
        return notes

    def capture_layout(self) -> dict[str, Any]:
        """The current layout as saved to the file."""
        frame = QRect(self.frameGeometry())
        client = QRect(self.geometry())
        if self.isMaximized():
            normal = self.normalGeometry()
            if normal.isValid():
                offset = client.topLeft() - frame.topLeft()
                margins = frame.size() - client.size()
                client = QRect(normal)
                frame = QRect(normal.topLeft() - offset, normal.size() + margins)
        screen = self.screen() or QGuiApplication.primaryScreen()
        floating = {
            rid: layout_store.rect_list(dock.frameGeometry())
            for rid, dock in self.docks.items()
            if shiboken6.isValid(dock) and dock.isFloating()
        }
        return {
            "schema_version": layout_store.SCHEMA_VERSION,
            "frame": layout_store.rect_list(frame),
            "client": layout_store.rect_list(client),
            "maximized": bool(self.isMaximized()),
            "screen": {"name": screen.name(), "geometry": layout_store.rect_list(screen.geometry())},
            "dock_state": layout_store.encode_state(self.saveState().data()),
            "hidden_docks": [rid for rid, dock in self.docks.items() if shiboken6.isValid(dock) and dock.isHidden()],
            "minimized_docks": [rid for rid in self.docks if rid in self._minimized and rid not in self._minimized_for_dialog],
            "floating_docks": floating,
        }

    def _schedule_layout_save(self, *_args) -> None:
        if self.layout_path is not None and not self._applying_layout and self.isVisible():
            self._layout_timer.start()

    def save_layout(self) -> Path | None:
        """Write the layout file now (also called by the delayed timer and on close)."""
        self._layout_timer.stop()
        if self.layout_path is None or not shiboken6.isValid(self) or not self.docks:
            return None
        try:
            layout_store.write_json(self.layout_path, self.capture_layout())
        except OSError as exc:
            log.warning("Could not save the window layout to %s: %s", self.layout_path, exc)
            return None
        return self.layout_path

    def reset_layout(self) -> None:
        """Back to the default: every dock shown, expanded and docked where it
        starts, the window un-maximized and fitted to the screen."""
        self._applying_layout = True
        try:
            if self.isMaximized():
                self.showNormal()
            self._hidden_at.clear()  # the default state's sizes are Qt's now, not the ones recorded (S171)
            for rid in list(self._minimized):
                self.set_dock_minimized(rid, False)
            for dock in self.docks.values():
                if shiboken6.isValid(dock):
                    dock.setFloating(False)
                    dock.show()
            if self._default_state is not None:
                self.restoreState(self._default_state)
            for rid, dock in self.docks.items():
                if shiboken6.isValid(dock):
                    dock.setVisible(self._dock_wanted(self.regions[rid]) if rid in self.regions else True)
            self._layout_restored = False
            self.fit_to_screen()
        finally:
            self._applying_layout = False
        self.statusBar().showMessage("Layout reset to the default", 6000)
        self._schedule_layout_save()

    def clamp_to_screen(self) -> None:
        """Move and shrink the window so its real frame lies inside its monitor."""
        frame = QRect(self.frameGeometry())
        margins = frame.size() - self.geometry().size()
        if margins.width() < 0 or margins.height() < 0:
            margins = FRAME_ALLOWANCE
        fitted = layout_store.fit_rect(frame, self._area_for(frame))
        if fitted != frame:
            self.resize((fitted.size() - margins).expandedTo(self.minimumSizeHint()))
            self.move(fitted.topLeft())

    def _fit_floating_docks(self) -> None:
        """A floating dock saved on a monitor that is gone (or off its edge)
        comes back inside a monitor, the main window's when its own is gone."""
        for dock in self.docks.values():
            if not shiboken6.isValid(dock) or not dock.isFloating():
                continue
            frame = QRect(dock.frameGeometry())
            screens = self.screens()
            on_screen = [s for s in screens if s.contains_centre(frame)]
            area = on_screen[0].available if on_screen else self._area_for(self.frameGeometry())
            fitted = layout_store.fit_rect(frame, area)
            if fitted != frame:
                offset = dock.geometry().topLeft() - frame.topLeft()
                dock.move(fitted.topLeft() + offset)
                if fitted.size() != frame.size():
                    dock.resize(fitted.size() - (frame.size() - dock.geometry().size()))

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
        if not self._keyboard_placed:  # at launch the canvas holds the keyboard, the command line strip shown or not
            self._keyboard_placed = True  # (Qt would give it to the first control in the Tab order: the strip; F2)
            self._canvas_takes_keyboard()
        if not self._fitted_with_frame:
            self._fitted_with_frame = True
            QTimer.singleShot(0, self._refit_with_frame)

    def _refit_with_frame(self) -> None:
        if not shiboken6.isValid(self) or not self.isVisible():
            return
        self._applying_layout = True
        try:
            if not self.isMaximized():
                if self._layout_restored:
                    self.clamp_to_screen()  # the saved place, kept fully on its monitor
                else:
                    self.fit_to_screen()
            self._fit_floating_docks()
        finally:
            self._applying_layout = False

    def moveEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().moveEvent(event)
        self._schedule_layout_save()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self._schedule_layout_save()

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._schedule_layout_save()

    def may_close(self) -> bool:
        """Ask every registered close check (the unsaved-changes prompt)."""
        checks = self.registry.close_checks()
        self._close_unasked = not checks  # with no question there is (the shell did not load) nobody is asked
        for spec in checks:
            try:
                if not spec.callback(self.session):
                    return False
            except Exception:  # noqa: BLE001 - a broken check must not trap the user in the app
                log.exception("Close check of %s failed; closing anyway", spec.owner)
                self._close_unasked = True  # nobody chose to lose anything: the design's recovery copy stays (item E13)
        return True

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if not self.may_close():
            event.ignore()
            return
        self.save_layout()  # while the docks still exist
        self.close_popups()
        jobs = getattr(getattr(self, "session", None), "jobs", None)
        if jobs is not None:  # no worker is left reading for a window that has gone (item E11)
            jobs.cancel_all()
        if self.recovery_timer is not None:
            self.recovery_timer.close(keep=self._close_unasked)
        # Regions release what they hold (the viewer its OpenGL view) while
        # the native windows still exist; letting Qt destroy them later
        # leaves GL contexts bound to dead windows.
        self._teardown()
        if self.shortcuts is not None:
            self.shortcuts.teardown()
        self._make_unsubscriber()()
        super().closeEvent(event)
