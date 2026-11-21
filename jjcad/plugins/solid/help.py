"""The solid plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table

HELP = help_table(
    {
        "solid.box": (
            "Makes a box body, 40 by 20 by 10 mm unless its sizes are given.",
            "Use it for a quick block to start a part from. Its dialog arrives with the solid tools; until then it is made at its default sizes.",
            "Box",
            ("block", "cube", "cuboid"),
        ),
        "solid.fillet": (
            "Rounds the selected edges of a body to a radius.",
            "Use it to break sharp edges on a part. Select the edges first; an edge the radius cannot round is refused in words.",
            "Fillet",
            ("round", "edge fillet", "blend"),
        ),
    }
)
