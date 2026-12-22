"""SVG reading, our own parser (Phase 2 chunk 6 item X6; decisions 161 and 162; no Qt).

``read_svg(path)`` turns an SVG file into an ``ImportedDrawing`` (``core.sketch.imported``) in millimetres, as the W3C
rules give its geometry (SVG 1.1's coordinate systems, transforms and paths; CSS's 96 pixels to the inch), the proven
leader's (the SPEC's X6):

- The size: the root's ``width`` and ``height`` with their units (mm, cm, in, pt, pc, px, Q; no unit is pixels at 96
  to the inch) and its ``viewBox`` with ``preserveAspectRatio`` (xMidYMid meet by default) give the millimetres of a
  user unit (decision 162, Confirm row DX14); a width or height given in percent, or missing, takes the viewBox's
  size in pixels; with no viewBox a user unit is a pixel.
- Y is flipped: the file's Y runs down, the sketch's up; the file's origin is the sketch's (Insert SVG centres it).
- Elements: ``path`` (M L H V C S Q T A Z, absolute and relative, the arc flags packed or not), ``rect`` (rounded
  corners too), ``circle``, ``ellipse``, ``line``, ``polyline``, ``polygon``, ``g`` and a nested ``svg``, and ``use``
  of any of them or of a ``symbol``, each through its ``transform`` (matrix, translate, scale, rotate about a point,
  skewX, skewY, chained) and every ancestor's. A line stays a line; a circle or arc stays one while its transform keeps
  it round, else it becomes an ellipse or elliptical arc; cubic and quadratic Beziers become control-point splines of
  degree 3 and 2 on their own control points, exactly.
- Stroke, fill and style are ignored, geometry only (Confirm row DX18). ``text`` is skipped and counted (decision 161,
  a labelled departure), as are ``image`` and any element JJ CAD does not draw, by name; the elements that never draw
  (``defs``, ``title``, gradients, ``style``...) are passed over without a count.
- Inkscape's layers (a ``g`` with ``inkscape:groupmode="layer"``) name the layer of what they hold, by their label;
  everything else is on layer 0.
- ``switch`` draws its first child whose test attributes hold (SVG 1.1 5.8: no extension is supported, every feature
  passes, English is the language), as Illustrator's files need; a viewport's missing or percentage width and height
  are of the nearest viewport's, and a root with one size takes the other from its viewBox's ratio.
- A file that is not XML (an entity bomb among them: Python's expat stops it, and fetches no external entity), or
  whose root is not ``svg``, or that cannot be opened, is refused in one plain sentence; a path whose data breaks off keeps the segments before the break, as the W3C's error rule says, and the
  drawing's notes say so; an element with a length, transform or reference it cannot read is counted, the rest of the
  file read, and a ``use`` that refers to what holds it, directly or through other uses, draws nothing (the W3C's
  circular reference).
- Damage (item E20's fuzz, ``tests/unit/test_svg_fuzz.py``): a file in an encoding Python does not know is refused as
  one that is not XML; a shape holding a number no drawing has (infinity, not-a-number, or further out than
  ``imported.LARGEST``) is skipped and counted as damaged; anything else a damaged file makes of the reader is the
  same one-sentence refusal. ``read_svg`` gives a drawing or raises ``ImportFileError``, nothing else.
- A crafted file (Phase 2.5 item E15; decisions 615 (c) and 616 (b)). ``use`` draws a piece again wherever it is named, so
  sixteen levels of two ask for 65,536 copies from a thousand bytes. The walk counts its work as it does it and marks
  every element it reaches, once, at any depth (``_Reader.reach``): an element's first reach is the file's own,
  bounded by the file's size, and every reach after it is counted, whichever ``use`` came there and whatever the
  element holds: the pieces it works on, drawn or too small to draw (``step``), against ``imported.EXPANDED_MOST``;
  itself, against ``imported.REACHED_MOST``; and the characters of it read again, its attributes' values, against
  ``imported.FOLLOWED_MOST``. The three are fixed, whatever the file's size (decision 616 (b)). Past any of them the
  file is refused in one sentence, nothing of it kept (a thousand copies of one path are an ordinary drawing and are
  read; a page of text drawn glyph by glyph waits for item E28). A path's data, a polyline's points and a transform are parsed once for an element (``once``), so a copy costs
  the pieces it draws, not the reading of them again; a ``switch`` counts each child it tests; whether a ``use`` refers
  to what holds it is two comparisons at any depth (``holds``). An internal entity can hold a hundred lines and be named
  a hundred times, and expat's own guard starts only past 8 MiB of growth (a 406-byte file gave 200,000 lines): what
  the parser builds is counted as it is built (``_Counted``) and refused once it passes ``GROWN_TIMES`` the file's own
  size and ``GROWN_SPARE`` more, which no file without such entities can reach; Illustrator's entities, which hold a
  namespace's address each, grow a file by a few bytes and are read.
"""

from __future__ import annotations

import logging
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from jjcad.core.errors import coded
from jjcad.core.sketch.imported import (
    EXPANDED_MOST,
    most_again,
    most_while_read,
    FOLLOWED_MOST,
    QUOTED_MOST,  # noqa: F401 - the readers' one figure, named here as it was
    REACHED_MOST,
    ImportedDrawing,
    ImportFileError,
    Told,
    clipped as _clipped,
    on_its_own_thread,
    run_nested,
    too_many_drawn,
    too_many_followed,
    too_many_reached,
)
from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Line

log = logging.getLogger(__name__)

TAU = 2 * math.pi
PX_MM = 25.4 / 96  # CSS's pixel
UNIT_MM = {"": PX_MM, "px": PX_MM, "mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6, "q": 0.25}
SMALL = 1e-9  # a piece this short in millimetres is too small to draw
ROUND = 1e-9  # a transformed circle whose axes differ by less than this share of their length stays a circle
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
INKSCAPE = "{http://www.inkscape.org/namespaces/inkscape}"
QUIET = frozenset(
    {
        "defs",
        "title",
        "desc",
        "metadata",
        "style",
        "script",
        "symbol",
        "clipPath",
        "mask",
        "pattern",
        "marker",
        "linearGradient",
        "radialGradient",
        "filter",
        "namedview",
        "font",
        "font-face",
        "cursor",
        "view",
    }
)
TEXT = frozenset({"text"})
LANGUAGES = ("en",)  # systemLanguage: the user's language (SVG 1.1 5.8.5)


def _conditions_hold(el) -> bool:
    """SVG 1.1 5.8's test attributes: JJ CAD supports no extension, so a ``requiredExtensions`` fails; every
    ``requiredFeatures`` passes, as SVG 2 and the browsers take it; a ``systemLanguage`` passes for English."""
    if el.get("requiredExtensions") is not None:
        return False
    languages = el.get("systemLanguage")
    if languages is None:
        return True
    return any(lang.strip().lower().split("-")[0] in LANGUAGES for lang in languages.split(","))


MAX_USE_DEPTH = 32  # a ``use`` chain this deep is taken as a loop
GROWN_TIMES = 10  # what the parser builds from a file may be this many times the file's own size, and
GROWN_SPARE = 4096  # this many bytes more (a small file's few short entities)


class _Counted(ET.TreeBuilder):
    """The tree builder, counting what it builds: 4 bytes an element (the shortest one written, ``<a/>``), its
    attributes' names and values and its text. With no entity or attribute default of the file's own, what is built
    stays within a few times the file's size (a namespaced attribute's name is built longer than written,
    ``xlink:href`` 34 characters for 10; a tag's name is not counted), so only an expansion reaches ``allowed``, ten
    times the size and more; ``refusal`` is raised then, the file's own sentence."""

    def __init__(self, allowed: int, refusal: ImportFileError) -> None:
        super().__init__()
        self.grown, self.allowed, self.refusal = 0, allowed, refusal

    def start(self, tag, attrs):
        self.grown += 4 + sum(map(len, attrs.values())) + sum(map(len, attrs))  # the names too: a DTD's defaulted attributes cost nothing written
        if self.grown > self.allowed:
            raise self.refusal
        return super().start(tag, attrs)

    def data(self, data):
        self.grown += len(data)
        if self.grown > self.allowed:
            raise self.refusal
        return super().data(data)

# ---------------------------------------------------------------------------- transforms
# an affine transform as (a, b, c, d, e, f): x' = a x + c y + e, y' = b x + d y + f (SVG's matrix order)
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def compose(m, n):
    """``m`` after ``n``: the transform that applies ``n`` first."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def apply(m, x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
# No "(" inside the brackets, and nothing given back once taken (``*+``): a list of a hundred thousand "matrix(" with
# no ")" is found wrong in one pass, where each "(" once had the rest of the text read again for its ")" (item E15)
_TRANSFORM = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*+\(([^()]*+)\)")
def parse_transform(text: str | None):
    """An SVG ``transform`` list as one transform; ``ValueError`` for one it cannot read."""
    m = IDENTITY
    if not text or not text.strip():
        return m
    rest = _TRANSFORM.sub("", text).replace(",", " ").strip()
    if rest:
        raise ValueError(f"the transform {_clipped(text)!r} is not one SVG knows")
    for name, args in _TRANSFORM.findall(text):
        v = [float(x) for x in _NUMBER.findall(args)]
        if name == "matrix" and len(v) == 6:
            t = tuple(v)
        elif name == "translate" and len(v) in (1, 2):
            t = (1.0, 0.0, 0.0, 1.0, v[0], v[1] if len(v) == 2 else 0.0)
        elif name == "scale" and len(v) in (1, 2):
            t = (v[0], 0.0, 0.0, v[1] if len(v) == 2 else v[0], 0.0, 0.0)
        elif name == "rotate" and len(v) in (1, 3):
            r = math.radians(v[0])
            t = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0.0, 0.0)
            if len(v) == 3:
                t = compose(compose((1.0, 0.0, 0.0, 1.0, v[1], v[2]), t), (1.0, 0.0, 0.0, 1.0, -v[1], -v[2]))
        elif name == "skewX" and len(v) == 1:
            t = (1.0, 0.0, math.tan(math.radians(v[0])), 1.0, 0.0, 0.0)
        elif name == "skewY" and len(v) == 1:
            t = (1.0, math.tan(math.radians(v[0])), 0.0, 1.0, 0.0, 0.0)
        else:
            raise ValueError(f"the transform {name}({_clipped(args)}) has the wrong number of values")
        m = compose(m, t)
    return m


def conic_image(m, center, axes, t0: float, t1: float):
    """The ellipse arc ``center + axes [cos t, sin t]`` for t from ``t0`` to ``t1`` (``axes`` a 2 x 2 as two columns)
    under ``m``: (centre, major, minor, angle, s0, s1) with the image's own parameter running s0 to s1, s1 > s0 (the
    2 x 2 singular value split in closed form: N = R(phi) diag(sx, sy) R(theta))."""
    a, b, c, d, _e, _f = m
    (u1, u2), (v1, v2) = axes  # the two columns
    n00, n01, n10, n11 = a * u1 + c * u2, a * v1 + c * v2, b * u1 + d * u2, b * v1 + d * v2
    e_, f_, g_, h_ = (n00 + n11) / 2, (n00 - n11) / 2, (n10 + n01) / 2, (n10 - n01) / 2
    q, r = math.hypot(e_, h_), math.hypot(f_, g_)
    sx, sy = q + r, q - r
    a1, a2 = math.atan2(g_, f_), math.atan2(h_, e_)
    theta, phi = (a2 - a1) / 2, (a2 + a1) / 2
    sign = 1.0 if sy >= 0 else -1.0
    s0, s1 = sign * (t0 + theta), sign * (t1 + theta)
    if s1 < s0:
        s0, s1 = s1, s0
    return apply(m, *center), sx, abs(sy), phi, s0, s1


# ---------------------------------------------------------------------------- lengths
# Each part takes all it can and gives nothing back (``++``, ``*+``, ``?+``): a length of a hundred thousand digits
# and a stray character is found wrong in one pass, where every split of the digits was once tried in turn (item E15)
_LENGTH = re.compile(r"^\s*+([-+]?(?:\d++\.?+\d*+|\.\d++)(?:[eE][-+]?\d++)?+)\s*+([a-zA-Z%]*+)\s*+$")


def length_mm(text: str | None) -> float | None:
    """A root ``width`` or ``height`` in millimetres; None for none, a percentage or a unit not of length."""
    if text is None:
        return None
    match = _LENGTH.match(text)
    if not match:
        raise ValueError(f"the size {_clipped(text)!r} is not a length")
    unit = match.group(2).lower()
    if unit not in UNIT_MM:
        return None  # percent, em, ex: no absolute size
    return float(match.group(1)) * UNIT_MM[unit]


def stated_unit(*sizes: str | None) -> str | None:
    """The unit a root's ``width``, else its ``height``, is given in (``mm``, ``in``, ``pt``...), for the design made
    by opening the file (item E19, decision 298); None when neither names a unit of length: a bare number and ``px``
    are pixels, which state no size in the world."""
    for text in sizes:
        match = _LENGTH.match(text) if text else None
        unit = match.group(2).lower() if match else ""
        if unit in UNIT_MM and unit not in ("", "px"):
            return unit
    return None


def numbers(text: str | None) -> list[float]:
    return [float(x) for x in _NUMBER.findall(text or "")]


def viewport(width_mm: float | None, height_mm: float | None, view_box: str | None, aspect: str | None):
    """The transform from user units to millimetres (Y still down) for a viewport of ``width_mm`` by ``height_mm``
    showing ``view_box`` as ``aspect`` says (the W3C's 7.8 rules)."""
    box = numbers(view_box) if view_box else []
    if len(box) != 4 or box[2] <= 0 or box[3] <= 0:
        return (PX_MM, 0.0, 0.0, PX_MM, 0.0, 0.0)  # no viewBox: a user unit is a pixel
    vx, vy, vw, vh = box
    w = width_mm if width_mm is not None else vw * PX_MM
    h = height_mm if height_mm is not None else vh * PX_MM
    sx, sy = w / vw, h / vh
    words = (aspect or "xMidYMid meet").split()
    if words and words[0] == "defer":  # "defer" is for an image's own ratio; here it changes nothing
        words = words[1:]
    align = words[0] if words else "xMidYMid"
    if align == "none":
        return (sx, 0.0, 0.0, sy, -vx * sx, -vy * sy)
    s = max(sx, sy) if len(words) > 1 and words[1] == "slice" else min(sx, sy)
    shares = {"Min": 0.0, "Mid": 0.5, "Max": 1.0}
    ax = shares.get(align[1:4], 0.5)
    ay = shares.get(align[5:8], 0.5)
    return (s, 0.0, 0.0, s, -vx * s + (w - vw * s) * ax, -vy * s + (h - vh * s) * ay)


# ---------------------------------------------------------------------------- paths
COMMANDS = "MmLlHhVvCcSsQqTtAaZz"


class PathDataError(ValueError):
    """Path data that does not read, said in plain English."""

    code = "import.svg.path"


class _Scanner:
    """Path data read a number or a flag at a time (the W3C's grammar: separators optional where unambiguous, an arc's
    flags packed against what follows, "1.5.5" two numbers)."""

    def __init__(self, d: str) -> None:
        self.d, self.i = d, 0

    def _skip(self) -> None:
        while self.i < len(self.d) and self.d[self.i] in " \t\r\n,":
            self.i += 1

    def command(self) -> str | None:
        """The command letter next, consumed; None when a number comes next or the data ends."""
        self._skip()
        if self.i < len(self.d) and self.d[self.i] in COMMANDS:
            self.i += 1
            return self.d[self.i - 1]
        return None

    def at_end(self) -> bool:
        self._skip()
        return self.i >= len(self.d)

    def number(self) -> float:
        self._skip()
        match = _NUMBER.match(self.d, self.i)
        if not match:
            raise PathDataError(f"a number is missing at character {self.i + 1}")
        self.i = match.end()
        return float(match.group())

    def flag(self) -> float:
        self._skip()
        if self.i >= len(self.d) or self.d[self.i] not in "01":
            raise PathDataError(f"an arc flag is not 0 or 1 at character {self.i + 1}")
        self.i += 1
        return float(self.d[self.i - 1])


def path_segments(d: str):
    """The path data as absolute segments: ("line", p, q), ("cubic", p, c1, c2, q), ("quad", p, c, q), ("arc", p, rx,
    ry, rotation, large, sweep, q); and whether it broke off at an error (the segments before it kept)."""
    scan = _Scanner(d)
    segs: list[tuple] = []
    cur = start = (0.0, 0.0)
    last_cubic = last_quad = None
    command = None
    try:
        while not scan.at_end():
            letter = scan.command()
            if letter is not None:
                if command is None and letter not in "Mm":
                    raise PathDataError("the data does not start with a move")  # the W3C's error: nothing drawn
                command = letter
                if command in "Zz":
                    if math.dist(cur, start) > 0:
                        segs.append(("line", cur, start))
                    cur = start
                    last_cubic = last_quad = None
                    continue
            elif command is None or command in "Zz":
                raise PathDataError("a number comes where a command should")
            rel = command.islower()
            up = command.upper()
            ox, oy = cur if rel else (0.0, 0.0)
            if up == "M":
                p = (ox + scan.number(), oy + scan.number())
                cur = start = p
                command = "l" if rel else "L"  # further pairs are lines
                last_cubic = last_quad = None
            elif up == "L":
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("line", cur, p))
                cur, last_cubic, last_quad = p, None, None
            elif up == "H":
                p = (ox + scan.number(), cur[1])
                segs.append(("line", cur, p))
                cur, last_cubic, last_quad = p, None, None
            elif up == "V":
                p = (cur[0], oy + scan.number())
                segs.append(("line", cur, p))
                cur, last_cubic, last_quad = p, None, None
            elif up == "C":
                c1 = (ox + scan.number(), oy + scan.number())
                c2 = (ox + scan.number(), oy + scan.number())
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("cubic", cur, c1, c2, p))
                cur, last_cubic, last_quad = p, c2, None
            elif up == "S":
                c1 = (2 * cur[0] - last_cubic[0], 2 * cur[1] - last_cubic[1]) if last_cubic else cur
                c2 = (ox + scan.number(), oy + scan.number())
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("cubic", cur, c1, c2, p))
                cur, last_cubic, last_quad = p, c2, None
            elif up == "Q":
                c = (ox + scan.number(), oy + scan.number())
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("quad", cur, c, p))
                cur, last_cubic, last_quad = p, None, c
            elif up == "T":
                c = (2 * cur[0] - last_quad[0], 2 * cur[1] - last_quad[1]) if last_quad else cur
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("quad", cur, c, p))
                cur, last_cubic, last_quad = p, None, c
            else:  # A
                rx, ry, rotation = abs(scan.number()), abs(scan.number()), scan.number()
                large, sweep = scan.flag(), scan.flag()
                p = (ox + scan.number(), oy + scan.number())
                segs.append(("arc", cur, rx, ry, rotation, large, sweep, p))
                cur, last_cubic, last_quad = p, None, None
    except PathDataError as exc:
        log.debug("path data broke off: %s", exc)  # the drawing's notes count the paths; a line for each would grow the log with the file
        return segs, True
    return segs, False


def arc_centre(p, rx: float, ry: float, rotation: float, large: float, sweep: float, q):
    """The W3C's endpoint-to-centre conversion (SVG 1.1 F.6.5, radii scaled up as F.6.6 says): (centre, axes as two
    columns, t0, t1) with t1 > t0, or None when the arc is a straight line (a zero radius) or nothing (ends equal)."""
    if math.dist(p, q) == 0.0:
        return None
    if rx == 0.0 or ry == 0.0:
        return "line"
    phi = math.radians(rotation)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx, dy = (p[0] - q[0]) / 2, (p[1] - q[1]) / 2
    x1, y1 = cos_p * dx + sin_p * dy, -sin_p * dx + cos_p * dy
    lam = (x1 / rx) ** 2 + (y1 / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    k = math.sqrt(max(0.0, num / den)) * (-1.0 if large == sweep else 1.0)
    cx1, cy1 = k * rx * y1 / ry, -k * ry * x1 / rx
    cx, cy = cos_p * cx1 - sin_p * cy1 + (p[0] + q[0]) / 2, sin_p * cx1 + cos_p * cy1 + (p[1] + q[1]) / 2
    t0 = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    t_end = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx)
    delta = (t_end - t0) % TAU
    if not sweep:
        delta -= TAU
    axes = ((rx * cos_p, rx * sin_p), (-ry * sin_p, ry * cos_p))
    return (cx, cy), axes, min(t0, t0 + delta), max(t0, t0 + delta)


# ---------------------------------------------------------------------------- the elements
CONTAINERS = frozenset({"g", "a"})
FLIP = (1.0, 0.0, 0.0, -1.0, 0.0, 0.0)  # the file's Y runs down, the sketch's up


def _local(tag) -> tuple[str, str]:
    """(namespace, local name) of an element's tag; a comment or processing instruction has no string tag."""
    if not isinstance(tag, str):
        return ("other", "")
    if tag.startswith("{"):
        ns, _, name = tag[1:].partition("}")
        return ns, name
    return "", tag


def _user(text: str | None, default: float = 0.0) -> float:
    """An attribute's length in user units (a pixel); a unit of length converted (``10mm``), a percentage refused."""
    if text is None or not text.strip():
        return default
    match = _LENGTH.match(text)
    if not match:
        raise ValueError(f"{_clipped(text)!r} is not a length")
    unit = match.group(2).lower()
    if unit not in UNIT_MM:
        raise ValueError(f"{_clipped(text)!r} is not a length JJ CAD reads (percent and font units are not)")
    return float(match.group(1)) * UNIT_MM[unit] / PX_MM


def _collinear_between(a, p, b) -> bool:
    """True when ``p`` lies on the segment ``a``-``b`` within ``SMALL``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length < SMALL:
        return math.dist(a, p) < SMALL
    u = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (length * length)
    return -1e-12 <= u <= 1 + 1e-12 and abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / length < SMALL


def own_at_most(elements) -> int:
    """No fewer pieces than ``elements`` can draw once, read off them with no walk: a rectangle eight (its corners
    rounded), a path one for each character (``z`` is a piece), a polyline one for each four, any other shape and a
    ``use`` one."""
    most = 0
    for el in elements:
        name = el.tag.rpartition("}")[2] if isinstance(el.tag, str) else ""
        if name == "rect":
            most += 8
        elif name == "path":
            most += len(el.get("d") or "")
        elif name in ("polyline", "polygon"):
            most += 1 + len(el.get("points") or "") // 4
        elif name in ("circle", "ellipse", "line", "use"):
            most += 1
    return most


class _Reader:
    def __init__(self, name: str, root, viewport_size: tuple[float, float], most: int | None = None) -> None:
        # the count from which the rule is asked; ``most``: what the caller takes drawn again at most (``read_svg``)
        self.at_once = EXPANDED_MOST if most is None else min(most, EXPANDED_MOST)
        self.drawing = ImportedDrawing(name, unit="mm", noun=("element", "elements"))
        self.ids: dict = {}
        # Each element's place in the file's order and its last descendant's, worked out once: whether one element
        # holds another is two comparisons, whatever the depth (``holds``; a climb to the root at every ``use`` cost
        # the depth each time, item E15's check).
        self.place: dict = {}
        self.last: dict = {}
        self.names: dict = {}  # each element's (namespace, local name), read from its tag once: a reach never reads it again
        tags: dict = {}  # one pair of strings for every element of one tag
        order = list(root.iter())
        for at, el in enumerate(order):
            self.place[el] = at
            self.ids.setdefault(el.get("id"), el)  # the first of two elements with one id wins, as browsers take it
            named = tags.get(el.tag)
            if named is None:
                named = tags[el.tag] = _local(el.tag)
            self.names[el] = named
        for el in reversed(order):  # a child comes after its parent, so its last descendant is known first
            self.last[el] = self.last[el[-1]] if len(el) else self.place[el]
        self.using: list = []  # the elements a use is drawing now, outermost first
        self.sizes = [viewport_size]  # the nearest viewport's width and height in its user units, innermost last
        self.broken = 0
        # The work counted as it is done (item E15; decision 615 (c)). Every element the walk reaches is marked,
        # once, at any depth: its first reach is the file's own, bounded by the file's size, and each reach after it
        # is counted, itself (``elements``), the characters of it read again (``followed``) and the pieces it works
        # on (``expanded``), each against the most any file may ask for.
        self.reached: set = set()  # every element the walk has reached
        self.again = False  # whether the shape being drawn now was reached before
        self.expanded = 0  # pieces worked on again, drawn or too small to draw
        self.own = 0  # pieces worked on the first time and use elements reached the first time: what the file draws once
        # What the walk may draw again before it has counted all the file draws once (``imported.most_while_read``): where
        # the most its elements could draw would earn the file no more than the floor, the floor itself, so a crafted file
        # of a thousand bytes is refused at it and not half a million pieces later (item E28).
        self.while_read = self.at_once if most_again(own_at_most(order), most) == self.at_once else most_while_read(most)
        self.elements = 0  # elements reached again
        self.followed = 0  # characters read again
        self.markups: dict = {}  # each element's own markup, in characters, once counted
        self.told = Told(log, "elements")  # the log's lines about single elements, a few of them (``imported.Told``)
        self.parsed: dict = {}  # (element, attribute) -> what ``once`` made of it

    def add(self, entity, layer: str) -> None:
        self.drawing.add(entity, layer)

    def skip(self, kind: str) -> None:
        self.drawing.skipped[kind] += 1

    def reach(self, el) -> bool:
        """Mark ``el`` reached; True, and counted, when it was reached before (by a ``use``, at any depth)."""
        if el not in self.reached:
            self.reached.add(el)
            return False
        self.count(el)
        return True

    def count(self, el) -> None:
        """One element reached again, drawn or not: itself, and its markup read again."""
        self.elements += 1
        if self.elements > REACHED_MOST:
            raise too_many_reached(self.drawing.name)
        self.followed += self.markup(el)
        if self.followed > FOLLOWED_MOST:
            raise too_many_followed(self.drawing.name)

    def markup(self, el) -> int:
        """The characters of ``el`` a reach reads again, its children apart: its attributes' values, but those
        parsed once for the element (``ONCE``). One rule for every element, whatever it draws: all the walk reads of
        an element at a reach is within this (its tag is read once, ``names``; its text never)."""
        size = self.markups.get(el)
        if size is None:
            size = self.markups[el] = _values(el)
        return size

    def once(self, el, key: str, parse):
        """``parse`` of the attribute ``key`` of ``el``, worked out the first time and kept, so an element reached
        again costs what it draws and not the reading of its text again; a ``ValueError`` is kept and raised at
        every reach, as it would be raised were the text read again."""
        slot = (el, key)
        made = self.parsed.get(slot, self)
        if made is self:
            try:
                made = parse(el.get(key))
            except ValueError as exc:
                made = exc
            self.parsed[slot] = made
        if isinstance(made, ValueError):
            raise made.with_traceback(None)  # the kept refusal itself, its trace begun anew so that it never grows
        return made

    def step(self) -> None:
        """One piece worked on, drawn or found too small to draw: counted when its element was reached before."""
        if not self.again:
            self.own += 1
            return
        self.expanded += 1
        if self.expanded > self.while_read:
            raise too_many_drawn(self.drawing.name, "use elements", own=0 if self.while_read == self.at_once else math.inf)

    # -- the walk ------------------------------------------------------------------------------------------------
    def walk(self, el, m, layer: str, depth: int = 0) -> None:
        """``el`` and all it holds, drawn through ``m``. What an element holds is walked from a list of the walks
        still open (``imported.run_nested``), never by a call within a call: a read's calls stand no deeper for a
        file nested deep than for a flat one."""
        nested = self.element(el, m, layer, depth)
        if nested is not None:
            run_nested(nested)

    def element(self, el, m, layer: str, depth: int):
        """One element reached: marked, and counted when a ``use`` has brought the walk here before. A shape, a text
        or a kind JJ CAD does not draw is dealt with here. Of an element that holds others (a group, a ``switch``, a
        nested ``svg``, a ``use``) its own part is done here, and the walk of what it holds is given back for
        ``run_nested`` to run: a generator, or None when there is nothing more to walk."""
        again = self.reach(el)  # marked, and counted when a ``use`` has brought the walk here before
        ns, name = self.names[el]
        if ns not in ("", SVG_NS) or not name or name in QUIET or not _conditions_hold(el):
            return None  # another program's data (Inkscape's, Sodipodi's), what never draws, or a test attribute failing (5.8)
        try:
            m = compose(m, self.once(el, "transform", parse_transform))
            if name in CONTAINERS:
                if el.get(f"{INKSCAPE}groupmode") == "layer":
                    layer = el.get(f"{INKSCAPE}label") or el.get("id") or layer
                return self.children(el, m, layer, depth) if len(el) else None
            if name == "switch":
                return self.switch(el, m, layer, depth, again)
            if name == "svg":  # a nested viewport, placed in the parent's user units
                inner = compose(m, (1.0, 0.0, 0.0, 1.0, _user(el.get("x")), _user(el.get("y"))))
                return self.viewport_children(el, inner, layer, depth, el.get("width"), el.get("height"))
            if name == "use":
                if not again:
                    self.own += 1  # a reference of the file's own, which draws
                return self.use(el, m, layer, depth)
            if name in TEXT:
                self.skip("text")
            elif name in SHAPES:
                self.again = again
                SHAPES[name](self, el, m, layer)
            else:
                self.skip(name)
        except ImportFileError:  # the whole file's refusal (``count``), not this element's
            raise
        except ValueError as exc:  # a length, a transform or a reference it cannot read: that element only
            self.told(logging.INFO, "%.60s %.60s skipped: %.200s", name, el.get("id", ""), exc)
            self.skip("unreadable")
        return None

    def children(self, el, m, layer: str, depth: int):
        """The walk of what ``el`` holds, in the file's order: each child reached (``element``), and the walk of what it holds in
        turn yielded for ``run_nested``."""
        for child in el:
            nested = self.element(child, m, layer, depth)
            if nested is not None:
                yield nested

    def switch(self, el, m, layer: str, depth: int, again: bool):
        """SVG 1.1 5.8: the first direct child whose conditions hold, and no other."""
        for child in el:
            child_ns, child_name = self.names[child]
            if child_ns in ("", SVG_NS) and child_name and child_name not in QUIET and _conditions_hold(child):
                nested = self.element(child, m, layer, depth)
                if nested is not None:
                    yield nested
                break
            if again:  # a child tested and passed over: read again as the switch is
                self.count(child)

    def _extent(self, text: str | None, whole: float) -> float:
        """A viewport's width or height: missing, ``auto`` or a percentage are of the nearest viewport's (SVG 1.1 5.1.2,
        5.6: "100%" by default)."""
        if text is None or not text.strip() or text.strip() == "auto":
            return whole
        if text.strip().endswith("%"):
            return float(text.strip()[:-1]) / 100 * whole
        return _user(text)

    def viewport_children(self, el, m, layer: str, depth: int, width: str | None, height: str | None):
        """The walk of what a viewport holds (a nested ``svg``, a ``symbol`` a ``use`` draws), its size and its
        viewBox read here and now: a generator for ``run_nested``."""
        outer_w, outer_h = self.sizes[-1]
        w, h = self._extent(width, outer_w), self._extent(height, outer_h)
        box = numbers(el.get("viewBox"))
        if len(box) == 4 and box[2] > 0 and box[3] > 0:
            if w <= 0 or h <= 0:  # no viewport size known (a root with no size and no viewBox): the viewBox's own, in pixels
                w, h = box[2], box[3]
            fit = viewport(w * PX_MM, h * PX_MM, el.get("viewBox"), el.get("preserveAspectRatio"))
            m = compose(m, compose((1 / PX_MM, 0.0, 0.0, 1 / PX_MM, 0.0, 0.0), fit))  # viewport() works in mm
            w, h = box[2], box[3]
        return self._within(el, m, layer, depth, (w, h))

    def _within(self, el, m, layer: str, depth: int, size: tuple[float, float]):
        self.sizes.append(size)
        try:
            yield from self.children(el, m, layer, depth)
        finally:
            self.sizes.pop()

    def use(self, el, m, layer: str, depth: int):
        """What a ``use`` draws, found and checked here and now; its walk is given back, a generator for ``run_nested``."""
        href = el.get(XLINK_HREF) or el.get("href") or ""
        target = self.ids.get(href[1:]) if href.startswith("#") else None
        if target is None:
            raise ValueError(f"use refers to {_clipped(href)!r}, which is not in the file")
        if target in self.using or self.holds(target, el) or depth >= MAX_USE_DEPTH:  # the W3C's circular reference: an error
            raise ValueError("use refers to itself through its own content")
        m = compose(m, (1.0, 0.0, 0.0, 1.0, _user(el.get("x")), _user(el.get("y"))))
        if self.names[target][1] == "symbol":
            self.reach(target)  # a symbol is reached here, never by the walk: its viewBox is read at each reach
            held = self.viewport_children(target, m, layer, depth + 1, el.get("width"), el.get("height"))
            return self._used(target, lambda: held)
        return self._used(target, lambda: self.element(target, m, layer, depth + 1))

    def _used(self, target, reached):
        """The walk of a ``use``'s target while it is in use: ``reached()`` reaches it then (a symbol's children,
        their viewport read already; any other element itself) and gives the walk of what it holds, or None."""
        self.using.append(target)
        try:
            nested = reached()
            if nested is not None:
                yield nested
        finally:
            self.using.pop()

    def holds(self, outer, el) -> bool:
        """True when ``el`` is ``outer`` or inside it: its place in the file's order lies within ``outer``'s span."""
        return self.place[outer] <= self.place[el] <= self.last[outer]

    # -- the pieces ----------------------------------------------------------------------------------------------
    def line(self, m, p, q, layer: str) -> None:
        self.step()
        self._line(m, p, q, layer)

    def _line(self, m, p, q, layer: str) -> None:
        a, b = apply(m, *p), apply(m, *q)
        if math.dist(a, b) < SMALL:
            self.skip("small")
            return
        self.add(Line("", start=a, end=b), layer)

    def bezier(self, m, points, layer: str) -> None:
        self.step()
        poles = [apply(m, *p) for p in points]
        if max(math.dist(poles[0], p) for p in poles[1:]) < SMALL:
            self.skip("small")
            return
        if all(_collinear_between(poles[0], p, poles[-1]) for p in poles[1:-1]):
            self._line(m, points[0], points[-1], layer)  # a straight Bezier, as Inkscape writes some lines: its chord
            return
        degree = len(poles) - 1
        self.add(BSpline("", poles=poles, knots=[0.0, 1.0], mults=[degree + 1, degree + 1], degree=degree), layer)

    def conic(self, m, centre, axes, t0: float, t1: float, layer: str) -> None:
        self.step()
        c, major, minor, angle, s0, s1 = conic_image(m, centre, axes, t0, t1)
        if minor < SMALL:
            self.skip("small")
            return
        whole = s1 - s0 >= TAU - 1e-12
        if major - minor <= ROUND * major:
            if whole:
                self.add(Circle("", center=c, radius=major), layer)
            else:
                self.add(Arc("", center=c, radius=major, start_angle=angle + s0, end_angle=angle + s1), layer)
        elif whole:
            self.add(Ellipse("", center=c, major=major, minor=minor, angle=angle), layer)
        else:
            self.add(EllipseArc("", center=c, major=major, minor=minor, angle=angle, start_param=s0, end_param=s1), layer)

    # -- the elements --------------------------------------------------------------------------------------------
    def path(self, el, m, layer: str) -> None:
        segments, broken = self.once(el, "d", _path_data)
        self.broken += broken
        for seg in segments:
            kind = seg[0]
            if kind == "line":
                self.line(m, seg[1], seg[2], layer)
            elif kind in ("cubic", "quad"):
                self.bezier(m, seg[1:], layer)
            else:
                _k, p, rx, ry, rotation, large, sweep, q = seg
                found = arc_centre(p, rx, ry, rotation, large, sweep, q)
                if found == "line":
                    self.line(m, p, q, layer)
                elif found is None:
                    self.step()  # its ends are one point: the W3C omits the arc (F.6.2); worked on all the same
                else:
                    self.conic(m, *found, layer)

    def rect(self, el, m, layer: str) -> None:
        x, y, w, h = (_user(el.get(k)) for k in ("x", "y", "width", "height"))
        if w <= 0 or h <= 0:
            self.skip("small")
            return
        rx_text, ry_text = el.get("rx"), el.get("ry")
        rx = _user(rx_text) if rx_text not in (None, "", "auto") else None
        ry = _user(ry_text) if ry_text not in (None, "", "auto") else None
        rx, ry = (rx if rx is not None else ry or 0.0), (ry if ry is not None else rx or 0.0)
        rx, ry = min(max(rx, 0.0), w / 2), min(max(ry, 0.0), h / 2)
        if rx <= 0 or ry <= 0:
            corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
            for p, q in zip(corners, corners[1:] + corners[:1]):
                self.line(m, p, q, layer)
            return
        half = math.pi / 2
        axes = ((rx, 0.0), (0.0, ry))
        sides = (((x + rx, y), (x + w - rx, y)), ((x + w, y + ry), (x + w, y + h - ry)), ((x + w - rx, y + h), (x + rx, y + h)), ((x, y + h - ry), (x, y + ry)))
        for p, q in sides:
            if math.dist(p, q) > 0:  # a side the corners meet across is no side
                self.line(m, p, q, layer)
        for centre, t0 in (((x + w - rx, y + ry), -half), ((x + w - rx, y + h - ry), 0.0), ((x + rx, y + h - ry), half), ((x + rx, y + ry), math.pi)):
            self.conic(m, centre, axes, t0, t0 + half, layer)

    def circle(self, el, m, layer: str) -> None:
        r = _user(el.get("r"))
        if r <= 0:
            self.skip("small")
            return
        self.conic(m, (_user(el.get("cx")), _user(el.get("cy"))), ((r, 0.0), (0.0, r)), 0.0, TAU, layer)

    def ellipse(self, el, m, layer: str) -> None:
        rx, ry = _user(el.get("rx")), _user(el.get("ry"))
        if rx <= 0 or ry <= 0:
            self.skip("small")
            return
        self.conic(m, (_user(el.get("cx")), _user(el.get("cy"))), ((rx, 0.0), (0.0, ry)), 0.0, TAU, layer)

    def line_element(self, el, m, layer: str) -> None:
        self.line(m, (_user(el.get("x1")), _user(el.get("y1"))), (_user(el.get("x2")), _user(el.get("y2"))), layer)

    def poly(self, el, m, layer: str, closed: bool) -> None:
        points = self.once(el, "points", _point_pairs)
        for p, q in zip(points, points[1:]):
            self.line(m, p, q, layer)
        if closed and len(points) > 2:
            self.line(m, points[-1], points[0], layer)


ONCE = frozenset({"d", "points", "transform"})  # the attributes ``_Reader.once`` parses once for an element


def _values(el) -> int:
    """The characters of an element's attributes' values, but the three parsed once for it."""
    return sum(len(value) for key, value in el.attrib.items() if key not in ONCE)


def _path_data(d: str | None):
    return path_segments(d or "")


def _point_pairs(text: str | None) -> list[tuple[float, float]]:
    values = numbers(text)
    return list(zip(values[0::2], values[1::2]))  # an odd number left over is dropped, as the W3C's error rule says


SHAPES = {
    "path": _Reader.path,
    "rect": _Reader.rect,
    "circle": _Reader.circle,
    "ellipse": _Reader.ellipse,
    "line": _Reader.line_element,
    "polyline": lambda self, el, m, layer: self.poly(el, m, layer, False),
    "polygon": lambda self, el, m, layer: self.poly(el, m, layer, True),
}

NOT_SVG = "{name} could not be read: it is not an SVG file, or it is damaged."


def read_svg(path, most: int | None = None) -> ImportedDrawing:
    """The SVG file at ``path`` as sketch geometry in millimetres (see the module), read on a thread of its own
    (``imported.on_its_own_thread``): the caller waits for it, as before. ``most``: refused past this many pieces
    drawn again, whatever the rule allows the file (``imported.most_again``)."""
    return on_its_own_thread(_read_svg, path, most)


def _read_svg(path, most: int | None = None) -> ImportedDrawing:
    path = Path(path)
    if not path.is_file():
        raise ImportFileError(f"{path} does not exist.")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ImportFileError(f"{path.name} could not be read: {exc.strerror or exc}.") from None
    try:  # expat (2.7.1 here) stops an entity bomb past 8 MiB itself and never fetches an external entity: a ParseError either way
        words = f"{path.name} was not read: its entities grow it past {GROWN_TIMES} times its own size, which no drawing needs."
        grown = coded(ImportFileError(words), "import.file.too_much", detail=f"entity expansion past {GROWN_TIMES} x {len(data)} + {GROWN_SPARE} bytes")
        parser = ET.XMLParser(target=_Counted(GROWN_TIMES * len(data) + GROWN_SPARE, grown))
        parser.feed(data)
        root = parser.close()
    except ImportFileError:
        raise
    except (ET.ParseError, LookupError, ValueError) as exc:  # LookupError: an encoding Python does not know; ValueError: one it cannot use
        log.warning("%s: not XML: %s", path.name, exc)
        root = None
    if root is None or _local(root.tag)[1] != "svg":
        raise ImportFileError(NOT_SVG.format(name=path.name))
    try:
        width, height = length_mm(root.get("width")), length_mm(root.get("height"))
        box = numbers(root.get("viewBox"))
        has_box = len(box) == 4 and box[2] > 0 and box[3] > 0
        if has_box and width is not None and height is None:  # one size given: the other from the viewBox's ratio (CSS's sizing)
            height = width * box[3] / box[2]
        elif has_box and height is not None and width is None:
            width = height * box[2] / box[3]
        size = viewport(width, height, root.get("viewBox"), root.get("preserveAspectRatio"))
        top = compose(compose(FLIP, size), parse_transform(root.get("transform")))
    except ValueError as exc:
        raise ImportFileError(f"{path.name} could not be read: {exc}.") from None
    if has_box:
        whole = (box[2], box[3])
    else:  # no viewBox: user units are pixels, the viewport the root's size in them
        whole = ((width or 0.0) / PX_MM, (height or 0.0) / PX_MM)
    reader = _Reader(path.name, root, whole, most)
    reader.drawing.stated_unit = stated_unit(root.get("width"), root.get("height"))
    try:
        try:
            for child in root:
                reader.walk(child, top, "0")
            if reader.expanded > reader.at_once and reader.expanded > most_again(reader.own, most):  # the rule, on all it draws once
                raise too_many_drawn(path.name, "use elements", own=reader.own)
        finally:
            reader.told.close(path.name)  # how many lines were kept back, said of a read that is refused too
    except ImportFileError:  # the file's ``use`` elements past the most: its own sentence
        raise
    except Exception as exc:  # noqa: BLE001 - whatever a damaged file makes of the reader is the file's fault, said as a refusal (item E20)
        log.warning("%s: the SVG reader failed: %s: %s", path.name, type(exc).__name__, exc, exc_info=True)
        raise coded(ImportFileError(NOT_SVG.format(name=path.name)), "import.file.invalid", detail=f"{type(exc).__name__}: {exc}") from None
    if reader.broken:
        n = reader.broken
        reader.drawing.notes.append(f"{n} path{'s' if n > 1 else ''} in {path.name} had damaged data: the part before the damage was read.")
    skipped = reader.drawing.skipped
    log.info("%s: %d entities read, %d skipped of %d kind%s", path.name, len(reader.drawing.entities), sum(skipped.values()), len(skipped), "" if len(skipped) == 1 else "s")
    return reader.drawing
