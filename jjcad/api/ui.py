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
from jjcad.core.session import CommandDisabled, Session
from jjcad.ui import theme
from jjcad.ui.icons import icon, pixmap
from jjcad.ui.region import Region

__all__ = ["Region", "CommandButton", "icon", "pixmap", "theme", "run_safely", "set_check_mark"]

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
    except Exception as exc:  # noqa: BLE001 - every failure must reach the user
        log.exception("Command %s failed", command_id)
        QMessageBox.warning(parent, "Command failed", f"{command_id}: {exc}")


class CommandButton(QToolButton):
    """A toolbar button bound to a registered command. With ``dropdown``
    (other command specs) an arrow beside the button opens a menu of them;
    the button itself still runs its own command. With ``menu_only`` the
    whole button opens the menu (the View menu) and the command only lends
    its label and icon. A dropdown entry whose command has ``checked`` shows
    a check mark, refreshed each time the menu opens."""

    def __init__(
        self,
        session: Session,
        spec: CommandSpec,
        parent: QWidget | None = None,
        text_under_icon: bool = True,
        size: int = 24,
        dropdown: list[CommandSpec] | tuple[CommandSpec, ...] = (),
        menu_only: bool = False,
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
        self.setToolTip(tip)
        self.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextUnderIcon if text_under_icon else Qt.ToolButtonStyle.ToolButtonIconOnly
        )
        if not menu_only:
            self.clicked.connect(lambda: run_safely(self.session, self.command_id, self.window()))
        if dropdown:
            menu = QMenu(self)
            menu.setObjectName(f"menu:{spec.id}")
            for item in dropdown:
                # A checkable entry shows a tick instead of its icon (see set_check_mark).
                action = menu.addAction(item.label) if item.checked is not None else menu.addAction(icon(item.icon or "square-rotated"), item.label)
                action.setObjectName(f"action:{item.id}")
                action.setToolTip(item.tooltip or item.label)
                if item.shortcut:
                    action.setShortcut(item.shortcut)  # shown in the menu; the window owns the binding
                    action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
                if item.checked is not None:
                    action.setCheckable(True)
                    self._checked_items.append((action, item))
                action.triggered.connect(lambda _checked=False, cid=item.id: run_safely(self.session, cid, self.window()))
                self.actions_by_id[item.id] = action
            menu.aboutToShow.connect(self.refresh_checks)
            menu.aboutToHide.connect(lambda: QTimer.singleShot(0, self._forget_hover))
            self.refresh_checks()
            self.setMenu(menu)
            self.setPopupMode(
                QToolButton.ToolButtonPopupMode.InstantPopup if menu_only else QToolButton.ToolButtonPopupMode.MenuButtonPopup
            )

    def _forget_hover(self) -> None:
        """Once the dropdown's menu has closed, the button is drawn hovered only if the pointer is on it. The open menu
        takes the pointer, so the button never had its leave event and Qt kept it under the mouse: it stayed in the hover
        grey until the pointer next crossed it (chunk 6b item N14's whole run, p2c4's split buttons; the row rebuilt on
        every tool start had hidden it by replacing the buttons)."""
        if not shiboken6.isValid(self):
            return
        under = self.isVisible() and self.rect().contains(self.mapFromGlobal(QCursor.pos()))
        if self.testAttribute(Qt.WidgetAttribute.WA_UnderMouse) != under:
            self.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, under)
            self.update()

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
