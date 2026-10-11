"""Selection helpers shared by core, the viewer and the UI (no Qt).

A selection is a list of IDs: stable element IDs (``F:``, ``E:``, ``V:``
prefixed, see ``core.naming``) or body IDs (``Body1``). The viewer keeps
its OCCT selection in step with ``Session.selection`` in both directions.

``SELECTION_KINDS`` are the kinds a selection filter may allow. The filter
is API for now (``Session.view.set_selection_filter``); a toolbar control
for it comes when a command needs it.
"""

from __future__ import annotations

from collections.abc import Iterable

from jjcad.core.naming import EDGE, FACE, VERTEX

SELECTION_KINDS = ("face", "edge", "vertex", "body")
DEFAULT_FILTER = frozenset(("face", "edge", "vertex"))
_PREFIX_KIND = {FACE: "face", EDGE: "edge", VERTEX: "vertex"}
_PLURAL = {"face": "faces", "edge": "edges", "vertex": "vertices", "body": "bodies"}


def kind_of_id(element_id: str) -> str:
    """``F:Box1:top`` -> ``face``; an ID without a known prefix is a body."""
    prefix, sep, _rest = element_id.partition(":")
    if sep and prefix in _PREFIX_KIND:
        return _PREFIX_KIND[prefix]
    return "body"


def describe(ids: Iterable[str]) -> str:
    """Status text for a selection: ``1 face selected``,
    ``2 faces, 1 edge selected``, ``Body1 selected``, or ``""`` when empty."""
    ids = list(ids)
    if not ids:
        return ""
    if len(ids) == 1 and kind_of_id(ids[0]) == "body":
        return f"{ids[0]} selected"
    counts: dict[str, int] = {}
    for element_id in ids:
        kind = kind_of_id(element_id)
        counts[kind] = counts.get(kind, 0) + 1
    parts = [f"{n} {kind if n == 1 else _PLURAL[kind]}" for kind, n in counts.items()]
    return ", ".join(parts) + " selected"


def check_filter(kinds: Iterable[str]) -> frozenset[str]:
    kinds = frozenset(kinds)
    unknown = kinds - set(SELECTION_KINDS)
    if unknown:
        raise ValueError(f"Unknown selection kinds {sorted(unknown)}; expected a subset of {list(SELECTION_KINDS)}")
    return kinds
