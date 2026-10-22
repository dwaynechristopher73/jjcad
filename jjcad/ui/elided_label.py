"""Text that never widens its window: the status bar's shortening (Dwayne's
chunk 3 finding 4) and a one-line label that uses it.

``shorten`` cuts a message that does not fit to its first sentence and, if
that is still too long, at a word with an ellipsis, never mid-word.
``ElidedLabel`` keeps its whole text (``text()``), draws it shortened to
the room it is given, with the whole text as its tooltip, and asks for no
more than an ellipsis's width as its minimum, so a long message can never
force the window past the screen (the command line's prompt, ``p2c4`` step
14 in session 4b: an unknown alias's message widened the window to 1406 px).
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontMetrics, QPainter
from PySide6.QtWidgets import QLabel

ELLIPSIS = "…"


def shorten(metrics: QFontMetrics, text: str, room: int) -> str:
    """``text`` as it fits ``room`` pixels: whole, its first sentence, or cut at a word with an ellipsis."""
    if metrics.horizontalAdvance(text) <= room:
        return text
    first = text
    for mark in (". ", "? ", "! "):
        index = text.find(mark)
        if index != -1:
            first = min(first, text[: index + 1], key=len)
    if metrics.horizontalAdvance(first) <= room:
        return first
    words = first.split(" ")
    for n in range(len(words) - 1, 0, -1):
        cut = " ".join(words[:n]).rstrip(",;:") + ELLIPSIS
        if metrics.horizontalAdvance(cut) <= room:
            return cut
    return metrics.elidedText(first, Qt.TextElideMode.ElideRight, room)


class ElidedLabel(QLabel):
    """A one-line plain-text label drawn shortened to its width (``shorten``), the whole text in its tooltip."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(False)
        self._sync_tooltip()

    def shown_text(self) -> str:
        return shorten(self.fontMetrics(), self.text(), self.contentsRect().width())

    def setText(self, text: str) -> None:  # noqa: N802 - Qt override
        super().setText(text)
        self._sync_tooltip()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        hint = super().minimumSizeHint()
        return QSize(min(hint.width(), self.fontMetrics().horizontalAdvance(ELLIPSIS) + 2 * self.margin() + 4), hint.height())

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self._sync_tooltip()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        shown = self.shown_text()
        if shown == self.text():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        self.style().drawItemText(painter, self.contentsRect(), int(self.alignment()), self.palette(), self.isEnabled(), shown, self.foregroundRole())

    def _sync_tooltip(self) -> None:
        self.setToolTip(self.text() if self.shown_text() != self.text() else "")
