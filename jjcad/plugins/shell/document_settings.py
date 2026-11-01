"""Document Settings > Units: Change Active Units (Phase 2 chunk 6 item X2, backlog P23).

Fusion's way (Autodesk's support article "How to change units in Fusion" and the Sheet Metal tutorial, read
2026-10-31): hover Units under the Browser's Document Settings to show the Change Active Units icon, click it, pick
the Unit Type in the Change Active Units dialog and click OK. The dialog opens in the Command panel; OK pushes one
undoable ``SetDocumentUnit``, which changes what every length is shown in and leaves the model as it is. Fusion's
Unit Type also lists Centimeter, Meter and Foot, and its dialog a Set as Default box for new designs: backlog P33
(departure labelled in the parity backlog); JJ CAD's lengths are millimetres or inches (Dwayne's P23).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from jjcad.api import Session, SetDocumentUnit, Unit

COMMAND = "document.units"
UNIT_TYPES = (("Millimeter", Unit.MM), ("Inch", Unit.INCH))  # Fusion's names in its Unit Type list


def change_units(session: Session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to pick from."""
    raise RuntimeError("Change Active Units needs the window's Command panel")


def set_unit(session: Session, unit: Unit) -> bool:
    """The document's display unit, as one undoable command; False when it is the unit already."""
    if session.document.display_unit is Unit(unit):
        return False
    session.push(SetDocumentUnit(session.document, Unit(unit)))
    return True


class UnitsDialog(QWidget):
    """Change Active Units: the Unit Type, OK and Cancel."""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("units_dialog")
        self.session = session
        self.region = parent  # the Command panel, which closes the dialog
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = QFormLayout()
        self.unit_type = QComboBox(self)
        self.unit_type.setObjectName("units_type")
        for label, unit in UNIT_TYPES:
            self.unit_type.addItem(label, unit.value)
        self.unit_type.setCurrentIndex(next(i for i, (_label, unit) in enumerate(UNIT_TYPES) if unit is session.document.display_unit))
        self.unit_type.setToolTip("The unit every length in this design is shown in, and a plain number you type is read in")
        form.addRow("Unit Type", self.unit_type)
        column.addLayout(form)
        # OK and Cancel in their own row, under the scrolling part of the Command panel (API 1.9 ``button_row``)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("units_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("units_ok")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("units_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)

    def accept(self) -> None:
        try:
            set_unit(self.session, Unit(self.unit_type.currentData()))
        except Exception as exc:  # noqa: BLE001 - shown, never a crash; the command put everything back (X2's review, note 2)
            bar = getattr(self.window(), "statusBar", None)
            if callable(bar):
                bar().showMessage(f"The units were not changed: {exc}", 6000)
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


def units_dialog(session: Session, parent: QWidget | None = None) -> UnitsDialog:
    return UnitsDialog(session, parent)
