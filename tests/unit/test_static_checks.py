"""The static checks (chunk 6 item B9, ``docs/specs/phase-2-chunk-6.md``): ``tools/static_checks.py`` runs ruff,
import-linter's layers contract and pyright on ``jjcad/core`` against ``tools/static_baseline.json``; today's tree
passes, a new finding of each kind fails, an added unformatted file fails, and the PostToolUse hook reports and
never fails. The tools run for real (each takes a second or three); the gate's wiring is in ``test_gate.py``."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def load(name: str):
    """A tool module loaded from its file, entered in ``sys.modules`` first (KB B14)."""
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


static = load("static_checks")


def test_ruff_finds_nothing_in_the_tree_beyond_the_baseline():
    baseline = static.load_baseline()["ruff"]
    assert static.new_findings(static.ruff_findings(static.LINT_PATHS), baseline) == []


def test_the_layers_contract_is_kept_on_today_s_tree():
    kept, report = static.contract()
    assert kept, report


def test_pyright_finds_nothing_in_jjcad_core_beyond_the_baseline():
    baseline = static.load_baseline()["pyright"]
    assert static.new_findings(static.pyright_findings(), baseline) == []


def test_a_count_above_the_baseline_is_new_and_one_at_or_below_it_is_not():
    found = Counter({"a.py|F401": 2, "b.py|F841": 1, "c.py|E702": 1})
    assert static.new_findings(found, {"a.py|F401": 1, "b.py|F841": 1, "c.py|E702": 3}) == ["a.py|F401 (+1)"]
    assert static.new_findings(Counter({"d.py|F401": 1}), {}) == ["d.py|F401 (+1)"]


def test_an_added_unformatted_file_fails_the_format_check_and_a_formatted_one_passes(tmp_path):
    unformatted, formatted = tmp_path / "unformatted.py", tmp_path / "formatted.py"
    unformatted.write_text("x = {  'a':1 }\n", encoding="utf-8")
    formatted.write_text('x = {"a": 1}\n', encoding="utf-8")
    assert static.format_check([str(unformatted), str(formatted)]) == [str(unformatted)]


def test_the_hook_reports_a_new_finding_to_claude_and_stays_quiet_on_a_clean_file(tmp_path):
    dirty, clean = tmp_path / "dirty.py", tmp_path / "clean.py"  # tmp_path is inside the repo (.pytest_tmp)
    dirty.write_text("import os\n", encoding="utf-8")
    clean.write_text("VALUE = 1\n", encoding="utf-8")
    out = json.loads(static.hook(json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(dirty)}})))
    context = out["hookSpecificOutput"]
    assert context["hookEventName"] == "PostToolUse" and "F401" in context["additionalContext"] and "dirty.py" in context["additionalContext"]
    assert static.hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(clean)}})) == ""
    assert static.hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(REPO / "STATUS.md")}})) == ""


def test_the_hook_leaves_a_file_outside_the_repository_alone():
    import tempfile

    outside = Path(tempfile.mkdtemp(prefix="jjcad_hook_")) / "outside.py"
    outside.write_text("import os\n", encoding="utf-8")
    try:
        assert static.hook(json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(outside)}})) == ""
    finally:
        outside.unlink()
        outside.parent.rmdir()


def test_the_hook_exits_0_whatever_it_is_given():
    for stdin in ("not json", "", json.dumps({"tool_input": {"file_path": "C:/nowhere/gone.py"}})):
        proc = subprocess.run(
            [sys.executable, str(REPO / "tools" / "static_checks.py"), "hook"], input=stdin, capture_output=True, text=True, cwd=REPO, timeout=120
        )
        assert proc.returncode == 0, (stdin, proc.stdout, proc.stderr)
    out = json.loads(static.hook("not json"))
    assert "could not run" in out["hookSpecificOutput"]["additionalContext"]


def test_the_hook_is_registered_in_exec_form_after_every_edit():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    (entry,) = [e for e in settings["hooks"]["PostToolUse"] if "static_checks.py" in json.dumps(e)]
    (hook,) = entry["hooks"]
    assert entry["matcher"] == "Edit|Write|MultiEdit"
    assert hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe" and hook["args"] == ["${CLAUDE_PROJECT_DIR}/tools/static_checks.py", "hook"]
    assert hook["onFailure"] == "block" and hook["type"] == "command"


def test_each_tool_is_pinned_exactly_in_the_dev_extra():
    import tomllib

    dev = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["dev"]
    assert {"ruff==0.17.3", "import-linter==2.15", "pyright[nodejs]==1.1.414"} <= set(dev)
