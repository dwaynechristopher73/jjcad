"""Expressions for dimensions and parameters (Phase 2 chunk 3, reference
section 10.4).

An expression is text such as ``40``, ``2 in``, ``3/8 in``, ``width / 2``,
``d1 + 5``, ``sin(30) * 10 mm`` or ``if(width > 50; 10; 5)``. It is parsed
into a small tree, evaluated against a lookup of the names it uses
(parameters and dimensions by name) and gives a ``Quantity``: a number with
a kind, ``"mm"`` for a length (always stored in millimetres), ``"deg"`` for
an angle (always in degrees) or ``""`` for a plain number. The caller then
asks for the length or the angle it needs; a plain number in a length
context is read in the document's display unit (U29), and in an angle
context in degrees.

Operators ``+ - * / ^ %``, parentheses, ``;`` between the arguments of a
function, the comparisons ``< <= > >= == !=`` (for ``if``), the functions
of ``FUNCTIONS`` (the API 1.8 table) and the constants PI and E. Unit
suffixes: mm, cm, m, in or ``"``, ft, yd, mil, micron, deg, rad, grad. A
unit applies to the product or quotient written before it, so ``3/8 in``
is three eighths of an inch and ``2 * 3 in`` is six inches (U29, a JJ CAD
reading of the reference; it is a Confirm row).

Text in single quotes (``'Hello'``) is the expression of a Text parameter, read by ``text_value`` and never in a
number (chunk 6b item N7).

``Name = expression`` typed in a box defines a parameter; ``split_assignment``
pulls the two apart. Every error is an ``ExpressionError`` in plain English.
The module lives in ``core`` rather than ``core.sketch`` because user
parameters belong to the document (plan departure, chunk 3).
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping

from jjcad.core.errors import coded
from jjcad.core.units import Unit

LENGTH, ANGLE, PLAIN, TEXT = "mm", "deg", "", "text"

# unit suffix -> (kind, factor to the stored unit)
UNITS: dict[str, tuple[str, float]] = {
    "mm": (LENGTH, 1.0),
    "cm": (LENGTH, 10.0),
    "m": (LENGTH, 1000.0),
    "in": (LENGTH, 25.4),
    '"': (LENGTH, 25.4),
    "ft": (LENGTH, 304.8),
    "yd": (LENGTH, 914.4),
    "mil": (LENGTH, 0.0254),
    "micron": (LENGTH, 0.001),
    "deg": (ANGLE, 1.0),
    "rad": (ANGLE, 180.0 / math.pi),
    "grad": (ANGLE, 0.9),
}

CONSTANTS: dict[str, float] = {"PI": math.pi, "E": math.e}

KIND_NAMES = {LENGTH: "a length", ANGLE: "an angle", PLAIN: "a plain number", TEXT: "text"}
TEXT_RULE = "A Text parameter holds text in single quotes, as 'Hello', joined to other Text parameters with +"


class ExpressionError(ValueError):
    """A plain-English reason an expression cannot be read or evaluated."""

    code = "expression.invalid"


@dataclass(frozen=True)
class Quantity:
    value: float
    kind: str = PLAIN

    def length_mm(self, default_unit: Unit) -> float:
        """The value as a length in millimetres; a plain number is read in
        ``default_unit`` (the document's display unit)."""
        if self.kind == LENGTH:
            return self.value
        if self.kind == PLAIN:
            return self.value * default_unit.to_mm_factor
        raise ExpressionError("This needs a length, but the expression gives an angle")

    def angle_deg(self) -> float:
        """The value as an angle in degrees; a plain number is read in degrees."""
        if self.kind in (ANGLE, PLAIN):
            return self.value
        raise ExpressionError("This needs an angle, but the expression gives a length")


# ---------------------------------------------------------------------------
# tokens
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"\s*(?:"
    r"(?P<number>(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)"
    r"|(?P<name>[A-Za-z_$][A-Za-z0-9_$]*)"
    r"|(?P<op><=|>=|==|!=|[-+*/^%();,<>=\"])"
    r"|(?P<text>'(?:[^'\\]|\\.)*')"
    r")"
)

NAME_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")


@dataclass(frozen=True)
class _Token:
    kind: str  # "number", "name", "op", "text", "end"
    text: str
    pos: int


def _tokenize(text: str) -> list[_Token]:
    tokens: list[_Token] = []
    pos = 0
    while pos < len(text):
        match = _TOKEN_RE.match(text, pos)
        if match is None or match.end() == pos:
            rest = text[pos:].lstrip()
            if not rest:
                break
            raise ExpressionError(f"Unexpected character {rest[0]!r} at position {len(text) - len(rest) + 1}")
        pos = match.end()
        for kind in ("number", "name", "op", "text"):
            value = match.group(kind)
            if value is not None:
                tokens.append(_Token(kind, value, match.start(kind)))
                break
    tokens.append(_Token("end", "", len(text)))
    return tokens


# ---------------------------------------------------------------------------
# the tree
# ---------------------------------------------------------------------------
# nodes are tuples: ("num", value) ("name", name) ("unit", node, unit)
# ("neg", node) ("bin", op, left, right) ("call", name, [args]) ("text", value)


class _Parser:
    """Recursive descent. Precedence from loose to tight: comparison;
    ``+ -``; ``* / %`` with a unit suffix applying to the chain so far;
    unary minus; ``^`` (right associative); atoms."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.tokens = _tokenize(text)
        self.i = 0

    @property
    def tok(self) -> _Token:
        return self.tokens[self.i]

    def take(self) -> _Token:
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def at_op(self, *ops: str) -> bool:
        return self.tok.kind == "op" and self.tok.text in ops

    def parse(self) -> tuple:
        if self.tok.kind == "end":
            raise ExpressionError("Nothing to evaluate")
        node = self.comparison()
        if self.tok.kind != "end":
            raise ExpressionError(f"Unexpected {self.tok.text!r} at position {self.tok.pos + 1}")
        return node

    def comparison(self) -> tuple:
        node = self.additive()
        while self.at_op("<", "<=", ">", ">=", "==", "!="):
            op = self.take().text
            node = ("bin", op, node, self.additive())
        return node

    def additive(self) -> tuple:
        node = self.multiplicative()
        while self.at_op("+", "-"):
            op = self.take().text
            node = ("bin", op, node, self.multiplicative())
        return node

    def multiplicative(self) -> tuple:
        """``a * b / c`` with unit suffixes: a unit wraps the run of operands
        written since the previous unit (``3/8 in`` is three eighths of an
        inch, ``2 in / 1 in`` divides two lengths), and ``^`` right after a
        unit applies to the wrapped value (``40 mm ^ 1``)."""
        items: list[tuple[str | None, tuple]] = [(None, self.unary())]
        run_start = 0
        while True:
            if self.at_op("*", "/", "%"):
                op = self.take().text
                items.append((op, self.unary()))
            elif self.is_unit():
                unit = self.take_unit()
                if run_start == len(items):
                    raise ExpressionError(f"{unit} cannot be applied to something that already has a unit")
                wrapped: tuple = ("unit", self._fold(items[run_start:]), unit)
                if self.at_op("^"):
                    self.take()
                    wrapped = ("bin", "^", wrapped, self.unary())
                items[run_start:] = [(items[run_start][0], wrapped)]
                run_start = len(items)
            else:
                return self._fold(items)

    @staticmethod
    def _fold(items: list[tuple[str | None, tuple]]) -> tuple:
        node = items[0][1]
        for op, operand in items[1:]:
            node = ("bin", op, node, operand)
        return node

    def is_unit(self) -> bool:
        tok = self.tok
        return (tok.kind == "name" and tok.text in UNITS) or (tok.kind == "op" and tok.text == '"')

    def take_unit(self) -> str:
        return self.take().text

    def unary(self) -> tuple:
        if self.at_op("-"):
            self.take()
            return ("neg", self.unary())
        if self.at_op("+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self) -> tuple:
        base = self.atom()
        if self.at_op("^"):
            self.take()
            return ("bin", "^", base, self.unary())  # right associative, -2^2 = -(2^2)
        return base

    def atom(self) -> tuple:
        tok = self.tok
        if tok.kind == "number":
            self.take()
            return ("num", float(tok.text))
        if tok.kind == "text":
            self.take()
            return ("text", re.sub(r"\\(.)", r"\1", tok.text[1:-1], flags=re.S))
        if tok.kind == "name":
            self.take()
            if self.at_op("("):
                self.take()
                args: list[tuple] = []
                if not self.at_op(")"):
                    args.append(self.comparison())
                    while self.at_op(";"):
                        self.take()
                        args.append(self.comparison())
                if not self.at_op(")"):
                    if self.at_op(","):
                        raise ExpressionError("Separate function arguments with ';', not ','")
                    raise ExpressionError(f"Missing ')' after the arguments of {tok.text}")
                self.take()
                if tok.text not in FUNCTIONS:
                    raise ExpressionError(f"{tok.text} is not a function")
                return ("call", tok.text, args)
            if tok.text in UNITS:
                raise ExpressionError(f"A unit ({tok.text}) needs a number before it")
            return ("name", tok.text)
        if tok.kind == "op" and tok.text == "(":
            self.take()
            node = self.comparison()
            if not self.at_op(")"):
                raise ExpressionError("Missing ')'")
            self.take()
            return node
        if tok.kind == "end":
            raise ExpressionError("The expression ends too early; a number or name is missing")
        if tok.text == ")":
            raise ExpressionError(f"Unexpected ')' at position {tok.pos + 1}")
        raise ExpressionError(f"A number or name is missing before {tok.text!r} at position {tok.pos + 1}")


def parse(text: str) -> tuple:
    """The tree of ``text``, or an ``ExpressionError``."""
    return _Parser(text).parse()


def names_in(text: str | tuple) -> set[str]:
    """Every parameter or dimension name the expression refers to."""
    node = parse(text) if isinstance(text, str) else text
    found: set[str] = set()

    def walk(n: tuple) -> None:
        if n[0] == "name":
            if n[1] not in CONSTANTS:
                found.add(n[1])
        elif n[0] == "unit":
            walk(n[1])
        elif n[0] == "neg":
            walk(n[1])
        elif n[0] == "bin":
            walk(n[2])
            walk(n[3])
        elif n[0] == "call":
            for arg in n[2]:
                walk(arg)

    walk(node)
    return found


# ---------------------------------------------------------------------------
# functions (the API 1.8 table)
# ---------------------------------------------------------------------------


def _unitless(name: str, q: Quantity) -> float:
    if q.kind != PLAIN:
        raise ExpressionError(f"{name} needs a plain number, not {KIND_NAMES[q.kind]}")
    return q.value


def _as_angle(name: str, q: Quantity) -> float:
    if q.kind == LENGTH:
        raise ExpressionError(f"{name} needs an angle, not a length")
    return math.radians(q.value)


def _angle(value_rad: float) -> Quantity:
    return Quantity(math.degrees(value_rad), ANGLE)


def _same_kind(name: str, args: list[Quantity]) -> str:
    kinds = {a.kind for a in args if a.kind != PLAIN}
    if len(kinds) > 1:
        raise ExpressionError(f"{name} cannot mix a length and an angle")
    return kinds.pop() if kinds else PLAIN


def _if(args: list[Quantity]) -> Quantity:
    return args[1] if args[0].value != 0 else args[2]


def _round(args: list[Quantity]) -> Quantity:
    """Round half away from zero (2.5 -> 3), as a user expects, not Python's half to even."""
    q = args[0]
    digits = int(_unitless("round", args[1])) if len(args) > 1 else 0
    scale = 10.0**digits
    value = math.floor(abs(q.value) * scale + 0.5) / scale
    return Quantity(math.copysign(value, q.value) if value else 0.0, q.kind)


FUNCTIONS: dict[str, tuple[tuple[int, ...], Callable[[list[Quantity]], Quantity]]] = {
    # name: (allowed argument counts, implementation)
    "sin": ((1,), lambda a: Quantity(math.sin(_as_angle("sin", a[0])))),
    "cos": ((1,), lambda a: Quantity(math.cos(_as_angle("cos", a[0])))),
    "tan": ((1,), lambda a: Quantity(math.tan(_as_angle("tan", a[0])))),
    "asin": ((1,), lambda a: _angle(math.asin(_unitless("asin", a[0])))),
    "acos": ((1,), lambda a: _angle(math.acos(_unitless("acos", a[0])))),
    "atan": ((1,), lambda a: _angle(math.atan(_unitless("atan", a[0])))),
    "sinh": ((1,), lambda a: Quantity(math.sinh(_unitless("sinh", a[0])))),
    "cosh": ((1,), lambda a: Quantity(math.cosh(_unitless("cosh", a[0])))),
    "tanh": ((1,), lambda a: Quantity(math.tanh(_unitless("tanh", a[0])))),
    "sqrt": ((1,), lambda a: Quantity(math.sqrt(_unitless("sqrt", a[0])))),
    "exp": ((1,), lambda a: Quantity(math.exp(_unitless("exp", a[0])))),
    "pow": ((2,), lambda a: Quantity(_unitless("pow", a[0]) ** _unitless("pow", a[1]))),
    "ln": ((1,), lambda a: Quantity(math.log(_unitless("ln", a[0])))),
    "log": ((1,), lambda a: Quantity(math.log10(_unitless("log", a[0])))),
    "floor": ((1,), lambda a: Quantity(math.floor(a[0].value), a[0].kind)),
    "ceil": ((1,), lambda a: Quantity(math.ceil(a[0].value), a[0].kind)),
    "round": ((1, 2), _round),
    "abs": ((1,), lambda a: Quantity(abs(a[0].value), a[0].kind)),
    "sign": ((1,), lambda a: Quantity(float((a[0].value > 0) - (a[0].value < 0)))),
    "max": (tuple(range(1, 33)), lambda a: Quantity(max(x.value for x in a), _same_kind("max", a))),
    "min": (tuple(range(1, 33)), lambda a: Quantity(min(x.value for x in a), _same_kind("min", a))),
    "random": ((0,), lambda a: Quantity(random.random())),  # noqa: S311 - a modelling helper, not security
    "if": ((3,), _if),
    "and": (tuple(range(2, 33)), lambda a: Quantity(float(all(x.value != 0 for x in a)))),
    "or": (tuple(range(2, 33)), lambda a: Quantity(float(any(x.value != 0 for x in a)))),
    "not": ((1,), lambda a: Quantity(float(a[0].value == 0))),
}


# ---------------------------------------------------------------------------
# evaluation
# ---------------------------------------------------------------------------

Lookup = Callable[[str], Quantity]


def _binary(op: str, a: Quantity, b: Quantity, default_unit: Unit) -> Quantity:
    if op in ("+", "-", "%"):
        if a.kind != b.kind:
            if a.kind == PLAIN:
                a = _promote(a, b.kind, default_unit)
            elif b.kind == PLAIN:
                b = _promote(b, a.kind, default_unit)
            else:
                verb = {"+": "add", "-": "subtract", "%": "take the remainder of"}[op]
                raise ExpressionError(f"Cannot {verb} a length and an angle")
        if op == "+":
            return Quantity(a.value + b.value, a.kind)
        if op == "-":
            return Quantity(a.value - b.value, a.kind)
        if b.value == 0:
            raise ExpressionError("Division by zero")
        return Quantity(math.fmod(a.value, b.value), a.kind)
    if op == "*":
        if a.kind != PLAIN and b.kind != PLAIN:
            raise ExpressionError(f"Cannot multiply {KIND_NAMES[a.kind]} by {KIND_NAMES[b.kind]}")
        return Quantity(a.value * b.value, a.kind or b.kind)
    if op == "/":
        if b.value == 0:
            raise ExpressionError("Division by zero")
        if a.kind == b.kind:
            return Quantity(a.value / b.value, PLAIN)
        if b.kind == PLAIN:
            return Quantity(a.value / b.value, a.kind)
        raise ExpressionError(f"Cannot divide {KIND_NAMES[a.kind]} by {KIND_NAMES[b.kind]}")
    if op == "^":
        if b.kind != PLAIN:
            raise ExpressionError(f"An exponent must be a plain number, not {KIND_NAMES[b.kind]}")
        if a.kind != PLAIN and b.value != 1:
            raise ExpressionError(f"Cannot raise {KIND_NAMES[a.kind]} to a power")
        try:
            return Quantity(float(a.value**b.value), a.kind)
        except (OverflowError, ZeroDivisionError, ValueError) as exc:
            raise ExpressionError(f"Cannot compute {a.value:g} ^ {b.value:g}") from exc
    # comparisons
    if a.kind != b.kind:
        if a.kind == PLAIN:
            a = _promote(a, b.kind, default_unit)
        elif b.kind == PLAIN:
            b = _promote(b, a.kind, default_unit)
        else:
            raise ExpressionError("Cannot compare a length with an angle")
    result = {
        "<": a.value < b.value, "<=": a.value <= b.value, ">": a.value > b.value,
        ">=": a.value >= b.value, "==": a.value == b.value, "!=": a.value != b.value,
    }[op]
    return Quantity(1.0 if result else 0.0)


def _promote(q: Quantity, kind: str, default_unit: Unit) -> Quantity:
    """A plain number joining a length is read in the document unit; joining an angle, in degrees."""
    if kind == LENGTH:
        return Quantity(q.value * default_unit.to_mm_factor, LENGTH)
    return Quantity(q.value, kind)


def evaluate(text: str | tuple, names: Lookup | Mapping[str, Quantity] | None = None, default_unit: Unit = Unit.MM) -> Quantity:
    """Evaluate ``text`` (or an already parsed tree). ``names`` gives the
    value of a parameter or dimension by name and raises ``KeyError`` for an
    unknown one. A plain number that meets a length is read in
    ``default_unit``; the result's kind says what came out."""
    node = parse(text) if isinstance(text, str) else text
    lookup: Lookup
    if names is None:
        lookup = _no_names
    elif callable(names):
        lookup = names
    else:
        mapping = names
        lookup = lambda name: mapping[name]  # noqa: E731

    def ev(n: tuple) -> Quantity:
        kind = n[0]
        if kind == "num":
            return Quantity(n[1])
        if kind == "text":
            raise ExpressionError("Text in quotes cannot be used in a number")
        if kind == "name":
            name = n[1]
            if name in CONSTANTS:
                return Quantity(CONSTANTS[name])
            try:
                q = lookup(name)
            except KeyError:
                raise coded(ExpressionError(f"{name} is not a parameter or dimension name"), "expression.name.unknown", params=[name]) from None
            if not isinstance(q, Quantity):
                q = Quantity(float(q), LENGTH)
            return q
        if kind == "unit":
            inner = ev(n[1])
            unit_kind, factor = UNITS[n[2]]
            if inner.kind != PLAIN:
                raise ExpressionError(f"{n[2]} cannot be applied to something that already has a unit")
            return Quantity(inner.value * factor, unit_kind)
        if kind == "neg":
            inner = ev(n[1])
            return Quantity(-inner.value, inner.kind)
        if kind == "bin":
            return _binary(n[1], ev(n[2]), ev(n[3]), default_unit)
        if kind == "call":
            name, args = n[1], [ev(a) for a in n[2]]
            counts, fn = FUNCTIONS[name]
            if len(args) not in counts:
                wanted = " or ".join(str(c) for c in counts) if len(counts) <= 2 else f"{counts[0]} to {counts[-1]}"
                plural = "" if wanted == "1" else "s"
                raise ExpressionError(f"{name} needs {wanted} argument{plural}, got {len(args)}")
            try:
                return fn(args)
            except (ValueError, OverflowError) as exc:
                raise ExpressionError(f"{name} cannot be computed for these values ({exc})") from None
        raise ExpressionError(f"Cannot evaluate {kind}")  # pragma: no cover - every node kind is handled

    result = ev(node)
    if math.isnan(result.value) or math.isinf(result.value):
        raise ExpressionError("The expression has no finite value")
    return result


def _no_names(name: str) -> Quantity:
    raise KeyError(name)


def unit_kind(unit: str) -> str:
    """What a parameter's own unit measures: ``mm`` for every length unit, ``deg`` for every angle unit; ``text`` and
    ``""`` (No unit) are their own kinds."""
    return UNITS[unit][0] if unit in UNITS else unit


def quote_text(text: str) -> str:
    """``text`` as a literal that reads back as exactly it: in single quotes, a quote or backslash in it escaped."""
    return "'" + str(text).replace("\\", "\\\\").replace("'", "\\'") + "'"


def text_value(text: str | tuple, names: Callable[[str], str]) -> str:
    """The text a Text parameter's expression gives: literals in single quotes and other Text parameters joined by
    ``+`` (Autodesk's ``Parameter.expression``); ``names`` gives another parameter's text and raises for one that has
    none. Everything else is refused in plain English."""
    node = parse(text) if isinstance(text, str) else text

    def ev(n: tuple) -> str:
        if n[0] == "text":
            return n[1]
        if n[0] == "name":
            return names(n[1])
        if n[0] == "bin" and n[1] == "+":
            return ev(n[2]) + ev(n[3])
        raise ExpressionError(TEXT_RULE)

    return ev(node)


def split_assignment(text: str) -> tuple[str, str] | None:
    """``"width = 2 in"`` -> ``("width", "2 in")``; None when the text is
    not an assignment. ``==`` is a comparison, not an assignment."""
    match = re.match(r"^\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*=(?!=)\s*(.*)$", text, re.S)
    if match is None:
        return None
    return match.group(1), match.group(2).strip()


def check_name(name: str) -> None:
    """Refuse a parameter name that cannot be used in an expression."""
    if not NAME_RE.match(name):
        raise ExpressionError(f"{name!r} is not a valid name: use letters, digits, _ and $, starting with a letter")
    if name in UNITS:
        raise ExpressionError(f"{name} is a unit and cannot be a parameter name")
    if name in CONSTANTS:
        raise ExpressionError(f"{name} is a constant and cannot be a parameter name")
    if name in FUNCTIONS:
        raise ExpressionError(f"{name} is a function and cannot be a parameter name")


def number_text(value: float) -> str:
    """The shortest text that reads back as exactly ``value`` (``40.0`` -> ``"40"``, ``25.4`` -> ``"25.4"``)."""
    text = repr(float(value))
    if text.endswith(".0"):
        text = text[:-2]
    return "0" if text == "-0" else text


def rename_in_expression(text: str, old: str, new: str) -> str:
    """``text`` with every reference to the name ``old`` replaced by ``new``
    (whole names only, never inside a function name or a unit)."""
    out: list[str] = []
    last = 0
    for tok in _tokenize(text):
        if tok.kind == "name" and tok.text == old:
            out.append(text[last:tok.pos])
            out.append(new)
            last = tok.pos + len(old)
    out.append(text[last:])
    return "".join(out)


def format_number(value: float, decimals: int = 3) -> str:
    """``40.0`` -> ``"40"``, ``25.4`` -> ``"25.4"``, ``1/3`` -> ``"0.333"``."""
    text = f"{value:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def display_unit_name(kind: str, default_unit: Unit) -> str:
    return default_unit.value if kind == LENGTH else ("deg" if kind == ANGLE else "")


# ---------------------------------------------------------------------------
# the document unit written in (chunk 6 item X2)
# ---------------------------------------------------------------------------

_PIN_PRECEDENCE = {"<": 0, "<=": 0, ">": 0, ">=": 0, "==": 0, "!=": 0, "+": 1, "-": 1, "*": 2, "/": 2, "%": 2, "^": 4}


def _has_unit(n: tuple) -> bool:
    if n[0] == "unit":
        return True
    if n[0] == "neg":
        return _has_unit(n[1])
    if n[0] == "bin":
        return _has_unit(n[2]) or _has_unit(n[3])
    return False  # a call's arguments are its own: written inside its brackets


def _unparse(n: tuple, need: int = 0) -> str:
    """The text of a tree, bracketed where the parser would read it otherwise: comparison 0, ``+ -`` 1,
    ``* / %`` and a unit 2, unary minus 3, ``^`` 4, an atom 5."""
    kind = n[0]
    if kind == "num":
        text, prec = number_text(n[1]), 5
    elif kind == "name":
        text, prec = n[1], 5
    elif kind == "call":
        text, prec = f"{n[1]}({'; '.join(_unparse(a) for a in n[2])})", 5
    elif kind == "neg":
        text, prec = f"-{_unparse(n[1], 3)}", 3
    elif kind == "unit":
        inner = n[1]
        # "-4 mm" reads back as the unit on minus four, as a dimension's typed value does (its label shows no fx:)
        bare = inner[0] in ("num", "name", "call") or (inner[0] == "neg" and inner[1][0] == "num") or (inner[0] == "bin" and inner[1] in ("*", "/", "%", "^") and not _has_unit(inner))
        text, prec = f"{_unparse(inner, 2) if bare else '(' + _unparse(inner) + ')'} {n[2]}", 2
    else:
        op = n[1]
        prec = _PIN_PRECEDENCE[op]
        if op == "^":
            text = f"{_unparse(n[2], 5)} ^ {_unparse(n[3], 3)}"
        else:
            # a unit on the right of * / % would wrap the whole run before it, so it is bracketed (need 3)
            text = f"{_unparse(n[2], prec)} {op} {_unparse(n[3], prec + 1)}"
    return f"({text})" if prec < need else text


def pin_units(text: str, names: Lookup | Mapping[str, Quantity] | None = None, default_unit: Unit = Unit.MM, length: bool = False) -> str:
    """``text`` with ``default_unit`` written after every plain number read in the document unit: one that joins a
    length by ``+ - %`` or a comparison, and the whole result when ``length`` (the expression feeds a length) and it
    comes out plain. The value is then the same whatever the document unit becomes (chunk 6 item X2: Change Active
    Units changes what the screen shows, never the model, as Fusion's "3 in" is "always interpreted as 3 inches,
    regardless of what the active unit is"). The text comes back unchanged when nothing in it is read that way."""
    node = parse(text)
    unit = default_unit.value
    lookup: Lookup
    if names is None:
        lookup = _no_names
    elif callable(names):
        lookup = names
    else:
        mapping = names
        lookup = lambda name: mapping[name]  # noqa: E731
    changed = False

    def pinned(n: tuple) -> tuple:
        nonlocal changed
        changed = True
        return ("unit", n, unit)

    def walk(n: tuple) -> tuple[tuple, Quantity]:
        kind = n[0]
        if kind == "bin":
            left, a = walk(n[2])
            right, b = walk(n[3])
            if n[1] in ("+", "-", "%", "<", "<=", ">", ">=", "==", "!=") and a.kind != b.kind:
                if a.kind == PLAIN and b.kind == LENGTH:
                    left = pinned(left)
                elif b.kind == PLAIN and a.kind == LENGTH:
                    right = pinned(right)
            return ("bin", n[1], left, right), _binary(n[1], a, b, default_unit)
        if kind == "neg":
            inner, q = walk(n[1])
            return ("neg", inner), Quantity(-q.value, q.kind)
        if kind == "unit":
            inner, q = walk(n[1])
            return ("unit", inner, n[2]), evaluate(("unit", ("num", q.value), n[2]))
        if kind == "call":
            args = [walk(a) for a in n[2]]
            nodes = [a[0] for a in args]
            if n[1] == "if" and len(args) == 3:
                # if returns the branch taken, so a plain branch beside a length one is read in the document unit
                # whenever it is taken: pinned whichever is taken now (X2's review, finding 2)
                kinds = (args[1][1].kind, args[2][1].kind)
                if kinds == (PLAIN, LENGTH):
                    nodes[1] = pinned(nodes[1])
                elif kinds == (LENGTH, PLAIN):
                    nodes[2] = pinned(nodes[2])
            call = ("call", n[1], nodes)
            return call, evaluate(call, lookup, default_unit)
        return n, evaluate(n, lookup, default_unit)

    tree, result = walk(node)
    if length and result.kind == PLAIN:
        tree = pinned(tree)
    return _unparse(tree) if changed else text


__all__ = [
    "ANGLE", "CONSTANTS", "ExpressionError", "FUNCTIONS", "LENGTH", "PLAIN", "Quantity", "TEXT", "UNITS",
    "check_name", "evaluate", "format_number", "names_in", "number_text", "parse", "pin_units", "quote_text", "rename_in_expression", "split_assignment",
    "text_value", "unit_kind",
]
