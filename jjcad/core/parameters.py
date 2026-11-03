"""Document parameters, version 2 (Phase 2 chunk 3, reference section 10.4
and 10.5).

``Document.parameters`` is a ``ParameterTable``: ``{name: {"expr": str,
"value": float, "unit": "mm" | "deg" | "", "comment": str}}``. Values are
stored in millimetres (length), degrees (angle) or as plain numbers (no
unit). Assigning a bare number, as Phase 0 code and tests do
(``doc.parameters["L"] = 40``), makes a millimetre record whose expression
is the number.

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

from dataclasses import dataclass, field
from typing import Any, Iterable

from jjcad.core.expressions import ANGLE, KIND_NAMES, LENGTH, PLAIN, ExpressionError, Quantity, evaluate, format_number, names_in, number_text, parse
from jjcad.core.units import Unit, format_length

UNITS = (LENGTH, ANGLE, PLAIN)


def make_record(expr: str, value: float, unit: str = LENGTH, comment: str = "") -> dict[str, Any]:
    if unit not in UNITS:
        raise ExpressionError(f"A parameter's unit is mm, deg or none, not {unit!r}")
    return {"expr": str(expr), "value": float(value), "unit": unit, "comment": str(comment)}


def normalize_record(value: Any) -> dict[str, Any]:
    """A bare number becomes a millimetre record; a dict is completed."""
    if isinstance(value, dict):
        expr = value.get("expr")
        number = float(value.get("value", 0.0))
        if expr is None or expr == "":
            expr = number_text(number)
        return make_record(expr, number, value.get("unit", LENGTH), value.get("comment", ""))
    number = float(value)
    return make_record(number_text(number), number, LENGTH, "")


class ParameterTable(dict):
    """``dict`` of parameter records that accepts bare numbers on assignment."""

    def __init__(self, items: Any = None, **kwargs: Any) -> None:
        super().__init__()
        if items:
            self.update(items)
        if kwargs:
            self.update(kwargs)

    def __setitem__(self, name: str, value: Any) -> None:
        super().__setitem__(str(name), normalize_record(value))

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
        return float(self[name]["value"])

    def quantity(self, name: str) -> Quantity:
        record = self[name]
        return Quantity(float(record["value"]), record["unit"])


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
) -> tuple[dict[str, float], dict[str, str]]:
    """Evaluate every user parameter and every driving model parameter in
    dependency order. Returns the new value of every name (unchanged where
    evaluation failed) and the errors by name, in plain English."""
    exprs: dict[str, str] = {}
    units: dict[str, str] = {}
    values: dict[str, float] = {}
    for name, record in user.items():
        exprs[name] = str(record["expr"])
        units[name] = record.get("unit", LENGTH)
        values[name] = float(record["value"])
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
            errors[name] = str(exc)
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
        return Quantity(values[ref], units[ref])

    for name in order:
        try:
            q = evaluate(trees[name], lookup, display_unit)
            values[name] = _convert(name, q, units[name], display_unit)
        except ExpressionError as exc:
            errors[name] = str(exc)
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
    text = repr(float(value))
    return f"{text} mm" if unit == LENGTH and display_unit != Unit.MM else text


@dataclass
class Resolved:
    """Decision 176 applied to the expressions outside the edited sketch that name a gone dimension: each feature's
    new params, the user parameters' new table (None: unchanged), and each dependent with the gone names it used,
    its value and its unit, for the message."""

    features: dict[str, dict[str, Any]] = field(default_factory=dict)
    parameters: ParameterTable | None = None
    dependents: list[tuple[str, list[str], float, str]] = field(default_factory=list)


def resolved_words(dependents: Iterable[tuple[str, list[str], float, str]], display_unit: Unit) -> str:
    """Each dependent in words, "d2 used d1 and now holds its value, 2 in", joined by "; "."""
    out = []
    for name, used, value, unit in dependents:
        if unit == LENGTH:
            shown = format_length(value, display_unit)
        elif unit == ANGLE:
            shown = f"{format_number(value, 4)} deg"
        else:
            shown = format_number(value, 4)
        out.append(f"{name} used {' and '.join(used)} and now holds its value, {shown}")
    return "; ".join(out)
