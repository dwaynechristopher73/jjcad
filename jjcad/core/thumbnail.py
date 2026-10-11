"""Thumbnail helpers. The real render comes from the viewer (Phase 1); until
then, and whenever no viewer is available, a flat placeholder PNG is written
so the file layout is complete."""

from __future__ import annotations

import struct
import zlib

SIZE = 64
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
