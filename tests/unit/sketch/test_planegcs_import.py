"""The sketch solver dependency: ``planegcs`` at the pinned version imports
and solves a trivial system (Phase 2 chunk 1, build item 1)."""

from __future__ import annotations

from importlib import metadata

PINNED = "0.9.6"


def test_planegcs_is_installed_at_the_pinned_version():
    import planegcs

    assert metadata.version("planegcs") == PINNED
    assert hasattr(planegcs, "Sketch") and hasattr(planegcs, "SolveStatus")


def test_planegcs_solves_a_horizontal_line():
    import planegcs

    sketch = planegcs.Sketch()
    a = sketch.add_point(0.0, 0.0)
    b = sketch.add_point(10.0, 3.0)
    line = sketch.add_line(a, b)
    sketch.horizontal(line)
    status = sketch.solve()
    assert status in (planegcs.SolveStatus.Success, planegcs.SolveStatus.Converged)
    assert sketch.get_point(b)[1] == sketch.get_point(a)[1]
    assert sketch.diagnose().dof == 3  # two free points minus one horizontal
