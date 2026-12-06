"""Which tests judge a wall-clock time: the reading behind the ``timing`` marker (item M-R22, decisions 549 (b), 559 (b)).

A test that compares a reading of ``time.perf_counter``, ``time.monotonic`` or ``time.time`` (or a figure made from one)
to a limit judges a wall-clock time, so its verdict can turn on how busy the machine is; it carries
``@pytest.mark.timing``, which item M-R25 runs one at a time after the rest. ``tests/unit/test_timing_marker.py`` holds the
rule over the tree with this module's reading, and ``docs/testing/timing-tests.md`` keeps the reading of every test file
that reads a clock, each test named as judging a time or not, with its reason.

The reading is by the syntax tree of one file at a time, fail-closed where it can be:

* a clock read is ``time.<clock>()`` (any name the ``time`` module is bound to), a clock imported bare
  (``from time import perf_counter``), the clock passed on uncalled, or a call to a function of the same file whose result
  carries a clock read;
* a value carries a clock read when it is assigned, appended, extended, iterated or unpacked from one, inside the test
  and every function nested in it, or filled into a list the test hands a function of the file that fills its parameter;
* a test judges a time where an ``assert`` (or an ``if`` that raises or calls ``pytest.fail``) holds an ordering
  comparison (``<``, ``<=``, ``>``, ``>=``) with a clock-carrying side, or a call with a clock-carrying argument to a
  function of the file that returns such a comparison of its parameters; or where it calls or names a function of the
  file that judges a time itself.

What it does not see, the reading in ``docs/testing/timing-tests.md`` names by hand: a time a child process measures and
prints, a time the product measures (``result.seconds``), and a verdict a product's own wall-clock budget decides (the
probe's 50 ms). For the last, every test that names the probe's figures (``probe_complete``, ``probe_seconds``,
``probe_budget_s``) or compares solve reports (``report_of``, a ``.constrained`` equality), in its body or a function of
its file it calls, is a test the reading must name (``budget``), judging or not (item-check round 1, Mr. Hamilton's
row 3). It is also blind, and fails open, to a clock bound to a name at module level (``CLOCK = time.perf_counter``),
a timing helper imported from another module or reached through a fixture's value, and a helper method of a class; no
test in the tree uses those forms at the item's reading (item-check round 1, notes 8 and 13).

    python tools/timing_reading.py            # every test that judges a time by this reading, marked or not
    python tools/timing_reading.py --readers  # every test that reads a clock, directly or through its file's functions
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
CLOCKS = frozenset({"perf_counter", "monotonic", "time", "perf_counter_ns", "monotonic_ns", "time_ns"})
# A file that names one of the clocks (the SPEC's set: 53 test files at 82f39bb by ``git grep -lw``), in every form the
# reading follows: the ``_ns`` forms, ``from time import time`` and the module under another name.
CLOCK_FILE = re.compile(
    r"\b(?:perf_counter|monotonic)(?:_ns)?\b|\btime\.time(?:_ns)?\b|\btime_ns\b|\bfrom\s+time\s+import\b[^\n]*\btime\b|\bimport\s+time\s+as\b"
)
# A test the reading must name though it reads no clock: the probe's figures, or two solve reports compared.
BUDGET = re.compile(r"\bprobe_(?:complete|seconds|budget_s)\b|\breport_of\(|\.constrained\s*==|==\s*[\w.\[\]()'\"]*\.constrained\b")
MARKER = "timing"
_ORDERING = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
_FILLERS = frozenset({"append", "extend", "insert", "add", "update", "setdefault", "appendleft", "put"})
_FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


class Verdict(NamedTuple):
    test: str  # ``name`` or ``Class::name``
    line: int
    reads: bool  # reads a clock, directly or through a function of its file
    judges: tuple[int, ...]  # the lines where it compares a clock reading to a limit
    marked: bool  # carries the ``timing`` marker (its own, its class's or the module's)
    budget: bool = False  # names the probe's figures or compares solve reports (``BUDGET``), itself or through its file


def _params(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    a = fn.args
    return [p.arg for p in a.posonlyargs + a.args] + ([a.vararg.arg] if a.vararg else []) + [p.arg for p in a.kwonlyargs]


class Reading:
    """One file's syntax tree, read for clock readings and the comparisons made on them."""

    def __init__(self, tree: ast.Module, text: str = ""):
        self.tree = tree
        self.text = text
        self.time_names: set[str] = set()
        self.clock_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.time_names.update(a.asname or "time" for a in node.names if a.name == "time")
            elif isinstance(node, ast.ImportFrom) and node.module == "time":
                self.clock_names.update(a.asname or a.name for a in node.names if a.name in CLOCKS)
        self.functions: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
        for node in tree.body:
            if isinstance(node, _FUNCS):
                self.functions[node.name] = node
        self.budgeted: set[str] = set()  # names the probe's figures or compares solve reports, itself or through the file
        grown = True
        while grown:
            grown = False
            for name, fn in self.functions.items():
                if name not in self.budgeted and self.budget(fn):
                    self.budgeted.add(name)
                    grown = True
        self.clock_functions: set[str] = set()  # a call carries a clock read
        self.readers: set[str] = set()  # reads a clock somewhere in its body
        self.judging: set[str] = set()  # compares a clock reading to a limit
        self.comparers: set[str] = set()  # returns an ordering comparison of its parameters
        self.fills: dict[str, set[int | str]] = {}  # the parameters (by place and name) it fills with clock readings
        self.applies: dict[str, set[int | str]] = {}  # the callable parameters whose results its own result carries
        changed = True
        while changed:
            changed = False
            for name, fn in self.functions.items():
                tainted, local = self.scope(fn)
                facts = [
                    (self.clock_functions, self.returns_clock(fn, tainted, local)),
                    (self.readers, self.reads(fn)),
                    (self.judging, bool(self.judgements(fn, tainted, local))),
                    (self.comparers, self._compares_parameters(fn)),
                ]
                for found, holds in facts:
                    if holds and name not in found:
                        found.add(name)
                        changed = True
                params = _params(fn)
                for table, names in ((self.fills, {p for p in params if p in tainted}), (self.applies, self._applied(fn, params))):
                    places = {i for i, p in enumerate(params) if p in names} | names
                    if places - table.get(name, set()):
                        table[name] = table.get(name, set()) | places
                        changed = True

    def _applied(self, fn: ast.FunctionDef | ast.AsyncFunctionDef, params: list[str]) -> set[str]:
        """The parameters ``fn`` calls whose results reach its own result, were they clocks."""
        called = {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in params}
        if not called:
            return set()
        tainted, local = self.scope(fn, callables=called)
        return called if self.returns_clock(fn, tainted, local) else set()

    def returns_clock(self, fn: ast.AST, tainted: set[str], local: frozenset[str]) -> bool:
        return any(isinstance(n, ast.Return) and n.value is not None and self.carries(n.value, tainted, local) for n in ast.walk(fn))

    # ------------------------------------------------------------------ what carries a clock reading
    def is_clock(self, node: ast.AST, local: frozenset[str] = frozenset()) -> bool:
        if isinstance(node, ast.Attribute) and node.attr in CLOCKS and isinstance(node.value, ast.Name) and node.value.id in self.time_names:
            return True  # time.perf_counter, called or handed on
        if isinstance(node, ast.Name) and node.id in self.clock_names:
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in self.clock_functions or node.func.id in local:
                return True
            places = self.applies.get(node.func.id)
            if places:  # a function that returns what the callable it is handed returns, handed a clock-carrying one
                handed = [a for i, a in enumerate(node.args) if i in places] + [k.value for k in node.keywords if k.arg in places]
                return any(self._clock_callable(a, local) for a in handed)
        return False

    def _clock_callable(self, node: ast.AST, local: frozenset[str]) -> bool:
        if isinstance(node, ast.Name):
            return node.id in local or node.id in self.clock_functions or node.id in self.clock_names
        if isinstance(node, ast.Lambda):
            return self.carries(node.body, set(), local)
        return self.is_clock(node, local)

    def carries(self, expr: ast.AST, tainted: set[str], local: frozenset[str] = frozenset()) -> bool:
        return any(self.is_clock(n, local) or (isinstance(n, ast.Name) and n.id in tainted) for n in ast.walk(expr))

    def taint(self, fn: ast.AST, seed: set[str] | None = None) -> set[str]:
        """The names inside ``fn`` (and every function nested in it) that carry a clock reading."""
        return self.scope(fn, seed)[0]

    def scope(self, fn: ast.AST, seed: set[str] | None = None, callables: set[str] | None = None) -> tuple[set[str], frozenset[str]]:
        """The names inside ``fn`` (and every function nested in it) that carry a clock reading, and the functions
        nested in it (or the parameters in ``callables``) whose result carries one."""
        tainted = set(seed or ())
        local: set[str] = set(callables or ())  # functions nested in ``fn`` whose result carries one
        nested = [n for n in ast.walk(fn) if isinstance(n, _FUNCS) and n is not fn]
        changed = True
        while changed:
            changed = False
            frozen = frozenset(local)

            def mark(target: ast.AST) -> None:
                nonlocal changed
                for n in ast.walk(target):
                    if isinstance(n, ast.Name) and n.id not in tainted:
                        tainted.add(n.id)
                        changed = True

            for n in ast.walk(fn):
                if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
                    if n.value is not None and self.carries(n.value, tainted, frozen):
                        for target in n.targets if isinstance(n, ast.Assign) else [n.target]:
                            mark(target)
                elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
                    if self.carries(n.iter, tainted, frozen):
                        mark(n.target)
                elif isinstance(n, ast.withitem):
                    if n.optional_vars is not None and self.carries(n.context_expr, tainted, frozen):
                        mark(n.optional_vars)
                elif isinstance(n, ast.Call):
                    if isinstance(n.func, ast.Attribute) and n.func.attr in _FILLERS and any(self.carries(a, tainted, frozen) for a in n.args):
                        mark(n.func.value)
                    if isinstance(n.func, ast.Name) and n.func.id in self.fills:
                        places = self.fills[n.func.id]
                        for i, arg in enumerate(n.args):
                            if i in places:
                                mark(arg)
                        for kw in n.keywords:
                            if kw.arg in places:
                                mark(kw.value)
            for inner in nested:
                if inner.name not in local and any(
                    isinstance(r, ast.Return) and r.value is not None and self.carries(r.value, tainted, frozenset(local)) for r in ast.walk(inner)
                ):
                    local.add(inner.name)
                    changed = True
        return tainted, frozenset(local)

    # ------------------------------------------------------------------ the comparisons
    def _ordering_on(self, node: ast.AST, tainted: set[str], local: frozenset[str] = frozenset()) -> bool:
        if not isinstance(node, ast.Compare) or not any(isinstance(op, _ORDERING) for op in node.ops):
            return False
        return any(self.carries(side, tainted, local) for side in [node.left, *node.comparators])

    def _compares_parameters(self, fn: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        ptaint = self.taint(fn, seed=set(_params(fn)))
        return any(isinstance(r, ast.Return) and r.value is not None and any(self._ordering_on(c, ptaint) for c in ast.walk(r.value)) for r in ast.walk(fn))

    def budget(self, fn: ast.AST) -> bool:
        """``fn`` names the probe's figures or compares solve reports (``BUDGET``), or names a function of the file that does."""
        if BUDGET.search(ast.get_source_segment(self.text, fn) or ""):
            return True
        return any(
            isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in self.budgeted and n.id != getattr(fn, "name", None) for n in ast.walk(fn)
        )

    def reads(self, fn: ast.AST) -> bool:
        return any(
            self.is_clock(n) or (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in self.readers and n.id != getattr(fn, "name", None))
            for n in ast.walk(fn)
        )

    def judgements(self, fn: ast.AST, tainted: set[str] | None = None, local: frozenset[str] | None = None) -> list[int]:
        """The lines where ``fn`` compares a clock reading to a limit, or calls or names a function that does."""
        if tainted is None or local is None:
            tainted, local = self.scope(fn)
        out: set[int] = set()
        for n in ast.walk(fn):
            test = None
            if isinstance(n, ast.Assert):
                test = n.test
            elif isinstance(n, ast.If) and any(
                isinstance(s, ast.Raise) or (isinstance(s, ast.Call) and ast.unparse(s.func) in ("pytest.fail", "fail")) for b in n.body for s in ast.walk(b)
            ):
                test = n.test
            if test is not None and any(
                self._ordering_on(c, tainted, local)
                or (
                    isinstance(c, ast.Call)
                    and isinstance(c.func, ast.Name)
                    and c.func.id in self.comparers
                    and any(self.carries(a, tainted, local) for a in [*c.args, *(k.value for k in c.keywords)])
                )
                for c in ast.walk(test)
            ):
                out.add(n.lineno)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in self.judging and n.id != getattr(fn, "name", None):
                out.add(n.lineno)
        return sorted(out)


# ---------------------------------------------------------------------- the markers
def _marks_timing(decorators: list[ast.expr]) -> bool:
    for d in decorators:
        target = d.func if isinstance(d, ast.Call) else d
        if isinstance(target, ast.Attribute) and target.attr == MARKER:
            return True
    return False


def _module_marked(tree: ast.Module) -> bool:
    for n in tree.body:
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
        if any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in targets) and n.value is not None:
            if any(isinstance(x, ast.Attribute) and x.attr == MARKER for x in ast.walk(n.value)):
                return True
    return False


def _tests(tree: ast.Module):
    for n in tree.body:
        if isinstance(n, _FUNCS) and n.name.startswith("test"):
            yield n.name, n, _marks_timing(n.decorator_list)
        elif isinstance(n, ast.ClassDef) and n.name.startswith("Test"):
            for m in n.body:
                if isinstance(m, _FUNCS) and m.name.startswith("test"):
                    yield f"{n.name}::{m.name}", m, _marks_timing(m.decorator_list) or _marks_timing(n.decorator_list)


def read_source(text: str) -> list[Verdict]:
    """Every test of one file's source, read."""
    tree = ast.parse(text)
    reading = Reading(tree, text)
    whole = _module_marked(tree)
    return [
        Verdict(name, fn.lineno, reading.reads(fn), tuple(reading.judgements(fn)), marked or whole, reading.budget(fn)) for name, fn, marked in _tests(tree)
    ]


def _text(path: Path) -> str:
    """A file's text as Python reads it: UTF-8, a leading byte order mark dropped (PowerShell's Set-Content writes one)."""
    return path.read_bytes().decode("utf-8-sig")


def read_file(path: Path) -> list[Verdict]:
    return read_source(_text(path))


def test_files(repo: Path = REPO) -> list[Path]:
    return sorted(p for p in (repo / "tests").rglob("*.py") if "__pycache__" not in p.parts)


def read_tree(repo: Path = REPO) -> dict[str, list[Verdict]]:
    """Every test file's reading by its repo path, read once."""
    return {p.relative_to(repo).as_posix(): read_file(p) for p in test_files(repo)}


def clock_files(repo: Path = REPO) -> list[str]:
    """The test-tree files that name a clock, as repo paths (the files ``docs/testing/timing-tests.md`` reads whole)."""
    return [p.relative_to(repo).as_posix() for p in test_files(repo) if CLOCK_FILE.search(_text(p))]


def unmarked(repo: Path = REPO, readings: dict[str, list[Verdict]] | None = None) -> list[str]:
    """Every test this reading finds comparing a clock reading to a limit without the marker, with its lines."""
    readings = read_tree(repo) if readings is None else readings
    return [
        f"{rel}::{v.test} (line {v.line}; the comparison at line(s) {', '.join(map(str, v.judges))})"
        for rel, verdicts in readings.items()
        for v in verdicts
        if v.judges and not v.marked
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--readers", action="store_true", help="every test that reads a clock or the probe's figures, judging or not")
    args = parser.parse_args(argv)
    for rel, verdicts in read_tree().items():
        for v in verdicts:
            if v.judges or (args.readers and (v.reads or v.budget)):
                verdict = (
                    f"judges (line {', '.join(map(str, v.judges))})"
                    if v.judges
                    else "reads a clock, judges nothing"
                    if v.reads
                    else "names the probe's figures"
                )
                print(f"{rel}::{v.test}: {verdict}; {'marked' if v.marked else 'NOT MARKED'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
