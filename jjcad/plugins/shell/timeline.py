"""Timeline strip: one marker per feature, in history order.

Rollback, reorder and suppress arrive in Phase 4; the transport buttons
exist now so the layout is complete, and stay disabled until then.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QScrollArea, QToolButton, QWidget

from jjcad.api import Document, Feature, MissingFeature, Session, plain_words
from jjcad.api.ui import Region, icon, theme

FEATURE_ICONS = {"Box": "cube", "Fillet": "vector", "Sketch": "sketch"}
MIN_HEIGHT = 44  # the strip is one row of markers; the dock adds its title bar


def not_built_words(document: Document, feature: Feature) -> str:
    """Why ``feature`` is not built, for its marker's tooltip (item E12): a placeholder needs an add-on that is not
    loaded; a feature waiting on one is built on it. "" for a feature that is built."""
    if isinstance(feature, MissingFeature):
        return f"needs {feature.needs()}, which is not loaded; kept as it was saved and not rebuilt"
    on = document.waiting.get(feature.name)
    if on:
        names = f"{', '.join(on[:-1])} and {on[-1]}" if len(on) > 1 else on[0]
        return f"not rebuilt: it is built on {names}, which {'are' if len(on) > 1 else 'is'} not built"
    return ""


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
        document = self.session.document
        features = document.features
        for index, feature in enumerate(features):
            marker = QToolButton(self.strip)
            marker.setObjectName(f"marker:{feature.name}")
            marker.setIcon(icon(FEATURE_ICONS.get(feature.type_name, "square-rotated")))
            marker.setToolTip(f"{feature.name} ({feature.type_name}){' - suppressed' if feature.suppressed else ''}")
            not_built = not_built_words(document, feature) if not feature.suppressed else ""
            if not_built:  # a placeholder, or a feature built on one (item E12): the warning glyph in amber, the words
                marker.setIcon(icon("alert-triangle", theme.FEATURE_NOT_BUILT))
                marker.setToolTip(f"{feature.name} ({feature.type_name}): {not_built}")
            marker.setProperty("not_built", bool(not_built))
            marker.setEnabled(not feature.suppressed)
            marker.setProperty("feature_name", feature.name)
            marker.setProperty("feature_type", feature.type_name)
            if feature.type_name == "Sketch":
                marker.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                marker.customContextMenuRequested.connect(lambda pos, m=marker: self._marker_menu(m, pos))
                marker.installEventFilter(self)
            self.strip_layout.insertWidget(index, marker)
            self.markers.append(marker)
        if not features:
            empty = QLabel("Empty history")
            empty.setObjectName("dim")
            self.strip_layout.insertWidget(0, empty)
            self.markers.append(empty)  # type: ignore[arg-type]

    def marker(self, feature_name: str) -> QToolButton | None:
        for marker in self.markers:
            if isinstance(marker, QToolButton) and marker.property("feature_name") == feature_name:
                return marker
        return None

    def _edit_sketch(self, name: str) -> None:
        if self.session.registry.has_command("sketch.edit"):
            try:
                self.session.invoke("sketch.edit", {"sketch": name})
            except Exception as exc:  # noqa: BLE001
                bar = getattr(self.window(), "statusBar", None)
                if callable(bar):
                    bar().showMessage(plain_words(exc), 4000)

    def _marker_menu(self, marker: QToolButton, pos: QPoint) -> None:
        menu = QMenu(marker)
        menu.setObjectName("timeline_sketch_menu")
        action = menu.addAction(icon("sketch"), "Edit Sketch")
        action.setObjectName("action:sketch.edit")
        action.triggered.connect(lambda _checked=False, n=marker.property("feature_name"): self._edit_sketch(n))
        self.context_menu = menu
        menu.popup(marker.mapToGlobal(pos))

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt override
        if event.type() == QEvent.Type.MouseButtonDblClick and isinstance(watched, QToolButton) and watched.property("feature_type") == "Sketch":
            self._edit_sketch(watched.property("feature_name"))
            return True
        return super().eventFilter(watched, event)
