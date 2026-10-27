"""Chunk 5, decision 48: the census and the step-by-step replay of the random-order test of the modify tools, whose
pytest test moved into the suite as ``tests/unit/sketch/test_modify_random_order.py`` (session 7c, item 5) once
faults 3 and 4 were fixed; ``Sequence`` is imported from there.

Run: ``python tools/spikes/sketch_random_order.py 1 60`` (a census of seeds 1 to 60: the first failure of each,
grouped), ``python tools/spikes/sketch_random_order.py --replay 33 41`` (one seed step by step, the committed params
solved afresh after each).

Figures (2026-10-26, this PC; 45 steps a seed):

  - on 25884a9 (before the two fixes): seed 2, step 19 raised ExpressionError from Offset's OK with "d" (fault 1,
    fixed in 85489a6); with that fixed, seed 7, step 36 found the committed sketch unsolvable after a cancelled
    pattern edit (fault 2, fixed in 556f700);
  - with both fixed, seeds 1 to 60: 57 pass; seeds 11 (step 28) and 21 (step 18) raise RegenError from
    ``GC_MakeArcOfCircle`` in the region split's face builder (fault 3, fixed in f0e9af4: two circles held tangent
    a hair deep cut each other twice inside one node); seed 33 (step 41) commits a mirror of a line whose end lies on
    the mirror line's extension, and the sketch read back from the committed params does not solve (fault 4, fixed
    in 423c60d: a pair mirrored onto itself made PlaneGCS's pair symmetry degenerate);
  - the census of seeds 1 to 60 with faults 1 and 2 fixed took 192 s on this PC (about 3.2 s a seed); with faults 3
    and 4 fixed (session 7c, at 423c60d plus the move), all 60 pass in 200.1 s.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repo root, for tests.unit when run as a script
from jjcad.core.sketch import Sketch  # noqa: E402
from jjcad.core.sketch.model import SketchError  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from tests.unit.sketch.test_modify_random_order import Sequence, StepFailed  # noqa: E402


# -- the census and the replay (the spike's command line) -------------------------------------------------------------


def _load_plugins() -> None:
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry

    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")


def census(first: int, last: int) -> None:
    import tempfile
    from collections import defaultdict

    groups: dict[str, list[str]] = defaultdict(list)
    for seed in range(first, last + 1):
        sequence = Sequence(seed, Path(tempfile.mkdtemp()))
        try:
            sequence.run()
            groups["passed"].append(str(seed))
        except StepFailed as exc:
            lines = str(exc).splitlines()
            problem = next((l.strip() for l in lines[1:] if l.strip() and not l.startswith("  ")), lines[-1])
            groups[problem[:160]].append(lines[0][:70])
    for problem, seeds in groups.items():
        print(f"[{len(seeds)}] {problem}")
        for s in seeds[:6]:
            print(f"      {s}")


def replay(seed: int, upto: int) -> None:
    import tempfile

    sequence = Sequence(seed, Path(tempfile.mkdtemp()))
    names = [n for n, w in sequence.OPERATIONS for _ in range(w)]
    for step in range(1, upto + 1):
        name = sequence.rng.choice(names)
        try:
            did = getattr(sequence, name)()
        except SketchError as exc:
            did = f"refused: {exc}"
        fresh = solve_sketch(Sketch.from_params(sequence.feature.params))
        print(f"{step}: {did} | working copy {sequence.editor.report.status} | committed, solved afresh {fresh.status} {fresh.message[:90] if fresh.status != 'ok' else ''}")


if __name__ == "__main__":
    import sys

    _load_plugins()
    if sys.argv[1:2] == ["--replay"]:
        replay(int(sys.argv[2]), int(sys.argv[3]))
    else:
        census(int(sys.argv[1]), int(sys.argv[2]))
