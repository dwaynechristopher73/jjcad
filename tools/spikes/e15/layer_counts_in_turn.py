"""Spike (item E15b, session PP73; decision 617 (d), Mr. Hamilton's J3): Insert DXF's list as it stood before
``ae6e00d``, each layer's count asked in turn (``ImportedDrawing.count([name])`` for each name, a walk of every entity
a layer), on 20,000 lines each on a layer of its own, beside the one pass that replaced it (``layer_rows``).

S346 (6) gave 9.48 s for the first with no command or output kept; decision 617 (d) strikes that figure, and this
script and its output (``layer_counts_in_turn.out``) measure it again. Run:
``.venv\\Scripts\\python.exe tools/spikes/e15/layer_counts_in_turn.py``.
"""

import time

from jjcad.core.sketch.imported import ImportedDrawing
from jjcad.core.sketch.model import Line

drawing = ImportedDrawing("layers.dxf")
for i in range(20_000):
    drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), f"L{i}")


def count_before(layers):
    """``ImportedDrawing.count`` as it stood before ``ae6e00d`` (``git show ae6e00d^:jjcad/core/sketch/imported.py``)."""
    return sum(1 for layer in drawing.layers if layers is None or layer in layers)


for name, work in (
    ("each layer's count asked in turn (the dialog and count before ae6e00d)", lambda: [f"{n} ({count_before([n])})" for n in drawing.layer_names()]),
    ("each layer's count asked in turn of today's count (a set)", lambda: [f"{n} ({drawing.count([n])})" for n in drawing.layer_names()]),
    ("every layer counted in one pass (layer_rows, since ae6e00d)", lambda: [f"{n} ({held})" for n, held in drawing.layer_rows()]),
):
    took = []
    for _ in range(2):
        began = time.perf_counter()
        rows = work()
        took.append(time.perf_counter() - began)
    print(f"{name}: {min(took):.2f} s, the slower of two {max(took):.2f} s; {len(rows):,} rows")
