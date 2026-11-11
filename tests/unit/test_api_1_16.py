"""Plugin API 1.16 (Phase 2 chunk 6b item N27, backlog P34): a canvas interaction that waits for a plane takes one from the Browser."""

from __future__ import annotations

import jjcad.api as api


def test_the_version_is_1_16_and_names_take_plane():
    major, minor, _patch = (int(p) for p in api.API_VERSION.split("."))
    assert (major, minor) >= (1, 16)
    assert "1.16.0" in api.__doc__ and "take_plane" in api.__doc__


def test_the_plane_pick_offers_take_plane_and_passes_the_plane_on_with_its_pending_tool():
    """Headless: ``PlanePick.take_plane`` hands the Browser's plane to ``chosen``, the road a canvas click takes, so a
    subclass that overrides ``chosen`` (Insert DXF's selector) gets it too."""
    from jjcad.plugins.sketch.controller import PlanePick

    made = []

    class Controller:
        def create_on(self, plane, pending_tool=""):
            made.append((plane, pending_tool))

    pick = PlanePick(None, Controller(), "line")
    assert pick.take_plane({"kind": "origin", "name": "XZ"}) is True
    assert made == [({"kind": "origin", "name": "XZ"}, "line")]

    class Selector(PlanePick):
        def chosen(self, plane):
            made.append(("selector", plane))

    assert Selector(None, Controller()).take_plane({"kind": "origin", "name": "YZ"}) is True
    assert made[-1] == ("selector", {"kind": "origin", "name": "YZ"}) and len(made) == 2
