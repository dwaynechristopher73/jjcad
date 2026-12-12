"""The static checks (chunk 6 item B9, ``docs/specs/phase-2-chunk-6.md``): ``tools/static_checks.py`` runs ruff,
import-linter's layers contract and pyright on ``jjcad/core`` against ``tools/static_baseline.json``; today's tree
passes, a new finding of each kind fails, the real import-linter and pyright, run with the repository's own contract
and pyright settings, catch the violations in a throwaway project and a pyright run of no file is refused, an added
unformatted file fails (also through the headless CI job's own command line, read from the workflow), and the
PostToolUse hook reports and never fails. The tools run for real (each takes a second or
three); the gate's wiring is in ``test_gate.py``."""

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


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def test_the_added_files_come_from_git_and_a_base_git_cannot_read_is_an_error(tmp_path):
    import pytest

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.py").write_text("A = 1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "one")
    (repo / "b.py").write_text("B = 1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "two")
    (repo / "a.py").write_text("A = 2\n", encoding="utf-8")  # modified, not added
    (repo / "c.py").write_text("C = 1\n", encoding="utf-8")  # untracked: added
    assert static.added_python_files("HEAD~1", repo) == ["b.py", "c.py"]
    with pytest.raises(RuntimeError, match="could not list the Python files added since HEAD~5"):
        static.added_python_files("HEAD~5", repo)


def _own_sections() -> str:
    """The repository's own ``[tool.importlinter]`` tables and ``[tool.pyright]`` from ``pyproject.toml``, verbatim, with
    ``jjcad`` renamed ``throwaway`` (a package named ``jjcad`` would resolve to the installed one)."""
    import re

    tables = re.split(r"(?m)^(?=\[)", (REPO / "pyproject.toml").read_text(encoding="utf-8"))
    own = [t for t in tables if re.match(r"\[{1,2}tool\.(importlinter|pyright)[\].]", t)]
    assert len(own) == 4, f"[tool.importlinter], its two contracts and [tool.pyright] not found: {[t.splitlines()[0] for t in own]}"
    return "".join(own).replace("jjcad", "throwaway")


def _throwaway(root: Path, include: str | None = None) -> Path:
    """A throwaway project checked by the repository's own contract and pyright settings (``_own_sections``), with a
    violation of each: its core and its kernel each import its ui (the layers contract) and its core assigns a string
    to an int (pyright); ``include`` replaces ``[tool.pyright]``'s folder. For the kernel boundary (Phase 2.5 item
    E18) its kernel imports OCP, every module the contract's exception list names exists and imports OCP (import-linter
    fails on a listed import that matches nothing), and a new panel outside the kernel imports OCP: the violation."""
    import re

    for package in ("throwaway", "throwaway/core", "throwaway/kernel", "throwaway/solver", "throwaway/ui"):
        (root / package).mkdir(parents=True, exist_ok=True)
        (root / package / "__init__.py").write_text("", encoding="utf-8")
    (root / "throwaway" / "ui" / "widgets.py").write_text('NAME = "w"\n', encoding="utf-8")
    (root / "throwaway" / "core" / "model.py").write_text('from throwaway.ui import widgets\n\nCOUNT: int = "one"\n', encoding="utf-8")
    (root / "throwaway" / "kernel" / "shape.py").write_text("from throwaway.ui import widgets\n", encoding="utf-8")
    sections = _own_sections()
    (root / "throwaway" / "kernel" / "solids.py").write_text("import OCP\n", encoding="utf-8")
    listed = re.findall(r'"(throwaway\.[\w.]+) -> OCP"', sections)
    assert len(listed) >= 1, "the kernel boundary's contract lists no file: its exception list is read from ignore_imports"
    for module in listed:
        parts = module.split(".")
        is_package = any(other.startswith(module + ".") for other in listed)
        folder = root.joinpath(*parts) if is_package else root.joinpath(*parts[:-1])
        folder.mkdir(parents=True, exist_ok=True)
        for depth in range(1, len(parts) + (1 if is_package else 0)):
            init = root.joinpath(*parts[:depth]) / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")
        target = folder / "__init__.py" if is_package else folder / f"{parts[-1]}.py"
        target.write_text(target.read_text(encoding="utf-8") + "import OCP\n" if target.exists() else "import OCP\n", encoding="utf-8")
    (root / "throwaway" / "ui" / "new_panel.py").write_text("from OCP.gp import gp_Pnt\n", encoding="utf-8")
    if include is not None:
        sections = sections.replace('include = ["throwaway/core"]', f'include = ["{include}"]')
    (root / "pyproject.toml").write_text(sections, encoding="utf-8")
    return root


def test_the_real_import_linter_and_pyright_each_catch_one_violation_in_a_throwaway_project(tmp_path):
    """B9's second review, finding 3, and its third review's finding 1 (decision 125): the tools themselves, not fakes,
    run on the repository's own contract and pyright settings, find both broken layers (core and kernel each importing
    ui) and the type error in core, so a layer dropped from the contract or pyright pointed away fails here."""
    project = _throwaway(tmp_path / "project")
    kept, report = static.contract(project)
    assert not kept, report
    assert "throwaway.core.model -> throwaway.ui.widgets" in report and "throwaway.kernel.shape -> throwaway.ui.widgets" in report, report
    found = static.pyright_findings(project)
    assert list(found) == ["throwaway/core/model.py|reportAssignmentType|Type \"Literal['one']\" is not assignable to declared type \"int\""], found


def test_the_real_import_linter_catches_an_ocp_import_in_a_new_file_outside_the_kernel(tmp_path):
    """Phase 2.5 item E18 (decision 234): the repository's own second contract, run by the real import-linter on the
    throwaway project, names the new panel's OCP import and none of the kernel's or the listed files'; with the three
    planted violations removed the project is kept, so the exception list and the kernel's line are what let it pass."""
    project = _throwaway(tmp_path / "project")
    kept, report = static.contract(project)
    assert not kept, report
    assert "throwaway.ui.new_panel -> OCP" in report, report
    assert "throwaway.kernel.solids -> OCP" not in report and "throwaway.core.document -> OCP" not in report, report
    for planted in ("ui/new_panel.py", "core/model.py", "kernel/shape.py"):
        (project / "throwaway" / planted).unlink()
    kept, report = static.contract(project)
    assert kept, report


def test_pyright_refuses_a_run_that_analysed_no_file(tmp_path):
    """pyright exits 0 with no finding when its include names nothing; that is an error, not a clean tree."""
    import pytest

    project = _throwaway(tmp_path / "project", "nothing_here")
    with pytest.raises(RuntimeError, match="pyright analysed no file"):
        static.pyright_findings(project)


def _ci_format_command() -> list[str]:
    """The headless job's static-checks step as ``.github/workflows/tests.yml`` has it (B9's third review, finding 2,
    decision 125): its one ``static_checks.py`` line, split into words."""
    lines = [line.strip() for line in (REPO / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8").splitlines()]
    (command,) = [line for line in lines if not line.startswith("#") and "tools/static_checks.py" in line]
    words = command.split()
    assert words[:2] == ["python", "tools/static_checks.py"], command
    return words[2:]


def test_the_ci_jobs_format_only_command_fails_an_unformatted_added_file_and_passes_once_it_is_formatted(tmp_path):
    """B9's second review, finding 4: the headless job's own command line, read from the workflow (today ``python
    tools/static_checks.py check --format-only --base HEAD~1``), run in a throwaway repository holding a copy of the
    script (its repository is the folder above it); a file there before the base, unformatted, is left alone (decision
    121)."""
    import shutil

    arguments = _ci_format_command()
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    shutil.copy(REPO / "tools" / "static_checks.py", repo / "tools" / "static_checks.py")
    _git(repo, "init", "-q")
    (repo / "kept.py").write_text("x = {  'kept':1 }\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "one")
    (repo / "added.py").write_text("x = {  'a':1 }\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "two")

    def run():
        command = [sys.executable, str(repo / "tools" / "static_checks.py"), *arguments]
        return subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=120)

    proc = run()
    assert proc.returncode == 1 and "an added file is not formatted: added.py" in proc.stdout, proc.stdout + proc.stderr
    (repo / "added.py").write_text('x = {"a": 1}\n', encoding="utf-8")
    proc = run()
    assert proc.returncode == 0 and "format 1 added file(s) checked" in proc.stdout, proc.stdout + proc.stderr


CLEAN = {
    "added_python_files": lambda base, repo: [],
    "format_check": lambda files, repo: [],
    "ruff_findings": lambda paths, repo: Counter(),
    "contract": lambda repo: (True, ""),
    "pyright_findings": lambda repo: Counter(),
}


def test_check_fails_on_each_kind_of_problem_and_passes_with_none(monkeypatch, tmp_path, capsys):
    clean = {**CLEAN, "stubs_left": lambda repo: []}
    problems = {
        "left in `jjcad/core/x.py:3`: restore the file from the copy kept before the stub": ("stubs_left", lambda repo: ["jjcad/core/x.py:3"]),
        "ruff format": ("format_check", lambda files, repo: ["new.py"]),
        "ruff: a new finding": ("ruff_findings", lambda paths, repo: Counter({"x.py|F401": 1})),
        "import-linter": ("contract", lambda repo: (False, "Broken contracts")),
        "pyright: a new finding": ("pyright_findings", lambda repo: Counter({"jjcad/core/x.py|r|m": 1})),
    }
    for name, fake in clean.items():
        monkeypatch.setattr(static, name, fake)
    baseline = tmp_path / "baseline.json"
    assert static.check("HEAD~1", tmp_path, baseline) == 0
    for kind, (name, fake) in problems.items():
        monkeypatch.setattr(static, name, fake)
        capsys.readouterr()
        assert static.check("HEAD~1", tmp_path, baseline) == 1, kind
        assert kind in capsys.readouterr().out, kind
        monkeypatch.setattr(static, name, clean[name])
    monkeypatch.setattr(static, "ruff_findings", problems["ruff: a new finding"][1])
    assert static.check("HEAD~1", tmp_path, baseline, format_only=True) == 0, "--format-only ran the lint"


def test_a_stub_left_under_jjcad_tools_or_tests_fails_the_check_with_its_file_and_line(monkeypatch, tmp_path, capsys):
    """Item M-R34, check S1: a line holding the fail-first stub's marker under jjcad, tools or tests, tracked or not,
    fails ``check`` with the sentence that names its file and line and how to restore it; a tree with none passes, and a
    marker elsewhere (docs) or in a file git ignores is not the check's. The real ``git grep`` runs on a made tree; the
    marker is built here as the tool builds it, so the rules' own ``git grep`` stays empty."""
    mark = "ST" + "UB"
    for name, fake in CLEAN.items():
        monkeypatch.setattr(static, name, fake)
    repo = tmp_path / "repo"
    for folder in ("jjcad/core", "tools", "tests/scratch", "docs"):
        (repo / folder).mkdir(parents=True)
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("tests/scratch/\n", encoding="utf-8")
    (repo / "jjcad" / "core" / "x.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
    (repo / "docs" / "notes.md").write_text(f"the {mark} rule\n", encoding="utf-8")
    (repo / "tests" / "scratch" / "kept.py").write_text(f"# {mark}\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "one")
    baseline = tmp_path / "baseline.json"
    assert static.check("HEAD", repo, baseline) == 0
    assert f"{mark.lower()} 0 left" in capsys.readouterr().out
    (repo / "jjcad" / "core" / "x.py").write_text(f"a = 1\nb = 0  # {mark}: the feature taken out\n", encoding="utf-8")
    (repo / "tests" / "test_new.py").write_text(f"x = 1\n\n# {mark}\n", encoding="utf-8")  # untracked: git cannot restore it
    assert static.check("HEAD", repo, baseline) == 1
    out = capsys.readouterr().out
    assert (
        f"{mark} left in `jjcad/core/x.py:2`: restore the file from the copy kept before the stub (git cannot restore an untracked one), then gate again."
        in out
    ), out
    assert f"{mark} left in `tests/test_new.py:3`" in out and "docs/notes.md" not in out and "scratch" not in out, out
    assert static.stubs_left(repo) == ["jjcad/core/x.py:2", "tests/test_new.py:3"]


def test_the_hook_checks_the_contract_for_a_jjcad_file_only_and_reports_a_broken_one(monkeypatch):
    calls = []
    monkeypatch.setattr(static, "contract", lambda repo=static.REPO: calls.append(1) or (False, "Broken contracts: jjcad.core -> jjcad.ui"))
    out = json.loads(static.hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(REPO / "jjcad" / "core" / "state.py")}})))
    assert "import-linter" in out["hookSpecificOutput"]["additionalContext"] and calls == [1]
    static.hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(REPO / "tests" / "unit" / "test_gate.py")}}))
    assert calls == [1], "the hook ran the contract for a file outside jjcad/"


def test_the_hook_is_quiet_on_a_file_whose_findings_are_all_in_the_baseline(monkeypatch):
    monkeypatch.setattr(static, "contract", lambda repo=static.REPO: (True, ""))
    baselined = sorted({key.split("|", 1)[0] for key in static.load_baseline()["ruff"]})[0]
    assert static.ruff_findings([baselined]), f"{baselined} has no finding to be quiet about"
    assert static.hook(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(REPO / baselined)}})) == ""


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


def test_cadquery_ocp_is_pinned_exactly_since_pyright_s_baseline_holds_its_stub_messages():
    """Decision 124 (Q4): 141 of pyright's baselined findings are OCP's own stub messages, so a new 7.8 release would
    move them; ``cadquery-ocp`` is pinned at the version every run has used."""
    import tomllib

    dependencies = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    assert [d for d in dependencies if d.startswith("cadquery-ocp")] == ["cadquery-ocp==7.8.1.1.post1"]


def test_ezdxf_and_what_it_brings_are_pinned_exactly_in_the_runtime_dependencies():
    """Decision 159: ``ezdxf==1.4.5`` reads and writes DXF (chunk 6 items X3 and X5), pinned exactly with its
    requirements, numpy and typing-extensions at the dev extra's pins."""
    import tomllib

    dependencies = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    wanted = {"ezdxf==1.4.5", "numpy==2.5.4", "typing-extensions==4.16.0", "pyparsing==3.3.3", "fonttools==4.67.0"}
    assert wanted <= set(dependencies), dependencies


def test_numpy_pillow_and_the_handson_extra_are_pinned_exactly():
    """Decision 131 (Q10): numpy and Pillow, which the hands-on tests import on the runner, are pinned in ``dev`` and
    ``handson`` at the versions every run has used, and so are the ``handson`` extra's pyautogui and winrt packages."""
    import tomllib

    extras = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    shared = {"numpy==2.5.4", "Pillow==13.0.0"}  # Pillow 13.0.0 since chunk 6b item UP1 (decision 259)
    winrt = ("runtime", "Windows.Media.Ocr", "Windows.Graphics.Imaging", "Windows.Storage.Streams", "Windows.Foundation",
             "Windows.Foundation.Collections", "Windows.Globalization")  # fmt: skip
    assert shared <= set(extras["dev"]), extras["dev"]
    assert shared | {"pyautogui==0.9.54"} | {f"winrt-{name}==3.2.1" for name in winrt} <= set(extras["handson"]), extras["handson"]
    assert [d for d in extras["handson"] if "==" not in d] == [], "every package of the handson extra is pinned exactly"


def test_each_tool_is_pinned_exactly_in_the_dev_extra():
    import tomllib

    dev = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["dev"]
    tools = {"ruff==0.17.3", "import-linter==2.15", "pyright[nodejs]==1.1.414"}
    brought = {"grimp==3.18", "click==8.5.0", "rich==15.0.0", "markdown-it-py==4.2.0", "mdurl==0.1.2", "nodeenv==1.11.0", "nodejs-wheel-binaries==24.19.0",
               "typing-extensions==4.16.0", "pygments==2.21.0"}
    assert tools | brought <= set(dev)
