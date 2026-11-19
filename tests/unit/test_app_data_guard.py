"""Item E20's review, the two blockers: while the build runs, JJ CAD's own data folder is never the user's. Each test
has a folder of its own; a test that takes it away falls back to the build's (``tests/conftest.py`` sets it for the
whole run before any test module is imported); and a build script that makes a session outside pytest (the hands-on
scripts, the spikes) gets the build's folder from its package or its own first lines."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from jjcad.core import logging_setup

REPO = Path(__file__).resolve().parents[2]
BUILDS = REPO / ".gate" / "appdata"
AT_IMPORT = os.environ.get("JJCAD_DATA_DIR")  # read while this module is imported: no fixture has run yet


def the_users() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / logging_setup.APP_NAME


def test_the_run_has_the_builds_folder_before_any_test_module_is_imported():
    assert AT_IMPORT and Path(AT_IMPORT) == BUILDS / "pytest", (
        f"at import the app data folder was {AT_IMPORT!r}: code run while tests are collected would use the user's"
    )


def test_each_test_has_an_app_data_folder_of_its_own_under_the_tests_temporary_folder(tmp_path):
    folder = Path(os.environ["JJCAD_DATA_DIR"])
    assert tmp_path.parent in folder.parents and logging_setup.app_data_dir() == folder


def test_with_the_tests_own_folder_taken_away_the_app_data_is_still_not_the_users(monkeypatch):
    monkeypatch.undo()  # what a test must not do, and one did: the autouse folder goes with everything else it set
    left = os.environ.get("JJCAD_DATA_DIR")
    assert left, "with a test's own app data folder gone, JJ CAD's data folder falls back to the user's (%LOCALAPPDATA%\\JJCAD)"
    assert Path(left) == BUILDS / "pytest" and the_users() not in Path(left).parents and Path(left) != the_users()


def where(program: str) -> str:
    """What JJCAD_DATA_DIR is in a new process that had none, after ``program`` ran."""
    env = {key: value for key, value in os.environ.items() if key != "JJCAD_DATA_DIR"}
    done = subprocess.run(
        [sys.executable, "-c", program + "; import os; print(os.environ.get('JJCAD_DATA_DIR', 'NONE'))"],
        cwd=str(REPO),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr[-1500:]
    return done.stdout.strip().splitlines()[-1]


def test_a_script_that_imports_the_tests_or_the_hands_on_package_gets_the_builds_folder():
    assert Path(where("import tests")) == BUILDS / "scripts"  # tools/spikes/sketch_random_order.py imports its Sequence from the tests
    assert Path(where("import sys; sys.path.insert(0, 'tools'); import handson")) == BUILDS / "handson"  # as tools/handson_check.py imports the scripts
    assert where("import jjcad") == "NONE", "the app itself is given no folder: python -m jjcad is Dwayne's JJ CAD"


def dwaynes_checkout() -> Path:
    """The checkout CLAUDE.md's "Dwayne's machine" names: the main checkout a build session runs in."""
    found = re.search(r"Repo at `([^`]+)`", (REPO / "CLAUDE.md").read_text(encoding="utf-8"))
    assert found, "CLAUDE.md names no repository folder under Dwayne's machine"
    return Path(found.group(1))


def test_a_build_sessions_own_processes_get_the_builds_folder():
    """Decision 361: Claude Code starts every process of a session (its shells, its hooks, its background tasks) with
    ``.claude/settings.json``'s ``env``, as session PP21 read live, so ``python -m jjcad`` started by a build session
    writes to the build's folder; Dwayne's own launches, outside a session, are unchanged (``import jjcad`` sets
    nothing, above). The folder is absolute, so a launch from another working folder never makes a ``.gate`` there;
    the session brief says at each start which folder the session's processes have (``tools/session_brief.py``)."""
    env = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8")).get("env", {})
    value = env.get("JJCAD_DATA_DIR")
    assert value, "the session settings give a build session's processes no JJ CAD data folder: `python -m jjcad` started by a session writes to Dwayne's own"
    assert Path(value).is_absolute() and Path(value) == dwaynes_checkout() / ".gate" / "appdata", value
    assert the_users() not in Path(value).parents and Path(value) != the_users(), value


def test_every_build_script_that_makes_a_session_takes_the_builds_folder():
    """A script under ``tools`` that makes a ``Session`` is in the hands-on package, imports the tests, or sets the
    folder in its own first lines; a new one that does none of these fails here."""
    bare = []
    for path in sorted((REPO / "tools").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "Session(" not in text or "handson" in path.relative_to(REPO).parts:
            continue
        if 'os.environ.setdefault("JJCAD_DATA_DIR"' not in text and "from tests." not in text:
            bare.append(path.relative_to(REPO).as_posix())
    assert not bare, f"these build scripts make a Session and would write its record of commands to the user's folder: {bare}"
