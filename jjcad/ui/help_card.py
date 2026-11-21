"""The two-stage tooltip card (Phase 2.5 item E17, decision 239).

Resting the pointer on a command's control, a toolbar or app-bar button (named ``cmd:<id>``) or a menu entry (named
``action:<id>``), shows the command's help record (decision 238) in a card: after the preference ``tooltip_delay_s``
(0.5 s) its first stage, the command's name, its key and its one-liner; ``second_level_tooltip_delay_s`` (1.5 s) after
that its second, when to use it, its picture where it has one and a Learn more link to its entry on the page
``tools/kb_gen.py`` writes (``jjcad.core.registry.HELP_PAGE``). The card is a frameless window 300 pixels wide in the
dark theme, as Fusion's are ("The width of all tooltips is limited to 300 pixels", Autodesk's
``CommandDefinition.tooltip``), shown below the control or beside the menu entry and never over the field being
edited; it goes on leaving the control (but onto the card itself), on a click, on a key and on a focus change.
Preferences > General's Show Tooltips turns every tooltip off, Qt's own as well (Fusion's
``GeneralPreferences.areTooltipsShown``); Show second-level Tooltips and the two Seconds to delay are Inventor's
(decision 302), and left alone the card behaves as decision 239 says. A rest starts with a move inside the control,
never an Enter alone (Qt sends one to whatever lies under the pointer when a window opens), and a click quiets the
control until the pointer leaves it. While the first stage shows, its one-liner is also on the status bar where the
bar says nothing (SolidWorks' status-bar hint; no message of the app's own is covered), and it is the control's
accessible description (``jjcad.api.ui.CommandButton``): nothing essential lives only in a tooltip.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QGuiApplication, QPixmap
from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QTextEdit, QVBoxLayout, QWidget

import jjcad
from jjcad.core.registry import HELP_PAGE
from jjcad.ui.theme import ACCENT, BG_PANEL, BORDER, TEXT, TEXT_DIM

log = logging.getLogger(__name__)

CARD_WIDTH = 300  # Fusion's: "The width of all tooltips is limited to 300 pixels"
GAP = 4  # between the control and the card
LEAVE_GRACE_MS = 150  # a pointer leaving the control has this long to reach the card before it goes
PACKAGE = Path(jjcad.__file__).resolve().parent
REPO = PACKAGE.parent
DEFAULTS = {"show_tooltips": True, "tooltip_delay_s": 0.5, "show_second_level_tooltips": True, "second_level_tooltip_delay_s": 1.5}
TEXT_FIELDS = (QLineEdit, QAbstractSpinBox, QTextEdit)
# a key the window binds as a shortcut (Esc, F6, L...) reaches the filter as ShortcutOverride and never as KeyPress
ENDS = frozenset({QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick, QEvent.Type.KeyPress, QEvent.Type.ShortcutOverride, QEvent.Type.Wheel})
MOVES = frozenset({QEvent.Type.HoverMove, QEvent.Type.MouseMove})
# every event type the watcher reads: any other passes on before the watcher's own checks
WATCHED = ENDS | MOVES | {QEvent.Type.ToolTip, QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.Hide, QEvent.Type.WindowDeactivate}


def page_url(kb_link: str) -> QUrl:
    """The Learn more link's page, a file of the knowledge base, with its entry's anchor."""
    page, _, anchor = (kb_link or HELP_PAGE).partition("#")
    url = QUrl.fromLocalFile(str(REPO / page))
    if anchor:
        url.setFragment(anchor)
    return url


class HelpCard(QFrame):
    """The card: the first stage's name, key and one-liner; the second stage's when-to-use, picture and Learn more."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("help_card")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(CARD_WIDTH)
        self.setStyleSheet(
            f"QFrame#help_card {{ background: {BG_PANEL}; border: 1px solid {BORDER}; }}"
            f" QLabel {{ color: {TEXT}; background: transparent; }}"
            f" QLabel#help_card_key {{ color: {TEXT_DIM}; }}"
            f" QFrame#help_card_rule {{ background: {BORDER}; }}"
        )
        column = QVBoxLayout(self)
        column.setContentsMargins(10, 8, 10, 8)
        column.setSpacing(6)
        head = QHBoxLayout()
        self.title = QLabel(self)
        self.title.setObjectName("help_card_title")
        self.title.setStyleSheet("font-weight: bold;")
        self.key = QLabel(self)
        self.key.setObjectName("help_card_key")
        head.addWidget(self.title)
        head.addStretch(1)
        head.addWidget(self.key)
        column.addLayout(head)
        self.one_liner = QLabel(self)
        self.one_liner.setObjectName("help_card_one_liner")
        self.one_liner.setWordWrap(True)
        column.addWidget(self.one_liner)
        self.second = QWidget(self)
        self.second.setObjectName("help_card_second")
        more = QVBoxLayout(self.second)
        more.setContentsMargins(0, 2, 0, 0)
        more.setSpacing(6)
        rule = QFrame(self.second)
        rule.setObjectName("help_card_rule")
        rule.setFixedHeight(1)
        more.addWidget(rule)
        self.when = QLabel(self.second)
        self.when.setObjectName("help_card_when")
        self.when.setWordWrap(True)
        more.addWidget(self.when)
        self.picture = QLabel(self.second)
        self.picture.setObjectName("help_card_picture")
        more.addWidget(self.picture)
        self.link = QLabel(self.second)
        self.link.setObjectName("help_card_link")
        self.link.setTextFormat(Qt.TextFormat.RichText)
        self.link.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.link.linkActivated.connect(self.open_link)
        more.addWidget(self.link)
        column.addWidget(self.second)
        self.second.hide()
        self.record: dict[str, Any] = {}
        self.opener = QDesktopServices.openUrl  # the page's opener; a test puts its own here, so no page opens in a test

    def fill(self, label: str, record: dict[str, Any]) -> None:
        """The command's name and record, the card at its first stage."""
        self.record = dict(record)
        self.title.setText(label)
        self.key.setText(record.get("shortcut", ""))
        self.one_liner.setText(record.get("one_liner", ""))
        self.one_liner.setVisible(bool(record.get("one_liner")))
        self.when.setText(record.get("when_to_use", ""))
        picture = QPixmap(str(PACKAGE / record["media"])) if record.get("media") else QPixmap()
        if not picture.isNull():  # within the card's width, its shape kept (decision 239's picture is 304 x 188)
            picture = picture.scaledToWidth(CARD_WIDTH - 20, Qt.TransformationMode.SmoothTransformation)
        self.picture.setPixmap(picture)
        self.picture.setVisible(not picture.isNull())
        self.link.setText(f'<a href="{record.get("kb_link", HELP_PAGE)}" style="color: {ACCENT}; text-decoration: none;">Learn more</a>')
        self.second.hide()
        self._fit()

    def _fit(self) -> None:
        """The card's height for its fixed width, from its layout's wrapped words: a fixed height, so growing to the
        second stage never asks the window for less than its layout needs (Qt warned at adjustSize)."""
        layout = self.layout()
        layout.activate()
        height = layout.totalHeightForWidth(CARD_WIDTH) if layout.hasHeightForWidth() else layout.totalSizeHint().height()
        self.setFixedHeight(max(height, layout.totalMinimumSize().height()))

    def has_second(self) -> bool:
        return bool(self.record.get("when_to_use"))

    def show_second(self) -> None:
        self.second.show()
        self._fit()

    def stage(self) -> int:
        """0 hidden, 1 the first stage, 2 the second."""
        return 0 if not self.isVisible() else 2 if self.second.isVisible() else 1

    def open_link(self, link: str) -> None:
        self.hide()
        self.opener(page_url(link))


class HelpCards(QObject):
    """The window's watcher: an application event filter that finds the command's control under the pointer and shows
    its card, its status-bar hint, and keeps Qt's own tooltips off a command's control (and off everything with Show
    Tooltips off)."""

    def __init__(self, window: QWidget, session: Any) -> None:
        super().__init__(window)
        self.host = window
        self.session = session
        self.card = HelpCard(window)
        self.card.link.linkActivated.connect(lambda _link: self.hide())  # after the card opens the page: the watcher lets go too
        self.target: tuple[QWidget, QAction | None, str] | None = None
        self.times: dict[Any, float] = {}  # when the pointer came onto the control and each stage showed (monotonic s)
        self._spent: QWidget | None = None  # the control last clicked, quiet until the pointer leaves it
        self._hint: str | None = None  # the status bar's words this put there
        self._first = QTimer(self)
        self._first.setSingleShot(True)
        self._first.timeout.connect(self.show_first)
        self._second = QTimer(self)
        self._second.setSingleShot(True)
        self._second.timeout.connect(self.show_second)
        self._leave = QTimer(self)
        self._leave.setSingleShot(True)
        self._leave.setInterval(LEAVE_GRACE_MS)
        self._leave.timeout.connect(self._left)
        app = QApplication.instance()
        app.installEventFilter(self)
        app.focusChanged.connect(self._focus_changed)
        window.destroyed.connect(self._release)  # before its children go: the application's signal outlives the window

    def _release(self, *_args: Any) -> None:
        app = QApplication.instance()
        try:
            app.removeEventFilter(self)
            app.focusChanged.disconnect(self._focus_changed)
        except (RuntimeError, TypeError):  # already gone with the window
            pass

    # -- preferences ------------------------------------------------------------------------------------------------
    def preference(self, key: str) -> Any:
        preferences = getattr(self.session, "preferences", None)
        try:
            return preferences.get(key) if preferences is not None else DEFAULTS[key]
        except KeyError:
            return DEFAULTS[key]

    # -- what is under the pointer ---------------------------------------------------------------------------------
    def command_of(self, obj: QObject) -> str:
        """The command a control runs, by its name (``cmd:<id>`` or ``action:<id>``), when the registry holds it."""
        name = obj.objectName() if isinstance(obj, (QWidget, QAction)) else ""
        prefix, _, command_id = name.partition(":")
        registry = getattr(self.session, "registry", None)
        if prefix in ("cmd", "action") and command_id and registry is not None and registry.has_command(command_id):
            return command_id
        return ""

    def _in_card(self, obj: QObject) -> bool:
        return isinstance(obj, QWidget) and (obj is self.card or self.card.isAncestorOf(obj))

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        kind = event.type()
        if kind not in WATCHED:  # the type test first: this filter sees every event of the application
            return False
        # a closed window's watcher answers nothing: Qt still sends events while the window is being destroyed, its
        # wrapper already dead, before the watcher (its child) goes with it
        if not shiboken6.isValid(self.host) or not shiboken6.isValid(self.card) or not self.host.isVisible():
            if self.target is not None and shiboken6.isValid(self.card):
                self.hide()
            return False
        if kind == QEvent.Type.ToolTip:
            return not self.preference("show_tooltips") or bool(self.command_of(obj))  # the card, not Qt's tooltip
        if kind in ENDS:
            if not self._in_card(obj):
                if self.target is not None and self.target[1] is None and obj is self.target[0]:
                    self._spent = obj  # the control itself clicked: no card again until the pointer leaves it
                self.hide()
        elif kind in MOVES and isinstance(obj, QWidget) and not isinstance(obj, QMenu):
            if self.target is not None and self.target[1] is None:
                if self._in_card(obj) or self._over_target(event):
                    self._back()  # on the card, or back on the control
                else:
                    self._off()  # a move off the control: a move sent as an event brings no Leave of its own
            if self._spent is not None and not (shiboken6.isValid(self._spent) and self._over(self._spent, event)):
                self._spent = None  # the pointer is off it now: by its place, as its parent hears the same move
            # a move inside the control, never an Enter alone: Qt sends one to whatever lies under the pointer when a
            # window opens or moves, and the pointer has not come to rest on anything then
            if obj is not self._spent and not (self.target is not None and obj is self.target[0]):
                command_id = self.command_of(obj)
                if command_id:
                    self.hover(obj, None, command_id)
        elif kind == QEvent.Type.Enter and self._in_card(obj):
            self._back()
        elif kind == QEvent.Type.Leave:
            if obj is self._spent:
                self._spent = None
            if self.target is not None and self.target[1] is None and (obj is self.target[0] or obj is self.card):
                self._off()
        elif kind == QEvent.Type.MouseMove and isinstance(obj, QMenu):
            action = obj.actionAt(event.position().toPoint())
            command_id = self.command_of(action) if action is not None else ""
            if command_id:
                self.hover(obj, action, command_id)
            elif self.target is not None and self.target[0] is obj:
                self.hide()
        elif kind == QEvent.Type.Hide and isinstance(obj, QMenu) and self.target is not None and self.target[0] is obj:
            self.hide()
        elif kind == QEvent.Type.WindowDeactivate and obj is self.host:
            self.hide()
        return False

    def _focus_changed(self, _old: QWidget | None, new: QWidget | None) -> None:
        if not shiboken6.isValid(self.card):
            return
        if new is None or not self._in_card(new):
            self.hide()

    def _over_target(self, event: QEvent) -> bool:
        """Whether a move's screen point lies on the control the card is for."""
        place = getattr(event, "globalPosition", None)
        if place is None or not self._alive():
            return False
        return self._control_rect().contains(place().toPoint())

    @staticmethod
    def _over(widget: QWidget, event: QEvent) -> bool:
        """Whether a move's screen point lies on ``widget``."""
        place = getattr(event, "globalPosition", None)
        return place is not None and QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size()).contains(place().toPoint())

    def _off(self) -> None:
        """The pointer is off the control and off the card: no stage comes while it is away; a card not shown yet is
        given up, one showing goes once the grace has passed unless the pointer reaches the card or comes back first.
        The grace runs from the first move off, never restarted by the next, so a pointer that moves on still leaves."""
        self._first.stop()
        self._second.stop()
        if not self.card.isVisible():
            self.hide()
        elif not self._leave.isActive():
            self._leave.start()

    def _back(self) -> None:
        """The pointer is on the card, or back on the control: the card stays, and a second stage the pointer's leaving
        held back comes after its delay, as from a rest."""
        self._leave.stop()
        if self.card.stage() == 1 and not self._second.isActive() and self.preference("show_second_level_tooltips") and self.card.has_second():
            self._second.start(max(0, round(float(self.preference("second_level_tooltip_delay_s")) * 1000)))

    def _left(self) -> None:
        if not self.card.underMouse():
            self.hide()

    # -- the stages ------------------------------------------------------------------------------------------------
    def hover(self, widget: QWidget, action: QAction | None, command_id: str) -> None:
        """The pointer came onto a command's control: its status-bar hint now, its card after the first delay."""
        if self.target is not None and self.target[0] is widget and self.target[1] is action:
            self._leave.stop()
            return
        self.hide()
        self.target = (widget, action, command_id)
        self.times = {"hover": time.monotonic()}
        if self.preference("show_tooltips"):
            self._first.start(max(0, round(float(self.preference("tooltip_delay_s")) * 1000)))

    def _alive(self) -> bool:
        return self.target is not None and shiboken6.isValid(self.target[0]) and self.target[0].isVisible()

    def show_first(self) -> None:
        if not self._alive():
            self.hide()
            return
        widget, action, command_id = self.target
        spec = self.session.registry.command(command_id)
        label = action.text().replace("&", "") if action is not None else spec.label
        self.card.fill(label, spec.help_record())
        self._place()
        self.card.show()
        self.card.raise_()
        self.times[1] = time.monotonic()
        self._show_hint(command_id)
        if self.preference("show_second_level_tooltips") and self.card.has_second():
            self._second.start(max(0, round(float(self.preference("second_level_tooltip_delay_s")) * 1000)))

    def show_second(self) -> None:
        if not self._alive() or not self.card.isVisible():
            return
        self.card.show_second()
        self._place()
        self.times[2] = time.monotonic()

    def hide(self) -> None:
        """The card and its timers gone, the status bar given back."""
        self._first.stop()
        self._second.stop()
        self._leave.stop()
        if self.card.isVisible():
            self.card.hide()
        self._drop_hint()
        self.target = None

    def stage(self) -> int:
        return self.card.stage()

    # -- where it goes ---------------------------------------------------------------------------------------------
    def _control_rect(self) -> QRect:
        widget, action, _ = self.target
        if action is not None and isinstance(widget, QMenu):
            area = widget.actionGeometry(action)
            return QRect(widget.mapToGlobal(area.topLeft()), area.size())
        return QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size())

    @staticmethod
    def edited_field() -> QRect | None:
        """The field being edited (a text field, a spin box, or a widget that says it takes text), on the screen."""
        focus = QApplication.focusWidget()
        if focus is None or not focus.isVisible():
            return None
        if isinstance(focus, TEXT_FIELDS) or focus.property("jjcad_text_entry"):
            return QRect(focus.mapToGlobal(QPoint(0, 0)), focus.size())
        return None

    def _place(self) -> None:
        """Below the control (beside a menu's entry), inside the screen, never over the field being edited."""
        control = self._control_rect()
        size = self.card.size()
        screen = QGuiApplication.screenAt(control.center()) or self.host.screen()
        area = screen.availableGeometry()
        widget, action, _ = self.target
        if action is not None:  # a menu's entry: beside the menu, the side with room
            menu_left = widget.mapToGlobal(QPoint(0, 0)).x()
            places = [QPoint(control.right() + 1 + GAP, control.top()), QPoint(menu_left - GAP - size.width(), control.top())]
            guard = QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size())  # never over the menu itself
        else:  # below the control, else above it, else beside it
            places = [
                QPoint(control.left(), control.bottom() + 1 + GAP),
                QPoint(control.left(), control.top() - GAP - size.height()),
                QPoint(control.right() + 1 + GAP, control.top()),
                QPoint(control.left() - GAP - size.width(), control.top()),
            ]
            guard = control
        avoid = self.edited_field()

        def inside(corner: QPoint) -> QRect:
            x = min(max(corner.x(), area.left()), area.right() + 1 - size.width())
            y = min(max(corner.y(), area.top()), area.bottom() + 1 - size.height())
            return QRect(QPoint(x, y), size)

        chosen = next((rect for rect in map(inside, places) if not rect.intersects(guard) and (avoid is None or not rect.intersects(avoid))), None)
        if chosen is None and avoid is not None:  # every place covers the field: beside the field, the side with room
            side = avoid.right() + 1 + GAP if area.right() - avoid.right() >= size.width() + GAP else avoid.left() - GAP - size.width()
            chosen = inside(QPoint(side, control.top()))
        self.card.move((chosen or inside(places[0])).topLeft())

    # -- the status bar --------------------------------------------------------------------------------------------
    def _bar(self) -> Any:
        bar = getattr(self.host, "statusBar", None)
        return bar() if callable(bar) else None

    def _show_hint(self, command_id: str) -> None:
        """The one-liner on the status bar beside the card's first stage, only where the bar says nothing: a message of
        the app's own, a refusal and its offered fix among them, is never covered."""
        bar = self._bar()
        words = self.session.registry.command(command_id).help_record()["one_liner"]
        if bar is None or not words or bar.currentMessage():
            return
        bar.showMessage(words)
        self._hint = bar.currentMessage()

    def _drop_hint(self) -> None:
        hint, self._hint = self._hint, None
        bar = self._bar()
        if hint is not None and bar is not None and bar.currentMessage() == hint:  # not when a message took its place
            bar.clearMessage()
