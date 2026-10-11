"""Renderer-tolerant image comparison for the screenshot test.

A per-pixel colour match would tie the golden image to one OpenGL
implementation: Mesa llvmpipe in CI, an NVIDIA or AMD driver on the real
machine, each with its own anti-aliasing, shading precision and gamma. The
comparison therefore checks what must be the same on every renderer:

1. **Silhouette**: pixels that differ from the known flat background colour
   form the model's silhouette. Its intersection-over-union with the golden
   silhouette must be at least ``MIN_IOU``. A wrong camera, a missing body
   or a missing fillet changes the silhouette.
2. **Regions**: both images are reduced to a coarse grid of mean colours.
   Each cell's mean may differ by at most ``MAX_CELL_DIFF`` per channel,
   and the average over all cells by at most ``MAX_MEAN_DIFF``. That
   tolerates anti-aliasing and small shading differences, not a different
   colour, a missing face or a different light.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QImage

MIN_IOU = 0.97
MAX_CELL_DIFF = 40  # per channel, 0..255
MAX_MEAN_DIFF = 12
BACKGROUND_TOLERANCE = 24  # a pixel this close to the background colour is background
GRID = (16, 12)


@dataclass
class Report:
    iou: float
    max_cell_diff: float
    mean_cell_diff: float
    size_matches: bool

    @property
    def ok(self) -> bool:
        return (
            self.size_matches
            and self.iou >= MIN_IOU
            and self.max_cell_diff <= MAX_CELL_DIFF
            and self.mean_cell_diff <= MAX_MEAN_DIFF
        )

    def __str__(self) -> str:
        return (
            f"silhouette IoU {self.iou:.4f} (min {MIN_IOU}), max cell diff {self.max_cell_diff:.1f} "
            f"(max {MAX_CELL_DIFF}), mean cell diff {self.mean_cell_diff:.2f} (max {MAX_MEAN_DIFF}), "
            f"size matches {self.size_matches}"
        )


def _rgb_bytes(image: QImage) -> tuple[bytes, int, int]:
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    width, height, stride = image.width(), image.height(), image.bytesPerLine()
    raw = image.constBits().tobytes()
    rows = b"".join(raw[y * stride : y * stride + width * 3] for y in range(height))
    return rows, width, height


def silhouette(image: QImage, background: tuple[int, int, int]) -> list[bool]:
    data, width, height = _rgb_bytes(image)
    br, bg, bb = background
    tol = BACKGROUND_TOLERANCE
    return [
        abs(data[i] - br) > tol or abs(data[i + 1] - bg) > tol or abs(data[i + 2] - bb) > tol
        for i in range(0, width * height * 3, 3)
    ]


def grid_means(image: QImage, grid: tuple[int, int] = GRID) -> list[tuple[float, float, float]]:
    data, width, height = _rgb_bytes(image)
    columns, rows = grid
    means = []
    for gy in range(rows):
        y0, y1 = gy * height // rows, (gy + 1) * height // rows
        for gx in range(columns):
            x0, x1 = gx * width // columns, (gx + 1) * width // columns
            r = g = b = 0
            count = 0
            for y in range(y0, y1):
                base = (y * width + x0) * 3
                row = data[base : base + (x1 - x0) * 3]
                r += sum(row[0::3])
                g += sum(row[1::3])
                b += sum(row[2::3])
                count += x1 - x0
            means.append((r / count, g / count, b / count))
    return means


def compare(actual: QImage, golden: QImage, background: tuple[int, int, int]) -> Report:
    size_matches = actual.size() == golden.size()
    if not size_matches:
        return Report(0.0, 255.0, 255.0, False)
    a_mask, g_mask = silhouette(actual, background), silhouette(golden, background)
    inter = sum(1 for a, g in zip(a_mask, g_mask, strict=True) if a and g)
    union = sum(1 for a, g in zip(a_mask, g_mask, strict=True) if a or g)
    iou = inter / union if union else 1.0
    diffs = [
        max(abs(a[0] - g[0]), abs(a[1] - g[1]), abs(a[2] - g[2]))
        for a, g in zip(grid_means(actual), grid_means(golden), strict=True)
    ]
    return Report(iou, max(diffs), sum(diffs) / len(diffs), True)


def diff_image(actual: QImage, golden: QImage, background: tuple[int, int, int]) -> QImage:
    """Silhouette differences in red (actual only) and blue (golden only)."""
    a_mask, g_mask = silhouette(actual, background), silhouette(golden, background)
    out = actual.convertToFormat(QImage.Format.Format_RGB888)
    width = out.width()
    for i, (a, g) in enumerate(zip(a_mask, g_mask, strict=True)):
        if a != g:
            out.setPixel(i % width, i // width, 0xFF3030 if a else 0x3060FF)
    return out
