"""The shell plugin's help records (Phase 2.5 item E17, decision 238): each command's one-liner, when to use it,
Fusion's command it matches (empty for a JJ CAD addition) and other words it is searched by."""

from __future__ import annotations

from jjcad.api import help_table


def _panel(name: str, holds: str) -> tuple[str, str, str, tuple[str, ...]]:
    return (
        f"Shows or hides the {name}.",
        f"Use it to make room on the screen or to bring the {name} back after closing it. The {name} holds {holds}.",
        name if name == "Browser" else "",
        ("panel", "dock", name.lower()),
    )


HELP = help_table(
    {
        "app.preferences": (
            "Opens Preferences: the settings JJ CAD keeps between starts.",
            "Use it to set how JJ CAD behaves for every design, such as the unit a new design starts in, the tooltips and how often a recovery copy of unsaved work is written. Apply keeps the dialog open; OK keeps the settings and closes it.",
            "Preferences",
            ("settings", "options"),
        ),
        "app.preferences.set": (
            "Sets one or more of JJ CAD's preferences by name.",
            "Use it from a script or an AI assistant to change a preference without the dialog. Each value is checked and kept for the next start.",
            "Preferences",
            ("settings", "options"),
        ),
        "app.profile_menu": (
            "Opens the profile menu, which holds Preferences.",
            "Use it to reach Preferences. JJ CAD has no account, so the menu holds no account entries.",
            "Profile menu",
            ("account", "user"),
        ),
        "document.units": (
            "Changes the unit every length in this design is shown and typed in.",
            "Use it when a design is drawn in inches but shown in millimetres, or the other way round. Lengths are stored in millimetres, so nothing moves; only the numbers shown change.",
            "Change Active Units",
            ("units", "inches", "millimetres"),
        ),
        "file.recover": (
            "Lists the recovery copies of designs whose last changes were not saved.",
            "Use it after JJ CAD or the PC stopped with unsaved work: Open brings a copy back and Save makes it the design; Delete takes one away for good. A copy is kept until you do one or the other.",
            "Recover Documents",
            ("recovery", "autosave", "backup", "crash", "restore"),
        ),
        "recovery.list": (
            "Lists the recovery copies JJ CAD keeps, as data.",
            "Use it from a script or an AI assistant to see which designs have unsaved work that can be brought back. A copy a running JJ CAD is still writing is not listed.",
            "Recover Documents",
            ("recovery", "autosave"),
        ),
        "recovery.open": (
            "Opens a recovery copy as the open design, unsaved.",
            "Use it through Recover Documents' Open. The copy is kept until the design is saved.",
            "Recover Documents",
            ("recovery", "restore"),
        ),
        "recovery.delete": (
            "Deletes a recovery copy for good.",
            "Use it through Recover Documents' Delete, which asks first. The changes in the copy are gone with it.",
            "Recover Documents",
            ("recovery", "discard"),
        ),
        "edit.delete": (
            "Deletes the selection.",
            "Use it to remove sketch geometry, constraints or dimensions you have selected. Undo brings them back.",
            "Delete",
            ("remove", "erase"),
        ),
        "edit.redo": (
            "Does again the step Undo last took back.",
            "Use it when you undid one step too many. Any new change clears what Redo could bring back.",
            "Redo",
            ("redo",),
        ),
        "edit.repeat": (
            "Runs the last command again.",
            "Use it to repeat a tool you have just used without finding it in the toolbar again. Undo, Redo and Repeat Last itself are never repeated.",
            "Repeat",
            ("again", "repeat last"),
        ),
        "edit.undo": (
            "Takes back the last step.",
            "Use it to step back after a change you did not mean. Each command is one step, however many entities it changed.",
            "Undo",
            ("back", "revert"),
        ),
        "file.new": (
            "Starts a new, empty design.",
            "Use it to begin a new part. With unsaved changes in the open design, JJ CAD asks first whether to save them.",
            "New Design",
            ("new file", "create"),
        ),
        "file.open": (
            "Opens a design, a STEP model, or a DXF or SVG drawing as a sketch.",
            "Use it to go on with a saved design or to bring in a model from another program. With unsaved changes in the open design, JJ CAD asks first whether to save them.",
            "Open",
            ("load", "import"),
        ),
        "file.save": (
            "Saves the design to its file, or asks for a file the first time.",
            "Use it often while you work. Ctrl+S saves from anywhere in the window.",
            "Save",
            ("store", "write"),
        ),
        "file.save_as": (
            "Saves the design to a new file, which it then works on.",
            "Use it to keep a copy under another name or in another folder. The design goes on in the new file.",
            "Save As",
            ("save copy", "rename file"),
        ),
        "jobs.cancel": (
            "Stops a running job, such as the read of a STEP file; nothing it was making is kept.",
            "Use it from a script or an AI assistant to stop long work. In the window, the Cancel button beside the progress in the status bar does the same.",
            "",
            ("stop", "abort"),
        ),
        "jobs.list": (
            "Lists the jobs running in the background, each with its progress, and the last that ended.",
            "Use it from a script or an AI assistant to see how far long work has got. In the window, the status bar shows the same progress.",
            "",
            ("progress", "background", "tasks"),
        ),
        "help.search": (
            "Opens the command search: type part of a command's name and press Enter to run it.",
            "Use it when you know what you want but not where its button is. A command that does not apply right now is listed grey.",
            "Toolbox search (S)",
            ("find command", "search"),
        ),
        "help.shortcuts": (
            "Lists every keyboard shortcut.",
            "Use it to learn the keys for the tools you use most. The list shows each key beside its command.",
            "Keyboard Shortcuts",
            ("keys", "hotkeys"),
        ),
        "view.command_line": (
            "Shows or hides the command line, where commands and points are typed.",
            "Use it to type a command by its alias, such as L for Line, and points as x,y or @dx,dy. The setting is kept for the next start.",
            "",
            ("command prompt", "alias", "typing"),
        ),
        "view.layout_menu": (
            "Opens the View menu: the panels to show or hide and Reset layout.",
            "Use it to bring back a closed panel. Reset layout puts every panel back where it starts.",
            "",
            ("panels", "window layout"),
        ),
        "view.reset_layout": (
            "Puts every panel and the window back where they start.",
            "Use it when panels have been moved, resized or closed and the window is hard to work in. Only the layout changes; the design is untouched.",
            "Reset to Default Layout",
            ("default layout", "restore panels"),
        ),
        "view.show_browser": _panel("Browser", "the design's origin, bodies and sketches"),
        "view.show_command_panel": _panel("Command panel", "the open command's dialog"),
    }
)
