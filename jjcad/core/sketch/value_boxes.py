"""``ToolValueBoxes`` (API 1.8, Phase 2 chunk 3 item 9): the on-canvas value
boxes a create tool shows while placing geometry (reference section 4,
14.4; U9, U10). No Qt: this is the state the tool reads and the host's
widgets mirror.

A tool declares its fields (``ValueField``: a key, a label and a unit) and
feeds them the cursor-derived *live* values on every move. The first field
is active and takes typed digits with no click; **Tab** locks a typed value
(only a typed one: a cursor-derived value is never locked) and moves to
the next field, **Shift+Tab** moves back; **Enter** commits every typed
value and the rest keep following the cursor until the click places the
entity. A field with typed text that reads as a value is *constrained*:
the tool honours it in the rubber band and, on placement, writes a driving
dimension for it (``dimensioned``). A click with nothing typed leaves the
geometry free. Typed text is evaluated by the callable the tool supplies
(an expression with the document's parameters and units) so ``30``,
``2 in`` and ``width / 2`` all work; the typed text itself becomes the
dimension's expression.

A **count field** (API 1.9, chunk 4 item 10: the polygon's Sides box) has
``unit="count"`` and ``dimension_type=""``: it takes a whole number in
``COUNT_RANGE`` (no unit, no expression), shows its live value as a whole
number and never becomes a dimension.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

Evaluate = Callable[[str, "ValueField"], float]  # (text, field) -> millimetres or degrees; raises on bad text
Format = Callable[[float, str], str]  # (value, unit) -> the text the box shows for a live value
COUNT = "count"  # a field's unit for a whole number that is never a dimension (the polygon's Sides)
COUNT_RANGE = (3, 64)  # the Sides a polygon takes (64: spike C's largest, 19 ms to solve and diagnose)


@dataclass(frozen=True)
class ValueField:
    key: str  # "length", "angle", "width", "height", "diameter", "radius"
    label: str  # the caption beside the box
    unit: str = "mm"  # "mm", "deg" or "count"
    dimension_type: str = "distance"  # the dimension a typed value becomes (``check_value`` uses it too); "" for a count


def read_count(text: str, label: str = "Sides") -> int:
    """A count field's text as a whole number in ``COUNT_RANGE``; a plain-English error otherwise."""
    low, high = COUNT_RANGE
    stripped = text.strip()
    if not stripped.isdigit() or not (low <= int(stripped) <= high):
        raise ValueError(f"{label} takes a whole number from {low} to {high}")
    return int(stripped)


def _plain_format(value: float, _unit: str) -> str:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return text or "0"


def _plain_evaluate(text: str, _field: ValueField) -> float:
    return float(text)


class ToolValueBoxes:
    def __init__(self, fields: Sequence[ValueField], evaluate: Evaluate | None = None, format: Format | None = None) -> None:
        if not fields:
            raise ValueError("A tool's value boxes need at least one field")
        self.fields: tuple[ValueField, ...] = tuple(fields)
        self.evaluate: Evaluate = evaluate or _plain_evaluate
        self.format: Format = format or _plain_format
        self.shown = False
        self.position: tuple[float, float] = (0.0, 0.0)  # the cursor, in canvas pixels; the boxes sit beside it
        self.live: dict[str, float] = {}  # the cursor-derived value per field
        self.typed: dict[str, str] = {}  # what the user typed, per field (absent: nothing typed)
        self.locked: set[str] = set()  # typed fields locked by Tab or Enter (the padlock)
        self.active: str = self.fields[0].key  # the field with the keyboard

    # -- fields ----------------------------------------------------------------------------------
    def field(self, key: str) -> ValueField:
        for f in self.fields:
            if f.key == key:
                return f
        raise KeyError(f"No value box called {key!r}")

    @property
    def keys(self) -> list[str]:
        return [f.key for f in self.fields]

    # -- showing -------------------------------------------------------------------------------------
    def show(self, position: tuple[float, float]) -> None:
        self.shown = True
        self.position = (float(position[0]), float(position[1]))

    def move(self, position: tuple[float, float]) -> None:
        self.position = (float(position[0]), float(position[1]))

    def hide(self) -> None:
        self.shown = False

    def reset(self) -> None:
        """For the next entity: nothing typed, nothing locked, the first field active."""
        self.typed.clear()
        self.locked.clear()
        self.active = self.fields[0].key

    # -- values ----------------------------------------------------------------------------------------
    def set_live(self, key: str, value: float) -> None:
        self.field(key)
        self.live[key] = float(value)

    def set_typed(self, key: str, text: str) -> None:
        """What the user typed; empty text means nothing typed. Typing into a
        locked field unlocks it (the padlock goes until Tab locks it again)."""
        self.field(key)
        if text:
            self.typed[key] = text
        else:
            self.typed.pop(key, None)
        self.locked.discard(key)

    def is_typed(self, key: str) -> bool:
        return key in self.typed

    def is_locked(self, key: str) -> bool:
        return key in self.locked

    def text(self, key: str) -> str:
        """What the box shows: the typed text, else the live value."""
        if key in self.typed:
            return self.typed[key]
        if key in self.live:
            f = self.field(key)
            return str(int(round(self.live[key]))) if f.unit == COUNT else self.format(self.live[key], f.unit)
        return ""

    def typed_value(self, key: str) -> float:
        """The typed text evaluated (millimetres, degrees or a count); raises for text that does not read."""
        f = self.field(key)
        if f.unit == COUNT:
            return float(read_count(self.typed[key], f.label))
        return float(self.evaluate(self.typed[key], f))

    def constrained(self, key: str) -> float | None:
        """The value the tool must honour for ``key``: a typed value that reads, else None (the cursor rules)."""
        if key not in self.typed:
            return None
        try:
            return self.typed_value(key)
        except Exception:  # noqa: BLE001 - half-typed text is no value yet; the click or Enter reports it
            return None

    def value(self, key: str) -> float | None:
        constrained = self.constrained(key)
        return constrained if constrained is not None else self.live.get(key)

    def check(self) -> None:
        """Every typed field must read as a value, else a plain-English error naming the box."""
        for f in self.fields:
            if f.key in self.typed:
                try:
                    self.typed_value(f.key)
                except Exception as exc:  # noqa: BLE001 - the message is what matters
                    raise ValueError(f"{f.label}: {exc}") from None

    # -- the keys ----------------------------------------------------------------------------------------
    def tab(self, forward: bool = True) -> str:
        """Tab locks the active field when something was typed there (never a
        cursor-derived value, 14.4) and moves to the next field; Shift+Tab
        moves back (U10). Returns the field now active."""
        if forward and self.active in self.typed:
            self.typed_value(self.active)  # raises for text that does not read: nothing locked, nothing moved
            self.locked.add(self.active)
        keys = self.keys
        index = keys.index(self.active)
        self.active = keys[(index + (1 if forward else -1)) % len(keys)]
        return self.active

    def commit(self) -> list[str]:
        """Enter: every typed value is locked; the rest follow the cursor until
        the click. Returns the keys locked. Raises for text that does not read."""
        self.check()
        for key in self.typed:
            self.locked.add(key)
        return [k for k in self.keys if k in self.locked]

    @property
    def all_locked(self) -> bool:
        return all(k in self.locked for k in self.keys)

    @property
    def any_typed(self) -> bool:
        return bool(self.typed)

    def dimensioned(self) -> list[tuple[str, str]]:
        """The fields that become driving dimensions on the new geometry: every typed one but a count, with its text."""
        return [(f.key, self.typed[f.key]) for f in self.fields if f.key in self.typed and f.unit != COUNT]
