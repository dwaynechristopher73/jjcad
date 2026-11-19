"""Item E20's review, the blocker: while tests run, JJ CAD's own data folder is never the user's, even when a test
takes its own folder away (``tests/conftest.py`` sets one for the whole run before any test module is imported)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from jjcad.core import logging_setup


def the_users() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / logging_setup.APP_NAME


def test_each_test_has_an_app_data_folder_of_its_own_under_the_tests_temporary_folder(tmp_path):
    folder = Path(os.environ["JJCAD_DATA_DIR"])
    assert tmp_path.parent in folder.parents and logging_setup.app_data_dir() == folder


def test_with_the_tests_own_folder_taken_away_the_app_data_is_still_not_the_users(monkeypatch):
    monkeypatch.undo()  # what a test must not do, and one did: the autouse folder goes with everything else it set
    left = os.environ.get("JJCAD_DATA_DIR")
    assert left, "with a test's own app data folder gone, JJ CAD's data folder falls back to the user's (%LOCALAPPDATA%\\JJCAD)"
    folder = Path(left)
    assert folder != the_users() and the_users() not in folder.parents and Path(tempfile.gettempdir()) in folder.parents, folder
