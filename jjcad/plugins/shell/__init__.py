"""Built-in shell plugin: the Fusion-style layout regions, workspaces, toolbar
tabs and panels, and the file and edit commands. Registered through the same
public API a third-party add-on uses (rule 2).

Regions provided here: app bar, workspace selector, toolbar, browser,
timeline, the command line strip above it (hidden until the View menu turns
it on), command dialogs. The viewer plugin provides the canvas, ViewCube
and navigation bar.
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext
from jjcad.plugins.shell import document_settings, file_commands, layout_commands, preference_ops, preferences_dialog, recover_documents
from jjcad.plugins.shell.app_bar import APP_BAR_RIGHT_TAB, APP_BAR_TAB, AppBar
from jjcad.plugins.shell.browser import Browser
from jjcad.plugins.shell.command_line import CommandLine
from jjcad.plugins.shell.command_dialogs import CommandDialogs
from jjcad.plugins.shell.shortcut_list import ShortcutList
from jjcad.plugins.shell.timeline import Timeline
from jjcad.plugins.shell.toolbar import Toolbar
from jjcad.plugins.shell.workspace_selector import WorkspaceSelector
from jjcad.plugins.shell.help import HELP
from jjcad.plugins.shell.records import RECORDS


def _set_preferences(session, **params) -> object:
    """``app.preferences.set``'s callback: the run with the preferences given by keyword (item E5e)."""
    return session.execute(preference_ops.COMMAND, params).unwrap()

WORKSPACES = [
    # id, label, enabled, order
    ("design", "Design", True, 0),
    ("leather", "Leather", False, 1),
    ("manufacture", "Manufacture", False, 2),
    ("drawing", "Drawing", False, 3),
    ("simulate", "Simulate", False, 4),
]

DESIGN_TABS = [
    # id, label, order
    ("solid", "Solid", 0),
    ("surface", "Surface", 1),
    ("mesh", "Mesh", 2),
    ("sheet_metal", "Sheet Metal", 3),
    ("utilities", "Utilities", 4),
]

SOLID_PANELS = [
    ("solid.create", "Create", 0),
    ("solid.modify", "Modify", 1),
    ("solid.construct", "Construct", 2),
    ("solid.inspect", "Inspect", 3),
    ("solid.insert", "Insert", 4),
    ("solid.select", "Select", 5),
]


class ShellPlugin(Plugin):
    name = "shell"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        for wid, label, enabled, order in WORKSPACES:
            ctx.register_workspace(wid, label, enabled=enabled, order=order)
        for tab_id, label, order in DESIGN_TABS:
            ctx.register_toolbar_tab(tab_id, label, workspace="design", order=order)
        for panel_id, label, order in SOLID_PANELS:
            ctx.register_panel(panel_id, label, tab="solid", order=order)

        # App bar buttons live in panels under a pseudo-tab (no workspace).
        ctx.register_toolbar_tab(APP_BAR_TAB, "App bar", workspace="", order=0)
        ctx.register_panel("app.file", "File", tab=APP_BAR_TAB, order=0)
        ctx.register_panel("app.edit", "Edit", tab=APP_BAR_TAB, order=1)
        # Item E5a: each is a typed operation (``execute``); the file dialogs are their collectors (``collects``)
        ctx.register_command(
            "file.new", "New", file_commands.new_document, "File", icon="file-plus", shortcut="Ctrl+N", execute=file_commands.execute_new,
            at_risk=file_commands.unsaved_at_risk, confirm=file_commands.confirm_close,  # the unsaved-changes box is its question (item E4)
        )
        ctx.register_command(
            "file.open", "Open", file_commands.open_document, "File", icon="folder-open", shortcut="Ctrl+O", execute=file_commands.execute_open,
            at_risk=file_commands.unsaved_at_risk, confirm=file_commands.confirm_close,
        )
        ctx.register_command("file.save", "Save", file_commands.save_document, "File", icon="device-floppy", shortcut="Ctrl+S", execute=file_commands.execute_save)
        ctx.register_command(
            "file.save_as", "Save As", file_commands.save_document_as, "File", icon="device-floppy", shortcut="Ctrl+Shift+S",
            execute=file_commands.execute_save_as, at_risk=file_commands.save_as_at_risk,
        )
        ctx.register_command(
            "edit.undo", "Undo", file_commands.undo, "Edit", icon="arrow-back-up", shortcut="Ctrl+Z", enabled=file_commands.can_undo, repeatable=False,
            execute=file_commands.execute_undo,
        )
        ctx.register_command(
            "edit.redo", "Redo", file_commands.redo, "Edit", icon="arrow-forward-up", shortcut="Ctrl+Y", enabled=file_commands.can_redo, repeatable=False,
            execute=file_commands.execute_redo,
        )
        # Marking menu entries (API 1.5): Repeat Last at the top, Undo left and
        # Redo right as in Fusion, Delete at the bottom (greyed until Phase 2).
        ctx.register_command(
            "edit.repeat", "Repeat Last", file_commands.repeat_last, "Edit", icon="history",
            tooltip="Run the last command again", enabled=file_commands.can_repeat,
            dynamic_label=file_commands.repeat_label, repeatable=False,
        )
        # Item E5d: a typed operation in the sketch being edited; the selection is its collector (``collects``)
        ctx.register_command(
            "edit.delete", "Delete", file_commands.delete, "Edit", icon="trash",
            tooltip="Delete the selection", shortcut="Del", enabled=file_commands.can_delete_given, repeatable=False,
            execute=file_commands.execute_delete,
        )
        # Item E11: the jobs in worker processes, read and stopped by a script or an AI assistant; the window's own
        # control is the status bar's readout and its Cancel. Hidden from the search: each answers with data.
        ctx.register_command("jobs.list", "Running Jobs", file_commands.jobs_list, "File", hidden=True, repeatable=False, execute=file_commands.execute_jobs_list)
        ctx.register_command("jobs.cancel", "Cancel Job", file_commands.jobs_cancel, "File", hidden=True, repeatable=False, execute=file_commands.execute_jobs_cancel)
        # Item E13: the recovery copies, listed in the Command panel; the three typed operations behind the list.
        ctx.register_command(
            recover_documents.COMMAND, "Recover Documents", recover_documents.recover_documents, "File", icon="history",
            tooltip="Open or delete the recovery copies of designs whose last changes were not saved", repeatable=False,
        )
        ctx.register_command_dialog(recover_documents.COMMAND, recover_documents.recover_dialog)
        ctx.register_command(recover_documents.LIST, "List Recovery Copies", recover_documents.list_copies, "File", hidden=True, repeatable=False, execute=recover_documents.execute_list)
        ctx.register_command(
            recover_documents.OPEN, "Open Recovery Copy", recover_documents.open_copy, "File", hidden=True, repeatable=False,
            execute=recover_documents.execute_open, at_risk=file_commands.unsaved_at_risk, confirm=file_commands.confirm_close,
        )
        ctx.register_command(
            recover_documents.DELETE, "Delete Recovery Copy", recover_documents.delete_copy, "File", hidden=True, repeatable=False,
            execute=recover_documents.execute_delete, at_risk=recover_documents.delete_at_risk,
        )
        ctx.register_marking_menu_item("n", "edit.repeat")
        ctx.register_marking_menu_item("e", "edit.redo")
        ctx.register_marking_menu_item("s", "edit.delete")
        ctx.register_marking_menu_item("w", "edit.undo")
        ctx.add_to_panel("app.file", "file.new", 0)
        ctx.add_to_panel("app.file", "file.open", 1)
        # Save with an arrow beside it offering Save and Save As, as in Fusion; Recover Documents, which Fusion's File
        # menu holds beside them, is there too: the File panel has no other menu (item E13).
        ctx.add_to_panel("app.file", "file.save", 2, dropdown=("file.save", "file.save_as", recover_documents.COMMAND))
        for order, command_id in enumerate(("edit.undo", "edit.redo")):
            ctx.add_to_panel("app.edit", command_id, order)

        # Right end of the app bar: the View menu (panels, reset layout) and
        # Help (the keyboard shortcut list).
        ctx.register_toolbar_tab(APP_BAR_RIGHT_TAB, "App bar (right)", workspace="", order=1)
        ctx.register_panel("app.view", "View", tab=APP_BAR_RIGHT_TAB, order=0)
        ctx.register_command("view.layout_menu", "View", layout_commands.view_menu, "View", icon="layout-sidebar", tooltip="Show or hide panels, reset the layout", hidden=True, repeatable=False)
        ctx.register_command("view.show_browser", "Browser", layout_commands.toggle_browser, "View", icon="layout-sidebar", tooltip="Show or hide the Browser", checked=layout_commands.browser_visible)
        ctx.register_command("view.show_command_panel", "Command panel", layout_commands.toggle_command_panel, "View", icon="layout-sidebar", tooltip="Show or hide the Command panel", checked=layout_commands.command_panel_visible)
        ctx.register_command("view.command_line", "Command line", layout_commands.toggle_command_line, "View", icon="keyboard", tooltip="Show or hide the command line: type L, C, REC... and points as x,y  @dx,dy  @r<angle", checked=layout_commands.command_line_visible)
        ctx.register_command("view.reset_layout", "Reset layout", layout_commands.reset_layout, "View", icon="refresh", tooltip="Put every panel and the window back where they start")
        # Frame rate (view.fps, a toggle from the viewer plugin) and Sketch Palette
        # (view.sketch_palette, from the sketch plugin) sit here too, so each has a
        # visible switch and not only a command.
        ctx.add_to_panel("app.view", "view.layout_menu", 0, dropdown=("view.show_browser", "view.show_command_panel", "view.sketch_palette", "view.command_line", "view.fps", "view.reset_layout"), menu_only=True)
        ctx.register_panel("app.help", "Help", tab=APP_BAR_RIGHT_TAB, order=9)
        ctx.register_command(
            "help.shortcuts", "Keyboard shortcuts", file_commands.show_shortcuts, "Help",
            icon="keyboard", tooltip="List every keyboard shortcut", shortcut="Ctrl+/",
        )
        ctx.register_command_dialog("help.shortcuts", ShortcutList)
        ctx.add_to_panel("app.help", "help.shortcuts", 0)
        # Fusion's S key: find and run any command by name. Opening the box starts no command: a kept message stays until
        # one is chosen from it, and Esc leaves it (decision 92)
        ctx.register_command(
            "help.search", "Command search", file_commands.show_search, "Help",
            icon="search", tooltip="Find and run a command by typing its name", shortcut="S", repeatable=False, within_command=True,
        )
        ctx.register_close_check(file_commands.confirm_close)
        # Document Settings > Units (chunk 6 item X2): the Browser's Units row shows its button on hover, as Fusion's
        # does; the command search finds it by name, as Fusion's S menu does ("Change active units")
        ctx.register_command(
            document_settings.COMMAND, "Change Active Units", document_settings.change_units, "Document",
            icon="ruler-measure", tooltip="The unit every length in this design is shown in (Document Settings > Units)", repeatable=False,
            execute=document_settings.execute_units,  # its dialog is the collector (item E5a)
        )
        ctx.register_command_dialog(document_settings.COMMAND, document_settings.units_dialog)
        # The profile button at the bar's very right end, Fusion's place for Preferences (chunk 6b item N26, decision
        # 270): its menu holds Preferences alone, JJ CAD having no account
        ctx.register_panel("app.profile", "Profile", tab=APP_BAR_RIGHT_TAB, order=10)
        ctx.register_command(
            preferences_dialog.MENU_COMMAND, "Profile", preferences_dialog.profile_menu, "Profile",
            icon="user-circle", tooltip="Preferences", hidden=True, repeatable=False,
        )
        ctx.register_command(
            preferences_dialog.COMMAND, "Preferences", preferences_dialog.preferences, "Profile",
            icon="settings", tooltip="The unit new designs start in (Default Units > Design)", repeatable=False,
        )
        ctx.register_command_dialog(preferences_dialog.COMMAND, preferences_dialog.preferences_dialog)
        # item E5e: a preference set by its typed command, whatever collects it (the palette, Grid Settings, Preferences)
        ctx.register_command(
            preference_ops.COMMAND, "Set Preferences", _set_preferences, "Profile", hidden=True, repeatable=False, within_command=True,
            tooltip="Set one or more of JJ CAD's preferences by name", execute=preference_ops.execute_set,
        )
        ctx.add_to_panel("app.profile", preferences_dialog.MENU_COMMAND, 0, dropdown=(preferences_dialog.COMMAND,), menu_only=True)

        ctx.register_region("app_bar", "app_bar", AppBar, "Application bar", order=0)
        ctx.register_region("workspace_selector", "workspace_selector", WorkspaceSelector, "Workspace", order=0)
        ctx.register_region("toolbar", "toolbar", Toolbar, "Toolbar", order=0)
        ctx.register_region("browser", "left_dock", Browser, "Browser", order=0)
        ctx.register_region("command_line", "bottom_dock", CommandLine, "Command line", order=-1)  # placed first: above the timeline
        ctx.register_region("timeline", "bottom_dock", Timeline, "Timeline", order=0)
        ctx.register_region("command_dialogs", "right_dock", CommandDialogs, "Command", order=0)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
        ctx.describe_commands(HELP)  # every command's help record (item E17, decision 238; API 1.33)
