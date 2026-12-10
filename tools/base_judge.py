"""A change never judges itself (item M-R15; decisions 548, 549 and 553 (a); Mr. Hamilton's H6, B4 and B5).

An item whose diff touches a checker file passes only on gates and checks run with those files as they stood at the
item's base commit, the commit ``tools/items.py start`` records; ``tools/items.py pass`` refuses otherwise. This module
holds the list (``is_checker``), works out what an item changed (``changed``), runs each judge at the base and says why
a pass is refused (``refusal``):

    python tools/base_judge.py status ITEM                  the item's base, its changed checker files and how each
                                                            judge reads them
    python tools/base_judge.py gate LEVEL ITEM              the gate at the item's base on this working tree (quick
                                                            with --base set to the item's base)
    python tools/base_judge.py hold ITEM                    item-check's changed files put back to the base in the
                                                            working tree, until
    python tools/base_judge.py release [--force]            gives the item's own versions back
    python tools/base_judge.py record-check ITEM --run WF --session-effort E
                                                            item-check's record written by the base item_check.py
                                                            while the hold stands, stamped with the files the run read
    python tools/base_judge.py run ITEM TOOL [ARGS ...]     items, item_check, mutate_lines, nightly, commit_guard,
                                                            verify_report, fault_hunt, public_guard or workflow_rules
                                                            run from the base copy on this working tree, logged in
                                                            .gate/judge/runs.jsonl

The base copy is the base commit's ``tools/`` and ``.claude/`` written by ``git archive`` into ``.gate/judge/<base>/``,
a plain folder (no extra git worktree, invariant 6); a tool runs from it with this working tree as its repository, so
the item's own tests still run the item's own code while the base's tool judges them. A file a judge reads as a plain
file in the working tree is held: written back to its base version for the run and given back after from a kept copy
(a hold starts only on a clean tree and is refused while one stands). How each judge reads each checker file:

- the gate (full, screen, quick; where the base's own quick reads the whole suite, its full level and the checks only
  quick runs after it, the static checks, ``kb_gen --check`` and ``--refs`` and the changed UI test files again at
  1024 x 728, each named in that full record's ``stands_for_quick``, stand for quick: item M-R21 (a), S266 (9)):
  ``gate.py``, ``gate_map.py``, ``gate_tier.py`` and ``gate_judged.py`` from the copy, since ``gate.py``
  imports them from its own folder; ``tests/conftest.py``, ``tools/gate_smoke.txt``, ``tools/gate_tree_readers.txt`` (the
  tests that read the test tree, item M-R24; held where the change takes a test off quick, else the item's own version,
  its added lines named as ordinary additions: ``readers_change``), ``tools/static_baseline.json``,
  ``pyproject.toml``'s four checker tables and the files that override them held, so the gate's record is of the judged
  tree, HEAD's with those files at the base (``judged_tree``); the modules the gate's processes load by name
  (``gate_reach.py``, ``gate_durations.py``, ``gate_counts.py``, any other ``tools/gate_*.py``, ``idle_input.py``,
  ``memory_ceiling.py``, ``static_checks.py`` and the trace plugin ``trace_diag.py``) from the copy too, loaded in each
  process the copy's gate starts by its start-up hook (``tools/gate_judged.py``, item M-R20), which the level's record
  names (``judged.loaded``) and the stamp keeps (``loaded``), while the item's tests of them run its own versions (a gate
  file new since the base judges nothing there). ``tools/desktop_lock.py`` is not on the list (S270): it keeps two runs
  off one screen and reads no test's result;
- item-check: the agents, the workflows, the item routine, ``.claude/settings.json`` and the hooks held for the whole
  workflow run, ``item_check.py`` from the copy; a session reads the settings' start-only keys and a new hook's wiring
  at its start, so a check run in a session that started after the item changed them is refused, held or not (when
  each is read: the note below);
- the test-side files a gate reads from the working tree (``tests/ui/conftest.py``, ``tests/ui/sketch/conftest.py``,
  ``tests/ui/golden/conftest.py``, ``tests/unit/sketch/conftest.py``, ``tests/ui/golden.py``,
  ``tests/ui/imagecompare.py``), ``tools/kb_gen.py`` (item M-R21 (b), ``JUDGING_FILES``) and, since item M-R28, what
  those take their judgement from (``tools/golden.py``, ``tests/ui/watchdog.py``, ``tests/replay_parity.py``,
  ``tests/untyped_steps.py``, ``tests/judged_at_once.py``) with ``tools/timing_reading.py``, each as one path,
  ``<file> [judging]``: a change that only adds new top-level functions that can act on nothing else (the rule beside
  ``JUDGING_FILES``), and in kb_gen.py new ``BLOCKS`` entries, is ordinary content and runs the item's own version; any
  other change judges and is held, the whole file at the base, since pytest and the gate read the file by path
  (``judging_change``; item-check rounds 1 to 3; ``status`` names the ordinary additions for item-check's lenses).
  ``python tools/golden.py promote``, run between gates, is the item's own version;
- a golden's profile, ``tests/golden/screen/<name>.json [compare_settings]`` (item M-R28): the T, P and A its test
  compares by. A value ``tools/golden.py promote`` writes with its picture runs as it is; one changed by hand is held
  at the base's (``golden_hold``);
- beside a held file, a gate's or item-check's, the KB's generated blocks ``tools/kb_gen.py`` renders from it are held
  too, so the judged tree is one ``test_kb_gen.py`` finds fresh (item M-R28, decision 561 (a), ``held_pages``);
- ``items.py pass``, ``item_check.py resolve``, the mutation step (``mutate_lines.py`` with ``line_hits.py``,
  ``nightly.py``), the commit guard's ``--range`` report, ``verify_report.py`` and ``fault_hunt.py``: from the copy.
  ``items.py pass`` refuses, before it reads any record and by its own code (``items.pass_modules_refusal``, so a
  changed copy of this file cannot clear it), a pass that runs ``items.py``, ``item_check.py``, this file or
  ``gate_counts.py`` in a version other than the base's, and a commit named for the item that is not after its base;
  then one whose changed resolver did not write each resolution of its current record from the copy, whose changed
  mutation tool did not run from the copy over every changed core and solver file at HEAD (the step runs on those
  alone), or whose changed commit guard's ``--range`` report from the copy did not read every commit since the base at
  HEAD. An item keeps its base when it is reopened after a pass or taken up again after a block. ``verify_report.py`` and ``fault_hunt.py`` judge no item's pass,
  nor do the public-repo guard's files (item M-R28, decisions 566 (e) and 577: ``public_guard.py``, ``public_baseline.json``, ``workflow_rules.py`` and git's
  own hooks in ``tools/githooks/``): an item that changes one is named, and ``run ITEM public_guard scan`` reads its tree by the base's rules and baseline; ``push_gate.py``,
  ``edit_guard.py`` and the session's other guards act on its tool calls and cannot let an unjudged pass through (the
  pass reads the judged records, and a gate refuses a tree that changed under it).

A session that starts while a hold stands reads the held files' base versions: each hold's start and end are logged
(``.gate/judge/holds.jsonl``), so a fresh session started under a hold of the settings may run item-check for an item
that changed them. ``release`` refuses while a held file was edited, or after a commit moved HEAD during the hold
(``release --force`` once that commit was looked at). The files that override pyproject.toml's tables are on the list and
held by the gate: a root ``conftest.py``, ``ruff.toml``, ``.ruff.toml``, ``pyrightconfig.json``, ``.importlinter``, and
pytest's ``pytest.ini``, ``pytest.toml``, ``.pytest.toml``, ``.pytest.ini``, ``tox.ini`` and ``setup.cfg`` at the root
and, with a ``pyproject.toml``, anywhere under ``tests/``. Each run has its own copy, removed when it ends, and logs the
HEAD it started at. A stamped item-check record carries a digest of itself as record-check wrote it; for an item that
changes ``item_check.py``, a record changed since (beyond its resolutions) is refused.

A changed file that acts only from a session's start (the settings, a new hook) has its effect shown in the next fresh
session and recorded there (``items.py shown``); that showing is not the item's pass. When a session reads what (item
M-R21 (e), decision 556 (b), Mr. Hamilton's N4): CLAUDE.md and the settings' start-only keys (the model and effort
lines, the auto-compact window) are read when the session starts; agent files and edits to hooks are picked up while it
runs (Anthropic's sub-agents page: "detects the change within a few seconds and the next delegation uses the updated
definition, with no restart needed"; its hooks page: "normally picked up automatically by the file watcher"). This file
still reads the whole settings file and a hook new since the base as start-only (``start_only``): "normally" leaves the
case of a hook the watcher missed, and a check refused on that reading is run again in a fresh session. ``.github/workflows/tests.yml``
cannot run at its base on the runner and is not on the list: an item that changes it is named in its planner file
first, and its report sets the old and new job steps side by side (Mr. Hamilton's B5).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tokenize
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
ITEMS = Path("docs") / "progress" / "items.json"
JUDGE_DIR = Path(".gate") / "judge"
HOLD = JUDGE_DIR / "hold.json"
KEPT = JUDGE_DIR / "held"
RUNS = JUDGE_DIR / "runs.jsonl"
HOLDS = JUDGE_DIR / "holds.jsonl"  # each hold's start and end, for a session started while one stood (start-only files)
RECORDS = Path(".gate") / "records"
REVIEW = Path(".gate") / "review"
PROJECTS = Path.home() / ".claude" / "projects"
COPIED = ("tools", ".claude")  # what the base copy holds: every judge's own folder and its helpers

# The list (the SPEC's, from Mr. Hamilton's H6 and B5), and this file, which holds it and runs the judges.
CHECK_DIRS = (".claude/agents/", ".claude/workflows/", ".claude/skills/item-done/", "tools/hooks/")  # item-check reads them
# Item M-R28 (decision 577): git's own hooks, which item-check runs none of (its agents make no commit and no push).
CHECKER_DIRS = (*CHECK_DIRS, "tools/githooks/")
CHECKER_FILES = frozenset(
    {
        ".claude/settings.json",
        "tools/item_check.py",
        "tools/items.py",
        "tools/gate_smoke.txt",
        "tools/gate_tree_readers.txt",  # item M-R24 (decision 562 (b)): judged as the smoke set is
        "tools/mutate_lines.py",
        "tools/nightly.py",
        "tools/verify_report.py",
        "tools/static_checks.py",
        "tools/static_baseline.json",
        "tools/fault_hunt.py",
        "tools/line_hits.py",
        "tests/conftest.py",
        "tools/base_judge.py",
        # item M-R20: the modules the gate's processes load besides tools/gate*.py (decision 554 (a) and (b))
        "tools/idle_input.py",
        "tools/memory_ceiling.py",
        "tools/spikes/canvas_grab/trace_diag.py",
        # item M-R28: the public-repo guard (decisions 566 (e), 576 and 577), judged as tools/verify_report.py is
        "tools/public_guard.py",
        "tools/public_baseline.json",
        "tools/workflow_rules.py",
        # the files that take precedence over pyproject.toml's checker tables (item-check round 1, row 19): none is in the
        # repository; one added is a checker change
        "pytest.ini",
        "conftest.py",
        "ruff.toml",
        ".ruff.toml",
        "pyrightconfig.json",
        ".importlinter",
    }
)
# pytest 9.2 reads pytest.ini, pytest.toml, .pytest.toml, .pytest.ini, tox.ini and setup.cfg before pyproject.toml, from
# the test paths' common folder up (tests/ first): each of them there or at the root overrides the root table (round 2, row 8)
_PYTEST_FILES = ("pytest.ini", "pytest.toml", ".pytest.toml", ".pytest.ini", "tox.ini", "setup.cfg")
OVERRIDES_FULL = frozenset({"conftest.py", *_PYTEST_FILES, *(f"tests/{name}" for name in (*_PYTEST_FILES, "pyproject.toml"))})
OVERRIDES_QUICK = frozenset({"ruff.toml", ".ruff.toml", "pyrightconfig.json", ".importlinter"})
_GATE_FILE = re.compile(r"^tools/gate[^/]*\.py$")  # tools/gate*.py
PYPROJECT = "pyproject.toml"
# pyproject.toml's checker tables, each with its sub-tables ([tool.ruff.lint], [[tool.importlinter.contracts]]), named
# as one path each.
TABLES = {
    "pyproject.toml [tool.ruff*]": "tool.ruff",
    "pyproject.toml [tool.importlinter*]": "tool.importlinter",
    "pyproject.toml [tool.pyright]": "tool.pyright",
    "pyproject.toml [tool.pytest.ini_options]": "tool.pytest.ini_options",
}

# Item M-R21 (b) (S270 (5), S271 row 6, decision 559 (a); item-check round 1, rows 1 to 4): the test-side files a gate
# reads from the working tree, and tools/kb_gen.py, join the list for what in them judges: a tolerance, a skip, a timeout,
# an auto-answer, the NEW-VIEW skip, the golden fixture and its check, kb_gen's --check comparison and --refs reading.
# Each file is one checker path, "<file> [judging]"; a change to it is ordinary content, which runs the item's version so
# its own new tests can pass, only where it adds new top-level functions (a new fixture, a golden helper, a renderer)
# that can act on nothing else: a name that appears nowhere under tests/ or tools/ at the base (a failed search
# reads as taken; tools/ since item M-R28, as tools/golden.py's callers are tools too), no builtin, no plugin
# fixture and no __dunder__ name (a module's __dir__ or __getattr__), no
# decorator but a plain @pytest.fixture or @pytest.fixture(scope=<text>), literal defaults, simple annotations; and in
# kb_gen.py new BLOCKS entries, a new text key to a name, every old entry kept (a new generated block). Every other
# change judges (an edited part, an import, a class, a top-level statement or assignment, a removal, a coding
# declaration, the file being read as its bytes as import reads them; item-check rounds 1 to 3), and the gate holds the
# whole file at the base, since pytest and the gate read these files by path.
# tests/conftest.py stays on the list whole (S284).
# Item M-R28 (decisions 559, 560 (b) and 561 (b); S288 (5), Mr. Hamilton's H1): what the first seven take their judgement
# from, under the same rule: the goldens' T, P and A, compare and runs_here (tools/golden.py, also the promotion tool:
# one file, held whole for a gate alone, so `golden.py promote` between gates is the item's own), the modal watchdog's
# TIMEOUT_S, the parity groups' counts, the untyped steps' list, the adds judged at once; and tools/timing_reading.py,
# which says which tests judge a time.
JUDGING = " [judging]"
JUDGING_FILES = (
    "tests/ui/conftest.py",
    "tests/ui/sketch/conftest.py",
    "tests/ui/golden/conftest.py",
    "tests/unit/sketch/conftest.py",
    "tests/ui/golden.py",
    "tests/ui/imagecompare.py",
    "tools/kb_gen.py",
    "tools/golden.py",
    "tests/ui/watchdog.py",
    "tests/replay_parity.py",
    "tests/untyped_steps.py",
    "tests/judged_at_once.py",
    "tools/timing_reading.py",
)
JUDGING_PATHS = frozenset(path + JUDGING for path in JUDGING_FILES)
# Item M-R24: the tests that read the test tree, each on a line; held as tools/gate_smoke.txt is, but for a change that
# takes no test off quick (``readers_change``), which is ordinary content.
READERS_LIST = "tools/gate_tree_readers.txt"
ADD_ONLY = {"tools/kb_gen.py": ("BLOCKS",)}  # a dict that may gain entries, every entry it had kept as it was
# Item M-R28 (decision 560 (b)): a golden's profile, whose compare_settings its test reads over tools/golden.py's T, P and A.
SETTINGS_OF = " [compare_settings]"
GOLDENS = re.compile(r"tests/golden/screen/.+\.json")  # a golden's name may hold a folder
GOLDEN_TOOL = "tools/golden.py"
TOLERANCES = ("T", "P", "A")
RUNS_WHERE = ("renderer", "screen", "device_pixel_ratio")  # tools/golden.py's MATCH_KEYS: elsewhere the golden test is deselected
# Item M-R28 (decision 561 (a), S292): what tools/kb_gen.py renders from a file a gate holds: pyproject.toml's pytest table
# as one block, and a row for each tool (its line count and first words) and each conftest; tests/conftest.py's GL modules
# are the test inventory's last line. A block these miss fails test_kb_gen.py in the judged gate: it fails closed.
TABLE_BLOCKS = {"pyproject.toml [tool.pytest.ini_options]": "pytest-options"}
ROW_BLOCKS = ("scripts", "test-inventory")
GL_MODULES = ("tests/conftest.py", "Modules that need a real OpenGL view")
_KB_BLOCK = re.compile(r"(?P<start><!-- kb:generated start:(?P<name>[\w./-]+) -->\n)(?P<body>.*?)(?=<!-- kb:generated end:(?P=name) -->)", re.S)
_KB_ROW = re.compile(r"\| `([^`]+)` \|")
# A new definition of one of these names overrides one: a fixture of pytest or a plugin the suite uses, by name.
PLUGIN_FIXTURES = frozenset(
    {
        "cache", "capfd", "capfdbinary", "caplog", "capsys", "capsysbinary", "doctest_namespace", "monkeypatch", "pytestconfig",
        "record_property", "record_testsuite_property", "record_xml_attribute", "recwarn", "request", "subtests", "testdir",
        "tmp_path", "tmp_path_factory", "tmpdir", "tmpdir_factory", "qapp", "qapp_args", "qapp_cls", "qtbot", "qtlog",
        "qtmodeltester", "worker_id", "testrun_uid", "capteesys", "anyio_backend", "anyio_backend_name", "anyio_backend_options",
        "free_tcp_port", "free_tcp_port_factory", "free_udp_port", "free_udp_port_factory", "platformdirs_isolated",
    }
)

# How each judge reads them (the module's docstring).
# The files the copy's gate runs in its own process (the stamp's `copy`, the copy's own blobs).
GATE_COPY = frozenset({"tools/gate.py", "tools/gate_map.py", "tools/gate_tier.py", "tools/gate_judged.py", "tools/base_judge.py"})
# Item M-R20: the modules the gate's processes load from the copy by the start-up hook (the stamp's `loaded`, read from
# the markers those processes wrote), with every other tools/gate*.py.
GATE_LOADED = frozenset(
    {
        "tools/gate_reach.py",
        "tools/gate_durations.py",
        "tools/gate_counts.py",
        "tools/idle_input.py",
        "tools/memory_ceiling.py",
        "tools/static_checks.py",
        "tools/spikes/canvas_grab/trace_diag.py",
    }
)
# Read by every level: the start wait and the per-test hold, the memory ceiling of every pytest run, the trace plugin.
EVERY_LEVEL = frozenset({"tools/idle_input.py", "tools/memory_ceiling.py", "tools/spikes/canvas_grab/trace_diag.py"})
GATE_HELD = frozenset({"tests/conftest.py", "tools/gate_smoke.txt", "tools/gate_tree_readers.txt", "tools/static_baseline.json", *TABLES, *OVERRIDES_FULL, *OVERRIDES_QUICK, *JUDGING_PATHS})
QUICK_ONLY = frozenset(
    {
        "tools/gate_smoke.txt",
        "tools/gate_tree_readers.txt",
        "tools/static_checks.py",
        "tools/static_baseline.json",
        "pyproject.toml [tool.ruff*]",
        "pyproject.toml [tool.importlinter*]",
        "pyproject.toml [tool.pyright]",
        *OVERRIDES_QUICK,
    }
)
# Item M-R21 (a), S266 (9): where the base's own quick read the whole suite, it ran the full level instead and then
# the checks only quick runs, each named in that full record's ``stands_for_quick`` (``tools/gate.py``'s QUICK_CHECKS):
# that base-judged full record stands for the quick of the same tree.
QUICK_CHECKS = ("static checks", "kb_gen --check", "kb_gen --refs", "1024x728 rerun")
CHECK_COPY = frozenset({"tools/item_check.py", "tools/base_judge.py"})
# The modules `items.py pass` runs from its own folder: the pass is judged by their base versions (item-check round 1,
# Mr. Hamilton's FAIL and the reviewer's blocker).
PASS_READS = ("tools/items.py", "tools/item_check.py", "tools/base_judge.py", "tools/gate_counts.py")
# A tool run from the base copy: its folder under tools/ and the checker files it reads.
RUN_TOOLS = {
    "items": ("", ("tools/items.py", "tools/item_check.py", "tools/gate_counts.py")),
    "item_check": ("", ("tools/item_check.py",)),
    "mutate_lines": ("", ("tools/mutate_lines.py", "tools/line_hits.py")),
    "nightly": ("", ("tools/nightly.py", "tools/mutate_lines.py", "tools/line_hits.py")),
    "verify_report": ("", ("tools/verify_report.py",)),
    "fault_hunt": ("", ("tools/fault_hunt.py",)),
    "public_guard": ("", ("tools/public_guard.py", "tools/public_baseline.json")),
    "workflow_rules": ("", ("tools/workflow_rules.py",)),
    "commit_guard": ("hooks", ("tools/hooks/commit_guard.py",)),
}
MUTATION = frozenset({"tools/mutate_lines.py", "tools/line_hits.py", "tools/nightly.py"})
COMMIT_GUARD = "tools/hooks/commit_guard.py"  # its --range report is the reviewer's first input (item M-R10)
PUBLIC_GUARD = {"tools/public_guard.py": "public_guard scan", "tools/public_baseline.json": "public_guard scan", "tools/workflow_rules.py": "workflow_rules"}
SETTINGS = ".claude/settings.json"
_HEADER = re.compile(r"^\s*\[\[?\s*([^\[\]]+?)\s*\]\]?\s*(?:#.*)?$")
_ZERO = "0" * 40
FILE_MODES = {"100644", "100755"}  # a plain file and an executable one, never a link or a submodule

# Runs a tool's main() from the base copy with this working tree as its repository: the copy's folder first on the path,
# the module's REPO and its main's ``repo`` (where it has one) set to the working tree; the public guard's baseline and
# the workflows folder are paths of their own.
BOOT = r"""
import importlib, inspect, sys
from pathlib import Path
tools, repo, name = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, tools)
sys.argv = [str(Path(tools) / (name + ".py")), *sys.argv[4:]]
module = importlib.import_module(name)
if hasattr(module, "REPO"):
    module.REPO = repo
if name == "public_guard":
    module.BASELINE = Path(tools) / "public_baseline.json"  # the copy's, beside it
if name == "workflow_rules":
    module.workflow_files.__defaults__ = (repo / ".github" / "workflows",)  # its main() names no folder
params = inspect.signature(module.main).parameters
if not params:
    sys.exit(module.main())  # a main that reads sys.argv itself (the commit guard's)
kwargs = {"repo": repo} if "repo" in params else {}
sys.exit(module.main(sys.argv[1:], **kwargs))
"""


class JudgeError(Exception):
    """A judge that cannot run, or a hold that cannot be taken or given back, with the sentence that says why."""


class Judgement(NamedTuple):
    """What ``items.py pass`` judges an item by: its base, the checker paths it changed (base to HEAD) and the tree whose
    gate record the pass reads (HEAD's with the held gate files at the base; HEAD's own when none changed)."""

    base: str
    changed: tuple[str, ...]
    gate_tree: str


# ---------------------------------------------------------------------------- the list
def _tests_ini(path: str) -> bool:
    """A pytest ini file, or a pyproject.toml, anywhere under tests/: a run of tests/ui (the screen level) or of one test
    file starts pytest's search below tests/ (item-check round 3, row 10)."""
    return path.startswith("tests/") and path.rsplit("/", 1)[-1] in (*_PYTEST_FILES, "pyproject.toml")


def is_checker(path: str) -> bool:
    """A checker file, or one of pyproject.toml's checker tables by its name in ``TABLES``."""
    return (
        path in CHECKER_FILES
        or path in OVERRIDES_FULL
        or _tests_ini(path)
        or path in TABLES
        or path in JUDGING_PATHS
        or golden_path(path)
        or path.startswith(CHECKER_DIRS)
        or bool(_GATE_FILE.match(path))
    )


def golden_path(path: str) -> bool:
    """A golden profile's ``[compare_settings]`` path (item M-R28)."""
    return path.endswith(SETTINGS_OF) and bool(GOLDENS.fullmatch(file_of(path)))


def gate_holds(path: str) -> bool:
    """A file the gate reads as a plain file, which a gate hold puts back to the base."""
    return path in GATE_HELD or _tests_ini(path) or golden_path(path)


def gate_reads(path: str, level: str) -> bool:
    """Whether a gate of ``level`` reads the checker path."""
    full = (
        bool(_GATE_FILE.match(path))
        or _tests_ini(path)
        or path in ("tests/conftest.py", "pyproject.toml [tool.pytest.ini_options]", "tools/base_judge.py", *EVERY_LEVEL, *OVERRIDES_FULL)
        or path in JUDGING_PATHS  # item M-R21 (b): the tests of every level load them by path (kb_gen.py: test_kb_gen, quick's check)
        or golden_path(path)
    )
    return full or (level == "quick" and path in QUICK_ONLY)


def gate_loaded(path: str) -> bool:
    """A module the gate's processes load from the base copy by the start-up hook (item M-R20): judged by the markers."""
    return path in GATE_LOADED or (bool(_GATE_FILE.match(path)) and path not in GATE_COPY)


def check_holds(path: str) -> bool:
    """A file item-check reads from the working tree, which a hold puts back to the base."""
    return path == SETTINGS or path.startswith(CHECK_DIRS)


def check_reads(path: str) -> bool:
    return check_holds(path) or path in CHECK_COPY


# ---------------------------------------------------------------------------- git and blobs
def git(repo: Path, *args: str, data: bytes | None = None, env: dict | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, input=data, capture_output=True, env=env)
    if proc.returncode:
        raise JudgeError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace").strip()


def git_bytes(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True)
    if proc.returncode:
        raise JudgeError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout


def head_of(repo: Path) -> str | None:
    """HEAD's full sha when ``repo`` is the top of a git work tree; None for a folder inside one (a test's scratch
    folder under this repository) or outside any."""
    proc = subprocess.run(["git", "rev-parse", "--show-toplevel", "HEAD"], cwd=repo, capture_output=True, text=True)
    lines = proc.stdout.split("\n")
    if proc.returncode or len(lines) < 2 or Path(lines[0]).resolve() != repo.resolve():
        return None
    return lines[1].strip()


def blob_id(data: bytes) -> str:
    """git's blob id of the content (line ends read as the repository stores them: CRLF as LF)."""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def table_name(header: str) -> str:
    return re.sub(r"\s*\.\s*", ".", header.strip())


def blocks(text: str) -> list[tuple[str | None, str]]:
    """The TOML text cut at each table header: (the table's name, its text); the text before the first header has None."""
    out: list[tuple[str | None, list[str]]] = [(None, [])]
    for line in text.replace("\r\n", "\n").splitlines(keepends=True):
        match = _HEADER.match(line)
        if match:
            out.append((table_name(match.group(1)), [line]))
        else:
            out[-1][1].append(line)
    return [(name, "".join(lines)) for name, lines in out]


def table_of(name: str | None) -> str | None:
    """The checker table a TOML table belongs to (its name in ``TABLES``), or None."""
    if name is None:
        return None
    for path, key in TABLES.items():
        if name == key or name.startswith(key + "."):
            return path
    return None


def table_ids(text: str) -> dict[str, str]:
    """Each checker table present in pyproject.toml's text, by its name, with a digest of its text."""
    parts: dict[str, str] = {}
    for name, body in blocks(text):
        path = table_of(name)
        if path:
            parts[path] = parts.get(path, "") + body
    return {path: "table:" + hashlib.sha256(body.encode("utf-8")).hexdigest() for path, body in parts.items()}


def held_pyproject(head_text: str, base_text: str) -> str:
    """pyproject.toml with HEAD's other tables and the base's checker tables (appended after them, TOML's tables being
    unordered), the one a gate hold writes and ``judged_tree`` hashes."""
    keep = "".join(body for name, body in blocks(head_text) if table_of(name) is None)
    if keep and not keep.endswith("\n"):
        keep += "\n"
    return keep + "".join(body for name, body in blocks(base_text) if table_of(name) is not None)


def listed(repo: Path, rev: str) -> dict[str, tuple[str, str]]:
    """Every file at ``rev`` (a commit or a tree): its mode and blob."""
    out = {}
    for line in git(repo, "ls-tree", "-r", "--full-tree", rev).splitlines():
        meta, _, path = line.partition("\t")
        mode, kind, sha = meta.split()
        if kind == "blob":
            out[path] = (mode, sha)
    return out


def _names(node: ast.stmt) -> list[str]:
    """The top-level names a part defines: a def's or a class's, an assignment's targets."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign)) else []
    return [n.id for t in targets for n in ast.walk(t) if isinstance(n, ast.Name)]


def _body(text: str | bytes) -> list[ast.stmt] | None:
    """A file's top-level statements, its docstring apart; None where it does not parse. Given the file's bytes, it is
    read as import and pytest's rewriter read it, its coding declaration honoured (item-check round 3, row 2)."""
    try:
        body = ast.parse(text).body
    except SyntaxError:
        return None
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def top_names(text: str) -> set[str]:
    return {name for node in _body(text) or [] for name in _names(node)}


def _bound(node: ast.stmt) -> list[str]:
    """The names a top-level part binds, imports' included."""
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return [(alias.asname or alias.name).split(".")[0] for alias in node.names]
    return _names(node)


_SIMPLE = (ast.Name, ast.Attribute, ast.Constant, ast.Subscript, ast.Tuple, ast.List, ast.BinOp, ast.BitOr, ast.Load)


def _simple(expr: ast.expr | None) -> bool:
    """An annotation that runs nothing when the def is made: names, attributes, constants, subscripts and | of them."""
    return expr is None or all(isinstance(n, _SIMPLE) for n in ast.walk(expr))


def _literal(expr: ast.expr) -> bool:
    """A default that runs nothing when the def is made: a literal, as ``ast.literal_eval`` reads one (a constant, a tuple,
    list, set or dict of them, a sign; item-check round 3, row 13)."""
    try:
        ast.literal_eval(expr)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False
    return True


def _plain_fixture(decorator: ast.expr) -> bool:
    """``@pytest.fixture`` or ``@pytest.fixture(scope=<text>)``: no autouse, no name=, no params, nothing run."""
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if not (isinstance(target, ast.Attribute) and target.attr == "fixture" and isinstance(target.value, ast.Name) and target.value.id == "pytest"):
        return False
    if not isinstance(decorator, ast.Call):
        return True
    return not decorator.args and all(
        k.arg == "scope" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str) for k in decorator.keywords
    )


def _ordinary_addition(node: ast.stmt, base_names: set[str], taken) -> bool:
    """A new top-level function that can act on nothing else (item-check rounds 1 to 4; S290): no name the file binds at
    the base or ``taken`` gives (a word under tests/ or tools/ at the base, a builtin, a plugin's fixture), no
    __dunder__ name, no pytest hook, no decorator but a plain fixture's, literal defaults, simple annotations. A class
    (its body runs at import), a decorator that calls anything else, or a default that runs code judges."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    if node.name in base_names or node.name.startswith("pytest_") or taken(node.name):
        return False
    if node.name.startswith("__") and node.name.endswith("__"):
        return False  # a name Python's own protocols call: a module's __dir__ or __getattr__ (item-check round 3, rows 1 and 3)
    if not all(_plain_fixture(d) for d in node.decorator_list):
        return False
    defaults = [*node.args.defaults, *(d for d in node.args.kw_defaults if d is not None)]
    if not all(_literal(d) for d in defaults):
        return False
    arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs, *filter(None, [node.args.vararg, node.args.kwarg])]
    return _simple(node.returns) and all(_simple(a.annotation) for a in arguments)


def _text_keys(value: ast.Dict) -> list[str] | None:
    """A dict literal's keys where every one is a text constant; None otherwise."""
    keys = [k.value for k in value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    return keys if len(keys) == len(value.keys) else None


def _dump(path: str, node: ast.stmt, base: list[ast.stmt]) -> str:
    """A part's dump (formatting and comments apart); an add-only dict (``ADD_ONLY``) reads as its base version where it
    keeps every old entry as it was and adds only text keys new by their value, each to a name (item-check round 2)."""
    names = _names(node)
    assigns = (ast.Assign, ast.AnnAssign)
    if isinstance(node, assigns) and len(names) == 1 and names[0] in ADD_ONLY.get(path, ()) and isinstance(node.value, ast.Dict):
        old = next((b for b in base if isinstance(b, type(node)) and _names(b) == names and isinstance(b.value, ast.Dict)), None)
        same_type = old is not None and ast.dump(getattr(old, "annotation", ast.Pass())) == ast.dump(getattr(node, "annotation", ast.Pass()))
        if old is not None and same_type:
            new_keys, old_keys = _text_keys(node.value), _text_keys(old.value)
            if new_keys is not None and old_keys is not None and len(set(new_keys)) == len(new_keys):
                new_pairs = dict(zip(new_keys, (ast.dump(v) for v in node.value.values)))
                old_pairs = dict(zip(old_keys, (ast.dump(v) for v in old.value.values)))
                added = [v for k, v in zip(new_keys, node.value.values) if k not in old_pairs]
                if all(new_pairs.get(k) == v for k, v in old_pairs.items()) and all(isinstance(v, ast.Name) for v in added):
                    return ast.dump(old)
    return ast.dump(node)


def _encoding(data: str | bytes) -> str | None:
    """The encoding Python reads a file's bytes in (a byte-order mark gives "utf-8-sig", a coding declaration its
    name); "utf-8" for text; None where the declaration is not one Python takes."""
    if isinstance(data, str):
        return "utf-8"
    try:
        return tokenize.detect_encoding(io.BytesIO(data).readline)[0]
    except SyntaxError:
        return None


def judging_change(path: str, base_text: str | bytes, text: str | bytes, taken) -> bool:
    """Whether a listed file's change (base to rev) judges (item M-R21 (b)): it does unless, once its ordinary additions
    are set apart, every other top-level part reads as at the base, in order (formatting and comments apart). ``taken``
    says whether a name is in use at the base beyond this file (``taken_names``)."""
    if _encoding(text) != "utf-8" or _encoding(base_text) != _encoding(text):
        # read as anything but plain UTF-8, a file's text is not what import runs: a coding declaration or a byte-order
        # mark judges, so the diff the lenses read, ruff, pyright and gate_map read the code that runs (item-check
        # round 4, rows 1 and 2)
        return base_text != text
    base, head = _body(base_text), _body(text)
    if base is None or head is None:
        return base_text != text
    base_names = {name for node in base for name in _bound(node)}
    kept = [node for node in head if not _ordinary_addition(node, base_names, taken)]
    return [_dump(path, node, base) for node in kept] != [ast.dump(node) for node in base]


def ordinary_additions(repo: Path, base: str, rev: str = "HEAD") -> dict[str, list[str]]:
    """Each listed file whose change reads as ordinary content, with the new definitions that make it up, for the report
    and item-check's lenses to read (item-check round 3, row 8)."""
    before, after = listed(repo, base), listed(repo, rev)
    taken = None
    out: dict[str, list[str]] = {}
    for path in JUDGING_FILES:
        if path not in before or path not in after or before[path][1] == after[path][1]:
            continue
        old, new = (git_bytes(repo, "cat-file", "blob", files[path][1]) for files in (before, after))
        taken = taken or taken_names(repo, base)
        base_body, head_body = _body(old), _body(new)
        if base_body is None or head_body is None or judging_change(path, old, new, taken):
            continue
        base_names = {name for node in base_body for name in _bound(node)}
        names = [n.name for n in head_body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and _ordinary_addition(n, base_names, taken)]
        for name in ADD_ONLY.get(path, ()):  # a new generated block: its key, whose renderer runs inside kb_gen --check
            old_keys, new_keys = (_dict_keys(body, name) for body in (base_body, head_body))
            names += [f"{name}[{key!r}]" for key in new_keys if key not in old_keys]
        out[path] = names
    if READERS_LIST in before and READERS_LIST in after and before[READERS_LIST][1] != after[READERS_LIST][1]:
        lines = [git_bytes(repo, "cat-file", "blob", files[READERS_LIST][1]).decode("utf-8", "replace").splitlines() for files in (before, after)]
        if not readers_change("\n".join(lines[0]), "\n".join(lines[1]), after.__contains__):
            out[READERS_LIST] = [f"{sign} {line.strip()}" for sign, a, b in (("-", 0, 1), ("+", 1, 0)) for line in lines[a] if line not in lines[b]]
    out.update(golden_notes(repo, before, after))
    return out


def golden_notes(repo: Path, before: dict, after: dict) -> dict[str, list[str]]:
    """What the goldens' rule lets through and a lens must read (item M-R28; item-check round 1, rows 1 and 3): a golden with a
    new picture whose test runs on other machines than the base's did, its settings held or not, or a new golden's (where the
    profile's renderer, screen or pixel ratio is not this machine's, the golden test is deselected, and no rule here can tell
    which machine is meant); and a golden taken out, whose test, if it stays, is skipped as NEW-VIEW, which a gate passes."""
    out = {}
    for path in sorted({p for p in (*before, *after) if GOLDENS.fullmatch(p)}):
        was, now_ = (files.get(path[: -len(".json")] + ".png", ("", ""))[1] for files in (before, after))
        if was and not now_:
            out[path] = ["taken out with its picture; its test, if it stays, is skipped as NEW-VIEW"]
        if was == now_ or not now_:  # a profile changed beside its standing picture is held whole
            continue
        old, new = (_profile(repo, files, path) or {} for files in (before, after))
        where = [f"{key} is {new.get(key)!r}" for key in RUNS_WHERE if key not in old or old[key] != new.get(key)]
        if where:
            out[path] = ["promoted; its test runs only where " + ", ".join(where)]
    return out


def _dict_keys(body: list[ast.stmt], name: str) -> list[str]:
    """The text keys of the top-level dict literal assigned to ``name``."""
    for node in body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and _names(node) == [name] and isinstance(node.value, ast.Dict):
            return _text_keys(node.value) or []
    return []


def taken_names(repo: Path, base: str):
    """Whether a new definition's name is in use at the base: a plugin's fixture, a builtin, or a word anywhere under tests/ or
    tools/ (a name any listed file or tests/conftest.py binds, a test, a helper or a tool that names it, a string-keyed
    lookup)."""
    import builtins

    names = set(PLUGIN_FIXTURES) | set(dir(builtins))
    seen: dict[str, bool] = {}

    def taken(name: str) -> bool:
        if name in names:
            return True
        if name not in seen:
            proc = subprocess.run(["git", "grep", "-q", "-w", "-F", "-e", name, base, "--", "tests", "tools"], cwd=repo, capture_output=True)
            seen[name] = proc.returncode != 1  # 1 is "no match"; an error reads as taken (item-check round 3, row 4)
        return seen[name]

    return taken


def reader_lines(text: str) -> dict[str, tuple[str, frozenset[str]]] | None:
    """The lines of ``READERS_LIST``, each test file with its kind (``reads``, ``only``, ``not``) and its files; None where a
    line does not read as one. This file's own reading, never ``gate_tier.py``'s: the pass runs this file at the item's
    base, and an item may change that one (item M-R24's item-check round 2, rows 2 and 3)."""
    out: dict[str, tuple[str, frozenset[str]]] = {}
    for line in text.splitlines():
        body, _, reason = line.partition("#")
        words = body.split()
        if not words:
            continue
        kind = words.pop(0) if words[0] in ("only", "not") else "reads"
        if not words or not re.fullmatch(r"tests/\S+\.py", words[0]) or words[0] in out or not reason.strip() or (kind == "only" and len(words) < 2):
            return None
        out[words[0]] = (kind, frozenset(words[1:]))
    return out


def readers_change(base_text: str, text: str, there) -> bool:
    """Whether a change of ``READERS_LIST`` judges (item M-R24, its item-check round 1, rows 1 and 2). The list says which
    tests quick runs, and an item's own test holds it whole, so an item that adds a test walking ``tests/`` must run with
    its own line: a line added, a ``not`` line and a reason take no test off quick and are ordinary content. A test the
    base's list runs that lost its line, runs on less (``only`` or ``not`` in place of every change) or lost one of its
    files judges, and the gate holds the base's list. The line of a file gone from the tree (``there``) is ordinary too, as
    the base's line would name nothing; so a listed test renamed, or a table of its line renamed, can leave quick by its
    new line, or by having none, and only ``status``, which names each line gone and come for item-check's lenses, shows it."""
    before, after = reader_lines(base_text), reader_lines(text)
    if before is None or after is None:
        return True
    for path, (kind, tables) in before.items():
        if kind == "not" or not there(path):
            continue
        now_kind, now_tables = after.get(path, ("", frozenset()))
        if now_kind not in ("reads", kind) or {t for t in tables if there(t)} - now_tables:
            return True
    return False


# ---------------------------------------------------------------------------- the goldens' profiles (item M-R28)
def _blob(repo: Path, files: dict[str, tuple[str, str]], path: str) -> bytes | None:
    return git_bytes(repo, "cat-file", "blob", files[path][1]) if path in files else None


def _profile(repo: Path, files: dict[str, tuple[str, str]], path: str) -> dict | None:
    """A golden's profile as its test reads it (``tests/ui/golden.py``: UTF-8 JSON); None where there is none or it does not
    read as one."""
    try:
        profile = json.loads((_blob(repo, files, path) or b"").decode("utf-8"))
    except ValueError:
        return None
    return profile if isinstance(profile, dict) else None


def tolerances(text: bytes | None) -> dict:
    """``tools/golden.py``'s T, P and A, each a literal assigned at the top level."""
    out = {}
    for node in _body(text or b"") or []:
        if isinstance(node, ast.Assign) and _literal(node.value):
            out.update({name: ast.literal_eval(node.value) for name in _names(node) if name in TOLERANCES})
    return out


def golden_hold(repo: Path, base: str, before: dict, after: dict, path: str) -> tuple[bool, bytes | None]:
    """Whether a changed golden profile judges, and what a hold writes for it (``before`` and ``after``: ``listed`` of the base
    and of the item; decision 560 (b), Mr. Hamilton's H1). ``promote`` writes a profile with a new picture and gives it the
    settings its test compared by: the golden's own at the base, or the tool's T, P and A for a new one. So:

    - the picture as at the base: every change of the profile was made by hand (its settings, or the renderer and the
      screen its test runs on) and is held, the base's whole profile;
    - a new picture: the item's profile, its ``compare_settings`` as ``promote`` gives them, which is the profile itself
      where nobody touched it;
    - no picture any more: nothing compares by the profile; the test, if it stays, is a NEW-VIEW skip, which ``status``
      names (``golden_notes``) and the count of goldens holds (``tests/rising_counts.txt``).

    A profile that cannot be read, or that is gone from its picture (the test then compares by the tool's own), is the
    base's. The formatting apart, as JSON reads it."""
    picture = path[: -len(".json")] + ".png"
    if picture not in after:
        return False, _blob(repo, after, path)
    old, new = (_profile(repo, files, path) for files in (before, after))
    if new is None or before.get(picture, ("", ""))[1] == after[picture][1]:
        return new is None or new != old, _blob(repo, before, path)
    own = (old or {}).get("compare_settings") if picture in before else None
    own = {key: value for key, value in own.items() if key in TOLERANCES} if isinstance(own, dict) else {}
    written = {**new, "compare_settings": {**tolerances(_blob(repo, before, GOLDEN_TOOL)), **own}}
    return new != written, (json.dumps(written, indent=1, sort_keys=True) + "\n").encode("utf-8")  # as promote writes one


def checker_ids(repo: Path, rev: str) -> dict[str, str]:
    """Each checker path at ``rev`` with its blob id (a checker table's digest for pyproject.toml's tables; a listed
    file's own blob for its ``[judging]`` path, which ``changed`` reads by its parts, and a golden profile's for its
    ``[compare_settings]`` path, which it reads beside its picture)."""
    files = listed(repo, rev)
    ids = {path: sha for path, (_mode, sha) in files.items() if is_checker(path)}
    if PYPROJECT in files:
        ids.update(table_ids(git_bytes(repo, "cat-file", "blob", files[PYPROJECT][1]).decode("utf-8", "replace")))
    ids.update({path + JUDGING: files[path][1] for path in JUDGING_FILES if path in files})
    ids.update({path + SETTINGS_OF: sha for path, (_mode, sha) in files.items() if GOLDENS.fullmatch(path)})
    return ids


def changed(repo: Path, base: str, rev: str = "HEAD") -> list[str]:
    """The checker paths whose content differs between ``base`` and ``rev`` (added and removed ones included); a listed
    file's ``[judging]`` path where its change judges (``judging_change``), a golden profile's where somebody changed it by
    hand (``golden_hold``)."""
    before, after = checker_ids(repo, base), checker_ids(repo, rev)
    paths = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    if READERS_LIST in paths and READERS_LIST in before and READERS_LIST in after:
        files = listed(repo, rev)
        old, new = (git_bytes(repo, "cat-file", "blob", ids[READERS_LIST]).decode("utf-8", "replace") for ids in (before, after))
        if not readers_change(old, new, files.__contains__):
            paths.remove(READERS_LIST)
    goldens = {p for p in paths if golden_path(p)}
    if goldens:
        trees = listed(repo, base), listed(repo, rev)
        paths = [p for p in paths if p not in goldens or golden_hold(repo, base, *trees, file_of(p))[0]]
    both = [p for p in paths if p in JUDGING_PATHS and p in before and p in after]
    if not both:
        return paths
    taken = taken_names(repo, base)

    def text(sha: str) -> bytes:
        return git_bytes(repo, "cat-file", "blob", sha)  # the bytes, as import reads them

    return [p for p in paths if p not in both or judging_change(file_of(p), text(before[p]), text(after[p]), taken)]


def file_of(path: str) -> str:
    """The file a checker path names: pyproject.toml for its tables, the file for its judging parts or its settings."""
    return PYPROJECT if path in TABLES else path.removesuffix(JUDGING).removesuffix(SETTINGS_OF)


def real(paths) -> list[str]:
    """The files the paths name (pyproject.toml once for its tables, a file once for its judging parts)."""
    return sorted({file_of(p) for p in paths})


def base_content(repo: Path, base: str, head: str, path: str) -> bytes | None:
    """What a hold writes for ``path``: the base's blob, None where the base has no such file, pyproject.toml rebuilt, a
    golden's profile as ``golden_hold`` reads it."""
    files = listed(repo, base)
    if GOLDENS.fullmatch(path):
        return golden_hold(repo, base, files, listed(repo, head), path)[1]
    if path == PYPROJECT:
        head_files = listed(repo, head)
        text = lambda files_, rev: git_bytes(repo, "cat-file", "blob", files_[PYPROJECT][1]).decode("utf-8") if PYPROJECT in files_ else ""  # noqa: E731
        return held_pyproject(text(head_files, head), text(files, base)).encode("utf-8")
    return git_bytes(repo, "cat-file", "blob", files[path][1]) if path in files else None


def kb_pages(repo: Path, rev: str, names: set[str]) -> dict[str, str]:
    """The KB's pages at ``rev`` that hold one of the generated blocks, by path."""
    patterns = [word for name in sorted(names) for word in ("-e", f"kb:generated start:{name} -->")]
    proc = subprocess.run(["git", "grep", "-l", "-F", *patterns, rev, "--", "docs/kb"], cwd=repo, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode not in (0, 1):  # 1 is "no page"
        raise JudgeError(f"git grep of the KB's pages at {rev[:7]} failed: {proc.stderr.strip()}")
    paths = [line.removeprefix(f"{rev}:") for line in proc.stdout.splitlines()]
    return {path: git_bytes(repo, "show", f"{rev}:{path}").decode("utf-8") for path in paths}


def held_rows(body: str, base_body: str, files: set[str]) -> str:
    """A generated table with the base's row for each held file (none where the base has none) and, for a held
    ``tests/conftest.py``, the base's line of its GL modules; every other line is the item's."""
    rows = {match[1]: line for line in base_body.splitlines(keepends=True) if (match := _KB_ROW.match(line))}
    gl_file, gl_words = GL_MODULES
    out = []
    for line in body.splitlines(keepends=True):
        row = _KB_ROW.match(line)
        if row and row[1] in files:
            line = rows.get(row[1], "")
        elif gl_file in files and line.startswith(gl_words):
            line = next((old for old in base_body.splitlines(keepends=True) if old.startswith(gl_words)), line)
        out.append(line)
    return "".join(out)


def held_pages(repo: Path, base: str, head: str, held) -> dict[str, bytes]:
    """The KB pages a hold writes beside the held files (item M-R28, decision 561 (a)): the item's own page, with what
    ``tools/kb_gen.py`` rendered from a held file as it read at the base, so the judged tree is fresh to the base's reading
    of it. A page none of them changes is left out."""
    files = {path for path in real(held) if path.endswith(".py")}
    tables = {block for path, block in TABLE_BLOCKS.items() if path in held}
    names = tables | (set(ROW_BLOCKS) if files else set())
    if not names:
        return {}
    at_base = {m["name"]: m["body"] for text in kb_pages(repo, base, names).values() for m in _KB_BLOCK.finditer(text)}

    def body_of(match: re.Match) -> str:
        name, body = match["name"], match["body"]
        if name in names and name in at_base:
            body = at_base[name] if name in tables else held_rows(body, at_base[name], files)
        return match["start"] + body

    pages = {path: (text, _KB_BLOCK.sub(body_of, text)) for path, text in kb_pages(repo, head, names).items()}
    return {path: new.encode("utf-8") for path, (text, new) in pages.items() if new != text}


def hold_writes(repo: Path, base: str, head: str, held) -> dict[str, bytes | None]:
    """What a hold writes, a gate's or item-check's: each held file at the base (None: removed) and the KB pages rendered from
    them, so the headless tests a lens runs under its hold read one consistent tree too (item-check round 1, row 2)."""
    return {**{path: base_content(repo, base, head, path) for path in real(held)}, **held_pages(repo, base, head, held)}


def judged_tree(repo: Path, head: str, base: str, held) -> str:
    """HEAD's tree with the held paths at the base (``hold_writes``), written from a scratch index (the real index and the
    object store untouched): the tree a gate run under the hold records."""
    head_files, base_files = listed(repo, head), listed(repo, base)
    lines = []
    for path, content in hold_writes(repo, base, head, held).items():
        mode = (head_files.get(path) or base_files.get(path) or ("100644", ""))[0]
        lines.append(f"0 {_ZERO}\t{path}" if content is None else f"{mode} {blob_id(content)}\t{path}")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        git(repo, "read-tree", head, env=env)
        if lines:
            git(repo, "update-index", "--index-info", data=("\n".join(lines) + "\n").encode("utf-8"), env=env)
        return git(repo, "write-tree", "--missing-ok", env=env)


def ids_in(repo: Path, tree: str) -> dict[str, str]:
    """``checker_ids`` of a tree, for a gate record's tree."""
    return checker_ids(repo, tree)


def first_change(repo: Path, base: str, path: str) -> datetime | None:
    """When the earliest commit after ``base`` that changed the file was made."""
    out = git(repo, "log", "--reverse", "--format=%cI", f"{base}..HEAD", "--", file_of(path))
    return datetime.fromisoformat(out.splitlines()[0]) if out else None


def start_only(path: str, base_ids: dict[str, str]) -> bool:
    """A file a session reads at its start: the settings, or a hook new since the base (its wiring is in the settings)."""
    return path == SETTINGS or (path.startswith("tools/hooks/") and path not in base_ids)


# ---------------------------------------------------------------------------- the item
def load_item(repo: Path, item_id: str) -> dict:
    try:
        data = json.loads((repo / ITEMS).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise JudgeError(f"{ITEMS.as_posix()} cannot be read ({exc})") from None
    for item in data.get("items", []):
        if item.get("id") == item_id:
            return item
    raise JudgeError(f"there is no item {item_id} in {ITEMS.as_posix()}")


def judgement(repo: Path, item_id: str, item: dict) -> Judgement | None:
    """The item's judgement; None for an item with no base outside a git work tree's top (a test's scratch folder), where
    there is no diff; an item that has a base is judged or refused, never let through (item-check round 1, row 23 (a))."""
    head = head_of(repo)
    base = item.get("base")
    if head is None:
        if base:
            raise JudgeError(f"{repo} is not the top of a git work tree, yet {item_id} has a base commit: its checker files cannot be judged here")
        return None
    if not base:
        raise JudgeError(f"{item_id} has no base commit: `items.py start` records it (item M-R15), and the pass judges the item's checker files by it")
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, head], cwd=repo, capture_output=True).returncode:
        raise JudgeError(f"{item_id}'s base commit {base[:7]} is not an ancestor of HEAD: its diff cannot be judged")
    diff = tuple(changed(repo, base, head))
    held = [p for p in diff if gate_holds(p)]
    tree = judged_tree(repo, head, base, held) if held else git(repo, "rev-parse", f"{head}^{{tree}}")
    return Judgement(base, diff, tree)


def _say(path: str, used: str | None, base_ids: dict, head_ids: dict) -> str:
    if used == head_ids.get(path):
        return "the item's own version"
    return "a version that is not the base's" if used is not None else "no such file"


def quick_by_full(full: dict | None) -> tuple[dict | None, str | None]:
    """Item M-R21 (a), S266 (9): a full entry that stands for quick, read as quick's (its base the one its quick named),
    and None; or None and why it cannot stand for quick, naming the first check only quick runs that it does not hold
    as passed; or None and None where the entry claims no such standing."""
    stand = (full or {}).get("stands_for_quick")
    if not isinstance(stand, dict):
        return None, None
    checks = stand.get("checks") if isinstance(stand.get("checks"), dict) else {}
    for name in QUICK_CHECKS:
        # "none" only for the rerun, the one check that can have nothing to run (item-check round 1, rows 10 and 16)
        if not str(checks.get(name, "")).startswith(("passed", "none") if name == QUICK_CHECKS[-1] else "passed"):
            return None, f"it names no passed `{name}`, which only quick runs"
    return {**(full or {}), "base": stand.get("base")}, None


def gate_refusal(repo: Path, item_id: str, j: Judgement) -> str | None:
    """Why the item's gate records do not judge its changed gate files at the base, or None."""
    need = [p for p in j.changed if gate_reads(p, "full") or gate_reads(p, "quick")]
    if not need:
        return None
    base_ids, head_ids = checker_ids(repo, j.base), checker_ids(repo, "HEAD")
    try:
        levels = json.loads((repo / RECORDS / f"{j.gate_tree}.json").read_text(encoding="utf-8")).get("levels", {})
    except (OSError, ValueError):
        levels = {}
    tree_ids = None
    for level in ("full", "quick"):
        read = [p for p in need if gate_reads(p, level) and (level == "full" or p in QUICK_ONLY)]
        if not read:
            continue
        entry = levels.get(level)
        command = f"python tools/base_judge.py gate {level} {item_id}"
        if level == "quick" and not entry:
            entry, why = quick_by_full(levels.get("full"))  # the base's quick read the whole suite (item M-R21 (a))
            if why:
                return (
                    f"{item_id}'s full gate of its judged tree {j.gate_tree[:12]} stands for its quick, but {why} (item M-R21 (a)): "
                    f"run `{command}`"
                )
        if not entry:
            return (
                f"{item_id} changes {read[0]}, which the {level} gate reads, and its judged tree {j.gate_tree[:12]} (HEAD's with the held "
                f"gate files at the base {j.base[:7]}) has no `{level}` record: run `{command}` (item M-R15: a change never judges itself)"
            )
        if level == "quick" and entry.get("base") != j.base:
            return f"{item_id}'s quick gate of its judged tree ran from {str(entry.get('base'))[:7]}, not the item's base {j.base[:7]}: run `{command}`"
        stamp = entry.get("judge") or {}
        copy, loaded = stamp.get("copy") or {}, stamp.get("loaded") or {}
        if tree_ids is None:
            tree_ids = ids_in(repo, j.gate_tree)
        for path in read:
            if _GATE_FILE.match(path) and base_ids.get(path) is None:
                continue  # a gate file new since the base: no base gate file names it, so it judges nothing (round 1, row 15)
            if gate_loaded(path) and path not in loaded:
                # item M-R20: only the markers of the processes the copy's gate started say which version they loaded
                return (
                    f"{item_id} changes {path}, and its {level} gate's record names no version of it loaded at the base {j.base[:7]} (a gate "
                    f"that is not the copy's, or a copy from before item M-R20, loads it from the working tree): run `{command}`"
                )
            used = loaded[path] if gate_loaded(path) else copy[path] if path in copy and path in GATE_COPY else tree_ids.get(path)
            want = base_ids.get(path)
            if golden_path(path):  # a new picture's profile is held with the item's other values (item M-R28)
                content = base_content(repo, j.base, "HEAD", file_of(path))
                want = None if content is None else blob_id(content)
            if used != want:
                return (
                    f"{item_id} changes {path}, and its {level} gate ran with {_say(path, used, base_ids, head_ids)} of it: an item whose "
                    f"diff touches a checker file passes only on gates run with it as it stood at the base {j.base[:7]} (item M-R15); run `{command}`"
                )
    return None


def _when(text: str | None) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(text))
    except ValueError:
        return None
    return when if when.tzinfo else when.astimezone()


def check_refusal(repo: Path, item_id: str, j: Judgement, record: dict | None, sequential: bool) -> str | None:
    """Why the item's check did not read its changed checker files at the base, or None."""
    need = [p for p in j.changed if check_reads(p)]
    if not need:
        return None
    how = "hold them (`python tools/base_judge.py hold ITEM`), run item-check, then `python tools/base_judge.py record-check ITEM ...` and `release`"
    if sequential:
        return f"{item_id} changes {need[0]}, which item-check's lenses read, and the sequential trial's verdicts carry no record of the files they read: {how}"
    stamp = (record or {}).get("judge")
    if not isinstance(stamp, dict) or stamp.get("base") != j.base:
        return (
            f"{item_id} changes {need[0]}, and its item-check record has no stamp of a run at the base {j.base[:7]}: the lenses read the working "
            f"tree's files, the item's own (item M-R15: a change never judges itself); {how}"
        )
    base_ids, head_ids = checker_ids(repo, j.base), checker_ids(repo, "HEAD")
    held_at, started = _when(stamp.get("held_at")), _when(stamp.get("run_started"))
    if any(check_holds(p) for p in need) and (held_at is None or started is None or held_at > started):
        return f"{item_id}'s item-check run began at {stamp.get('run_started')}, before the hold of {stamp.get('held_at')}: the hold covers a whole run; {how}"
    session_started = _when(stamp.get("session_started"))
    for path in need:
        held = stamp.get("copy") if path in CHECK_COPY else stamp.get("held")
        used = (held or {}).get(path, "missing")
        if used != base_ids.get(path):
            what = "no version" if used == "missing" else _say(path, used, base_ids, head_ids)
            return (
                f"{item_id} changes {path}, and its item-check ran with {what} of it, not the base's {j.base[:7]} (item M-R15: a change never "
                f"judges itself); {how}"
            )
        if start_only(path, base_ids):
            changed_at = first_change(repo, j.base, path)
            held_then = session_started is not None and any(
                path in paths and start <= session_started and (end is None or session_started <= end)
                for paths, start, end in hold_windows(repo, item_id, j.base)
            )
            if changed_at is not None and not held_then and (session_started is None or session_started >= changed_at):
                return (
                    f"{item_id} changes {path}, which a session reads at its start, and its item-check ran in session {stamp.get('session')}, "
                    f"started {stamp.get('session_started')}, after the change of {changed_at.isoformat()} and under no hold of it: it ran with "
                    f"the item's own version, held or not (item M-R15); hold it at the base (`python tools/base_judge.py hold {item_id}`), start "
                    "a fresh session while the hold stands and run item-check there, and show the change's effect in the next fresh session "
                    "(`items.py shown`)"
                )
    if "tools/item_check.py" in j.changed:
        # the record as the base's item_check.py wrote it, its resolutions apart: the item's own item_check.py may rewrite
        # a row, a lens or a severity after record-check (round 3, row 4)
        if stamp.get("digest") != record_digest(record or {}):
            return (
                f"{item_id} changes tools/item_check.py, and its item-check record changed since record-check wrote it, beyond its "
                "resolutions: the item's own item_check.py may have rewritten it (item M-R15); run record-check again, and resolve rows "
                f"with `python tools/base_judge.py run {item_id} item_check resolve ...`"
            )
        row = unlogged_resolution(repo, item_id, j, record or {})
        if row is not None:
            return (
                f"{item_id} changes tools/item_check.py, and its item-check row {row}'s resolution was not written by the base's "
                f"item_check.py (item M-R15): resolve it with `python tools/base_judge.py run {item_id} item_check resolve {item_id} "
                f"{row} --fixed <sha>`"
            )
    return None


def unlogged_resolution(repo: Path, item_id: str, j: Judgement, record: dict) -> object | None:
    """The first row of the record holding a resolution that no resolve run from the base copy wrote into it, or None. A
    resolution is the base's item_check.py's to write (round 1, row 1), in this record as it stands (round 2, row 1: rows
    are numbered afresh in each round's record)."""
    base_id = checker_ids(repo, j.base).get("tools/item_check.py")
    resolved = [
        (str((r.get("args") or [None] * 3)[2]), r.get("resolution"))
        for r in runs(repo)
        if r.get("item") == item_id
        and r.get("tool") == "item_check"
        and r.get("base") == j.base
        and r.get("exit") == 0
        and (r.get("copy") or {}).get("tools/item_check.py", "missing") == base_id
        and (r.get("args") or [])[:2] == ["resolve", item_id]
        and len(r.get("args") or []) > 2
        and r.get("record_run") == record.get("run")
    ]
    for row in record.get("rows", []):
        if row.get("resolution") and (str(row.get("row")), row.get("resolution")) not in resolved:
            return row.get("row")
    return None


def record_digest(record: dict) -> str:
    """A digest of an item-check record without its stamp and its rows' resolutions: what record-check wrote, which only
    a resolution may change afterwards (item-check round 3, row 4)."""
    body = {key: value for key, value in record.items() if key != "judge"}
    body["rows"] = [{key: value for key, value in row.items() if key != "resolution"} for row in record.get("rows", [])]
    return "sha256:" + hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def hold_windows(repo: Path, item_id: str, base: str) -> list[tuple[list[str], datetime, datetime | None]]:
    """Each hold of the item's at its base: the paths it held, its start and its end (None while it stands)."""
    try:
        lines = (repo / HOLDS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out: list[tuple[list[str], datetime, datetime | None]] = []
    standing = read_hold(repo) or {}
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("item") != item_id or event.get("base") != base:
            continue
        at = _when(event.get("at"))
        if at is None:
            continue
        if event.get("event") == "hold":
            out.append((list(event.get("paths") or []), at, None))
        elif event.get("event") == "release" and out and out[-1][2] is None:
            out[-1] = (out[-1][0], out[-1][1], at)
    if out and out[-1][2] is None and _when(standing.get("held_at")) != out[-1][1]:
        out[-1] = (out[-1][0], out[-1][1], out[-1][1])  # no release logged and no such hold standing: no window (round 2, row 10)
    return [w if w[2] is not None or w is out[-1] else (w[0], w[1], w[1]) for w in out]


def runs(repo: Path) -> list[dict]:
    try:
        lines = (repo / RUNS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _item_run(run: dict, item_id: str) -> bool:
    """A mutation run of the item's own step (it names ``--item <id>``), not any run of the tool (round 1, row 23 (b))."""
    args = [str(a) for a in run.get("args") or []]
    return any(a == "--item" and b == item_id for a, b in zip(args, args[1:])) or f"--item={item_id}" in args


def _files_of(run: dict) -> list[str] | None:
    """The files a mutation run named with ``--files`` (a part of the step), or None for a run of the whole step."""
    args = [str(a) for a in run.get("args") or []]
    if "--files" not in args:
        return None
    out = []
    for word in args[len(args) - args[::-1].index("--files") :]:  # its last occurrence, as argparse reads it
        if word.startswith("--"):
            break
        out.append(word.replace("\\", "/"))
    return out


def mutation_files(repo: Path, base: str, head: str) -> list[str]:
    """The core and solver files with an added line since ``base``, by their new names: a deleted file, or one with only
    removed lines, has none to mutate (round 3, row 13); renames off, so a renamed and edited file is named, not
    ``{a.py => b.py}`` (round 4, row 2 (b))."""
    numstat = git(repo, "diff", "--numstat", "--no-renames", base, head, "--", "jjcad/core", "jjcad/solver").splitlines()
    rows = (line.split("\t", 2) for line in numstat if line.count("\t") >= 2)
    return [path for added, _removed, path in rows if path.endswith(".py") and added not in ("0", "-")]


def _value(args: list[str], flag: str) -> str | None:
    """A flag's value as argparse reads it: its last occurrence (round 4, notes 15 and 20)."""
    places = [n for n, word in enumerate(args) if word == flag and n + 1 < len(args)]
    return args[places[-1] + 1] if places else None


def _mutation_reaches(repo: Path, run: dict, base: str) -> bool:
    """Whether a mutation run mutated the lines changed since ``base``: mutate_lines' ``--base``, or nightly's mutation
    step's ``--lines-since`` (which runs mutate_lines; its ``--since`` runs mutmut on whole modules instead, round 4,
    row 2 (a)), at the base or before it (item-check round 3, rows 3 and 11)."""
    args = [str(a) for a in run.get("args") or []]
    if run.get("tool") == "nightly":
        if "mutation" not in (_value(args, "--only") or "").split(","):
            return False
        start = _value(args, "--lines-since")
    else:
        start = _value(args, "--base")
    return bool(start) and _reaches(repo, str(start), base)


def _reaches(repo: Path, start: str, base: str) -> bool:
    """Whether a --range from ``start`` reads every commit since ``base``: ``start`` is ``base`` or one of its ancestors."""
    full = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{start}^{{commit}}"], cwd=repo, capture_output=True, text=True).stdout.strip()
    return bool(full) and subprocess.run(["git", "merge-base", "--is-ancestor", full, base], cwd=repo, capture_output=True).returncode == 0


def runs_refusal(repo: Path, item_id: str, j: Judgement) -> str | None:
    """Why the item's mutation step, or the commit guard's report on its commits, did not run its changed tool at the
    base, or None."""
    base_ids = checker_ids(repo, j.base)
    head = git(repo, "rev-parse", "HEAD")
    # every run counted read the item's commits as they stand at the pass (round 2, rows 5 and 16 (b))
    done = [r for r in runs(repo) if r.get("item") == item_id and r.get("base") == j.base and r.get("exit") == 0 and r.get("head") == head]
    core = mutation_files(repo, j.base, head)
    for path in (p for p in j.changed if p in MUTATION and core):  # the step runs on changed core and solver lines alone
        steps = [
            r
            for r in done
            if r.get("tool") in ("mutate_lines", "nightly")
            and _item_run(r, item_id)
            and _mutation_reaches(repo, r, j.base)
            and (r.get("copy") or {}).get(path, "missing") == base_ids.get(path)
        ]
        if not (any(_files_of(r) is None for r in steps) or set(core) <= {f for r in steps for f in (_files_of(r) or [])}):
            return (
                f"{item_id} changes {path}, and no mutation step of the item ran it at the base {j.base[:7]} over its changed core and solver "
                f"files at HEAD: run it with `python tools/base_judge.py run {item_id} mutate_lines --base <{j.base[:7]} or before it> --item "
                f"{item_id} ...` (item M-R15: a change never judges itself)"
            )
    if COMMIT_GUARD in j.changed and not any(
        r.get("tool") == "commit_guard"
        and (r.get("args") or [])[:1] == ["--range"]
        and len(r.get("args") or []) == 2
        and _reaches(repo, str(r["args"][1]), j.base)
        and (r.get("copy") or {}).get(COMMIT_GUARD, "missing") == base_ids.get(COMMIT_GUARD)
        for r in done
    ):
        return (
            f"{item_id} changes {COMMIT_GUARD}, and there is no run of the commit guard's --range report from the base copy, which the "
            f"reviewer reads first (item M-R10): run `python tools/base_judge.py run {item_id} commit_guard --range <the commit before the "
            "item's first>` (item M-R15)"
        )
    return None


def commits_refusal(repo: Path, item_id: str, j: Judgement, commits: list[str]) -> str | None:
    """Why a commit named for the item is not one of its own: each comes after its base (round 1, row 10), or None."""
    for sha in commits:
        full = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"], cwd=repo, capture_output=True, text=True).stdout.strip()
        if not full:
            return f"{sha} is not a commit here"
        if full == j.base or subprocess.run(["git", "merge-base", "--is-ancestor", j.base, full], cwd=repo, capture_output=True).returncode:
            return f"{sha} is not after {item_id}'s base {j.base[:7]}: an item's commits are the ones made since it started (item M-R15)"
    return None


def refusal(repo: Path, item_id: str, j: Judgement, record: dict | None, sequential: bool) -> str | None:
    """The first reason ``items.py pass`` refuses the item's records under item M-R15, or None (the pass's own check of
    the modules it runs, ``items.pass_modules_refusal``, and ``commits_refusal`` come first, before it reads any record)."""
    for why in (
        gate_refusal(repo, item_id, j),
        check_refusal(repo, item_id, j, record, sequential),
        runs_refusal(repo, item_id, j),
    ):
        if why:
            return why
    return None


def start_only_paths(repo: Path, j: Judgement) -> list[str]:
    base_ids = checker_ids(repo, j.base)
    return [p for p in j.changed if start_only(p, base_ids)]


# ---------------------------------------------------------------------------- the copy and the hold
def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def export(repo: Path, base: str) -> Path:
    """The base commit's tools/ and .claude/ in a folder of this run's own, .gate/judge/<base>-<time>/ (a plain folder, not a
    worktree; a run beside another keeps its own, item-check round 1, row 16); the run removes it when it ends."""
    dest = repo / JUDGE_DIR / f"{base[:12]}-{datetime.now():%Y%m%d-%H%M%S-%f}-{os.getpid()}"
    dest.mkdir(parents=True)
    names = [p for p in COPIED if any(path.startswith(p + "/") for path in listed(repo, base))]
    data = git_bytes(repo, "archive", "--format=tar", base, "--", *names)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return dest


def clean(repo: Path) -> None:
    dirty = git(repo, "status", "--porcelain", "--untracked-files=all")
    if dirty:
        first = dirty.splitlines()[0]
        raise JudgeError(
            f"the working tree is not clean ({first.strip()}{', ...' if len(dirty.splitlines()) > 1 else ''}): commit first, since a hold puts "
            "files back to the base and gives them back from its copies"
        )


def hold(repo: Path, item_id: str, base: str, judge: str, paths) -> dict:
    """Put the paths back to the base in the working tree, keeping the item's own versions in .gate/judge/held/."""
    if (repo / HOLD).exists():
        raise JudgeError(f"a hold stands already ({HOLD.as_posix()}): `python tools/base_judge.py release` first")
    clean(repo)
    head = git(repo, "rev-parse", "HEAD")
    kept = KEPT / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    manifest = {"item": item_id, "base": base, "head": head, "judge": judge, "held_at": now(), "kept": kept.as_posix(), "paths": {}}
    writes = hold_writes(repo, base, head, paths)
    for path, content in writes.items():
        target = repo / path
        entry = {"had": target.is_file()}
        if target.is_file():
            (repo / kept / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, repo / kept / path)  # its mode too (round 1, row 24)
        entry["base"] = None if content is None else blob_id(content)
        manifest["paths"][path] = entry
    (repo / HOLD).parent.mkdir(parents=True, exist_ok=True)
    (repo / HOLD).write_text(json.dumps(manifest, indent=1), encoding="utf-8")  # before any file changes: release can undo a cut hold
    log_hold(repo, "hold", manifest)
    for path, content in writes.items():
        target = repo / path
        if content is None:
            target.unlink(missing_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    return manifest


def read_hold(repo: Path) -> dict | None:
    try:
        return json.loads((repo / HOLD).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise JudgeError(f"{HOLD.as_posix()} cannot be read ({exc}): its kept copies are in {KEPT.as_posix()}") from None


def current(repo: Path, path: str) -> str | None:
    target = repo / path
    return blob_id(target.read_bytes()) if target.is_file() else None


def log_hold(repo: Path, event: str, manifest: dict) -> None:
    """A hold's start or end in .gate/judge/holds.jsonl: a session started while it stood read the held files' base."""
    at = manifest["held_at"] if event == "hold" else now()  # a hold's start is its manifest's, which hold_windows matches
    entry = {"event": event, "item": manifest["item"], "base": manifest["base"], "paths": sorted(manifest["paths"]), "at": at}
    with (repo / HOLDS).open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")


def release(repo: Path, force: bool = False) -> list[str]:
    """Give the held files their own versions back; refused, the hold kept, where a held file was edited meanwhile or
    HEAD moved during the hold (a commit made then holds the base's versions: item-check round 1, row 9); ``force``
    gives them back after a HEAD that moved, once that commit was looked at, never over an edit."""
    manifest = read_hold(repo)
    if manifest is None:
        return ["no hold stands"]
    kept = repo / manifest["kept"]
    head = git(repo, "rev-parse", "HEAD")
    if head != manifest["head"] and not force:
        raise JudgeError(
            f"HEAD moved during the hold ({manifest['head'][:7]} to {head[:7]}): a commit made while it stood may hold the base's versions of "
            f"{', '.join(manifest['paths'])} in place of the item's; nothing is given back: look at {head[:7]}, then `release --force` "
            f"(the item's own versions are in {manifest['kept']})"
        )
    edited = []
    for path, entry in manifest["paths"].items():
        now_id = current(repo, path)
        own = blob_id((kept / path).read_bytes()) if entry["had"] else None
        if now_id not in (entry["base"], own):
            edited.append(path)
    if edited:
        raise JudgeError(
            f"{', '.join(edited)} changed during the hold: nothing is given back; the item's own versions are in {manifest['kept']} "
            f"and the hold's record in {HOLD.as_posix()}"
        )
    for path, entry in manifest["paths"].items():
        target = repo / path
        if entry["had"]:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kept / path, target)
        else:
            target.unlink(missing_ok=True)
    (repo / HOLD).unlink()
    log_hold(repo, "release", manifest)
    shutil.rmtree(kept, ignore_errors=True)
    return [f"given back: {', '.join(manifest['paths'])}"]


def boot(repo: Path, tools: Path, name: str, args: list[str]) -> int:
    """Run the module's main() from the base copy's tools folder on this working tree."""
    return subprocess.run([sys.executable, "-c", BOOT, str(tools), str(repo), name, *args], cwd=repo).returncode


def write_json(path: Path, data: dict) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(part, path)


def tree_now(repo: Path) -> str:
    """The working tree's id as ``tools/gate.py``'s ``tree_id`` records it: every file git does not ignore, added to an index
    of its own read from HEAD with no file times, so every file is read again (a copy of the real index let git trust a
    file's time and size, and a same-size edit read as HEAD's tree: S296, decision 562 (c)), each file's mode as the real
    index holds it (a staged ``--chmod``: decision 578 (b)). This file's own reading, not ``gate.py``'s: an item may change
    that one."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=repo, capture_output=True).returncode == 0:
            git(repo, "read-tree", "HEAD", env=env)  # with no commit yet, every file is new
        git(repo, "add", "-A", env=env)
        modes = {path: mode for path, (mode, _sha) in index_files(repo, None).items()}
        rows = [
            f"{modes[path]} {sha}\t{path}\0"
            for path, (mode, sha) in index_files(repo, env).items()
            if modes.get(path, mode) != mode and {modes[path], mode} == FILE_MODES
        ]
        if rows:
            git(repo, "update-index", "-z", "--index-info", data="".join(rows).encode("utf-8"), env=env)
        return git(repo, "write-tree", env=env)


def index_files(repo: Path, env: dict | None) -> dict[str, tuple[str, str]]:
    """Each file of an index (the real one, or the one ``env`` names) with its mode and blob."""
    out = {}
    for row in git(repo, "ls-files", "-s", "-z", env=env).split("\0"):
        meta, _, path = row.partition("\t")
        if path:
            mode, sha, _stage = meta.split()
            out[path] = (mode, sha)
    return out


def written_at(path: Path) -> int | None:
    """When a record was last written, None where there is none."""
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return None


def own_id() -> str:
    return blob_id(Path(__file__).read_bytes())


def copy_ids(repo: Path, base: str, paths) -> dict[str, str | None]:
    """The base's blob of each path the copy supplies; this runner's own file for base_judge.py."""
    ids = checker_ids(repo, base)
    return {p: (own_id() if p == "tools/base_judge.py" else ids.get(p)) for p in paths}


def run_gate(repo: Path, item_id: str, level: str) -> int:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    copy = export(repo, j.base)
    held = [p for p in j.changed if gate_holds(p)]
    manifest: dict = {}
    if held:
        manifest = hold(repo, item_id, j.base, "gate", held)
    else:
        clean(repo)
    try:
        tree = tree_now(repo)
        if tree != j.gate_tree:
            raise JudgeError(f"the working tree's id {tree[:12]} is not the judged tree {j.gate_tree[:12]}: nothing else may differ from HEAD")
        path = repo / RECORDS / f"{tree}.json"
        earlier = written_at(path)
        code = boot(repo, copy / "tools", "gate", [level, *(["--base", j.base] if level == "quick" else [])])
    finally:
        try:
            if held:
                print("\n".join(release(repo)))
        finally:  # the copy goes even when the release is refused (round 2, row 11)
            shutil.rmtree(copy, ignore_errors=True)
    if code:
        return code
    if written_at(path) in (None, earlier):  # item M-R28 (decision 562 (c)): an earlier run's record is not this one's
        raise JudgeError(f"the base's {level} gate wrote no record of the judged tree {tree[:12]} in this run: it read another tree, and nothing is stamped")
    record = json.loads(path.read_text(encoding="utf-8"))
    entry = record.get("levels", {}).get(level)
    if entry is None and level == "quick":
        stood, _why = quick_by_full(record.get("levels", {}).get("full"))
        if stood is not None:  # item M-R21 (a), S266 (9): the base's quick ran the full level and the checks only quick runs
            entry = record["levels"]["full"]
            level = "full"
            print("base_judge: the base's quick read the whole suite: its full record, with the checks only quick runs, stands for quick")
    if entry is None:  # item-check round 1, rows 14 and 22: the base's quick ran the full level instead
        raise JudgeError(
            f"the base's gate wrote no `{level}` record of the judged tree {tree[:12]} (it wrote {', '.join(record.get('levels', {})) or 'none'}): "
            "quick at the base runs the full level when the change reaches the whole suite, so its record cannot judge a file only quick reads"
        )
    if entry.get("tree") != tree:
        raise JudgeError(f"the base's {level} gate recorded the tree {str(entry.get('tree'))[:12]}, not the judged tree {tree[:12]}: nothing is stamped")
    entry["judge"] = {
        "item": item_id,
        "base": j.base,
        "copy": copy_ids(repo, j.base, sorted(GATE_COPY)),
        # item M-R20: what the copy's gate's processes loaded, as their start-up hooks wrote it (none for a copy's gate
        # from before that item, which loads these from the working tree)
        "loaded": dict((entry.get("judged") or {}).get("loaded") or {}),
        "held": {path: entry["base"] for path, entry in manifest.get("paths", {}).items()},  # each file as the hold wrote it
        "date": now(),
    }
    write_json(path, record)
    print(f"base_judge: the {level} gate of {item_id} ran at its base {j.base[:7]} on the judged tree {tree[:12]}; its record is stamped")
    return 0


def find_run(run_id: str, projects: Path) -> Path:
    found = sorted(projects.glob(f"*/*/subagents/workflows/{run_id}"))
    if len(found) != 1:
        raise JudgeError(f"the workflow run {run_id} is {'not' if not found else 'more than once'} under {projects}")
    return found[0]


def first_time(path: Path) -> str | None:
    """The first ``timestamp`` in a transcript's lines."""
    try:
        with path.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    stamp = json.loads(line).get("timestamp")
                except (ValueError, AttributeError):
                    continue
                if stamp:
                    return stamp
    except OSError:
        return None
    return None


def run_times(run_dir: Path) -> tuple[str | None, str, str | None]:
    """When the workflow run's first agent started, its session's id, and when that session's transcript began."""
    starts = [t for t in (first_time(p) for p in sorted(run_dir.glob("agent-*.jsonl"))) if t]
    session = run_dir.parents[2].name
    return (
        min(starts, key=lambda t: _when(t) or datetime.max.replace(tzinfo=timezone.utc)) if starts else None,
        session,
        first_time(run_dir.parents[3] / f"{session}.jsonl"),
    )


def record_check(repo: Path, item_id: str, run_id: str, effort: str, projects: Path = PROJECTS) -> int:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    held_paths = real(p for p in j.changed if check_holds(p))
    manifest = read_hold(repo)
    if held_paths and (manifest is None or manifest.get("item") != item_id or manifest.get("judge") != "check"):
        raise JudgeError(f"{item_id} changes {held_paths[0]}: item-check runs under its hold (`python tools/base_judge.py hold {item_id}`), and none stands")
    if held_paths and set(manifest["paths"]) != set(hold_writes(repo, j.base, "HEAD", [p for p in j.changed if check_holds(p)])):
        raise JudgeError(f"the hold holds {', '.join(manifest['paths'])}, not the item's {', '.join(held_paths)}")
    if "tools/item_check.py" in j.changed:
        # the base's record_run drops a resolved row from the carry, so the record this one replaces is checked first
        # (item-check round 4, Mr. Hamilton's row 5)
        try:
            earlier = json.loads((repo / REVIEW / f"{item_id}-check.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            earlier = {}
        row = unlogged_resolution(repo, item_id, j, earlier) if isinstance(earlier, dict) else None
        if row is not None:
            raise JudgeError(
                f"{item_id} changes tools/item_check.py, and row {row} of the earlier record {earlier.get('run')} was resolved by no run from the "
                f"base copy: the next round's record would drop it unchecked; resolve it with `python tools/base_judge.py run {item_id} item_check "
                "resolve ...` (item M-R15)"
            )
    started, session, session_started = run_times(find_run(run_id, projects))
    held_ids = {p: current(repo, p) for p in held_paths}
    base_ids = checker_ids(repo, j.base)
    moved = [p for p in held_paths if held_ids[p] != base_ids.get(p)]
    if moved:
        raise JudgeError(f"{', '.join(moved)} is not at the base under the hold: it was edited since the hold began")
    copy = export(repo, j.base)
    try:
        code = boot(repo, copy / "tools", "item_check", ["record", item_id, "--run", run_id, "--session-effort", effort, "--projects", str(projects)])
    finally:
        shutil.rmtree(copy, ignore_errors=True)
    if code:
        return code
    path = repo / REVIEW / f"{item_id}-check.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["judge"] = {
        "item": item_id,
        "base": j.base,
        "digest": record_digest(record),  # the record as the base's item_check.py wrote it (round 3, row 4)
        "held": held_ids,
        "copy": copy_ids(repo, j.base, sorted(CHECK_COPY)),
        "held_at": manifest["held_at"] if manifest else None,
        "run_started": started,
        "session": session,
        "session_started": session_started,
        "date": now(),
    }
    write_json(path, record)
    print(f"base_judge: {item_id}'s item-check record is stamped: the run read {', '.join(held_paths) or 'no held file'} at the base {j.base[:7]}")
    return 0


def run_tool(repo: Path, item_id: str, tool: str, args: list[str]) -> int:
    if tool not in RUN_TOOLS:
        raise JudgeError(f"{tool} is not one of the tools run from the base copy ({', '.join(RUN_TOOLS)})")
    item = load_item(repo, item_id)
    base = item.get("base")
    if not base:
        raise JudgeError(f"{item_id} has no base commit: `items.py start` records it (item M-R15)")
    folder, reads = RUN_TOOLS[tool]
    copy = export(repo, base)
    started = now()
    head = git(repo, "rev-parse", "HEAD")  # the commits the run read: a commit made during it is not credited (round 3, row 12)
    try:
        code = boot(repo, copy / "tools" / folder, tool, args)
    finally:
        shutil.rmtree(copy, ignore_errors=True)
    entry = {
        "item": item_id,
        "tool": tool,
        "args": args,
        "base": base,
        "copy": copy_ids(repo, base, [*reads, "tools/base_judge.py"]),
        "head": head,
        "started": started,
        "finished": now(),
        "exit": code,
    }
    if tool == "item_check" and args[:1] == ["resolve"] and len(args) > 2:
        # the record it resolved and the resolution it wrote, which check_refusal matches (round 2, row 1)
        try:
            record = json.loads((repo / REVIEW / f"{args[1]}-check.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record = {}
        entry["record_run"] = record.get("run")
        entry["resolution"] = next((r.get("resolution") for r in record.get("rows", []) if str(r.get("row")) == str(args[2])), None)
    (repo / RUNS).parent.mkdir(parents=True, exist_ok=True)
    with (repo / RUNS).open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")
    return code


def status(repo: Path, item_id: str) -> list[str]:
    item = load_item(repo, item_id)
    j = judgement(repo, item_id, item)
    if j is None:
        raise JudgeError(f"{repo} is not the top of a git work tree")
    lines = [f"{item_id}: base {j.base[:7]}; {len(j.changed)} checker path(s) changed"]
    for path in j.changed:
        how = []
        if gate_reads(path, "full") or gate_reads(path, "quick"):
            how.append(
                "the gate: "
                + (
                    "from the copy"
                    if path in GATE_COPY
                    else "from the copy, loaded by the start-up hook in each process the gate starts (item M-R20)"
                    if gate_loaded(path)
                    else "held"
                    if gate_holds(path)
                    else "from the working tree (cannot be judged at the base)"
                )
            )
        if check_reads(path):
            how.append(
                "item-check: "
                + ("from the copy" if path in CHECK_COPY else "held")
                + (" (read at a session's start)" if start_only(path, checker_ids(repo, j.base)) else "")
            )
        if path in MUTATION:
            how.append("the mutation step: from the copy")
        if path == COMMIT_GUARD:
            how.append("its --range report: from the copy")
        if path in PASS_READS:
            how.append("items.py pass: from the copy")
        if path in ("tools/verify_report.py", "tools/fault_hunt.py"):
            how.append("run from the copy when used")
        if path in PUBLIC_GUARD:  # item M-R28: live in the hooks from the working tree, so the base's reading is a run of its own
            how.append(f"run from the copy when used: `python tools/base_judge.py run {item_id} {PUBLIC_GUARD[path]}`")
        if path.startswith("tools/githooks/"):
            how.append("git runs the item's own; a change goes by decision 578 (c)")
        lines.append(f"- {path}: {'; '.join(how) or 'read by no judge of the pass'}")
    for path, names in ordinary_additions(repo, j.base).items():
        lines.append(f"- {path}: ordinary additions, run in the item's own version: {', '.join(names) or 'none (formatting or comments)'}")
    if any(gate_holds(p) for p in j.changed):
        pages = held_pages(repo, j.base, "HEAD", [p for p in j.changed if gate_holds(p)])
        lines.append(f"the gate's judged tree: {j.gate_tree[:12]}" + (f" (held with them, for the blocks kb_gen.py renders from them: {', '.join(pages)})" if pages else ""))
    return lines


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="base_judge.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, help=argparse.SUPPRESS)  # set when this runs from a base copy
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("status")
    p.add_argument("item")
    p = sub.add_parser("gate")
    p.add_argument("level", choices=("quick", "full", "screen"))
    p.add_argument("item")
    p = sub.add_parser("hold")
    p.add_argument("item")
    p = sub.add_parser("release")
    p.add_argument("--force", action="store_true", help="give back after a HEAD that moved during the hold, once that commit was looked at")
    p = sub.add_parser("record-check")
    p.add_argument("item")
    p.add_argument("--run", required=True)
    p.add_argument("--session-effort", required=True)
    p.add_argument("--projects", type=Path, default=PROJECTS)
    p = sub.add_parser("run")
    p.add_argument("item")
    p.add_argument("tool")
    p.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    repo = (args.repo or repo or REPO).resolve()
    try:
        if args.command not in ("release",) and args.repo is None:
            item = load_item(repo, args.item)
            base = item.get("base")
            base_runner = checker_ids(repo, base).get("tools/base_judge.py") if base else None
            if base_runner is None and base:
                print(f"base_judge: {args.item}'s base {base[:7]} has no tools/base_judge.py, so this one, the first, runs its base's tools")
            elif base and own_id() != base_runner:
                copy = export(repo, base)  # this runner changed: the base's runs the judges
                try:
                    return subprocess.run(
                        [sys.executable, str(copy / "tools" / "base_judge.py"), "--repo", str(repo), *(argv if argv is not None else sys.argv[1:])], cwd=repo
                    ).returncode
                finally:
                    shutil.rmtree(copy, ignore_errors=True)
        if args.command == "status":
            lines = status(repo, args.item)
        elif args.command == "gate":
            return run_gate(repo, args.item, args.level)
        elif args.command == "hold":
            item = load_item(repo, args.item)
            j = judgement(repo, args.item, item)
            if j is None:
                raise JudgeError(f"{repo} is not the top of a git work tree")
            paths = [p for p in j.changed if check_holds(p)]
            if not paths:
                raise JudgeError(f"{args.item} changes none of the files item-check reads from the working tree: run item-check as it is")
            manifest = hold(repo, args.item, j.base, "check", paths)
            lines = [
                f"held at the base {j.base[:7]}: {', '.join(manifest['paths'])}; run item-check, `record-check`, then `release`",
                "while the hold stands, the item's own tests of these files fail against the base's versions: tell the lenses and the verifiers "
                "(item-check round 1, row 18); make no commit until `release`",
            ]
        elif args.command == "release":
            lines = release(repo, args.force)
        elif args.command == "record-check":
            return record_check(repo, args.item, args.run, args.session_effort, args.projects)
        else:
            rest = args.args[1:] if args.args[:1] == ["--"] else args.args
            return run_tool(repo, args.item, args.tool, rest)
    except JudgeError as exc:
        print(f"base_judge {args.command}: {exc}.", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
