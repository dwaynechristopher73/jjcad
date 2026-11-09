"""Setup Curvature Display (Phase 2 chunk 6b item N17, backlog P3; reference 5.8; Confirm row U99).

Autodesk's "Create splines in a sketch" (help.autodesk.com, Fusion-Sketch, SKT-CREATE-SPLINES, read 2026-11-09): select
the spline, right-click, Toggle Curvature Display; "In the Setup Curvature Display dialog, adjust the Density and Scale
of the curvature comb display." Its Curvature Comb Analysis reference gives Density as the teeth "per edge", "Range:
2-100", and Scale as "the scale of the gradient", with no range. What no Autodesk page says is built to the least
mechanism (U99): the dialog opens in the Command panel when Toggle Curvature Display turns a spline's comb on (turning it
off opens nothing); Density is a whole number of teeth along the spline, 2 to 100, starting at the teeth the comb drew
before N17 (17 or more, 8 a span); Scale multiplies the comb's longest tooth (40 px), 0.1 to 10, starting at 1; each
change shows on the comb at once; OK keeps the comb with them; Cancel and Esc take the command back: the comb off and its
settings as they were. Each spline keeps its own settings while the sketch is open, display state, never saved.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QFormLayout, QHBoxLayout, QPushButton, QSpinBox, QVBoxLayout, QWidget

from jjcad.core.sketch import splines
from jjcad.plugins.sketch.spline_tools import COMB_SETUP

COMMAND = COMB_SETUP
TITLE = "Setup Curvature Display"


def comb_setup(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): the comb shows with the
    settings it has; nothing to set."""


class CombDialog(QWidget):
    """Setup Curvature Display: Density and Scale for the comb Toggle Curvature Display just turned on."""

    def __init__(self, session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("comb_dialog")
        self.session = session
        self.region = parent  # the Command panel, which closes the dialog
        editor = session.active_sketch
        self.editor = editor
        self.spline_id = getattr(editor, "comb_setup", None) if editor is not None else None
        if editor is not None:
            editor.comb_setup = None  # taken as the dialog opens: a dialog it replaces never clears the next one's (round 2's blocker)
        entity = editor.sketch.entities.get(self.spline_id) if editor is not None and self.spline_id else None
        self.before = editor.comb_settings.get(self.spline_id) if entity is not None else None
        density, scale = self.before or (splines.comb_teeth_count(len(entity.knots)) if entity is not None else 17, 1.0)
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = QFormLayout()
        self.density = QSpinBox(self)
        self.density.setObjectName("comb_density")
        self.density.setRange(*splines.COMB_DENSITY_RANGE)
        self.density.setValue(int(density))
        self.density.setToolTip("How many teeth the comb shows along the spline, 2 to 100")
        form.addRow("Density", self.density)
        self.scale = QDoubleSpinBox(self)
        self.scale.setObjectName("comb_scale")
        self.scale.setRange(*splines.COMB_SCALE_RANGE)
        self.scale.setDecimals(2)
        self.scale.setSingleStep(0.1)
        self.scale.setValue(float(scale))
        self.scale.setToolTip("How long the comb's teeth are drawn: 1 draws the longest 40 pixels")
        form.addRow("Scale", self.scale)
        column.addLayout(form)
        # OK and Cancel in their own row, under the scrolling part of the Command panel (API 1.9 ``button_row``)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("comb_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName("comb_ok")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName("comb_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        self.density.valueChanged.connect(self._show)
        self.scale.valueChanged.connect(self._show)
        self._done = False  # OK or the take-back ran: nothing else may run
        close = getattr(parent, "close_button", None)
        if close is not None:  # the panel's x, and Esc from the window through it (decision 62): Cancel; the panel's own close
            close.clicked.connect(self._take_back)  # runs first and its title change takes it back, so this one is the guard behind it
        changed = getattr(parent, "dock_title_changed", None)
        if changed is not None:  # another command's dialog took the panel: Cancel
            changed.connect(self._panel_changed)
        if editor is not None:  # the sketch finished or the spline gone while the dialog is open: Cancel (N17's review)
            editor.subscribe(self._on_editor_event)

    def _show(self, *_args) -> None:
        """Each change on the comb at once (U99)."""
        if not self._done and self.editor is not None and self.spline_id in self.editor.sketch.entities:
            self.editor.set_comb_settings(self.spline_id, (self.density.value(), self.scale.value()))

    def accept(self) -> None:
        if self._done:
            return
        self._show()
        self._finish()
        self._close()

    def reject(self) -> None:
        """Cancel and Esc take the command back: the comb off, its settings as they were before the dialog."""
        self._take_back()
        self._close()

    def _take_back(self) -> None:
        """Cancel's work, once, whichever way the dialog closes but OK: the comb off and its settings as before, the spline
        there or not (a spline deleted or undone away keeps no comb a redo could bring back)."""
        if self._done:
            return
        ed = self.editor
        if ed is not None and self.spline_id:
            ed.set_comb_settings(self.spline_id, self.before)
            if self.spline_id in ed.combs:
                if self.spline_id in ed.sketch.entities:
                    ed.toggle_comb(self.spline_id)
                else:
                    ed.combs.discard(self.spline_id)
        self._finish()

    def _finish(self) -> None:
        self._done = True
        if self.editor is not None:
            self.editor.unsubscribe(self._on_editor_event)

    def _panel_changed(self, _title: str) -> None:
        if getattr(self.region, "active_widget", None) is not self:
            self._take_back()

    def _on_editor_event(self, event: str) -> None:
        if self._done or self.editor is None:
            return
        if event == "leave" or (event == "sketch" and self.spline_id not in self.editor.sketch.entities):
            self._take_back()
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


def comb_dialog(session, parent: QWidget | None = None) -> CombDialog:
    return CombDialog(session, parent)
