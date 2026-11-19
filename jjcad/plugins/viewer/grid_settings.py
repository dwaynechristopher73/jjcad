"""Grid Settings (Phase 2 chunk 6b item N20, backlog P14; reference 2.2; Confirm row U101).

Autodesk's "How to edit your grid spacing in Fusion" (help.autodesk.com, read 2026-11-09): "On the navigation toolbar in
Autodesk Fusion (across the bottom), select the Grids and Snaps menu." "Select Grid Settings." "Change from Adaptive or
Fixed." For Fixed, "set major grid spacing length, and the amount of subdivisions that are needed." The navigation bar's
Grids and Snaps button opens a menu with Grid Settings; the dialog opens in the Command panel, as JJ CAD's other command
dialogs do. What no Autodesk page says is built to the least mechanism (U101): the two fields' labels after the
reference's words (Major Grid Spacing, a length read in the document's unit; Minor Subdivisions, a whole number 1 to
100), both used only in Fixed; OK sets them, an app-wide preference, and the sketch grid redraws; Cancel and Esc change
nothing. The rest of Fusion's Grids and Snaps menu (Layout Grid, Layout Grid Lock, Snap to Grid, Incremental Move, Set
Increments) is backlog P62.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton, QSpinBox, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.core.errors import said
from jjcad.core.sketch import grid
from jjcad.core.units import format_length, parse_length

COMMAND = "view.grid_settings"
TITLE = "Grid Settings"


def grid_settings(session: Session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to set."""
    raise RuntimeError("Grid Settings needs the window's Command panel")


def major_refusal(text: str, unit) -> tuple[float | None, str]:
    """Major Grid Spacing read in the document's unit: (millimetres, "") or (None, the plain refusal)."""
    low, high = grid.MAJOR_RANGE_MM
    try:
        value = parse_length(text, unit)
    except ValueError:
        return None, said(f"Major Grid Spacing must be a length, such as {format_length(10.0, unit)}", "viewer.grid.invalid")
    if not low <= value <= high:
        return None, said(f"Major Grid Spacing must be between {format_length(low, unit)} and {format_length(high, unit)}", "viewer.grid.invalid")
    return value, ""


class GridSettingsDialog(QWidget):
    """Grid Settings: Adaptive or Fixed, Fixed's major spacing and subdivisions, OK and Cancel."""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("grid_dialog")
        self.session = session
        self.region = parent  # the Command panel, which closes the dialog
        mode, major, subdivisions = grid.settings(session.preferences)
        unit = session.document.display_unit
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        self.adaptive = QRadioButton("Adaptive", self)
        self.adaptive.setObjectName("grid_adaptive")
        self.adaptive.setToolTip("The grid's spacing changes with the zoom")
        self.fixed = QRadioButton("Fixed", self)
        self.fixed.setObjectName("grid_fixed")
        self.fixed.setToolTip("Major lines a set length apart, divided by minor lines, whatever the zoom")
        (self.fixed if mode == grid.FIXED else self.adaptive).setChecked(True)
        column.addWidget(self.adaptive)
        column.addWidget(self.fixed)
        form = QFormLayout()
        self.major = QLineEdit(format_length(major, unit), self)
        self.major.setObjectName("grid_major")
        self.major.setToolTip("How far apart the major grid lines are; a plain number is read in the document's unit")
        form.addRow("Major Grid Spacing", self.major)
        self.subdivisions = QSpinBox(self)
        self.subdivisions.setObjectName("grid_subdivisions")
        self.subdivisions.setRange(*grid.SUBDIVISIONS_RANGE)
        self.subdivisions.setValue(subdivisions)
        self.subdivisions.setToolTip("How many parts each major spacing is divided into; Snap to grid snaps to them")
        form.addRow("Minor Subdivisions", self.subdivisions)
        column.addLayout(form)
        self.message = QLabel("", self)
        self.message.setObjectName("grid_message")
        self.message.setWordWrap(True)
        column.addWidget(self.message)
        # OK and Cancel in their own row, under the scrolling part of the Command panel (API 1.9 ``button_row``)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("grid_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("grid_ok")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("grid_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        self.fixed.toggled.connect(self._enable)
        self._enable()

    def _enable(self, *_args) -> None:
        """Fixed's two fields take input only while Fixed is chosen."""
        on = self.fixed.isChecked()
        self.major.setEnabled(on)
        self.subdivisions.setEnabled(on)

    def accept(self) -> None:
        """OK: the dialog collects, its values handed to ``app.preferences.set`` in one run (item E5e)."""
        if self.fixed.isChecked():
            major, refusal = major_refusal(self.major.text(), self.session.document.display_unit)
            if major is None:
                self.message.setText(refusal)
                bar = getattr(self.window(), "statusBar", None)
                if callable(bar):
                    bar().showMessage(refusal)
                return
            values = {"grid_major_mm": float(major), "grid_subdivisions": int(self.subdivisions.value()), "grid_mode": grid.FIXED}
        else:
            values = {"grid_mode": grid.ADAPTIVE}
        self.session.invoke("app.preferences.set", values)
        view = self.session.view
        if view is not None:
            view.update()  # the sketch grid redraws on the next frame by the new settings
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


def grid_dialog(session: Session, parent: QWidget | None = None) -> GridSettingsDialog:
    return GridSettingsDialog(session, parent)
