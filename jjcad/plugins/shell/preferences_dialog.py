"""Preferences, opened from the profile button at the app bar's right end (chunk 6b item N26, decision 270).

Fusion's way (Autodesk's support article "How to change units in Autodesk Fusion", read by the planner chat on
2026-11-11): "Click the profile in the upper right corner of Fusion. Select Preferences from the drop-down menu. Click
Design under Default Units. Change the Default units for a new design to the desired unit. Choose Apply. Click OK."

The button opens a menu that holds Preferences alone: JJ CAD has no account (scope S3), so the menu has none of
Fusion's account entries, a labelled difference. The dialog opens in the Command panel and holds one page so far,
Default Units > Design: the unit a new design starts in, the preference ``default_design_unit`` that Change Active
Units' Set as Default writes too. Apply writes it and leaves the dialog open, OK writes it and closes, Cancel and Esc
close and leave what was last applied; a write the file refuses is said on the status bar and keeps the dialog open. Other pages join as their items are built (backlog A1); what Autodesk's words
do not say about the dialog's look is a Confirm row (S136).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from jjcad.api import Session, Unit, plain_words
from jjcad.plugins.shell.document_settings import UNIT_TYPES

MENU_COMMAND = "app.profile_menu"
COMMAND = "app.preferences"
PREFERENCE = "default_design_unit"


def profile_menu(session: Session) -> None:
    """The profile button only opens its menu; this command lends it a label and icon."""


def preferences(session: Session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to show."""
    raise RuntimeError("Preferences needs the window's Command panel")


class PreferencesDialog(QWidget):
    """Preferences: the Default Units > Design page, Apply, OK and Cancel."""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("preferences_dialog")
        self.session = session
        self.region = parent  # the Command panel, which closes the dialog
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        self.page_title = QLabel("Default Units: Design", self)
        self.page_title.setObjectName("preferences_page")
        self.page_title.setStyleSheet("font-weight: bold;")
        column.addWidget(self.page_title)
        caption = QLabel("Default units for a new design", self)
        caption.setObjectName("preferences_default_units_label")
        caption.setWordWrap(True)
        column.addWidget(caption)
        self.default_units = QComboBox(self)
        self.default_units.setObjectName("preferences_default_units")
        for label, unit in UNIT_TYPES:
            self.default_units.addItem(label, unit.value)
        current = session.default_design_unit()
        self.default_units.setCurrentIndex(next(i for i, (_label, unit) in enumerate(UNIT_TYPES) if unit is current))
        self.default_units.setToolTip("The unit every new design starts in; a design's own unit is changed under Document Settings > Units")
        column.addWidget(self.default_units)
        # Apply, OK and Cancel in their own row, under the scrolling part of the Command panel (API 1.9 ``button_row``)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("preferences_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.apply_button = QPushButton("Apply", self.button_row)
        self.apply_button.setObjectName("preferences_apply")
        self.apply_button.clicked.connect(self.apply)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("preferences_ok")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("preferences_cancel")
        self.cancel_button.clicked.connect(self.reject)
        for button in (self.apply_button, self.ok, self.cancel_button):
            buttons.addWidget(button)
        column.addWidget(self.button_row)
        column.addStretch(1)

    def apply(self) -> bool:
        """Write the page's settings; False, with the reason on the status bar, when they could not be kept."""
        problem = ""
        try:
            done = self.session.invoke("app.preferences.set", {PREFERENCE: Unit(self.default_units.currentData()).value})  # item E5e
            problem = done.get("problem", "") if isinstance(done, dict) else ""  # the file could not be written: kept for this run only
        except Exception as exc:  # noqa: BLE001 - shown, never a crash
            problem = plain_words(exc)
        if problem:
            bar = getattr(self.window(), "statusBar", None)
            if callable(bar):
                bar().showMessage(f"The preferences were not saved: {problem}", 8000)
            return False
        return True

    def accept(self) -> None:
        if self.apply():  # a write that failed keeps the dialog, its reason on the status bar
            self._close()

    def reject(self) -> None:
        self._close()

    def _close(self) -> None:
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def preferences_dialog(session: Session, parent: QWidget | None = None) -> PreferencesDialog:
    return PreferencesDialog(session, parent)
