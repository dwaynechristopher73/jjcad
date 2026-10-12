"""The box-selection rectangle drawn over the canvas during a left drag.

An ordinary child widget (no native window), transparent to mouse events
so the drag keeps going to the canvas. A left-to-right drag (select what is
fully inside) draws a solid frame; a right-to-left drag (select what the
rectangle touches, crossing mode) draws a dashed one, as AutoCAD and Fusion
360 do, with the same translucent accent fill.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from jjcad.ui import theme

FILL_ALPHA = 48
BORDER_WIDTH = 1


class RubberBand(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("rubber_band")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.crossing = False
        self.hide()

    def show_rect(self, rect: QRect, crossing: bool) -> None:
        """Cover ``rect`` (parent coordinates, any corner order) and paint."""
        self.crossing = crossing
        self.setGeometry(rect.normalized().adjusted(0, 0, 1, 1))
        if not self.isVisible():
            self.show()
        self.raise_()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        colour = QColor(theme.ACCENT)
        fill = QColor(colour)
        fill.setAlpha(FILL_ALPHA)
        pen = QPen(colour, BORDER_WIDTH)
        pen.setStyle(Qt.PenStyle.DashLine if self.crossing else Qt.PenStyle.SolidLine)
        painter.setPen(pen)
        painter.setBrush(fill)
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        painter.end()
