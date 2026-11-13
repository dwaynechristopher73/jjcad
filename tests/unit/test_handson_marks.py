"""The hands-on scripts' reading of a check box from a screenshot (``tools/handson/marks.py``), against boxes drawn as
the theme draws them since chunk 6b item F15 (decision 272, S167). Headless: no app, no screen.

F15's review (major 1): the scripts read a box by the Windows style's old look (a light tick and no square; an empty
box a near-black outline), so after F15 an empty box read "ticked" and a check for "clear" could not pass, nor a check
for "ticked" fail.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

from handson.marks import tick_state  # noqa: E402

from jjcad.ui import theme  # noqa: E402

ORIGIN = (100, 200)  # where the shot was taken on the screen
BOX = [130, 240, 160, 24]  # the check box's screen rectangle [x, y, w, h]


def _rgb(colour: str) -> tuple[int, int, int]:
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))


def shot(ticked: bool, enabled: bool = True) -> Image.Image:
    """A 400 x 200 shot of the panel with one check box drawn as the theme draws it: a 14 px square 5 px in, its 1 px
    border, its fill and the tick; the box's words to its right."""
    image = Image.new("RGB", (400, 200), _rgb(theme.BG_PANEL))
    draw = ImageDraw.Draw(image)
    x0, y0 = BOX[0] - ORIGIN[0] + theme.CHECK_MARGIN, BOX[1] - ORIGIN[1] + theme.CHECK_MARGIN
    if ticked:
        fill = (255, 255, 255) if enabled else _rgb(theme.TEXT_DIM)
        draw.rectangle([x0, y0, x0 + 13, y0 + 13], fill=fill, outline=fill)
        draw.line([(x0 + 3, y0 + 7), (x0 + 6, y0 + 10), (x0 + 11, y0 + 4)], fill=_rgb(theme.BG_PANEL), width=2)
    else:
        draw.rectangle([x0, y0, x0 + 13, y0 + 13], fill=_rgb(theme.BG_RAISED), outline=_rgb(theme.TEXT_DIM if enabled else theme.BG_HOVER))
    draw.rectangle([BOX[0] - ORIGIN[0] + 27, y0 + 2, BOX[0] - ORIGIN[0] + 80, y0 + 10], fill=_rgb(theme.TEXT))  # the words
    return image


def test_a_ticked_box_reads_ticked():
    assert tick_state(shot(True), ORIGIN, BOX) == "ticked"


def test_an_empty_box_reads_clear():
    assert tick_state(shot(False), ORIGIN, BOX) == "clear"


def test_the_panel_alone_reads_neither():
    blank = Image.new("RGB", (400, 200), _rgb(theme.BG_PANEL))
    assert tick_state(blank, ORIGIN, BOX) == "unknown"
