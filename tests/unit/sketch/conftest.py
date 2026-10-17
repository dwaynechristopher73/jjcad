"""Fixtures for the headless sketch tests: a registry with the solid and
sketch plugins, and a few ready-made sketches."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch


@pytest.fixture
def sketch_registry():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


def rectangle(sketch: Sketch, x: float, y: float, w: float, h: float) -> list:
    """Four lines joined by badge-less coincidents, horizontal and vertical (the 2-Point Rectangle)."""
    a = sketch.add_line((x, y), (x + w, y))
    b = sketch.add_line((x + w, y), (x + w, y + h))
    c = sketch.add_line((x + w, y + h), (x, y + h))
    d = sketch.add_line((x, y + h), (x, y))
    for p, q in ((a, b), (b, c), (c, d), (d, a)):
        sketch.add_constraint("coincident", [f"{p.id}.end", f"{q.id}.start"], badge=False)
    sketch.add_constraint("horizontal", [a.id])
    sketch.add_constraint("vertical", [b.id])
    sketch.add_constraint("horizontal", [c.id])
    sketch.add_constraint("vertical", [d.id])
    return [a, b, c, d]


def plate_sketch(plane=None) -> Sketch:
    """A 40 x 20 rectangle with a 4 mm hole and a loose arc: one profile with a hole, one open wire."""
    sketch = Sketch(plane)
    rectangle(sketch, 0, 0, 40, 20)
    sketch.add_circle((20, 10), 4)
    sketch.add_arc((60, 10), 5, 0, math.pi)
    return sketch
