"""SVG writing (Phase 2 chunk 6 item X8; a JJ CAD addition, Fusion has none [A10]; no Qt).

``write_svg(sketch, path, options)`` writes a sketch's geometry by the proven leader's rules (the W3C's SVG 1.1 as
Inkscape writes a file in millimetres; PHASE2-PLAN's answer 8; the SPEC's X8):

- Millimetre user units: the root's ``width`` and ``height`` are given in mm and equal its ``viewBox``'s size, so one
  user unit is one millimetre and the file opens at its true size (CSS's 96 pixels to the inch in a browser).
- Y flipped back: the sketch's Y runs up, an SVG's down, so a sketch point (x, y) is written (x, -y).
- The ``viewBox``: the geometry's exact bounding box with a 1 mm margin, so a stroke on the box's edge is drawn whole;
  its top left corner is the page's, where an SVG reader (X6's among them) puts the drawing's origin.
- Numbers to 6 decimals, trailing zeros dropped: a round trip within 0.001 mm (PHASE2-PLAN's answer 8). The ends of
  a short arc of a circle take more (Phase 2.5 item E15, S141): a reader finds an arc's centre from its ends, and
  the rounding of an end moves that centre by the rounding times the radius over the half chord (0.0022 mm for an
  R500 arc of 0.01 degrees at 6 decimals), so an arc piece of under some 11 degrees has its ends written to as many
  decimals as keep the centre it reads back with within ``CENTRE_MM`` (``arc_decimals``), 15 at most.
- Lines and arcs joined end to end (the DXF writer's ``chains``) are one ``path`` each, with ``L`` and arc (``A``)
  commands, a closed chain ending on ``Z`` when its last piece is a line; a circle is a ``circle``, an ellipse an
  ``ellipse`` turned by ``rotate``; an arc or an elliptical arc is ``A`` commands of a quarter turn at most, so its
  rounded ends keep its centre within the round trip (an arc near a half turn would not); splines and the letters of a text (D3 of
  2026-10-27, as the DXF writer's) are cubic or quadratic Bezier commands (``C``, ``Q``), exact for a non-rational
  curve of degree 3 or less (every curve a sketch draws), else within 0.0001 mm (``kernel.bspline2d.bezier_spans``).
- Construction geometry is left out unless asked (the SPEC's X8); asked, it is written in its own group, an Inkscape
  layer named Construction, dashed. Points have no SVG shape and are not written.
- The drawing's stroke is black, 0.25 mm wide, with no fill, so a browser draws the lines; a reader of geometry ignores
  both (Confirm row DX18).

A sketch with nothing to write is refused in words before any file is written.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from pathlib import Path

from jjcad.core.sketch.curve_types import text_pieces
from jjcad.core.sketch.dxf_export import CHAINED, chains
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.imported import bezier_points, entity_points
from jjcad.core.errors import carry
from jjcad.core.sketch.model import Arc, Circle, Ellipse, EllipseArc, Entity, Line, Sketch, SketchError

log = logging.getLogger(__name__)

MARGIN_MM = 1.0  # round the geometry's box, so a stroke on its edge is drawn whole
QUARTER = math.pi / 2  # the largest arc one ``A`` command holds (X8's review, the blocker)
STROKE_MM = 0.25
BEZIER_MM = 1e-4  # a curve no Bezier holds exactly (rational, or of degree 4 or more) is approximated within this
CONSTRUCTION_LAYER = "Construction"
DECIMALS = 6
MOST_DECIMALS = 15  # a double holds no more
CENTRE_MM = 1e-5  # an arc of a circle read back from the file has its centre within this of the sketch's (item E15)
SVG_NS = "http://www.w3.org/2000/svg"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"


@dataclass(frozen=True)
class SvgExportOptions:
    construction: bool = False  # the SPEC's X8: construction geometry left out unless asked


def number(value: float, decimals: int = DECIMALS) -> str:
    """``value`` to 6 decimals (or ``decimals``), trailing zeros and a minus on zero dropped."""
    text = f"{value:.{decimals}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def arc_decimals(radius: float, sweep: float) -> int:
    """The decimals the ends of one ``A`` command of a circle's arc are written to, so that the centre a reader
    finds from them is within ``CENTRE_MM`` of the arc's own: an end rounded at the last decimal turns the chord, and
    the centre with it, by that rounding times the radius over the half chord. 6 for any arc of 12 degrees or more."""
    half = radius * abs(math.sin(sweep / 2))
    decimals = DECIMALS
    while decimals < MOST_DECIMALS and (half <= 0 or radius * 10.0**-decimals > CENTRE_MM * half):
        decimals += 1
    return decimals


def comment_safe(text: str) -> str:
    """``text`` with no "--" in it, which an XML comment may not hold (a sketch named after a DXF layer "Cut--Outer"
    would make the file unreadable: X8's review, finding 7)."""
    while "--" in text:
        text = text.replace("--", "- -")
    return text


class _Writer:
    def __init__(self, sketch: Sketch, options: SvgExportOptions) -> None:
        self.sketch, self.options = sketch, options
        self.normal: list[str] = []  # the elements, each one line
        self.construction: list[str] = []
        self.points: list[tuple[float, float]] = []  # the box's points, in sketch millimetres

    @staticmethod
    def xy(point: tuple[float, float], decimals: int = DECIMALS) -> str:
        return f"{number(point[0], decimals)},{number(-point[1], decimals)}"

    @staticmethod
    def decimals_of(e: Entity) -> int:
        """The decimals ``e``'s ends are written to: a short arc of a circle's own (``arc_decimals``, by the pieces
        ``arc_commands`` writes it in), 6 for anything else."""
        if not isinstance(e, Arc):
            return DECIMALS
        sweep = abs(e.end_angle - e.start_angle)
        return arc_decimals(e.radius, sweep / max(1, math.ceil(sweep / QUARTER - 1e-9)))

    def out(self, entity: Entity) -> list[str]:
        return self.construction if entity.linetype == "construction" else self.normal

    def written(self, entity: Entity) -> bool:
        return entity.type != "point" and (entity.linetype != "construction" or self.options.construction)

    # -- the entities ------------------------------------------------------------------------------------------------
    def write(self) -> None:
        entities = [e for e in self.sketch.entities.values() if self.written(e)]
        for layer_construction in (False, True):  # chains never cross the two groups
            ids = [e.id for e in entities if e.type in CHAINED and (e.linetype == "construction") == layer_construction]
            for chain, closed in chains(self.sketch, ids):
                self.chain(chain, closed)
        for e in entities:
            if e.type not in CHAINED:
                self.entity(e)

    def chain(self, chain: list[tuple[str, bool]], closed: bool) -> None:
        entities = [self.sketch.entities[entity_id] for entity_id, _forward in chain]
        first, forward = entities[0], chain[0][1]
        start = first.start if forward else first.end  # type: ignore[attr-defined]
        needs = [self.decimals_of(e) for e in entities]  # a joint is an end of both its pieces: written to the finer one's decimals
        commands = [f"M {self.xy(start, max(needs[0], needs[-1]) if closed else needs[0])}"]
        for k, ((_entity_id, forward), e) in enumerate(zip(chain, entities)):
            self.points += entity_points(e)
            end = e.end if forward else e.start  # type: ignore[attr-defined]
            joint = max(needs[k], needs[(k + 1) % len(needs)] if closed or k + 1 < len(needs) else DECIMALS)
            if isinstance(e, Line):
                commands.append("Z" if closed and k == len(chain) - 1 else f"L {self.xy(end, joint)}")
            elif isinstance(e, Arc):
                t0, t1 = (e.start_angle, e.end_angle) if forward else (e.end_angle, e.start_angle)
                commands += self.arc_commands(e.center, e.radius, e.radius, 0.0, t0, t1, end, needs[k], joint)
        self.out(first).append(f'<path d="{" ".join(commands)}" />')

    def arc_commands(self, centre, rx: float, ry: float, phi: float, t0: float, t1: float, end: tuple[float, float], decimals: int = DECIMALS, last: int = DECIMALS) -> list[str]:
        """An arc of a circle or an ellipse from parameter ``t0`` to ``t1`` as ``A`` commands of a quarter turn at most,
        split at equal angles, the last ending on ``end`` exactly (X8's review, the blocker): a reader finds an ``A``
        command's centre from its rounded ends and radii, and near a half turn that centre moves by the square root
        of the rounding (0.00215 mm on an R5 slot end turned 5 degrees), where a quarter turn keeps it to the
        rounding's size. The pieces' ends are written to ``decimals``, the last one to ``last`` (the joint's)."""
        c, s = math.cos(phi), math.sin(phi)
        n = max(1, math.ceil(abs(t1 - t0) / QUARTER - 1e-9))
        # the sketch's counter-clockwise is the file's negative angle once Y is flipped: sweep-flag 0 as t grows
        flag = 0 if t1 >= t0 else 1
        turn = number(-math.degrees(phi))
        out = []
        for k in range(1, n + 1):
            t = t0 + (t1 - t0) * k / n
            point = end if k == n else (centre[0] + rx * c * math.cos(t) - ry * s * math.sin(t), centre[1] + rx * s * math.cos(t) + ry * c * math.sin(t))
            out.append(f"A {number(rx)},{number(ry)} {turn} 0 {flag} {self.xy(point, last if k == n else decimals)}")
        return out

    def entity(self, e: Entity) -> None:
        if isinstance(e, Circle):
            self.points += entity_points(e)
            cx, cy = e.center
            self.out(e).append(f'<circle cx="{number(cx)}" cy="{number(-cy)}" r="{number(e.radius)}" />')
        elif isinstance(e, Ellipse):
            self.points += entity_points(e)
            cx, cy = e.center
            turn = number(-math.degrees(e.angle))  # the sketch's counter-clockwise turn, clockwise on the file's page
            self.out(e).append(
                f'<ellipse cx="{number(cx)}" cy="{number(-cy)}" rx="{number(e.major)}" ry="{number(e.minor)}" transform="rotate({turn} {number(cx)} {number(-cy)})" />'
            )
        elif isinstance(e, EllipseArc):
            self.points += entity_points(e)
            commands = self.arc_commands(e.center, e.major, e.minor, e.angle, e.start_param, e.end_param, e.end)
            self.out(e).append(f'<path d="M {self.xy(e.start)} {" ".join(commands)}" />')
        elif e.type == "text":
            try:
                pieces = text_pieces(e)  # type: ignore[arg-type]
            except SketchError as exc:
                raise SketchError(f"{e.id}'s text cannot be written: {exc}") from None
            for piece in pieces:
                self.curve(e, piece)
        else:
            curve = spec_of(e).curve2d
            if curve is None:
                log.warning("%s (%s) has no curve to write; left out", e.id, e.type)
                return
            self.curve(e, curve(e))

    def curve(self, e: Entity, curve) -> None:
        """A ``Geom2d`` curve as Bezier commands: a straight span ``L``, a quadratic ``Q``, a cubic ``C``."""
        from jjcad.kernel.bspline2d import bezier_spans

        try:
            spans = bezier_spans(curve, BEZIER_MM)
        except ValueError as exc:
            raise carry(SketchError(f"{e.id} cannot be written: {exc}"), exc) from None
        commands = [f"M {self.xy(spans[0][0])}"]
        for poles in spans:
            self.points += bezier_points(poles) if len(poles) in (3, 4) else list(poles)
            letter = {2: "L", 3: "Q", 4: "C"}[len(poles)]
            commands.append(f"{letter} {' '.join(self.xy(p) for p in poles[1:])}")
        self.out(e).append(f'<path d="{" ".join(commands)}" />')

    # -- the file ----------------------------------------------------------------------------------------------------
    def text(self, name: str) -> str:
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        x0, y0, x1, y1 = min(xs) - MARGIN_MM, min(ys) - MARGIN_MM, max(xs) + MARGIN_MM, max(ys) + MARGIN_MM
        w, h = number(x1 - x0), number(y1 - y0)
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f"<!-- {comment_safe(name)} from JJ CAD: one user unit is one millimetre -->",
            f'<svg xmlns="{SVG_NS}" xmlns:inkscape="{INKSCAPE_NS}" width="{w}mm" height="{h}mm" viewBox="{number(x0)} {number(-y1)} {w} {h}">',
            f'  <g fill="none" stroke="#000000" stroke-width="{number(STROKE_MM)}" stroke-linecap="round" stroke-linejoin="round">',
            *(f"    {element}" for element in self.normal),
        ]
        if self.construction:
            lines.append(f'    <g inkscape:groupmode="layer" inkscape:label="{CONSTRUCTION_LAYER}" stroke-dasharray="1,1">')
            lines += [f"      {element}" for element in self.construction]
            lines.append("    </g>")
        lines += ["  </g>", "</svg>", ""]
        return "\n".join(lines)


def svg_text(sketch: Sketch, options: SvgExportOptions | None = None, name: str = "The sketch") -> tuple[str, int]:
    """``sketch`` as an SVG file's text (see the module) and the number of shapes in it, so a refusal comes before a
    file is asked for. ``SketchError`` in words for nothing to write or a letter that cannot be built."""
    writer = _Writer(sketch, options or SvgExportOptions())
    writer.write()
    count = len(writer.normal) + len(writer.construction)
    if not count:
        raise SketchError(f"{name} has nothing to export with these settings")
    return writer.text(name), count


def save_svg(text: str, path) -> None:
    """Save ``text`` to ``path`` as UTF-8; ``SketchError`` naming the file and the reason when it cannot be written."""
    path = Path(path)
    try:
        path.write_text(text, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise SketchError(f"{path.name} could not be written: {exc.strerror or exc}") from None
    log.info("%s: written", path.name)


def write_svg(sketch: Sketch, path, options: SvgExportOptions | None = None, name: str = "The sketch") -> int:
    """Write ``sketch`` to the SVG file at ``path`` (see the module); returns the number of shapes written."""
    text, count = svg_text(sketch, options, name)
    save_svg(text, path)
    return count
