"""Bundled icons (Tabler Icons, MIT, see ``assets/LICENSE-tabler-icons.txt``),
tinted for the dark theme.

``icon("cube")`` returns a ``QIcon`` with normal and disabled states. Plugins
reference icons by Tabler name through ``CommandSpec.icon``; an unknown name
falls back to a generic glyph so a missing file never breaks a toolbar.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from jjcad.ui import theme

ICON_DIR = Path(__file__).parent / "assets" / "tabler"
FALLBACK = "square-rotated"
SIZES = (16, 20, 24, 32, 48)


def available() -> list[str]:
    return sorted(p.stem for p in ICON_DIR.glob("*.svg"))


def svg_source(name: str, colour: str) -> bytes:
    path = ICON_DIR / f"{name}.svg"
    if not path.is_file():
        path = ICON_DIR / f"{FALLBACK}.svg"
    return path.read_text(encoding="utf-8").replace("currentColor", colour).encode("utf-8")


def _render(source: bytes, size: int) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(source))
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    return QPixmap.fromImage(image)


@lru_cache(maxsize=256)
def icon(name: str, colour: str = theme.TEXT, disabled_colour: str = theme.TEXT_DIM) -> QIcon:
    result = QIcon()
    normal = svg_source(name, colour)
    dim = svg_source(name, disabled_colour)
    for size in SIZES:
        result.addPixmap(_render(normal, size), QIcon.Mode.Normal)
        result.addPixmap(_render(dim, size), QIcon.Mode.Disabled)
    return result


def pixmap(name: str, size: int = 24, colour: str = theme.TEXT) -> QPixmap:
    return icon(name, colour).pixmap(QSize(size, size))
