"""Document parameters, version 2 (Phase 2 chunk 3, reference section 10.4
and 10.5).

``Document.parameters`` is a ``ParameterTable``: ``{name: {"expr": str,
"value": float, "unit": str, "comment": str}}``. ``unit`` is the parameter's
own unit (``OWN_UNITS``: a length or angle unit, ``text``, or ``""`` for No
unit, schema 9, chunk 6b item N7): what its Value is shown in, and ``unit_kind``
says what it measures. Values are stored in millimetres (any length), degrees
(any angle) or as plain numbers (no unit), whatever the unit; a Text parameter's
value is its text. A bare number in an expression is read in the document's
unit, whatever the parameter's own unit (Autodesk's ``Parameter.expression``:
"interpreted based on whatever the default units are for the document"); one
typed into a row of Change Parameters takes the row's own unit, the table
writing it after the number (``typed_number``, decision 201).
Assigning a bare number, as Phase 0 code and tests do
(``doc.parameters["L"] = 40``), sets the value in database units, as Fusion's
``Parameter.value``: millimetres, degrees or a plain number by what the
parameter measures, its own unit and comment kept, the expression the equivalent
one with its unit written, so it reads the same in a design in any unit (S150).

Model parameters (``d1``, ``d2``...) belong to sketch dimensions; a feature
hands them over through ``Feature.model_parameters()`` as ``ModelParameter``
records and takes new values, expressions or a new name back through
``Feature.set_model_parameter``. A renamed dimension keeps its ID
(``ModelParameter.id``); expressions and the table use its name. A driven dimension is measured, never
evaluated, but its name can still be used in an expression.

``evaluate_parameters`` evaluates every expression in dependency order,
refuses cycles ("width depends on itself through height") and unknown
names, converts each result to the unit of the parameter it feeds, and
keeps the last value of anything that fails, with the error reported by
name.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Iterable

from jjcad.core.expressions import (
    ANGLE,
    KIND_NAMES,
    LENGTH,
    PLAIN,
    TEXT,
    TEXT_RULE,
    UNITS,
    ExpressionError,
    Quantity,
    evaluate,
    format_number,
    names_in,
    number_text,
    parse,
    quote_text,
    text_value,
    unit_kind,
)
from jjcad.core.errors import worded
from jjcad.core.units import Unit, format_length

# A parameter's own unit: Fusion's list as far as expressions read it (reference 10.5; the rest, backlog row P45)
OWN_UNITS = (*(unit for unit in UNITS if unit != '"'), TEXT, PLAIN)


def make_record(expr: str, value: Any, unit: str = LENGTH, comment: str = "") -> dict[str, Any]:
    if unit not in OWN_UNITS:
        raise ExpressionError(f"A parameter's unit is a length or angle unit, Text or No unit, not {unit!r}")
    return {"expr": str(expr), "value": str(value) if unit == TEXT else float(value), "unit": unit, "comment": str(comment)}


def number_record(number: float, old: dict[str, Any] | None) -> dict[str, Any]:
    """A number given as a value, in database units for what the parameter measures (Autodesk: "The real value is assumed
    to be in database units for whatever unit type is associated with the parameter", and "Fusion will create the
    equivalent expression to display in the dialog"); a new one is a length in millimetres."""
    unit, comment = (old["unit"], old["comment"]) if old else (LENGTH, "")
    kind = unit_kind(unit)
    if kind == TEXT:
        raise ExpressionError("A Text parameter takes text in single quotes, not a number")
    text = number_text(number)
    return make_record(f"{text} {kind}" if kind else text, number, unit, comment)


def normalize_record(value: Any, old: dict[str, Any] | None = None) -> dict[str, Any]:
    """A bare number is a value in database units (``number_record``); a dict is completed."""
    if isinstance(value, dict):
        if value.get("unit") == TEXT:
            return make_record(value.get("expr", ""), value.get("value", ""), TEXT, value.get("comment", ""))
        expr = value.get("expr")
        number = float(value.get("value", 0.0))
        if expr is None or expr == "":
            return number_record(number, {"unit": value.get("unit", LENGTH), "comment": value.get("comment", "")})
        return make_record(expr, number, value.get("unit", LENGTH), value.get("comment", ""))
    return number_record(float(value), old)


class ParameterTable(dict):
    """``dict`` of parameter records that accepts bare numbers on assignment."""

    def __init__(self, items: Any = None, **kwargs: Any) -> None:
        super().__init__()
        if items:
            self.update(items)
        if kwargs:
            self.update(kwargs)

    def __setitem__(self, name: str, value: Any) -> None:
        super().__setitem__(str(name), normalize_record(value, self.get(str(name))))

    def update(self, items: Any = None, **kwargs: Any) -> None:  # type: ignore[override]
        if items:
            pairs = items.items() if hasattr(items, "items") else items
            for name, value in pairs:
                self[name] = value
        for name, value in kwargs.items():
            self[name] = value

    def setdefault(self, name: str, default: Any = None) -> Any:  # type: ignore[override]
        if name not in self:
            self[name] = default if default is not None else 0.0
        return self[name]

    def copy(self) -> ParameterTable:
        return ParameterTable({name: dict(record) for name, record in self.items()})

    def value(self, name: str) -> float:
        return self.quantity(name).value

    def quantity(self, name: str) -> Quantity:
        record = self[name]
        kind = unit_kind(record["unit"])
        if kind == TEXT:
            raise ExpressionError(not_a_number(name))
        return Quantity(float(record["value"]), kind)


def not_a_number(name: str) -> str:
    return f"{name} is a Text parameter and cannot be used in a number"


def typed_text(typed: str, texts: Iterable[str]) -> str:
    """What a Text row keeps of what was typed in its Expression cell (Autodesk's help: "In the Expression box, enter
    the text"): an expression of quoted text and the Text parameters ``texts`` as it is, anything else as one quoted
    text. Through the API an unquoted value is refused, as Autodesk's is."""
    known = set(texts)

    def reads(name: str) -> str:
        if name not in known:
            raise ExpressionError(name)
        return ""

    try:
        text_value(typed, reads)
    except ExpressionError:
        return quote_text(typed)
    return typed


def _plain_number(node: tuple) -> bool:
    while node[0] == "neg":
        node = node[1]
    return node[0] == "num"


def typed_number(typed: str, unit: str) -> str:
    """What a numeric row keeps of what was typed in its Expression cell (decision 201): a bare number takes the row's own
    unit, written after it, as Autodesk's ``UserParameters.add`` says creating a parameter does ("the result will be 5 of
    that unit"; "it's the same as creating a parameter in the user-interface"); anything else as it is, and a No unit row
    has no unit to write. An expression set through the API keeps the document's default units (``Parameter.expression``)."""
    if unit_kind(unit) == PLAIN:
        return typed
    try:
        node = parse(typed)
    except ExpressionError:
        return typed  # the edit refuses it in its own words
    return f"{typed} {unit}" if _plain_number(node) else typed


def _in_unit_text(value: float, factor: float, given: float) -> str:
    """A number converted into a row's unit, as an expression writes it: rounded to nine places when that reads back
    as the number given (``50.8 / 25.4`` reads ``2``, the division's last-bit noise left out), otherwise in full, so
    the expression is the value given (50.8 on a foot row reads ``0.16666666666666666 ft``, not 50.8000001 mm; the
    E5a review)."""
    rounded = round(float(value), 9)
    if abs(rounded * factor - given) <= 1e-12 * max(1.0, abs(given)):
        return number_text(rounded)
    return number_text(value)


def number_expression(value: float, unit: str) -> str:
    """The expression a row of ``unit`` keeps for a number given in database units, millimetres for a length and
    degrees for an angle, as is for No unit (P66, decision 274): the equivalent value written in the row's own unit,
    as Fusion's ``Parameter.value`` "will set/reset the expression value for this parameter", so 50.8 on an inch row
    reads ``2 in``, not ``50.8 mm``. Whether Fusion's text carries the unit is Confirm row U85. A Text row takes no
    number."""
    kind = unit_kind(unit)
    if kind == TEXT:
        raise ExpressionError(f"A Text parameter holds text, not the number {number_text(value)}: {TEXT_RULE}")
    if kind == PLAIN or unit not in UNITS:
        return number_text(value)
    factor = UNITS[unit][1]
    return f"{_in_unit_text(float(value) / factor, factor, float(value))} {unit}"


def unit_changed(expr: str, old: str, unit: str) -> str:
    """A numeric row's expression as its Unit list moves it from ``old`` to another numeric ``unit`` (U83): as it is, so
    the value stays; to a unit that measures something else a plain number, its unit written or not, keeps the number and
    takes the new unit, as if typed there (``45 mm`` picked to deg reads ``45 deg``, ``3 mm`` to No unit ``3``), so a row
    added with a number can still become an angle or a plain number; anything else as it is, which the change refuses."""
    if unit_kind(old) == unit_kind(unit):
        return expr
    try:
        node = parse(expr)
    except ExpressionError:
        return expr
    if node[0] == "unit" and _plain_number(node[1]):
        return typed_number(expr[: expr.rindex(node[2])].rstrip(), unit)
    return typed_number(expr, unit)


@dataclass
class ModelParameter:
    """A sketch dimension seen as a parameter (reference 10.5, Model Parameters)."""

    name: str
    expr: str
    value: float
    unit: str = LENGTH
    driven: bool = False
    feature: str = ""
    comment: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
    id: str = ""  # the dimension's ID (``d1``), which never changes; ``name`` is what a rename sets (chunk 4 item 14); empty: the name

    def quantity(self) -> Quantity:
        return Quantity(self.value, self.unit)

    @property
    def dimension_id(self) -> str:
        return self.id or self.name


def as_measured(model: Iterable[ModelParameter], sketches: Any) -> list[ModelParameter]:
    """The model parameters as the Parameters table and the state query show them: a driven dimension with the value
    its sketch's last regeneration measured (the solved copy in ``Document.sketches``: the design as it now stands, item
    F13, decision 230), its expression the stored text, as the sketch's own dimensions give it; the stored value when its
    sketch has no result (suppressed, or after a regeneration that raised). Every other reader (the evaluation of
    expressions, the commands, the editor) keeps the stored values, so a regeneration depends on the saved params alone
    (architecture rules 3 and 8; an expression naming a driven dimension: Confirm row U97)."""
    out: list[ModelParameter] = []
    for m in model:
        result = sketches.get(m.feature) if m.driven else None
        dimension = getattr(getattr(result, "sketch", None), "dimensions", {}).get(m.dimension_id) if result is not None else None
        if dimension is not None:
            m = replace(m, value=float(dimension.value))
        out.append(m)
    return out


# ---------------------------------------------------------------------------
# evaluation
# ---------------------------------------------------------------------------


def _convert(name: str, q: Quantity, unit: str, display_unit: Unit) -> float:
    if unit == LENGTH:
        if q.kind == ANGLE:
            raise ExpressionError(f"{name} needs a length, but the expression gives an angle")
        return q.length_mm(display_unit)
    if unit == ANGLE:
        if q.kind == LENGTH:
            raise ExpressionError(f"{name} needs an angle, but the expression gives a length")
        return q.angle_deg()
    if q.kind != PLAIN:
        raise ExpressionError(f"{name} has no unit, but its expression gives {KIND_NAMES[q.kind]}")
    return q.value


def _cycle_path(start: str, deps: dict[str, set[str]]) -> list[str]:
    """The names a cycle passes through from ``start`` back to itself (without ``start``)."""
    stack: list[tuple[str, list[str]]] = [(start, [])]
    seen: set[str] = set()
    while stack:
        node, path = stack.pop()
        for dep in sorted(deps.get(node, ())):
            if dep == start:
                return path
            if dep not in seen:
                seen.add(dep)
                stack.append((dep, path + [dep]))
    return []


def evaluate_parameters(
    user: dict[str, dict[str, Any]], model: Iterable[ModelParameter], display_unit: Unit = Unit.MM,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Evaluate every user parameter and every driving model parameter in
    dependency order. Returns the new value of every name (unchanged where
    evaluation failed; a Text parameter's is its text) and the errors by name,
    in plain English."""
    exprs: dict[str, str] = {}
    units: dict[str, str] = {}  # what each name measures (``unit_kind``)
    values: dict[str, Any] = {}
    for name, record in user.items():
        exprs[name] = str(record["expr"])
        units[name] = unit_kind(record.get("unit", LENGTH))
        values[name] = record["value"] if units[name] == TEXT else float(record["value"])
    for m in model:
        units[m.name] = m.unit
        values[m.name] = float(m.value)
        if not m.driven:
            exprs[m.name] = m.expr
    errors: dict[str, str] = {}
    trees: dict[str, tuple] = {}
    deps: dict[str, set[str]] = {}
    for name, expr in exprs.items():
        try:
            trees[name] = parse(expr)
        except ExpressionError as exc:
            errors[name] = worded(exc)  # the sentence, its code kept with it (item E6a)
            continue
        deps[name] = {n for n in names_in(trees[name]) if n in exprs}
    # Kahn's algorithm; whatever is left sits on a cycle
    remaining = {name: set(d) for name, d in deps.items()}
    order: list[str] = []
    ready = sorted(name for name, d in remaining.items() if not d)
    while ready:
        name = ready.pop(0)
        order.append(name)
        for other, d in remaining.items():
            if name in d:
                d.discard(name)
                if not d and other not in order and other not in ready:
                    ready.append(other)
        ready.sort()
    for name in sorted(set(remaining) - set(order)):
        through = ", ".join(_cycle_path(name, deps))
        errors[name] = f"{name} depends on itself through {through}" if through else f"{name} depends on itself"

    def lookup(ref: str) -> Quantity:
        if units[ref] == TEXT:
            raise ExpressionError(not_a_number(ref))
        return Quantity(values[ref], units[ref])

    def text_of(ref: str) -> str:
        if units.get(ref) != TEXT:
            raise ExpressionError(f"{ref} is not a Text parameter. {TEXT_RULE}")
        return str(values[ref])

    for name in order:
        try:
            if units[name] == TEXT:
                values[name] = text_value(trees[name], text_of)
                continue
            q = evaluate(trees[name], lookup, display_unit)
            values[name] = _convert(name, q, units[name], display_unit)
        except ExpressionError as exc:
            errors[name] = worded(exc)  # the sentence, its code kept with it (item E6a)
    return values, errors


def references_to(name: str, user: dict[str, dict[str, Any]], model: Iterable[ModelParameter]) -> list[str]:
    """The parameters and dimensions whose expressions use ``name``."""
    found: list[str] = []
    for other, record in user.items():
        if other != name and _uses(str(record["expr"]), name):
            found.append(other)
    for m in model:
        if not m.driven and m.name != name and _uses(m.expr, name):
            found.append(m.name)
    return found


def _uses(expr: str, name: str) -> bool:
    try:
        return name in names_in(expr)
    except ExpressionError:
        return False


# ---------------------------------------------------------------------------
# a removed dimension that other expressions name (chunk 6 decision 176, item X16)
# ---------------------------------------------------------------------------


def used_names(expr: str) -> set[str]:
    """The names ``expr`` uses; none for an expression that does not read."""
    try:
        return names_in(expr)
    except ExpressionError:
        return set()


def gone_names_in(expr: str, gone: set[str]) -> list[str]:
    """The names of ``gone`` that ``expr`` uses, sorted."""
    return sorted(used_names(expr) & gone)


def value_expression(value: float, unit: str, display_unit: Unit) -> str:
    """What an expression becomes when a name it used is gone (decision 176): its value, with ``mm`` written after a
    length in a document not in millimetres, so it reads the same at the next regeneration (as ``Sketch.plain_expr``);
    an angle's degrees and a plain number stay bare."""
    text = number_text(value)
    return f"{text} mm" if unit == LENGTH and display_unit != Unit.MM else text


@dataclass
class Resolved:
    """Decision 176 applied to the expressions outside the edited sketch that name a gone dimension: each feature's
    new params, the user parameters' new table (None: unchanged), and each dependent with the gone names it used,
    its value and its unit, for the message."""

    features: dict[str, dict[str, Any]] = field(default_factory=dict)
    parameters: ParameterTable | None = None
    dependents: list[tuple[str, list[str], Any, str]] = field(default_factory=list)


def resolved_words(dependents: Iterable[tuple[str, list[str], Any, str]], display_unit: Unit) -> str:
    """Each dependent in words, "d2 used d1 and now holds its value, 2 in", joined by "; "."""
    out = []
    for name, used, value, unit in dependents:
        if unit == LENGTH:
            shown = format_length(value, display_unit)
        elif unit == ANGLE:
            shown = f"{format_number(value, 4)} deg"
        elif unit == TEXT:
            shown = quote_text(value)
        else:
            shown = format_number(value, 4)
        out.append(f"{name} used {' and '.join(used)} and now holds its value, {shown}")
    return "; ".join(out)
