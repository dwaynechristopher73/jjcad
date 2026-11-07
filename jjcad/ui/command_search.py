"""The S-key command search, after Fusion 360's shortcut box.

Press S anywhere in the window (outside a text field) and a small box
opens over the canvas near the pointer with the keyboard focus in its text
field. Typing filters every visible command by label, ID and category
(``core.command_search.rank``); Enter runs the highlighted match, Up and
Down move the highlight, a click on a row runs it, Esc closes the box, and
so does the focus leaving the field. Commands that do not apply right now
(``CommandSpec.enabled``) are listed grey; running one shows the reason in
the status bar instead.

An ordinary child widget of the canvas host, kept inside it when opened
near an edge; no popup window.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHeaderView, QLineEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from jjcad.api.ui import icon, run_safely
from jjcad.core.command_search import rank
from jjcad.core.session import Session
from jjcad.ui import theme

WIDTH = 320
MAX_ROWS = 8
ROLE_ID = Qt.ItemDataRole.UserRole
NO_MATCH = "No command matches"
PLACEHOLDER = "Type a command"


class CommandSearch(QWidget):
    closed = Signal()

    def __init__(self, session: Session, parent: QWidget, window: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self._window = window
        self._closed = False
        self.setObjectName("command_search")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(
            f"QWidget#command_search {{ background-color: {theme.BG_PANEL}; border: 1px solid {theme.BORDER}; border-radius: 6px; }}"
        )
        self.setFixedWidth(WIDTH)
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 6)
        column.setSpacing(4)
        self.field = QLineEdit(self)
        self.field.setObjectName("command_search_field")
        self.field.setPlaceholderText(PLACEHOLDER)
        self.field.setClearButtonEnabled(True)
        self.field.textChanged.connect(self.refresh)
        self.field.returnPressed.connect(self.run_current)
        self.field.installEventFilter(self)
        column.addWidget(self.field)
        self.tree = QTreeWidget(self)
        self.tree.setObjectName("command_search_list")
        self.tree.setColumnCount(2)
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setIndentation(4)
        self.tree.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # the field keeps the keyboard
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.itemClicked.connect(self._row_clicked)
        header = self.tree.header()
        header.setStretchLastSection(False)
        # the shortcut column takes its text's width and the label the rest of the list's own width, which the scroll
        # bar narrows: fixed widths (214 + 90) ran 6 px under the bar and cut the 2-Point Rectangle row's R (item F7)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        column.addWidget(self.tree)
        self._rows: list[tuple[str, bool, str]] = []  # command id, enabled, reason
        self.refresh()
        self.hide()

    # -- opening and closing ----------------------------------------------
    def open_at(self, parent_pos: QPoint) -> None:
        """Show the box with its top-left corner near ``parent_pos`` (parent
        coordinates), moved inside the parent when near an edge, and give
        the field the keyboard focus."""
        parent = self.parentWidget()
        top_left = QPoint(parent_pos)
        if parent is not None:
            area = parent.rect()
            top_left.setX(max(area.left(), min(top_left.x(), area.right() - self.width() + 1)))
            top_left.setY(max(area.top(), min(top_left.y(), area.bottom() - self.height() + 1)))
        self.move(top_left)
        self.show()
        self.raise_()
        self.field.setFocus(Qt.FocusReason.PopupFocusReason)

    def close_search(self) -> None:
        if self._closed:
            return
        self._closed = True
        # closed by its own keys (Esc, or Enter running a row) the box still holds the keyboard, and the window gives
        # it back where it was; closed because a click went elsewhere, the click's target keeps it (decision 53)
        self.had_keyboard = self.field.hasFocus()
        self.hide()
        self.closed.emit()
        self.deleteLater()

    @property
    def is_open(self) -> bool:
        return not self._closed

    # -- rows ---------------------------------------------------------------
    def refresh(self) -> None:
        self.tree.clear()
        self._rows = []
        specs = rank(self.session.registry.commands(), self.field.text())
        binder = getattr(self._window, "shortcuts", None)
        for spec in specs:
            enabled, reason = spec.availability(self.session)
            key = binder.key_for(spec.id) if binder is not None else spec.shortcut
            row = QTreeWidgetItem([spec.label_for(self.session), key])
            row.setIcon(0, icon(spec.icon or "square-rotated"))
            row.setData(0, ROLE_ID, spec.id)
            row.setToolTip(0, reason if not enabled else (spec.tooltip or spec.label))
            row.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            colour = QColor(theme.TEXT_DIM)
            row.setForeground(1, colour)
            if not enabled:
                row.setForeground(0, colour)
            self.tree.addTopLevelItem(row)
            self._rows.append((spec.id, enabled, reason))
        if not specs:
            row = QTreeWidgetItem([f"{NO_MATCH} '{self.field.text().strip()}'", ""])
            row.setFlags(Qt.ItemFlag.NoItemFlags)
            row.setForeground(0, QColor(theme.TEXT_DIM))
            self.tree.addTopLevelItem(row)
        else:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        row_height = self.tree.sizeHintForRow(0) if self.tree.topLevelItemCount() else 20
        shown = max(1, min(MAX_ROWS, self.tree.topLevelItemCount()))
        self.tree.setFixedHeight(shown * row_height + 6)
        self.adjustSize()

    def rows(self) -> list[tuple[str, bool]]:
        """(command ID, enabled) for every listed row, for tests."""
        return [(cid, enabled) for cid, enabled, _reason in self._rows]

    def current_command(self) -> str | None:
        item = self.tree.currentItem()
        return item.data(0, ROLE_ID) if item is not None else None

    def row_rect(self, command_id: str):
        """The on-screen rectangle of a row in the list viewport's coordinates (for tests)."""
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.data(0, ROLE_ID) == command_id:
                return self.tree.visualItemRect(item)
        return None

    # -- running ------------------------------------------------------------
    def run_current(self) -> None:
        command_id = self.current_command()
        if command_id is None:
            return
        self._run(command_id)

    def _row_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        command_id = item.data(0, ROLE_ID)
        if command_id:
            self._run(command_id)

    def _run(self, command_id: str) -> None:
        self.close_search()
        run_safely(self.session, command_id, self._window)

    def _move(self, step: int) -> None:
        count = self.tree.topLevelItemCount()
        if not count or not self._rows:
            return
        current = self.tree.indexOfTopLevelItem(self.tree.currentItem()) if self.tree.currentItem() else 0
        self.tree.setCurrentItem(self.tree.topLevelItem(max(0, min(count - 1, current + step))))

    # -- keys and focus -----------------------------------------------------
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 - Qt override
        if watched is self.field:
            if event.type() == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Down:
                    self._move(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self._move(-1)
                    return True
                if key == Qt.Key.Key_Escape:
                    self.close_search()
                    return True
            elif event.type() == QEvent.Type.FocusOut:
                # The keyboard went elsewhere in the window: the box is done.
                # Losing the whole window (Alt+Tab) keeps it, so it is still
                # there when the window comes back.
                if event.reason() != Qt.FocusReason.ActiveWindowFocusReason and not self._closed:
                    self.close_search()
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.close_search()
            event.accept()
            return
        super().keyPressEvent(event)
