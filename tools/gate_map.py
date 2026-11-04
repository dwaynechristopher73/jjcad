"""Which tests a change can reach, for ``tools/gate.py quick`` (chunk 6 item B1, the file-to-test map).

Each test module's imports are followed through ``jjcad`` (and the test helpers under ``tests/``) with ``ast``,
together with what the ``conftest.py`` files above it give it: their module-level imports, and the imports inside
each fixture the module asks for (by argument name, through other fixtures, ``usefixtures`` or ``autouse``; a
``qtbot`` or ``qapp`` asks for ``qapp_args``). A plugin loaded by name (``"jjcad.plugins.sketch"``, or
``f"jjcad.plugins.{name}"`` beside the literal names) counts as an import, and a module that calls
``discover_builtin`` (other than the one defining it) reaches every built-in plugin. Fixed rules cover the rest:
``pyproject.toml``, ``.github/**`` and ``tests/conftest.py`` reach the whole suite (``None``: ``gate.py quick`` then
runs the full level); ``jjcad/ui/assets/**`` reaches
``tests/ui``; ``tests/golden/**`` its folder's tests; a changed ``conftest.py`` every test below it; any other file
(a script under ``tools/``, a sample under ``tests/data``, a helper run as a subprocess) the test modules whose text
names it (its file name, or its stem in quotes as a loader passes it); Markdown and ``docs/**`` reach nothing (the KB checks run on every change).
"""

from __future__ import annotations

import ast
import re
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

_MODULE = re.compile(r"^jjcad(?:\.\w+)+$")
_QT_FIXTURES = {"qtbot", "qapp", "qtlog"}


def module_name(repo: Path, path: Path) -> str | None:
    """``jjcad/core/a.py`` -> ``jjcad.core.a``; a package's ``__init__.py`` -> the package; None outside the roots."""
    rel = path.relative_to(repo)
    if rel.parts[0] not in ("jjcad", "tests") or rel.suffix != ".py":
        return None
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


class Fixture(NamedTuple):
    imports: frozenset[str]
    asks: frozenset[str]
    autouse: bool


class ImportMap:
    """The modules of ``jjcad`` and ``tests``, what each imports and, for a conftest, what each fixture imports."""

    def __init__(self, repo: Path):
        self.repo = repo
        self.files: dict[str, Path] = {}
        for root in ("jjcad", "tests"):
            for path in sorted((repo / root).rglob("*.py")):
                if "__pycache__" not in path.parts:
                    name = module_name(repo, path)
                    if name:
                        self.files[name] = path
        self.plugins = sorted(n for n in self.files if n.count(".") == 2 and n.startswith("jjcad.plugins."))
        self.fixtures: dict[str, dict[str, Fixture]] = {}
        self.asked: dict[str, set[str]] = {}
        self._direct = {name: self._read(name, path) for name, path in self.files.items()}

    def _imports(self, name: str, package: str, nodes, defines: set[str]) -> set[str]:
        found: set[str] = set()
        literals: set[str] = set()
        by_fstring = False
        for node in nodes:
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    anchor = package.split(".")
                    anchor = anchor[: len(anchor) - (node.level - 1)] if node.level > 1 else anchor
                    base = ".".join([*anchor, base] if base else anchor)
                found.add(base)
                found.update(f"{base}.{alias.name}" for alias in node.names)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if _MODULE.match(node.value):
                    found.add(node.value)
                literals.add(node.value)
            elif isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0], ast.Constant) and str(node.values[0].value).startswith("jjcad.plugins."):
                by_fstring = True
            elif isinstance(node, ast.Attribute) and node.attr == "discover_builtin" and "discover_builtin" not in defines:
                found.update(self.plugins)
        if by_fstring:
            found.update(p for p in self.plugins if p.rsplit(".", 1)[1] in literals)
        expanded = set()
        for item in found:
            parts = item.split(".")
            expanded.update(".".join(parts[: i + 1]) for i in range(len(parts)))
        return {m for m in expanded if m in self.files and m != name}

    def _read(self, name: str, path: Path) -> set[str]:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            return set()
        package = name if path.name == "__init__.py" else name.rpartition(".")[0]
        defines = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        self.asked[name] = _asked_for(tree)
        if path.name != "conftest.py":
            return self._imports(name, package, ast.walk(tree), defines)
        inside = {id(n) for f in functions for n in ast.walk(f)}
        module_level = [n for n in ast.walk(tree) if id(n) not in inside]
        self.fixtures[name] = {
            f.name: Fixture(frozenset(self._imports(name, package, ast.walk(f), defines)), frozenset(a.arg for a in f.args.args), _autouse(f))
            for f in functions
        }
        return self._imports(name, package, module_level, defines)

    @lru_cache(maxsize=None)
    def closure(self, name: str) -> frozenset[str]:
        seen, todo = set(), [name]
        while todo:
            current = todo.pop()
            for dep in self._direct.get(current, ()):
                if dep not in seen:
                    seen.add(dep)
                    todo.append(dep)
        return frozenset(seen)

    def test_modules(self) -> list[str]:
        return [n for n, p in self.files.items() if p.name.startswith("test_")]

    def conftests_above(self, test: str) -> list[str]:
        parts = test.split(".")
        return [c for c in (".".join([*parts[:i], "conftest"]) for i in range(1, len(parts))) if c in self.files]

    def reach(self, test: str) -> frozenset[str]:
        """Every module a test module can import: its own closure, each conftest above it at module level, and the
        imports of every fixture of those conftests that the module asks for."""
        names = set(self.closure(test))
        conftests = self.conftests_above(test)
        available = {fixture: (conftest, spec) for conftest in conftests for fixture, spec in self.fixtures.get(conftest, {}).items()}
        wanted = set(self.asked.get(test, set()))
        if wanted & _QT_FIXTURES:
            wanted.add("qapp_args")
        wanted.update(f for f, (_, spec) in available.items() if spec.autouse)
        todo = list(wanted)
        while todo:
            fixture = todo.pop()
            if fixture in available:
                for more in available[fixture][1].asks - wanted:
                    wanted.add(more)
                    todo.append(more)
        for conftest in conftests:
            names.add(conftest)
            names.update(self.closure(conftest))
        for fixture in wanted:
            if fixture in available:
                for module in available[fixture][1].imports:
                    names.add(module)
                    names.update(self.closure(module))
        return frozenset(names)


def _autouse(function: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for decorator in function.decorator_list:
        if isinstance(decorator, ast.Call):
            for keyword in decorator.keywords:
                if keyword.arg == "autouse" and isinstance(keyword.value, ast.Constant) and keyword.value.value:
                    return True
    return False


def _asked_for(tree: ast.Module) -> set[str]:
    """Every fixture name a module can ask for: its functions' argument names and its ``usefixtures`` strings."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.update(a.arg for a in node.args.args)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "usefixtures":
            names.update(a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str))
    return names


def reachable(repo: Path, changed: list[str], imports: ImportMap | None = None) -> list[str] | None:
    """The test files (repo paths) the changed files can reach; None when a change reaches the whole suite. ``imports``:
    a map already read, for a caller that asks about one file at a time."""
    imports = imports or ImportMap(repo)
    tests = {name: imports.files[name] for name in imports.test_modules()}
    texts: dict[str, str] = {}
    selected: set[str] = set()
    for rel in changed:
        rel = rel.replace("\\", "/")
        if rel in ("pyproject.toml", "tests/conftest.py") or rel.startswith(".github/"):
            return None
        if rel.endswith(".md") or rel.startswith("docs/"):
            continue
        path = repo / rel
        if rel.startswith("jjcad/ui/assets/"):
            selected.update(n for n in tests if n.startswith("tests.ui."))
            continue
        if rel.startswith("tests/golden/") and not rel.endswith(".py"):
            selected.update(n for n in tests if n.startswith("tests.golden."))
            continue
        name = module_name(repo, path) if path.suffix == ".py" and rel.split("/")[0] in ("jjcad", "tests") else None
        if name and path.name == "conftest.py":
            folder = name.rpartition(".")[0]
            selected.update(n for n in tests if n.startswith(folder + "."))
            continue
        if name and name in tests:
            selected.add(name)
            continue
        if name:
            hits = {t for t in tests if name in imports.reach(t)}
            if hits:
                selected.update(hits)
                continue
        named = (Path(rel).name, f'"{Path(rel).stem}"', f"'{Path(rel).stem}'")
        for test, test_path in tests.items():
            if test not in texts:
                texts[test] = test_path.read_text(encoding="utf-8", errors="replace")
            if any(n in texts[test] for n in named):
                selected.add(test)
    return sorted(str(tests[n].relative_to(repo)).replace("\\", "/") for n in selected)
