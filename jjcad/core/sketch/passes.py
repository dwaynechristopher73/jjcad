"""The sketch's whole-sketch passes, counted (Phase 2.5 item E14c, decisions 533 and 541 (c)).

An edit beside a large import costs the window's thread the pieces it touches and the whole-sketch checks that guard
it. Each pass S230 (5) (a) names tells ``walked`` how many members it read or made (curves, constraints, dimensions),
so a test holds a pass to the touched pieces and a spike prints what each edit walked. Nothing is recorded, and nothing
is paid but one global read, unless a recorder stands (``recording``).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

_recorder: dict[str, list[int]] | None = None


def walked(name: str, members: int) -> None:
    """The pass ``name`` read or made ``members`` members in one call."""
    if _recorder is not None:
        _recorder.setdefault(name, []).append(int(members))


@contextmanager
def recording() -> Iterator[dict[str, list[int]]]:
    """Record every pass made inside the block: its name, and the members each call walked."""
    global _recorder
    before, _recorder = _recorder, {}
    try:
        yield _recorder
    finally:
        _recorder = before


__all__ = ["recording", "walked"]
