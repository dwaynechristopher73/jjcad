"""The names the hands-on scripts find controls by through UI Automation (Phase 2 chunk 6 item T3): spike T3a
(``tools/spikes/uia_names.py``) found that UI Automation gives each Qt widget its objectName chain as its AutomationId,
so a widget with no objectName shows only its class (``...QCheckBox``) and the script cannot tell Bold from Italic, or
one message box button from another but by its text. These are the names the spike's table asked for; nothing on the
screen changes."""

from __future__ import annotations

from types import SimpleNamespace

from PySide6.QtWidgets import QMessageBox, QWidget


def test_the_text_dialog_names_its_style_flip_and_alignment_controls(qtbot, session):
    from jjcad.plugins.sketch.text_tools import TextDialog

    dialog = TextDialog(session)
    qtbot.addWidget(dialog)
    names = {w.objectName() for w in dialog.findChildren(QWidget)}
    assert {"text_bold", "text_italic", "text_flip_h", "text_flip_v", "text_align_h", "text_align_v"} <= names, sorted(names)


def test_the_unsaved_changes_and_over_constrained_boxes_name_their_buttons(qtbot, session, monkeypatch):
    from jjcad.plugins.shell.file_commands import confirm_close
    from jjcad.plugins.sketch import controller

    seen = []

    def answer(box):  # in place of the modal exec: the box's buttons by name, then Cancel
        seen.append({b.objectName(): b.text() for b in box.buttons()})
        return QMessageBox.StandardButton.Cancel

    monkeypatch.setattr(QMessageBox, "exec", answer)
    session.mark_dirty()  # the design changed, with its line in the record of commands (the flag set by hand parted the two: item E3b's replay parity)
    monkeypatch.setattr(controller, "DIALOG_ANSWER", None)
    assert confirm_close(session) is False
    assert controller.SketchController.confirm_driven(SimpleNamespace(session=SimpleNamespace(ui=None))) is False
    assert seen == [
        {"unsaved_changes_save": "Save", "unsaved_changes_dont_save": "Don't Save", "unsaved_changes_cancel": "Cancel"},
        {"over_constrained_create_driven": "Create driven", "over_constrained_cancel": "Cancel"},
    ], seen


def test_the_workspace_menu_names_each_entry_by_its_workspace(qtbot, session):
    from jjcad.plugins.shell.workspace_selector import WorkspaceSelector

    selector = WorkspaceSelector(session)
    qtbot.addWidget(selector)
    assert selector.actions, "no workspace in the menu"
    assert {wid: a.objectName() for wid, a in selector.actions.items()} == {wid: f"action:workspace.{wid}" for wid in selector.actions}
