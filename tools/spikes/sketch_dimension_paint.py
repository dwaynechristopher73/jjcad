"""Chunk 3 spike: what does it cost to paint dimension labels (text, two
arrow heads, two extension lines and a dimension line each) in the canvas
overlay on every frame?

Two measurements for N = 50 and 400 dimensions:

  a  the QPainter cost alone, drawing the labels into an image of the
     canvas's size (fixed-size text, as the chunk 3 overlay will draw it);
  b  the real path: a painter registered on the window's ``CanvasOverlay``
     while the 3D canvas repaints, the whole frame timed the way the
     chunk 1 redisplay spike timed it (request a frame, wait until painted).

Run from the repo root inside .venv::

    python tools/spikes/sketch_dimension_paint.py
"""

from __future__ import annotations

import math
import os
import statistics
import sys
from pathlib import Path as _Path

# A build process is not Dwayne's JJ CAD: whatever it makes of JJ CAD's own data (a Session's record of commands,
# logs, crash reports) goes to the build's folder, never to %LOCALAPPDATA%\JJCAD (invariant 7; item E20, S129: a
# census run as a script filled his folder with 200 records and pushed every older one out).
os.environ.setdefault("JJCAD_DATA_DIR", str(_Path(__file__).resolve().parents[2] / ".gate" / "appdata" / "scripts"))
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

COUNTS = (50, 400)
FRAMES = 30
FONT_PX = 12
ARROW = 8.0


def layout(n: int, width: int, height: int) -> list[tuple[float, float, float, float, str]]:
    """n dimension lines spread over the canvas: (x0, y0, x1, y1, text)."""
    out = []
    cols = max(1, int(math.sqrt(n * width / max(height, 1))))
    rows = max(1, math.ceil(n / cols))
    for i in range(n):
        c, r = i % cols, i // cols
        x = 30 + (width - 60) * (c + 0.5) / cols
        y = 30 + (height - 60) * (r + 0.5) / rows
        length = min(70.0, (width - 60) / cols * 0.8)
        angle = (i % 7) * 0.4
        dx, dy = math.cos(angle) * length / 2, math.sin(angle) * length / 2
        out.append((x - dx, y - dy, x + dx, y + dy, f"{10 + i % 90}.{i % 10:d}"))
    return out


def draw_dimensions(painter, items, font, pen, text_pen) -> None:
    from PySide6.QtCore import QPointF, QRectF
    from PySide6.QtGui import QPainterPath

    painter.setFont(font)
    for x0, y0, x1, y1, text in items:
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux
        painter.setPen(pen)
        # extension lines, 6 px past the dimension line
        painter.drawLine(QPointF(x0 - nx * 6, y0 - ny * 6), QPointF(x0 + nx * 6, y0 + ny * 6))
        painter.drawLine(QPointF(x1 - nx * 6, y1 - ny * 6), QPointF(x1 + nx * 6, y1 + ny * 6))
        painter.drawLine(QPointF(x0, y0), QPointF(x1, y1))
        # arrow heads
        for px, py, sx, sy in ((x0, y0, ux, uy), (x1, y1, -ux, -uy)):
            path = QPainterPath(QPointF(px, py))
            path.lineTo(QPointF(px + sx * ARROW + (-sy) * ARROW * 0.35, py + sy * ARROW + sx * ARROW * 0.35))
            path.lineTo(QPointF(px + sx * ARROW - (-sy) * ARROW * 0.35, py + sy * ARROW - sx * ARROW * 0.35))
            path.closeSubpath()
            painter.fillPath(path, pen.color())
        painter.setPen(text_pen)
        metrics = painter.fontMetrics()
        w, h = metrics.horizontalAdvance(text) + 6, metrics.height() + 2
        cx, cy = (x0 + x1) / 2 + nx * 10, (y0 + y1) / 2 + ny * 10
        rect = QRectF(cx - w / 2, cy - h / 2, w, h)
        painter.fillRect(rect, QColorBacking)
        painter.drawText(rect, 0x0084, text)  # AlignCenter


QColorBacking = None


class DimensionPainter:
    def __init__(self, items, font, pen, text_pen) -> None:
        self.items, self.font, self.pen, self.text_pen = items, font, pen, text_pen
        self.last_ms = 0.0

    def has_content(self) -> bool:
        return True

    def paint(self, painter) -> None:
        t = time.perf_counter()
        draw_dimensions(painter, self.items, self.font, self.pen, self.text_pen)
        self.last_ms = (time.perf_counter() - t) * 1000


def main() -> int:
    global QColorBacking
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from jjcad.core.commands import AddFeature
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry
    from jjcad.core.session import Session
    from jjcad.plugins.solid.features import BoxFeature
    from jjcad.ui import theme
    from jjcad.ui.app import apply_theme
    from jjcad.ui.main_window import MainWindow
    from jjcad.ui.viewer import configure_surface_format

    configure_surface_format()
    app = QApplication(sys.argv)
    apply_theme(app)
    manager = PluginManager(registry)
    manager.load_all()
    session = Session(registry)
    window = MainWindow(session)
    for dock in window.docks.values():
        dock.hide()
    window.show()
    app.processEvents()
    QTest.qWaitForWindowExposed(window)
    canvas = window.region("canvas")
    assert canvas.scene is not None and canvas.scene.is_attached, canvas.error
    scene = canvas.scene
    session.push(AddFeature(session.document, BoxFeature("Box1", {"length": 100, "width": 40, "height": 10})))
    session.run("view.top")
    app.processEvents()
    width, height = canvas.width(), canvas.height()
    print(f"renderer {scene.renderer}, canvas {width} x {height} logical px, scale {canvas.devicePixelRatioF()}")

    QColorBacking = QColor(theme.BG_BASE)
    QColorBacking.setAlpha(160)
    font = QFont(app.font())
    font.setPixelSize(FONT_PX)
    pen = QPen(QColor(216, 216, 216), 1.0)
    text_pen = QPen(QColor(216, 216, 216), 1.0)

    def paint_frame() -> float:
        n = canvas.frame_count
        t = time.perf_counter()
        canvas.update()
        app.processEvents()
        for _ in range(200):
            if canvas.frame_count > n:
                break
            QTest.qWait(1)
        app.processEvents()
        return time.perf_counter() - t

    baseline = statistics.median([paint_frame() for _ in range(10)]) * 1000
    print(f"baseline frame (no overlay content): {baseline:.2f} ms")

    overlay = window.canvas_overlay
    assert overlay is not None
    for n in COUNTS:
        items = layout(n, width, height)
        # a: QPainter alone into an image of the canvas size
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        times = []
        for _ in range(FRAMES):
            t = time.perf_counter()
            p = QPainter(image)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            draw_dimensions(p, items, font, pen, text_pen)
            p.end()
            times.append(time.perf_counter() - t)
        a_med, a_worst = statistics.median(times) * 1000, max(times) * 1000
        # b: the real overlay while the canvas repaints
        dim_painter = DimensionPainter(items, font, pen, text_pen)
        overlay.add_painter("spike_dimensions", dim_painter)
        frames, paints = [], []
        for _ in range(FRAMES):
            frames.append(paint_frame())
            paints.append(dim_painter.last_ms)
        overlay.overlay_painters = [(name, p) for name, p in overlay.overlay_painters if name != "spike_dimensions"]
        overlay.update()
        app.processEvents()
        print(f"{n:4d} dimensions: QPainter alone median {a_med:.2f} ms (worst {a_worst:.2f}); in the overlay: paint median {statistics.median(paints):.2f} ms (worst {max(paints):.2f}), whole frame median {statistics.median(frames) * 1000:.2f} ms (worst {max(frames) * 1000:.2f})")
    image.save(os.path.join(REPO, "test-output", "spike_dimension_paint.png")) if os.path.isdir(os.path.join(REPO, "test-output")) else None
    window.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
