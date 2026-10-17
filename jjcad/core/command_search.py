"""Ranking for the S-key command search (no Qt, so it is unit-tested headless).

The user types a few letters; every visible command whose label, ID or
category contains them is a match. Matches are ordered the way a user
expects: a label that starts with the text first, then a word of the label
that starts with it, then a label that contains it, then the ID, then the
category; ties keep label order. An empty query lists every command, so the
box doubles as a browsable list of everything the app can do.
"""

from __future__ import annotations

from collections.abc import Iterable

from jjcad.core.registry import CommandSpec


def _score(spec: CommandSpec, needle: str) -> int | None:
    """Lower is better; None when the command does not match."""
    label = spec.label.lower()
    if label.startswith(needle):
        return 0
    if any(word.startswith(needle) for word in label.split()):
        return 1
    if needle in label:
        return 2
    if needle in spec.id.lower():
        return 3
    if needle in spec.category.lower():
        return 4
    return None


def rank(specs: Iterable[CommandSpec], query: str) -> list[CommandSpec]:
    """The visible commands matching ``query``, best match first. Several
    words must all match (each against label, ID or category)."""
    words = [w for w in query.lower().split() if w]
    rows: list[tuple[int, str, CommandSpec]] = []
    for spec in specs:
        if spec.hidden:
            continue
        scores = [_score(spec, w) for w in words]
        if any(s is None for s in scores):
            continue
        rows.append((max(scores) if scores else 0, spec.label.lower(), spec))
    rows.sort(key=lambda r: (r[0], r[1], r[2].id))
    return [r[2] for r in rows]
