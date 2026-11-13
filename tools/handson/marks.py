"""What a control's pixels say, for the hands-on scripts: no app, no screen, no input (a unit test imports it alone).

``tick_state`` reads a Qt check box from a screenshot. Since chunk 6b item F15 (decision 272, S167) a check box is drawn
by the theme: ticked, a 14 px white square with a dark tick, 5 px in from the box's left edge; unticked, a 1 px light
outline (``theme.TEXT_DIM``) round the raised field colour; switched off and ticked, a dim square (``TEXT_DIM``). The
pattern dialogs' copy boxes over the canvas paint themselves and are read by ``p2c5.copy_tick_state``.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

INDICATOR_WIDTH = 20  # the left part of a check box's rectangle that holds its square (5 px margin, 14 px square)


def tick_state(shot: Image.Image, origin, rect) -> str:
    """A check box's indicator (the left ``INDICATOR_WIDTH`` px of its screen rectangle [x, y, w, h], in a shot taken
    at ``origin``): ``ticked`` when its white square is drawn (60 or more pixels white in every channel), ``clear`` when
    only its light outline is (20 or more pixels 100 or lighter, none white), else ``unknown``."""
    x, y, _w, h = rect
    ox, oy = origin
    rgb = np.asarray(shot.crop((x - ox, y - oy, x - ox + INDICATOR_WIDTH, y - oy + h)).convert("RGB"), dtype=np.int16).reshape(-1, 3)
    white = int((rgb.min(axis=1) >= 220).sum())
    light = int((rgb.max(axis=1) >= 100).sum())
    if white >= 60:
        return "ticked"
    return "clear" if white == 0 and light >= 20 else "unknown"
