"""A pytest plugin: which lines of the named source files each test runs (item M-R9, decision 330).

Loaded with ``-p line_hits`` (``tools/`` on ``PYTHONPATH``) by ``tools/mutate_lines.py``'s mapping pass, so each mutant
of a changed line runs only the tests that reach that line. It reads two variables: ``JJCAD_LINE_HITS_FILES``, the
source files to watch (absolute paths joined by ``os.pathsep``), and ``JJCAD_LINE_HITS_OUT``, the JSON file it writes
at the end: ``{"tests": {"<test node id>": [["<watched file>", <line>], ...]}, "imported": ["<watched file>", ...]}``,
each file as given and each line counted from 1; ``imported`` names the watched files whose code ran at all (their
import included), so the caller can tell a line no test reaches from a file the tests took from somewhere else, and
``outside`` (``[["<watched file>", <line>], ...]``) the lines run outside any one test's own work: a module's own code
(its import), and a fixture's set-up of module, class, package or session scope, which pytest runs inside the first
test that asks for it though every later test leans on it. Any test may lean on such a line.

It uses Python 3.12's ``sys.monitoring`` (the standard library: no coverage package): a LINE event records the place
once and turns that place off, and each test's start turns every place on again, so a test pays once for each line it
runs.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

ENV_FILES = "JJCAD_LINE_HITS_FILES"
ENV_OUT = "JJCAD_LINE_HITS_OUT"
_TOOL_NAME = "jjcad-line-hits"

_watched: dict[str, str] = {}  # the normalised path -> the path as given
_names: dict[str, str | None] = {}  # a code object's file name -> its watched path, or None
_hits: dict[str, set[tuple[str, int]]] = {}
_imported: set[str] = set()
_outside: set[tuple[str, int]] = set()
_current: str | None = None
_shared = 0  # how deep inside a set-up of a fixture wider than one test the run is
_tool: int | None = None


def _normal(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def _on_line(code, line: int):
    name = code.co_filename
    watched = _names.get(name, "")
    if watched == "":
        watched = _names[name] = _watched.get(_normal(name))
    if watched is not None:
        _imported.add(watched)
        if _current is not None and not _shared and code.co_name != "<module>":
            _hits.setdefault(_current, set()).add((watched, line))
        else:
            _outside.add((watched, line))  # a module's own code, a wider fixture's set-up, no test running
    return sys.monitoring.DISABLE


@pytest.hookimpl(hookwrapper=True)
def pytest_fixture_setup(fixturedef, request):
    """A fixture wider than one test is set up inside the first test that asks for it; what its set-up runs is shared."""
    global _shared
    shared = fixturedef.scope != "function"
    _shared += shared
    try:
        yield
    finally:
        _shared -= shared


def _start() -> str | None:
    """Watching begins when ``-p line_hits`` imports this module, before pytest loads any conftest: a conftest that
    imports a watched module runs its module-level lines then, before ``pytest_configure`` (E5b's ``errors.py:79``)."""
    global _tool
    files = [p for p in os.environ.get(ENV_FILES, "").split(os.pathsep) if p]
    if not files or not os.environ.get(ENV_OUT):
        return f"line_hits: set {ENV_FILES} and {ENV_OUT}"
    _watched.update({_normal(p): p for p in files})
    mon = sys.monitoring
    _tool = next((tool for tool in (mon.COVERAGE_ID, 3, 4) if mon.get_tool(tool) is None), None)
    if _tool is None:
        return "line_hits: no free sys.monitoring tool id"
    mon.use_tool_id(_tool, _TOOL_NAME)
    mon.register_callback(_tool, mon.events.LINE, _on_line)
    mon.set_events(_tool, mon.events.LINE)
    return None


_refusal = _start()


def pytest_configure(config) -> None:
    if _refusal:
        raise pytest.UsageError(_refusal)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    global _current
    _current = item.nodeid
    sys.monitoring.restart_events()
    try:
        yield
    finally:
        _current = None


def pytest_unconfigure(config) -> None:
    if _tool is not None:
        sys.monitoring.set_events(_tool, 0)
        sys.monitoring.register_callback(_tool, sys.monitoring.events.LINE, None)
        sys.monitoring.free_tool_id(_tool)
    tests = {test: sorted([f, line] for f, line in places) for test, places in sorted(_hits.items())}
    outside = sorted([f, line] for f, line in _outside)
    Path(os.environ[ENV_OUT]).write_text(json.dumps({"tests": tests, "imported": sorted(_imported), "outside": outside}), encoding="utf-8")
