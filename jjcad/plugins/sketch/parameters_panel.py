"""Change Parameters (Phase 2 chunk 3 item 10, reference 10.5): Fusion's
Parameters dialog, a window of its own over the canvas (the main window's
``dialog`` slot, chunk 6b item F10, decision 230; until then a modeless
right-dock region). It is modal: nothing else reaches the window until it
closes (OK, Esc or its close button), as Fusion's "cannot be up at the same
time" as other design work; the design updates behind it as the parameters
are edited. On the Sketch tab's Modify panel and the Solid tab's Modify
panel (parameters belong to the document).

The table has Name, Unit, Expression, Value and Comments columns. **User
Parameters**: an Add row (the draft becomes a parameter once it has a name
and an expression), rename by editing the Name cell (every expression that
uses the name follows), Unit from a drop-down of the parameter's own unit
(a length or angle unit, Text, No unit; a new one starts in the document's
unit), Expression and Comments editable
(a bare number typed in a numeric row's Expression takes the row's own unit,
the table writing it after the number, decision 201), Delete refused in plain
English while anything uses the parameter.
**Model Parameters** grouped per sketch: the
dimensions by name (the d-number until renamed), driven ones greyed with
the value in parentheses, Name, Expression and Comments editable; a rename
keeps the dimension's ID and every expression follows (chunk 4 item 14).
Tab in a cell moves to the next editable cell of the row (Name,
Expression, Comments). Double-click or F2 edits a cell; a key typed with no
cell being edited starts nothing (the dialog is modal). **Automatic Compute**
(on by default; Autodesk: "Automatic Compute is on by default and
automatically updates the design in the background as you edit
parameters.") applies every edit at once; off batches the edits (shown in
italics) until Apply or OK. OK (Autodesk: "Click OK.") applies what waits
and closes the dialog; Esc and the close button close it, what waits kept
in italics for the next time. A refused edit
shows its message under the table and in the status bar, no timer clearing it
(decision 60), and the cell goes back to what it was; the message goes with
the next edit taken or the next command, and when the dialog closes (decision 92).
**Value** is computed, never typed: a length in the design's unit and an angle in
degrees, the number alone as a dimension's label writes it, whatever the row's
own Unit (chunk 6b item F16, decision 278; Confirm row U110).
Every edit is an undoable document command, so the unsaved-changes prompt
applies.
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import QEvent, QModelIndex, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStyledItemDelegate,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from jjcad.api import CommandRefused, Session
from jjcad.api.ui import Region
from jjcad.core.expressions import ANGLE, LENGTH, PLAIN, TEXT, ExpressionError, format_number, parse, unit_kind
from jjcad.core.parameters import OWN_UNITS, as_measured, typed_number, typed_text, unit_changed
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.units import Unit
from jjcad.ui import theme

log = logging.getLogger(__name__)

REGION_ID = "parameters"
DIALOG_SIZE = QSize(460, 340)  # the dialog's first size: five columns with Comments' header whole (N13), a dozen rows
COLUMN_WIDTHS = {0: 60, 1: 54, 2: 78, 3: 66}  # Name, Unit (wide enough for "No unit"), Expression, Value; Comments takes the rest, from where it stood
NAME, UNIT, EXPR, VALUE, COMMENT = range(5)
HEADERS = ("Name", "Unit", "Expression", "Value", "Comments")
TAB_COLUMNS = (NAME, EXPR, COMMENT)  # the cells Tab moves between (Unit is a drop-down, Value is computed)
ROLE_KIND = Qt.ItemDataRole.UserRole
ROLE_NAME = Qt.ItemDataRole.UserRole + 1
UNIT_LABELS = {unit: {TEXT: "Text", PLAIN: "No unit"}.get(unit, unit) for unit in OWN_UNITS}  # reference 10.5
UNIT_KEYS = {label: key for key, label in UNIT_LABELS.items()}
SELECT_TO_DELETE = "Select a user parameter row to delete it"
NEEDS_NAME = "Type a name for the new parameter"
NEEDS_EXPRESSION = "Type an expression for the new parameter"


def value_label(value: Any, unit: str, display_unit: Unit = Unit.MM, driven: bool = False) -> str:
    """The Value cell (F16, decision 278; Autodesk's API guide, "Understanding Units in Fusion": the value "shown in
    the current document default unit"): a length in the design's unit and an angle in degrees, whatever the row's own
    Unit, the number alone as a dimension's label writes it (Confirm row U110): ``50.8``, ``2`` in an inch design,
    ``45``; a number with no unit as it is, a Text parameter's text; parentheses when driven."""
    kind = unit_kind(unit)
    if kind == TEXT:
        return str(value)
    if kind == PLAIN:
        text = format_number(float(value))
    else:
        text = value_text(float(value), "deg" if kind == ANGLE else "mm", display_unit)
    return f"({text})" if driven else text


class UnitDelegate(QStyledItemDelegate):
    """The Unit cell of a user parameter: a drop-down of its own unit (``UNIT_LABELS``)."""

    def __init__(self, tree: ParameterTree) -> None:
        super().__init__(tree)
        self.tree = tree

    def createEditor(self, parent: QWidget, option, index: QModelIndex) -> QWidget:  # noqa: N802 - Qt override
        self.tree.note_editing(index)
        if index.column() == UNIT:
            box = QComboBox(parent)
            box.setObjectName("parameters_unit")
            for label in UNIT_LABELS.values():
                box.addItem(label)
            box.setMaxVisibleItems(len(UNIT_LABELS))  # the whole list on show: Text and No unit stand last
            box.activated.connect(lambda _index: self._chosen(box))
            return box
        editor = super().createEditor(parent, option, index)
        editor.setObjectName("parameters_cell")
        return editor

    def _chosen(self, box: QComboBox) -> None:
        """A line picked in the list takes effect at once, as a drop-down does; the editor was left open until the
        keyboard moved on."""
        self.commitData.emit(box)
        self.closeEditor.emit(box, QAbstractItemDelegate.EndEditHint.NoHint)

    def setEditorData(self, editor: QWidget, index: QModelIndex) -> None:  # noqa: N802
        if isinstance(editor, QComboBox):
            editor.setCurrentText(index.data() or "mm")
            editor.showPopup()
            return
        super().setEditorData(editor, index)

    def setModelData(self, editor: QWidget, model, index: QModelIndex) -> None:  # noqa: N802
        if isinstance(editor, QComboBox):
            model.setData(index, editor.currentText())
            return
        super().setModelData(editor, model, index)


class ParameterTree(QTreeWidget):

    """Tab in a cell moves along the row's editable cells (Name, Expression, Comments), never into Unit or Value."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editing: tuple[str, str, int] | None = None  # (kind, name, column) of the open editor
        self.after_close: Any = None  # a callable run once the editor is closed

    def event(self, event) -> bool:
        """F2 edits the current cell while the table has the keyboard: the
        window's F2 (Pan) would otherwise take it first (the plan's item 14:
        double-click and F2 edit a cell). Every other key goes on as before;
        no tool letter starts a tool while the dialog holds the window (F10)."""
        if (
            event.type() == QEvent.Type.ShortcutOverride
            and event.key() == Qt.Key.Key_F2
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
            and self.state() != QAbstractItemView.State.EditingState
            and self.currentIndex().isValid()
        ):
            event.accept()
            return True
        return super().event(event)

    def note_editing(self, index: QModelIndex) -> None:
        item = self.itemFromIndex(index)
        if item is not None:
            self.editing = (item.data(0, ROLE_KIND), item.data(0, ROLE_NAME), index.column())

    def closeEditor(self, editor: QWidget, hint) -> None:  # noqa: N802 - Qt override
        key = self.editing
        forward = hint == QAbstractItemDelegate.EndEditHint.EditNextItem
        backward = hint == QAbstractItemDelegate.EndEditHint.EditPreviousItem
        if forward or backward:
            hint = QAbstractItemDelegate.EndEditHint.NoHint
        renamed = editor.text().strip() if key is not None and key[2] == NAME and hasattr(editor, "text") else ""
        super().closeEditor(editor, hint)
        self.editing = None
        after, self.after_close = self.after_close, None
        if after is not None:
            QTimer.singleShot(0, after)  # the refresh the edit deferred comes first, so a renamed row carries its new name
        if key is not None and (forward or backward):
            kind, name, column = key
            position = TAB_COLUMNS.index(column) if column in TAB_COLUMNS else -1
            target = TAB_COLUMNS[(position + (1 if forward else -1)) % len(TAB_COLUMNS)]
            QTimer.singleShot(0, lambda: self.edit_cell(kind, name, target, renamed=renamed))

    def edit_cell(self, kind: str, name: str, column: int, renamed: str = "") -> None:
        """Open a cell's editor; after a Name edit the row goes by its new name when the rename was taken."""
        item = (self.find_row(kind, renamed) if renamed else None) or self.find_row(kind, name)
        if item is None:
            return
        self.setCurrentItem(item, column)
        self.editItem(item, column)

    def find_row(self, kind: str, name: str) -> QTreeWidgetItem | None:
        for item in self.rows():
            if item.data(0, ROLE_KIND) == kind and item.data(0, ROLE_NAME) == name:
                return item
        return None

    def rows(self) -> list[QTreeWidgetItem]:
        out: list[QTreeWidgetItem] = []

        def walk(parent: QTreeWidgetItem) -> None:
            for i in range(parent.childCount()):
                child = parent.child(i)
                out.append(child)
                walk(child)

        for i in range(self.topLevelItemCount()):
            top = self.topLevelItem(i)
            out.append(top)
            walk(top)
        return out


class ParametersPanel(Region):
    region_id = REGION_ID

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.setMinimumWidth(260)
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 6)
        column.setSpacing(4)
        top = QHBoxLayout()
        self.auto = QCheckBox("Automatic Compute", self)
        self.auto.setObjectName("parameters_auto")
        self.auto.setChecked(True)
        self.auto.setToolTip("Apply every edit at once; off, edits wait for Apply (reference 10.5)")
        self.auto.toggled.connect(self._on_auto_toggled)
        top.addWidget(self.auto, 1)
        self.apply_button = QPushButton("Apply", self)
        self.apply_button.setObjectName("parameters_apply")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.apply_pending)
        top.addWidget(self.apply_button)
        column.addLayout(top)
        buttons = QHBoxLayout()
        self.add_button = QPushButton("Add", self)
        self.add_button.setObjectName("parameters_add")
        self.add_button.setToolTip("A new user parameter: type its name, Tab, its expression")
        self.add_button.clicked.connect(self.add_row)
        self.delete_button = QPushButton("Delete", self)
        self.delete_button.setObjectName("parameters_delete")
        self.delete_button.setToolTip("Delete the selected user parameter (refused while an expression uses it)")
        self.delete_button.clicked.connect(self.delete_selected)
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)
        column.addLayout(buttons)
        self.tree = ParameterTree(self)
        self.tree.setObjectName("parameters_tree")
        self.tree.setColumnCount(len(HEADERS))
        self.tree.setHeaderLabels(list(HEADERS))
        self.tree.setIndentation(12)
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(False)
        # double-click or F2 edits a cell; no AnyKeyPressed: a key typed with a row selected and no cell being edited goes in no cell
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed)
        self.tree.setItemDelegate(UnitDelegate(self.tree))
        header = self.tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        for col, width in COLUMN_WIDTHS.items():
            self.tree.setColumnWidth(col, width)
        self.tree.itemChanged.connect(self._on_item_changed)
        column.addWidget(self.tree, 1)
        self.message = QLabel("", self)
        self.message.setObjectName("dim")
        self.message.setWordWrap(True)
        said = QHBoxLayout()
        said.addWidget(self.message, 1)
        # a value checked in a worker (item E14e, decision 541 (b)): its Cancel, here because the dialog is modal and
        # the status bar's cannot be clicked while it is open; shown only while a check runs
        self.cancel_button = QPushButton("Cancel", self)
        self.cancel_button.setObjectName("parameters_cancel")
        self.cancel_button.setToolTip("Stop the check: the value and the design stay as they were")
        self.cancel_button.clicked.connect(self._cancel_check)
        self.cancel_button.hide()
        said.addWidget(self.cancel_button)
        column.addLayout(said)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.ok_button = QPushButton("OK", self)
        self.ok_button.setObjectName("parameters_ok")
        self.ok_button.setToolTip("Apply what waits and close the dialog")
        self.ok_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # a click leaves an open cell open for ``ok`` to take
        self.ok_button.clicked.connect(self.ok)
        bottom.addWidget(self.ok_button)
        column.addLayout(bottom)
        for button in (self.apply_button, self.add_button, self.delete_button, self.ok_button, self.cancel_button):
            button.setAutoDefault(False)  # Enter belongs to the cell being edited, never to a button of the dialog
        self.refusal = ""  # the last refusal on the status bar, until an edit is taken
        self.refusals = 0  # how many edits were refused, so OK knows whether the cell it took was
        self.pending: dict[tuple[str, str, int], str] = {}  # (kind, name, column) -> text waiting for Apply
        self.draft: dict[str, str] | None = None  # the Add row until it has a name and an expression
        self.checking: Any = None  # the value checked in a worker (``parameter_check.ParameterCheck``), None when none is
        self._waited = False  # the last edit applied waits on such a check
        # the waiting edit's cells with their texts, and the cells Apply took after it with theirs: on the answer each is
        # applied only while it reads as it did when Apply was clicked (Mr. Hamilton's FLAG on item-check round 1)
        self._waiting: tuple[dict[tuple[str, str, int], str], dict[tuple[str, str, int], str]] | None = None
        self._waiting_draft = False  # the Add row's parameter is the one checked: the row goes once it is set
        self._updating = False
        self._refresh_wanted = False
        self.refresh()

    # -- the dialog ----------------------------------------------------------------------------------
    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        """Enough for the buttons and a few rows (the rest scroll)."""
        return QSize(300, 200)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        """The dialog's first size (``DIALOG_SIZE``); the user may resize it."""
        return DIALOG_SIZE

    def show_panel(self) -> None:
        """Change Parameters: the dialog over the canvas, the table read afresh, the keyboard in it."""
        setter = getattr(self.session.ui, "set_dialog_visible", None)
        if callable(setter) and REGION_ID in getattr(self.session.ui, "dialogs", {}):
            setter(REGION_ID, True)
        self.refresh()
        self.tree.setFocus()

    def ok(self) -> None:
        """OK: a cell still being edited is taken first, then what waits for Apply; the dialog closes only when neither
        is refused, so a refusal stays on the screen with the dialog, as a refused value keeps any dialog (F4). OK takes
        no focus on a click (``TabFocus``), so the open cell is still open here to be taken."""
        refusals = self.refusals
        editor = QApplication.focusWidget()
        if self.tree.state() == QAbstractItemView.State.EditingState and isinstance(editor, QWidget) and self.tree.isAncestorOf(editor):
            self.tree.commitData(editor)
            self.tree.closeEditor(editor, QAbstractItemDelegate.EndEditHint.NoHint)
        if self.refusals != refusals or self.checking is not None:
            return  # refused, or its value is being checked: the dialog stays until that is answered
        if self.pending:
            self.apply_pending()
            if self.pending or self.checking is not None:
                return
        setter = getattr(self.session.ui, "set_dialog_visible", None)
        if callable(setter) and REGION_ID in getattr(self.session.ui, "dialogs", {}):
            setter(REGION_ID, False)

    def on_session_event(self, event: str) -> None:
        if event in ("document", "history"):
            if event == "document":
                self.pending.clear()
                self._waiting = None
                self._waiting_draft = False
                self.draft = None
            self.refresh()

    # -- the table ------------------------------------------------------------------------------------
    def _status(self, text: str) -> None:
        self.refusals += 1
        self.message.setText(text)
        bar = getattr(self.session.ui, "statusBar", None)
        if callable(bar):
            (getattr(bar(), "show_until_next_command", None) or bar().showMessage)(text)  # no timer (decision 60)
            self.refusal = text

    def _taken(self) -> None:
        """An edit was taken, so what the table refused is over: its words go from the line and the status bar (decision 92)."""
        self.message.setText("")
        words, self.refusal = self.refusal, ""
        bar = getattr(self.session.ui, "statusBar", None)
        ended = getattr(bar(), "command_ended", None) if callable(bar) else None
        if words and callable(ended):
            ended(words)

    # -- a value checked in a worker (item E14e) ------------------------------------------------------
    def _set(self, params: dict[str, Any]) -> None:
        """``parameters.set`` through the window's run of it (``parameter_check.run_checked``): at once as before, its
        refusal raised; or, where the value moves a sketch piece too large to solve here, checked in a worker first
        (``_waited`` set: the edit is neither taken nor refused yet), ``_checked`` hearing how it ended."""
        from jjcad.plugins.sketch.parameter_check import run_checked

        check = run_checked(self.session, "parameters.set", params, self._checked, self._checking_said)
        if check is not None:
            self.checking = check
            self._waited = True

    def _checking_said(self, words: str) -> None:
        """The check's words on the dialog's own line with its Cancel beside them; "" when it has ended."""
        self.message.setText(words)
        self.cancel_button.setVisible(bool(words))

    def _cancel_check(self) -> None:
        if self.checking is not None:
            self.checking.cancel()

    def _checked(self, error: BaseException | None, words: str) -> None:
        """The check has ended: the value set (the edit taken, and what waited behind it applied in turn), refused in
        the command's own words, or not set for the check's own reason (cancelled, not finished), said in ``words``."""
        self.checking = None
        self.cancel_button.hide()
        (cells, rest), self._waiting = self._waiting or ({}, {}), None
        draft, self._waiting_draft = self._waiting_draft, False
        if error is None and not words:
            self._taken()
            for cell, text in cells.items():
                if self.pending.get(cell) == text:  # typed again while it was checked: the new text still waits
                    del self.pending[cell]
            if draft:
                self.draft = None
            self.refresh()
            if rest:
                self._apply_taken(rest)
            self.apply_button.setEnabled(bool(self.pending))
            return
        self._status(words or str(error))
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt override
        if not event.spontaneous() and self.refusal:
            self._taken()  # the dialog closed: what it refused goes with it, as a tool's words do (P38)
        super().hideEvent(event)

    def refresh(self) -> None:
        if self.tree.state() == QAbstractItemView.State.EditingState:
            self._refresh_wanted = True  # never under an open editor: the typing would be lost
            self.tree.after_close = self._refresh_if_wanted
            return
        self._refresh_wanted = False
        document = self.session.document
        self._updating = True
        try:
            self.tree.clear()
            user_group = self._group("User Parameters")
            for name, record in document.parameters.items():
                self._user_row(user_group, name, record, document.parameter_errors.get(name))
            if self.draft is not None:
                self._draft_row(user_group)
            model_group = self._group("Model Parameters")
            by_feature: dict[str, list] = {}
            for m in as_measured(document.model_parameters(), document.sketches):  # a driven row as the design now stands (F13)
                by_feature.setdefault(m.feature, []).append(m)
            for feature_name, members in by_feature.items():
                sketch_group = self._group(feature_name, parent=model_group)
                for m in members:
                    self._model_row(sketch_group, m, document.parameter_errors.get(m.name))
            self.tree.expandAll()
            self.apply_button.setEnabled(bool(self.pending))
        finally:
            self._updating = False

    def _refresh_if_wanted(self) -> None:
        if self._refresh_wanted:
            self.refresh()

    def _group(self, label: str, parent: QTreeWidgetItem | None = None) -> QTreeWidgetItem:
        item = QTreeWidgetItem([label])
        item.setData(0, ROLE_KIND, "group")
        item.setData(0, ROLE_NAME, label)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        font = QFont(item.font(0))
        font.setBold(True)
        item.setFont(0, font)
        if parent is None:
            self.tree.addTopLevelItem(item)
        else:
            parent.addChild(item)
        item.setFirstColumnSpanned(True)  # the label runs across the row, never cut to "User Par..." by the Name column (p2c3 step 4)
        return item

    def _pending_text(self, kind: str, name: str, column: int, text: str, item: QTreeWidgetItem) -> str:
        waiting = self.pending.get((kind, name, column))
        if waiting is None:
            return text
        font = QFont(item.font(column))
        font.setItalic(True)
        item.setFont(column, font)
        return waiting

    def _user_row(self, group: QTreeWidgetItem, name: str, record: dict, error: str | None) -> QTreeWidgetItem:
        item = QTreeWidgetItem(group)
        item.setData(0, ROLE_KIND, "user")
        item.setData(0, ROLE_NAME, name)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
        item.setText(NAME, self._pending_text("user", name, NAME, name, item))
        item.setText(UNIT, self._pending_text("user", name, UNIT, UNIT_LABELS.get(record.get("unit", "mm"), "mm"), item))
        item.setText(EXPR, self._pending_text("user", name, EXPR, str(record.get("expr", "")), item))
        item.setText(VALUE, value_label(record.get("value", 0.0), record.get("unit", LENGTH), self.session.document.display_unit))
        item.setText(COMMENT, self._pending_text("user", name, COMMENT, str(record.get("comment", "")), item))
        if error:
            item.setToolTip(VALUE, error)
            item.setForeground(VALUE, QColor(*theme.SKETCH_CONFLICT))
        return item

    def _draft_row(self, group: QTreeWidgetItem) -> QTreeWidgetItem:
        assert self.draft is not None
        item = QTreeWidgetItem(group)
        item.setData(0, ROLE_KIND, "draft")
        item.setData(0, ROLE_NAME, "")
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
        item.setText(NAME, self.draft["name"])
        item.setText(UNIT, UNIT_LABELS.get(self.draft["unit"], "mm"))
        item.setText(EXPR, self.draft["expr"])
        item.setText(VALUE, "")
        item.setText(COMMENT, self.draft["comment"])
        return item

    def _model_row(self, group: QTreeWidgetItem, m, error: str | None) -> QTreeWidgetItem:
        item = QTreeWidgetItem(group)
        item.setData(0, ROLE_KIND, "model")
        item.setData(0, ROLE_NAME, m.name)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
        item.setText(NAME, m.name)
        item.setText(UNIT, UNIT_LABELS.get(m.unit, m.unit))
        item.setText(EXPR, "" if m.driven else self._pending_text("model", m.name, EXPR, m.expr, item))
        item.setText(VALUE, value_label(m.value, m.unit, self.session.document.display_unit, driven=m.driven))
        item.setText(COMMENT, self._pending_text("model", m.name, COMMENT, m.comment, item))
        if m.driven:
            dim = QColor(theme.TEXT_DIM)
            for col in range(len(HEADERS)):
                item.setForeground(col, dim)
            item.setToolTip(EXPR, f"{m.name} is driven: it shows the measured value. Toggle Driving in the sketch to set it")
        if error:
            item.setToolTip(VALUE, error)
        return item

    # -- editing ------------------------------------------------------------------------------------------
    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._updating:
            return
        kind, name = item.data(0, ROLE_KIND), item.data(0, ROLE_NAME)
        text = item.text(column).strip()
        if kind == "draft":
            self._draft_changed(column, text)
            return
        if kind not in ("user", "model"):
            return
        if not self.auto.isChecked():
            self.pending[(kind, name, column)] = text
            font = QFont(item.font(column))
            font.setItalic(True)
            self._updating = True
            try:
                item.setFont(column, font)
            finally:
                self._updating = False
            self.apply_button.setEnabled(True)
            self.message.setText("Edits wait for Apply while Automatic Compute is off")
            return
        self._apply_edit(kind, name, column, text)
        self.refresh()

    def _draft_changed(self, column: int, text: str) -> None:
        assert self.draft is not None
        if column == NAME:
            self.draft["name"] = text
        elif column == UNIT:
            self.draft["unit"] = UNIT_KEYS.get(text, "mm")
        elif column == EXPR:
            self.draft["expr"] = text
        elif column == COMMENT:
            self.draft["comment"] = text
        if self.draft["name"] and self.draft["expr"]:
            draft = self.draft
            self._waited = False
            try:  # the cell is the collector, the typed operation the work (item E5a)
                expr = self._typed(draft["expr"], draft["unit"])
                # through the check: a name already in the table sets that parameter, which may move a piece past the bound
                self._set({"name": draft["name"], "expression": expr, "unit": draft["unit"], "comment": draft["comment"]})
            except (ExpressionError, ValueError, KeyError, CommandRefused) as exc:
                self._status(str(exc))
                return  # the draft stays for another try
            if self._waited:
                self._waiting_draft = True  # the row goes when the check sets it (``_checked``)
                return
            self.draft = None
            self._taken()
            self.refresh()
        elif not self.draft["name"] and column == EXPR and text:
            self.message.setText(NEEDS_NAME)
        elif self.draft["name"] and column == NAME:
            self.message.setText(NEEDS_EXPRESSION)

    def _typed(self, text: str, unit: str) -> str:
        """What an Expression cell's text becomes in a row of ``unit``."""
        if unit != TEXT:
            return typed_number(text, unit)
        return typed_text(text, [name for name, record in self.session.document.parameters.items() if record.get("unit") == TEXT])

    def _for_unit(self, record: dict, unit: str) -> str:
        """A row's expression as its Unit changes: quoted for Text; from one number to another by ``unit_changed`` (U83); out
        of Text its text when that reads, as if typed in the row, so a number turned to Text comes back, and otherwise as it
        is, which the change refuses."""
        if unit == TEXT:
            return self._typed(str(record["expr"]), unit)
        if record.get("unit") != TEXT:
            return unit_changed(str(record["expr"]), record.get("unit", LENGTH), unit)
        try:
            parse(str(record["value"]))
        except ExpressionError:
            return str(record["expr"])
        return self._typed(str(record["value"]), unit)

    def _apply_edit(self, kind: str, name: str, column: int, text: str) -> bool:
        """One edit through its typed operation (item E5a: the cell is the collector); False (with the message
        shown) when refused."""
        document, invoke = self.session.document, self.session.invoke
        self._waited = False
        try:
            if kind == "user":
                record = document.parameters.get(name)
                if record is None:
                    raise ExpressionError(f"There is no parameter named {name}")
                if column == NAME:
                    if text and text != name:
                        invoke("parameters.rename", {"name": name, "new_name": text})
                elif column == UNIT:
                    unit = UNIT_KEYS.get(text)
                    if unit is None:
                        raise ExpressionError(f"{text!r} is not in the Unit list")
                    if unit != record.get("unit", LENGTH):
                        self._set({"name": name, "expression": self._for_unit(record, unit), "unit": unit})
                elif column == EXPR:
                    typed = self._typed(text, record.get("unit", LENGTH))
                    if typed != record.get("expr", ""):
                        self._set({"name": name, "expression": typed})
                elif column == COMMENT:
                    if text != record.get("comment", ""):
                        invoke("parameters.set", {"name": name, "comment": text})
            elif kind == "model":
                current = next((m for m in document.model_parameters() if m.name == name), None)
                if current is None:
                    raise ExpressionError(f"There is no dimension named {name}")
                if column == EXPR:
                    if current.driven:
                        raise ExpressionError(f"{name} is a driven dimension and shows the measured value; Toggle Driving in the sketch to set it")
                    if text != current.expr:
                        self._set({"name": name, "expression": text})
                elif column == COMMENT:
                    if text != current.comment:
                        invoke("parameters.set", {"name": name, "comment": text})
                elif column == NAME:
                    if text and text != name:
                        invoke("parameters.rename", {"name": name, "new_name": text})  # the dimension keeps its ID; expressions follow
                elif column == UNIT:
                    raise ExpressionError(f"{name} is a dimension: its unit comes from the sketch")
        except (ExpressionError, ValueError, KeyError, CommandRefused) as exc:
            self._status(str(exc))
            return False
        if self._waited:
            return False  # not taken yet: ``_checked`` hears how its check ends
        self._taken()
        return True

    def _on_auto_toggled(self, checked: bool) -> None:
        if checked and self.pending:
            self.apply_pending()
        self.apply_button.setEnabled(bool(self.pending))

    def apply_pending(self) -> None:
        """Apply the batched edits in the order they were made; a refused one stays pending. A row's waiting Unit and
        Expression go as one edit, as the row reads while they wait: 25 beside a waiting cm is 25 cm, whichever came first."""
        self._apply_taken(dict(self.pending))

    def _apply_taken(self, taken: dict[tuple[str, str, int], str]) -> None:
        """``apply_pending`` on ``taken``, the cells with their texts as Apply took them (after a checked one, what Apply
        took after it): a cell typed again since is left waiting with its new text."""
        keys = list(taken)
        for index, key in enumerate(keys):
            if key not in self.pending or self.pending[key] != taken[key]:
                continue  # it went with its row's other cell, or it was typed again after Apply took it
            kind, name, column = key
            pair = [(kind, name, UNIT), (kind, name, EXPR)]
            together = kind == "user" and column in (UNIT, EXPR) and all(cell in self.pending for cell in pair)
            if not (self._apply_row(name, *(self.pending[cell] for cell in pair)) if together else self._apply_edit(kind, name, column, self.pending[key])):
                if self._waited:  # its value is checked in a worker: it and what Apply took after it go on from ``_checked``
                    cells = pair if together else [key]
                    self._waiting = ({cell: self.pending[cell] for cell in cells}, {k: taken[k] for k in keys[index + 1:] if k not in cells})
                break
            for cell in pair if together else [key]:
                del self.pending[cell]
        self.refresh()

    def _apply_row(self, name: str, label: str, text: str) -> bool:
        """A user row's Unit and Expression as one document command, the expression typed in the new Unit."""
        self._waited = False
        try:
            unit = UNIT_KEYS.get(label)
            if unit is None:
                raise ExpressionError(f"{label!r} is not in the Unit list")
            self._set({"name": name, "expression": self._typed(text, unit), "unit": unit})
        except (ExpressionError, ValueError, KeyError, CommandRefused) as exc:
            self._status(str(exc))
            return False
        if self._waited:
            return False
        self._taken()
        return True

    # -- Add and Delete -----------------------------------------------------------------------------------
    def add_row(self) -> None:
        if self.draft is None:
            self.draft = {"name": "", "unit": self.session.document.display_unit.value, "expr": "", "comment": ""}
            self.refresh()
        item = self.tree.find_row("draft", "")
        if item is not None:
            self.tree.setCurrentItem(item, NAME)
            self.tree.editItem(item, NAME)
            self.message.setText("Type a name, Tab, then an expression (a value, a unit, other parameters)")

    def delete_selected(self) -> None:
        item = self.tree.currentItem()
        kind = item.data(0, ROLE_KIND) if item is not None else None
        if kind == "draft":
            self.draft = None
            self._taken()
            self.refresh()
            return
        if kind != "user":
            self._status(SELECT_TO_DELETE)
            return
        name = item.data(0, ROLE_NAME)
        try:
            self.session.invoke("parameters.delete", {"name": name})
        except (ExpressionError, ValueError, KeyError, CommandRefused) as exc:
            self._status(str(exc))
            return
        self.pending = {k: v for k, v in self.pending.items() if k[1] != name}
        self._taken()
        self.refresh()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Delete and self.tree.hasFocus() and self.tree.state() != QAbstractItemView.State.EditingState:
            self.delete_selected()
            event.accept()
            return
        super().keyPressEvent(event)

    # -- for the probe and tests ------------------------------------------------------------------------------
    def row(self, kind: str, name: str) -> QTreeWidgetItem | None:
        return self.tree.find_row(kind, name)

    def cell_rect(self, kind: str, name: str, column: int):
        item = self.tree.find_row(kind, name)
        if item is None:
            return None
        index = self.tree.indexFromItem(item, column)
        return self.tree.visualRect(index)
