"""Timeline strip: one marker per feature, in history order.

Rollback, reorder and suppress arrive in Phase 4; the transport buttons
exist now so the layout is complete, and stay disabled until then.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QScrollArea, QToolButton, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon

FEATURE_ICONS = {"Box": "cube", "Fillet": "vector"}
MIN_HEIGHT = 44  # the strip is one row of markers; the dock adds its title bar


class Timeline(Region):
    region_id = "timeline"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(2)
        self.transport: dict[str, QToolButton] = {}
        for name, glyph in (
            ("first", "player-skip-back"),
            ("previous", "chevron-left"),
            ("play", "player-play"),
            ("next", "chevron-right"),
            ("last", "player-skip-forward"),
        ):
            button = QToolButton(self)
            button.setObjectName(f"timeline_{name}")
            button.setIcon(icon(glyph))
            button.setToolTip(f"{name.title()} (Phase 4)")
            button.setEnabled(False)
            row.addWidget(button)
            self.transport[name] = button
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.strip = QWidget()
        self.strip_layout = QHBoxLayout(self.strip)
        self.strip_layout.setContentsMargins(4, 0, 4, 0)
        self.strip_layout.setSpacing(1)
        self.strip_layout.addStretch(1)
        self.scroll.setWidget(self.strip)
        row.addWidget(self.scroll, 1)
        self.markers: list[QToolButton] = []
        self.setMinimumHeight(MIN_HEIGHT)
        self.setMaximumHeight(MIN_HEIGHT)
        self.refresh()

    def on_session_event(self, event: str) -> None:
        if event in ("document", "history"):
            self.refresh()

    def refresh(self) -> None:
        for marker in self.markers:
            self.strip_layout.removeWidget(marker)
            marker.hide()
            marker.deleteLater()
        self.markers = []
        features = self.session.document.features
        for index, feature in enumerate(features):
            marker = QToolButton(self.strip)
            marker.setObjectName(f"marker:{feature.name}")
            marker.setIcon(icon(FEATURE_ICONS.get(feature.type_name, "square-rotated")))
            marker.setToolTip(f"{feature.name} ({feature.type_name}){' - suppressed' if feature.suppressed else ''}")
            marker.setEnabled(not feature.suppressed)
            self.strip_layout.insertWidget(index, marker)
            self.markers.append(marker)
        if not features:
            empty = QLabel("Empty history")
            empty.setObjectName("dim")
            self.strip_layout.insertWidget(0, empty)
            self.markers.append(empty)  # type: ignore[arg-type]
