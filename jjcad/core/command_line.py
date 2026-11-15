"""The command line's input (Phase 2 chunk 4 item 13; plan departures 1 to 3
and 33 to 35; reference section 16: an AutoCAD-style addition, Fusion has
only the S search box).

A line typed into the strip is one of:

- empty: Enter repeats the last command, or is Enter inside a running tool
  (the strip decides which);
- a command alias (``L``, ``REC``...; API 1.9 ``register_command_alias``),
  any case;
- a point in the display unit: absolute ``x,y``, relative ``@dx,dy``,
  polar ``r<angle`` from the sketch origin or ``@r<angle`` from the last
  point (degrees, counter-clockwise from the sketch X axis; AutoCAD's
  absolute and relative polar, departure 34 as changed on 2026-10-21),
  each part a value or an expression (the chunk 3 evaluator: units,
  parameters, dimension names). Relative points are taken from
  ``last_point`` (departure 34); ``@`` alone is that point.

Anything else is refused with a plain-English message. No Qt here.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass

Point = tuple[float, float]
FORMS = "x,y, @dx,dy, r<angle or @r<angle"
_ALIAS = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


class CommandLineError(ValueError):
    """What was typed cannot be used; the message is for the user."""

    code = "command_line.invalid"


@dataclass(frozen=True)
class Typed:
    kind: str  # "empty", "command" or "point"
    command_id: str = ""
    alias: str = ""
    point: Point | None = None


def parse(text: str, aliases: Mapping[str, str], length: Callable[[str], float] | None = None,
          angle: Callable[[str], float] | None = None, last_point: Point = (0.0, 0.0), labels: Mapping[str, str] | None = None) -> Typed:
    """Read one line. ``aliases`` maps an upper-case alias to its command
    (``labels`` a command to its label, for the message); ``length(text)``
    gives a part's value in millimetres and ``angle(text)`` in degrees (both
    raise with a plain message); without them (no sketch open) points are
    refused."""
    text = text.strip()
    if not text:
        return Typed("empty")
    if text.startswith("@") or "," in text or "<" in text:
        if length is None or angle is None:
            raise CommandLineError("Points are typed while a sketch tool runs: start one first, for example L for Line")
        return Typed("point", point=parse_point(text, length, angle, last_point))
    if not _ALIAS.fullmatch(text):
        raise CommandLineError(f"'{text}' is not a command or a point. Type a command such as L for Line, or a point as {FORMS}")
    command_id = aliases.get(text.upper())
    if command_id is None:
        raise CommandLineError(f"There is no command '{text}'. {alias_hint(aliases, labels)}")
    return Typed("command", command_id=command_id, alias=text.upper())


def parse_point(text: str, length: Callable[[str], float], angle: Callable[[str], float], last_point: Point = (0.0, 0.0)) -> Point:
    """A point from ``x,y``, ``@dx,dy``, ``r<angle`` or ``@r<angle`` (see the module note)."""
    text = text.strip()
    relative = text.startswith("@")
    body = text[1:].strip() if relative else text
    if relative and not body:
        return (float(last_point[0]), float(last_point[1]))
    if "<" in body:
        base = last_point if relative else (0.0, 0.0)  # r<angle is from the origin, @r<angle from the last point (AutoCAD)
        parts = body.split("<")
        if len(parts) != 2:
            example = "@30<90" if relative else "30<90"
            raise CommandLineError(f"A polar point has one '<' between the distance and the angle, for example {example}; '{text}' has {len(parts) - 1}")
        r = _part(parts[0], "the distance", length)
        a = math.radians(_part(parts[1], "the angle", angle))
        return (base[0] + r * math.cos(a), base[1] + r * math.sin(a))
    parts = body.split(",")
    if len(parts) != 2:
        raise CommandLineError(f"A point has two parts, x and y, separated by a comma (for example 10,20); '{text}' has {len(parts)}")
    names = ("dx", "dy") if relative else ("x", "y")
    x, y = (_part(p, n, length) for p, n in zip(parts, names))
    return (last_point[0] + x, last_point[1] + y) if relative else (x, y)


def _part(text: str, name: str, evaluate: Callable[[str], float]) -> float:
    if not text.strip():
        raise CommandLineError(f"{name} is missing: type a point as {FORMS}")
    try:
        return float(evaluate(text.strip()))
    except Exception as exc:  # noqa: BLE001 - the evaluator's plain message, named after the part
        raise CommandLineError(f"{name}: {exc}") from None


def alias_hint(aliases: Mapping[str, str], labels: Mapping[str, str] | None = None) -> str:
    """"Commands: L (Line), C (Circle)..." for a message."""
    if not aliases:
        return "No command aliases are loaded."
    shown = ", ".join(f"{a} ({labels.get(c, c)})" if labels else a for a, c in sorted(aliases.items(), key=lambda item: (len(item[0]), item[0])))
    return f"Commands: {shown}"
