"""Qt-facing half of the public plugin API (import only from UI plugins).

Everything a plugin needs to build regions and dialogs: the ``Region`` base
class, bundled icons, theme colours, and ``CommandButton``. Kept separate
from ``jjcad.api`` so headless plugins never import Qt.
"""

from __future__ import annotations

import logging

import shiboken6
from PySide6.QtCore import QRect, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QCursor, QIcon
from PySide6.QtWidgets import QMenu, QMessageBox, QStyle, QStyleOptionToolButton, QToolButton, QWidget

from jjcad.core.registry import CommandSpec
from jjcad.core.errors import INTERNAL as INTERNAL_ERROR
from jjcad.core.errors import KERNEL as KERNEL_ERROR
from jjcad.core.errors import plain_words
from jjcad.core.execute import CommandRefused
from jjcad.core.session import CommandDisabled, Session
from jjcad.ui import theme
from jjcad.ui.icons import icon, pixmap
from jjcad.ui.region import Region

__all__ = ["Region", "CommandButton", "command_action", "forget_hover_after", "icon", "pixmap", "theme", "run_safely", "set_check_mark"]

log = logging.getLogger(__name__)

CHECK_ICON = "check"


def set_check_mark(action: QAction, checked: bool) -> None:
    """Show a tick before a checkable menu entry, or nothing.

    Qt's stylesheet renderer draws a menu entry's icon in the indicator
    column and then never draws the check mark, so an entry that carried
    its command's icon looked unchecked whatever its state (the chunk 4
    hands-on check). The tick is therefore the entry's icon: the bundled
    check glyph when checked, no icon when not.
    """
    action.setChecked(checked)
    action.setIcon(icon(CHECK_ICON) if checked else QIcon())


def run_safely(session: Session, command_id: str, parent: QWidget | None = None) -> None:
    """Invoke a command from the UI; failures become a dialog, never a crash.
    A command that does not apply right now (``CommandSpec.enabled``, API
    1.5) is not a failure: its reason goes to the status bar."""
    try:
        session.invoke(command_id)
    except CommandDisabled as exc:
        log.info("Command %s is not available: %s", command_id, exc)
        window = parent.window() if parent is not None else None
        status_bar = getattr(window, "statusBar", None)
        if callable(status_bar):
            status_bar().showMessage(str(exc), 4000)
    except CommandRefused as exc:
        if exc.error.code in (INTERNAL_ERROR, KERNEL_ERROR):  # a fault, already in the log with its traceback
            QMessageBox.warning(parent, "Command failed", f"{command_id}: {exc.error.message}")
            return
        log.info("Command %s was refused: %s (%s)", command_id, exc, exc.error.code)  # a refusal is not a failure: its sentence, as a disabled command's
        window = parent.window() if parent is not None else None
        status_bar = getattr(window, "statusBar", None)
        if callable(status_bar):
            # a permission class's refusal is shown with its code: it names the rule, not this run's values (item E4)
            words = f"{exc} ({exc.error.code})" if exc.error.code.startswith("permission.") else str(exc)
            status_bar().showMessage(words, 6000)
    except Exception as exc:  # noqa: BLE001 - every failure must reach the user
        log.exception("Command %s failed", command_id)
        QMessageBox.warning(parent, "Command failed", f"{command_id}: {plain_words(exc)}")


def command_action(session: Session, menu: QMenu, spec: CommandSpec, owner: QWidget) -> QAction:
    """A menu entry that runs a registered command: its icon, label and shortcut, named ``action:<command id>``. A
    command with ``checked`` gets a checkable entry with no icon, its tick set by ``set_check_mark``."""
    # A checkable entry shows a tick instead of its icon (see set_check_mark).
    action = menu.addAction(spec.label) if spec.checked is not None else menu.addAction(icon(spec.icon or "square-rotated"), spec.label)
    action.setObjectName(f"action:{spec.id}")
    action.setToolTip(spec.tooltip or spec.label)
    if spec.shortcut:
        action.setShortcut(spec.shortcut)  # shown in the menu; the window owns the binding
        action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
    if spec.checked is not None:
        action.setCheckable(True)
    action.triggered.connect(lambda _checked=False, cid=spec.id: run_safely(session, cid, owner.window()))
    return action


def forget_hover_after(button: QToolButton, menu: QMenu) -> None:
    """Once ``menu``, opened from ``button``, has closed, the button is drawn hovered only if the pointer is on it. The
    open menu takes the pointer, so the button never had its leave event and Qt kept it under the mouse: it stayed in
    the hover grey until the pointer next crossed it (chunk 6b item N14's whole run, p2c4's split buttons; the row
    rebuilt on every tool start had hidden it by replacing the buttons). A toolbar panel's name, which opens the
    panel's drop-down, takes the same care (item N22)."""

    def forget() -> None:
        if not shiboken6.isValid(button):
            return
        under = button.isVisible() and button.rect().contains(button.mapFromGlobal(QCursor.pos()))
        if button.testAttribute(Qt.WidgetAttribute.WA_UnderMouse) != under:
            button.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, under)
            button.update()

    menu.aboutToHide.connect(lambda: QTimer.singleShot(0, forget))


def named_tooltip(spec: CommandSpec) -> str:
    """The tooltip of a button that shows an icon alone: the command's name and key first, then what it does, as
    Fusion's toolbar tooltips are headed by the command's name (chunk 6b item N22)."""
    name = f"{spec.label} ({spec.shortcut})" if spec.shortcut else spec.label
    return f"{name}\n{spec.tooltip}" if spec.tooltip and spec.tooltip != spec.label else name


class CommandButton(QToolButton):
    """A toolbar button bound to a registered command. With ``dropdown``
    (other command specs) an arrow beside the button opens a menu of them;
    the button itself still runs its own command. With ``menu_only`` the
    whole button opens the menu (the View menu) and the command only lends
    its label and icon. A dropdown entry whose command has ``checked`` shows
    a check mark, refreshed each time the menu opens. ``named_tip`` heads the
    tooltip with the command's name (a toolbar panel's icon, which shows no
    text)."""

    def __init__(
        self,
        session: Session,
        spec: CommandSpec,
        parent: QWidget | None = None,
        text_under_icon: bool = True,
        size: int = 24,
        dropdown: list[CommandSpec] | tuple[CommandSpec, ...] = (),
        menu_only: bool = False,
        named_tip: bool = False,
    ) -> None:
        super().__init__(parent)
        self.session = session
        self.command_id = spec.id
        self.menu_only = menu_only
        self.actions_by_id: dict[str, QAction] = {}
        self._checked_items: list[tuple[QAction, CommandSpec]] = []
        self.setObjectName(f"cmd:{spec.id}")
        self.setText(spec.label)
        self.setIcon(icon(spec.icon or "square-rotated"))
        self.setIconSize(QSize(size, size))
        tip = spec.tooltip or spec.label
        if spec.shortcut:
            tip = f"{tip} ({spec.shortcut})"
        self.setToolTip(named_tooltip(spec) if named_tip else tip)
        self.setAccessibleDescription(spec.help_record()["one_liner"])  # the help record's one-liner (item E17)
        self.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextUnderIcon if text_under_icon else Qt.ToolButtonStyle.ToolButtonIconOnly
        )
        if not menu_only:
            self.clicked.connect(lambda: run_safely(self.session, self.command_id, self.window()))
        if dropdown:
            menu = QMenu(self)
            menu.setObjectName(f"menu:{spec.id}")
            for item in dropdown:
                action = command_action(self.session, menu, item, self)
                if item.checked is not None:
                    self._checked_items.append((action, item))
                self.actions_by_id[item.id] = action
            menu.aboutToShow.connect(self.refresh_checks)
            forget_hover_after(self, menu)
            self.refresh_checks()
            self.setMenu(menu)
            self.setPopupMode(
                QToolButton.ToolButtonPopupMode.InstantPopup if menu_only else QToolButton.ToolButtonPopupMode.MenuButtonPopup
            )

    def refresh_checks(self) -> None:
        """Re-read every toggle entry's state (``CommandSpec.checked``)."""
        for action, item in self._checked_items:
            try:
                set_check_mark(action, bool(item.checked(self.session)))
            except Exception:  # noqa: BLE001 - a broken toggle must not break the menu
                log.exception("checked() of %s failed", item.id)

    def action(self, command_id: str) -> QAction | None:
        """A dropdown entry by command ID, or None."""
        return self.actions_by_id.get(command_id)

    def arrow_rect(self) -> QRect:
        """Where the dropdown arrow is drawn (the part of the button that opens the menu)."""
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        return self.style().subControlRect(
            QStyle.ComplexControl.CC_ToolButton, option, QStyle.SubControl.SC_ToolButtonMenu, self
        )
