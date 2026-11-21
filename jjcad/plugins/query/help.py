"""The query plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table

HELP = help_table(
    {
        "history.diff": (
            "Lists what changed in the design between two steps of its record of commands.",
            "Use it from a script or an AI assistant to see what a run of commands did. It names the entities added, removed and changed.",
            "",
            ("changes", "difference"),
        ),
        "history.list": (
            "Lists the design's record of commands, each step with its values and what it changed.",
            "Use it from a script or an AI assistant to read back what was done. Each line names its command, its values and the step it made.",
            "",
            ("journal", "history", "log"),
        ),
        "query.diff": (
            "Compares two snapshots of the design and lists the keys that differ.",
            "Use it after a command to check exactly what it changed. Take a snapshot before and after, then compare the two.",
            "",
            ("compare", "difference"),
        ),
        "query.measure": (
            "Measures a body or a face: its volume, area and centre, in millimetres.",
            "Use it to check a part's size or mass properties. The values are the kernel's own, exact to the model.",
            "Measure",
            ("volume", "area", "inspect"),
        ),
        "query.snapshot": (
            "Takes a snapshot of the whole design's state as data.",
            "Use it from a script or an AI assistant to read the design in one call. Two snapshots compared show what changed between them.",
            "",
            ("state", "dump"),
        ),
        "query.summary": (
            "Summarises the design: its features, bodies, sketches and units.",
            "Use it first from a script or an AI assistant to see what the design holds. It is short; take a snapshot for every detail.",
            "",
            ("inspect design", "overview"),
        ),
    }
)
