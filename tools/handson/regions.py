"""Region views and state checks for the hands-on scripts (Phase 2 chunk 6b item M-G, decision 216).

A hands-on view used to be the whole window, so a change anywhere (the app bar's height, the right column's width)
moved every golden of every chunk. Since M-G a view is the region its words are about: the widgets its expected words
name (the status bar, the Browser, the Command panel, the Change Parameters table, the toolbar row, ...), located by
their geometry through UI Automation (``uia.py``, read only) at the moment of the shot, each cropped out of the window
shot and stacked one under another in the window's own order (``compose``), so a widget that only moved still matches.
The canvas and the status bar are in every region view (whole-window views held them, so nothing they compared is
lost); a view whose words are about a dialog or the table alone drops the canvas. A few whole-window views per chunk
stay as sentinels (``SENTINELS``), so a change between the regions is still seen. The edit fields stay masked (a caret
blinks) and so does the taskbar's clock in a whole-screen shot (``driver.Run.shot_region``).

Beside every view, the state dump (T1, ``jjcad/core/state.py``) is reduced to what the run itself fixes (``digest``:
the temporary folder's path, the app's version and the probe's time-bound flag left out) and compared with the state
approved with the golden (``differences``, floats within ``TOLERANCE``): a view whose pixels match but whose model
does not is a FAIL.
"""

from __future__ import annotations

import re
from pathlib import PurePath

from PIL import Image

CAPTURE = "region/1"  # a golden approved before M-G (a whole window) is NEW-VIEW until its region view is approved
GAP = 8  # pixels between two stacked regions
BACKGROUND = (128, 128, 128)
TOLERANCE = 1e-4  # millimetres (or degrees, or a plain number) between a state's float and the approved one's

# The regions a view may name, in the window's order (the order they are stacked in): the objectName UI Automation finds
# each by (``uia.named``); the status bar has no objectName, so its class name ends its AutomationId.
REGIONS = {
    "app_bar": "app_bar_toolbar",
    "toolbar": "toolbar_row_toolbar",
    "browser": "dock:browser",
    "canvas": "canvas_host",
    "palette": "dock:sketch_palette",
    "command": "dock:command_dialogs",
    "parameters": "dock:parameters",
    "command_line": "dock:command_line",
    "timeline": "dock:timeline",
    "status": "StatusBar",
}
ALWAYS = ("canvas", "status")

# A few whole-window views per chunk (decision 216): the first, one from the middle and the last of each script.
SENTINELS = {
    "p2c1": ("step_01_before", "step_07_cancel", "step_10_sketch2"),
    "p2c2": ("step_00_before", "step_05_fixed", "step_10_unsolvable"),
    "p2c3": ("step_00_drawn", "step_07_padlock", "step_10_two_circles_picked"),
    "p2c4": ("step_00_cleared", "step_08_badge_deleted", "step_16_reopened"),
    "p2c5": ("step_00_new_document", "step_13_distance_d", "step_19_reopened"),
    "p2c6": ("step_01_constrained", "step_13_opened", "step_20_units_sketch_esc"),
    "p2c6b": ("step_01_new_row_inch", "step_08_box_8_s", "step_13_table_open"),
}

# What words name each region (case is ignored). A view's words are its own expected text (p2c5 on) or its step's.
WORDS = {
    "app_bar": (r"\bapp bar\b", r"\btitle\b", r"\bdocument name\b", r"\bunsaved\b", r"\bsave button\b"),
    "toolbar": (r"\btoolbar\b", r"\btabs?\b", r"\bbuttons?\b", r"\bsketch row\b", r"\bpanels?\b", r"\bfinish sketch\b"),
    "browser": (r"\bbrowser\b", r"\bsketches \(", r"\bunits row\b"),
    "palette": (r"\bpalette\b", r"\bshow profile\b", r"\blook at\b", r"\bslice\b"),
    "command": (r"\bdialog\b", r"\bfields?\b", r"\bcommand panel\b", r"\bmessage line\b", r"\bok\b", r"\bcancel\b", r"\bselectors?\b"),
    "parameters": (r"\bchange parameters\b", r"\btable\b", r"\bexpression\b", r"\bunit (list|column)\b", r"\bcomments?\b", r"\bparameters?\b"),
    "command_line": (r"\bcommand line\b",),
    "timeline": (r"\btimeline\b", r"\bmarkers?\b"),
}
WHOLE = (r"\bwhole window\b", r"\bright column\b", r"\blayout\b", r"\bcanvas (narrower|wider|taller|shorter)\b", r"\bproportions\b")
# Words that put the canvas in a view whose words otherwise name a dialog or the table alone.
CANVAS_WORDS = (
    r"\bcanvas\b",
    r"\blines?\b",
    r"\bcircles?\b",
    r"\barcs?\b",
    r"\brectangles?\b",
    r"\bpoints?\b",
    r"\bdimensions?\b",
    r"\bbadges?\b",
    r"\bpreview\b",
    r"\bprofiles?\b",
    r"\bsplines?\b",
    r"\bpart\b",
    r"\bbody\b",
    r"\bface\b",
    r"\bplanes?\b",
    r"\bgrid\b",
    r"\bcursor\b",
    r"\bvalue box",
    r"\bcopy\b",
    r"\bcopies\b",
    r"\bdrawn\b",
    r"\bdragged\b",
    r"\bsketch\b",
    r"\bellipse",
    r"\bslot",
    r"\bpolygon",
    r"\btext\b",
    r"\bmanipulator\b",
    r"\barrows?\b",
    r"\bselection colour\b",
)


def is_sentinel(chunk: str, view: str) -> bool:
    return view in SENTINELS.get(chunk, ())


def regions_for(words: str) -> tuple[str, ...]:
    """The regions a view's ``words`` are about, in the window's order; ("window",) for words about the layout."""
    text = words or ""
    if any(re.search(p, text, re.IGNORECASE) for p in WHOLE):
        return ("window",)
    named = {r for r, patterns in WORDS.items() if any(re.search(p, text, re.IGNORECASE) for p in patterns)}
    chosen = set(ALWAYS) | named
    panels = named & {"command", "parameters"}
    if panels and not any(re.search(p, text, re.IGNORECASE) for p in CANVAS_WORDS):
        chosen.discard("canvas")
    return tuple(r for r in REGIONS if r in chosen)


def _overlap(a, b):
    """The part of rectangle ``a`` (x, y, w, h) inside ``b``, or None."""
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None


def compose(image: Image.Image, origin, rects, masks=()):
    """The ``rects`` [(region, (x, y, w, h) in screen pixels)] cut out of ``image`` (a shot taken at ``origin``) and
    stacked top to bottom, ``GAP`` pixels apart, on ``BACKGROUND``; returns the picture, the ``masks`` (screen pixels)
    moved into it, and the layout [(region, (x, y, w, h) in the picture)]. A region off the shot is left out."""
    bounds = (origin[0], origin[1], image.size[0], image.size[1])
    parts = []
    for region, rect in rects:
        inside = _overlap(tuple(int(v) for v in rect), bounds)
        if inside is not None:
            parts.append((region, inside))
    if not parts:
        return image, [(x - origin[0], y - origin[1], w, h) for x, y, w, h in masks], [("window", (0, 0) + image.size)]
    width = max(r[2] for _n, r in parts)
    height = sum(r[3] for _n, r in parts) + GAP * (len(parts) - 1)
    out = Image.new("RGB", (width, height), BACKGROUND)
    moved, layout, top = [], [], 0
    for region, (x, y, w, h) in parts:
        out.paste(image.crop((x - origin[0], y - origin[1], x - origin[0] + w, y - origin[1] + h)), (0, top))
        layout.append((region, (0, top, w, h)))
        for mask in masks:
            part = _overlap(tuple(int(v) for v in mask), (x, y, w, h))
            if part is not None:
                moved.append((part[0] - x, part[1] - y + top, part[2], part[3]))
        top += h + GAP
    return out, moved, layout


def digest(state: dict | None) -> dict | None:
    """What of a state dump a hands-on run fixes: the document's path as its file name (each run's folder is new), the
    app's version and the dump's and the file's schema numbers left out (a golden outlives a release and a format bump),
    and an incomplete probe's per-entity ``constrained`` left out (the probe stops on a time budget, KB A4), which
    ``differences`` then takes as no difference (``OPTIONAL``)."""
    if not state:
        return None
    out = {k: v for k, v in state.items() if k not in ("app", "schema")}
    document = {k: v for k, v in (out.get("document") or {}).items() if k != "file_schema"}
    if document.get("path"):
        document["path"] = PurePath(str(document["path"]).replace("\\", "/")).name
    out["document"] = document
    sketch = out.get("sketch")
    if isinstance(sketch, dict) and isinstance(sketch.get("solve"), dict):
        solve = dict(sketch["solve"])
        if not solve.get("probe_complete", True):
            solve.pop("constrained", None)
        solve.pop("probe_complete", None)
        out["sketch"] = dict(sketch, solve=solve)
    return out


OPTIONAL = ("sketch.solve.constrained",)  # a key one side may lack with no difference: an unfinished probe's (``digest``)


def _number(value):
    """A float from a number or a number written as text (a dimension with no expression dumps its value's ``repr``)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def differences(approved, here, tolerance: float = TOLERANCE, path: str = "", limit: int = 5) -> list[str]:
    """Where ``here`` differs from ``approved`` (two digests), as "key: approved -> here" lines, at most ``limit``;
    numbers (or numbers written as text) within ``tolerance`` of each other are the same, and a key in ``OPTIONAL``
    missing on one side is no difference."""
    found: list[str] = []

    def walk(a, b, at):
        if len(found) >= limit:
            return
        if isinstance(a, bool) or isinstance(b, bool):
            if a is not b:
                found.append(f"{at or 'the state'}: {a!r} -> {b!r}")
            return
        x, y = _number(a), _number(b)
        if x is not None and y is not None:
            if abs(x - y) > tolerance:
                found.append(f"{at}: {a!r} -> {b!r}")
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for k in sorted(set(a) | set(b)):
                key = f"{at}.{k}" if at else str(k)
                if (k not in a or k not in b) and key in OPTIONAL:
                    continue
                if k not in a:
                    found.append(f"{at}.{k}: (none) -> {_short(b[k])}".lstrip("."))
                elif k not in b:
                    found.append(f"{at}.{k}: {_short(a[k])} -> (none)".lstrip("."))
                else:
                    walk(a[k], b[k], f"{at}.{k}" if at else str(k))
                if len(found) >= limit:
                    return
            return
        if isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                found.append(f"{at}: {len(a)} items -> {len(b)} items")
                return
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{at}[{i}]")
            return
        if a != b:
            found.append(f"{at or 'the state'}: {_short(a)} -> {_short(b)}")

    walk(approved, here, path)
    return found[:limit]


def _short(value) -> str:
    text = repr(value)
    return text if len(text) <= 60 else text[:57] + "..."
