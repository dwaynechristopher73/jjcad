"""Thumbnail helpers.

The viewer renders the real thumbnail (``THUMBNAIL_SIZE`` square, the
current view fitted, no ViewCube) when a document is saved from the app.
Whenever no viewer is available (headless save, tests) a flat placeholder
PNG is written so the file layout is complete."""

from __future__ import annotations

import struct
import zlib

THUMBNAIL_SIZE = 256  # pixels, square; what the viewer renders on save
SIZE = 64  # placeholder size
_COLOUR = (43, 43, 43)  # same dark grey as the UI background


def _chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def placeholder_png(size: int = SIZE, colour: tuple[int, int, int] = _COLOUR) -> bytes:
    row = b"\x00" + bytes(colour) * size
    raw = row * size
    return b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            _chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)),
            _chunk(b"IDAT", zlib.compress(raw, 9)),
            _chunk(b"IEND", b""),
        ]
    )


def is_placeholder(png: bytes) -> bool:
    """True when ``png`` is the placeholder this module writes (any size)."""
    try:
        import struct as _struct

        width, height = _struct.unpack(">II", png[16:24])
    except (ValueError, _struct.error):
        return False
    return png == placeholder_png(width) if width == height else False
