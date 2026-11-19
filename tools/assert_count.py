"""Count what ``jjcad/core``, ``jjcad/kernel`` and ``jjcad/solver`` check about themselves (Phase 2.5 item E20 (d)).

    python tools/assert_count.py            the table, one row for each package
    python tools/assert_count.py --files    and one row for each file that holds a function

Read from the source with ``ast``, nothing imported or run. For each package:

- ``assert``: ``assert`` statements, the checks of what the code itself believes (an invariant, a state that cannot
  be), which stop the program where the belief breaks;
- ``raise``: ``raise`` statements, the refusals of what a caller or a file handed in (a re-raise, a bare ``raise``,
  is counted apart);
- ``finite``: calls of ``math.isfinite``, ``math.isnan`` and ``math.isinf``, the checks that a number is a number;
- ``shape``: calls of ``BRepCheck_Analyzer``, OCCT's check of a shape (architecture rule 5);
- ``functions``: functions and methods, and how many hold none of the above anywhere in their body.

The figures are a count, not a judgement: a function with no check may need none.
"""

from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass, fields
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PACKAGES = ("jjcad/core", "jjcad/kernel", "jjcad/solver")
FINITE = frozenset({"isfinite", "isnan", "isinf"})
SHAPE = frozenset({"BRepCheck_Analyzer"})


@dataclass
class Count:
    files: int = 0
    lines: int = 0
    asserts: int = 0
    raises: int = 0
    reraises: int = 0
    finite: int = 0
    shape: int = 0
    functions: int = 0
    unchecked: int = 0

    def add(self, other: Count) -> None:
        for f in fields(self):
            setattr(self, f.name, getattr(self, f.name) + getattr(other, f.name))


def _called(node: ast.Call) -> str:
    func = node.func
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""


def _checks(node: ast.AST) -> Count:
    """The checks anywhere under ``node`` (a module, or one function's body with the functions nested in it)."""
    count = Count()
    for child in ast.walk(node):
        if isinstance(child, ast.Assert):
            count.asserts += 1
        elif isinstance(child, ast.Raise):
            if child.exc is None:
                count.reraises += 1
            else:
                count.raises += 1
        elif isinstance(child, ast.Call):
            name = _called(child)
            count.finite += name in FINITE
            count.shape += name in SHAPE
    return count


def count_source(text: str) -> Count:
    """One file's count."""
    tree = ast.parse(text)
    count = _checks(tree)
    count.files, count.lines = 1, len(text.splitlines())
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            count.functions += 1
            own = _checks(node)
            count.unchecked += not (own.asserts or own.raises or own.reraises or own.finite or own.shape)
    return count


def count_package(folder: Path) -> dict[str, Count]:
    """Every ``.py`` file under ``folder``, by its path from the folder, in name order."""
    return {path.relative_to(folder).as_posix(): count_source(path.read_text(encoding="utf-8")) for path in sorted(folder.rglob("*.py"))}


def table(repo: Path = REPO, packages: tuple[str, ...] = PACKAGES, files: bool = False) -> str:
    head = f"{'':34}{'files':>6}{'lines':>8}{'assert':>8}{'raise':>7}{'re-raise':>9}{'finite':>8}{'shape':>7}{'functions':>11}{'with no check':>15}"
    out, whole = [head], Count()

    def row(name: str, c: Count) -> str:
        return f"{name:34}{c.files:>6}{c.lines:>8}{c.asserts:>8}{c.raises:>7}{c.reraises:>9}{c.finite:>8}{c.shape:>7}{c.functions:>11}{c.unchecked:>15}"

    for package in packages:
        counted = count_package(repo / package)
        total = Count()
        for count in counted.values():
            total.add(count)
        whole.add(total)
        out.append(row(package, total))
        if files:
            out += [row("  " + name, count) for name, count in counted.items() if count.functions]
    out.append(row("all", whole))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Count what jjcad/core, kernel and solver check about themselves.")
    parser.add_argument("--files", action="store_true", help="one row for each file too")
    args = parser.parse_args(argv)
    print(table(files=args.files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
