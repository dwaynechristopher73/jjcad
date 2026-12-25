"""Document Settings > Units: Change Active Units (Phase 2 chunk 6 item X2, backlog P23).

Fusion's way (Autodesk's support article "How to change units in Fusion" and the Sheet Metal tutorial, read
2026-10-31): hover Units under the Browser's Document Settings to show the Change Active Units icon, click it, pick
the Unit Type in the Change Active Units dialog and click OK. The dialog opens in the Command panel; OK pushes one
undoable ``SetDocumentUnit``, which changes what every length is shown in and leaves the model as it is. Since chunk
6b item N26 (backlog P33) the Unit Type is Fusion's whole list, Centimeter, Millimeter, Meter, Inch and Foot (the API
guide's picture ``UnitsChangeActiveUnits.png``), and the dialog's Set as Default box makes the chosen unit the one new
designs start in (the preference ``default_design_unit``). That picture shows the box greyed in a millimetre design:
the box is disabled while the chosen Unit Type is the default already, and enabled once another is chosen (Confirm
row U104: Autodesk's words do not say when it is greyed).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from jjcad.api import ExecuteContext, Session, SetDocumentUnit, Unit, plain_words

COMMAND = "document.units"
# Fusion's names and order in its Unit Type list
UNIT_TYPES = (("Centimeter", Unit.CM), ("Millimeter", Unit.MM), ("Meter", Unit.M), ("Inch", Unit.INCH), ("Foot", Unit.FT))


def change_units(session: Session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to pick from."""
    raise RuntimeError("Change Active Units needs the window's Command panel")


def set_unit(session: Session, unit: Unit) -> bool:
    """The document's display unit through the typed operation; False when it is the unit already."""
    if session.document.display_unit is Unit(unit):
        return False
    session.execute(COMMAND, {"unit": Unit(unit).value}).unwrap()
    return True


def execute_units(ctx: ExecuteContext, params: dict) -> dict:
    """Change Active Units (item E5a): the design's unit, as one undoable step when it changes (``SetDocumentUnit``),
    and with ``set_default`` the unit new designs start in, a preference of JJ CAD's own that Undo never sees, but a
    transaction that is taken back puts back (``Session.outside_undo``)."""
    session, unit, problem = ctx.session, Unit(params["unit"]), ""
    if session.document.display_unit is not unit:
        session.push(SetDocumentUnit(session.document, unit))
    if params.get("set_default"):  # after the unit change, so a refused change leaves the default as it was
        preferences = session.preferences
        held = preferences.get("default_design_unit")
        preferences.set("default_design_unit", unit.value)  # an equal value too, as app.preferences.set: a write that failed is tried again
        problem = preferences.save_error  # it holds for this run and is not in the person's file (item E8d)
        if held != unit.value:
            session.outside_undo(lambda: preferences.set("default_design_unit", held), design=False)
    return {"unit": session.document.display_unit.value, "default": session.default_design_unit().value, "problem": problem}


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
        self.set_default = QCheckBox("", self)
        self.set_default.setObjectName("units_set_default")
        self.set_default.setToolTip("Also start every new design in this unit")
        form.addRow("Set as Default", self.set_default)
        self.unit_type.currentIndexChanged.connect(self._sync_set_default)
        self._sync_set_default()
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

    def _sync_set_default(self) -> None:
        """Set as Default is greyed, and unticked, while the chosen unit is the one new designs start in already."""
        is_default = Unit(self.unit_type.currentData()) is self.session.default_design_unit()
        if is_default:
            self.set_default.setChecked(False)
        self.set_default.setEnabled(not is_default)

    def accept(self) -> None:
        bar = getattr(self.window(), "statusBar", None)
        try:
            # the dialog is the collector (item E5a): the typed operation does the work, one undo step
            values = {"unit": Unit(self.unit_type.currentData()).value, "set_default": self.set_default.isChecked()}
            self.session.invoke(COMMAND, values)
            if values["set_default"] and self.session.preferences.save_error and callable(bar):
                bar().showMessage(f"The default unit was not saved: {self.session.preferences.save_error}", 8000)
        except Exception as exc:  # noqa: BLE001 - shown, never a crash; the command put everything back (X2's review, note 2)
            if callable(bar):
                bar().showMessage(f"The units were not changed: {plain_words(exc)}", 6000)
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
