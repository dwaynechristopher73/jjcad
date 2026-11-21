"""The design plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table

HELP = help_table(
    {
        "feature.delete": (
            "Deletes a feature from the timeline and rebuilds the design without it.",
            "Use it when a step of the design is no longer wanted. Undo brings it back.",
            "Delete",
            ("remove feature", "erase"),
        ),
        "feature.suppress": (
            "Suppresses a feature, or brings a suppressed one back, without deleting it.",
            "Use it to see the design without a step while keeping the step to bring back later. A suppressed feature stays in the timeline.",
            "Suppress Features",
            ("unsuppress", "disable feature"),
        ),
        "parameters.delete": (
            "Deletes a user parameter that nothing in the design refers to.",
            "Use it to tidy the parameters table. A parameter that something in the design still uses is refused.",
            "Change Parameters",
            ("remove parameter",),
        ),
        "parameters.rename": (
            "Renames a parameter and every expression that refers to it.",
            "Use it when a parameter's name no longer says what it holds. Every expression that names it is rewritten to the new name in the same step.",
            "Change Parameters",
            ("parameter name",),
        ),
        "parameters.set": (
            "Gives a parameter a new expression and rebuilds the design from it.",
            "Use it to change a size held as a parameter. Every dimension and parameter that refers to it follows.",
            "Change Parameters",
            ("parameter value", "expression"),
        ),
    }
)
