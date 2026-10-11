"""Qt-facing half of the public plugin API (import only from UI plugins).

Everything a plugin needs to build regions and dialogs: the ``Region`` base
class, bundled icons, theme colours, and ``CommandButton``. Kept separate
from ``jjcad.api`` so headless plugins never import Qt.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QMessageBox, QToolButton, QWidget

from jjcad.core.registry import CommandSpec
from jjcad.core.session import Session
from jjcad.ui import theme
from jjcad.ui.icons import icon, pixmap
from jjcad.ui.region import Region

__all__ = ["Region", "CommandButton", "icon", "pixmap", "theme", "run_safely"]

log = logging.getLogger(__name__)


def run_safely(session: Session, command_id: str, parent: QWidget | None = None) -> None:
    """Invoke a command from the UI; failures become a dialog, never a crash."""
    try:
        session.invoke(command_id)
    except Exception as exc:  # noqa: BLE001 - every failure must reach the user
        log.exception("Command %s failed", command_id)
        QMessageBox.warning(parent, "Command failed", f"{command_id}: {exc}")


class CommandButton(QToolButton):
    """A toolbar button bound to a registered command."""

    def __init__(
        self,
        session: Session,
        spec: CommandSpec,
        parent: QWidget | None = None,
        text_under_icon: bool = True,
        size: int = 24,
    ) -> None:
        super().__init__(parent)
        self.session = session
        self.command_id = spec.id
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
        self.clicked.connect(lambda: run_safely(self.session, self.command_id, self.window()))
