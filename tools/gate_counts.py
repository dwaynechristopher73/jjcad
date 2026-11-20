"""The counts that only rise (item M-R11, decision 355).

``tests/rising_counts.txt`` (tracked) holds one figure a line: the tests each suite collects (``unit``, ``golden``,
``regen``, ``ui``: every test pytest collects under ``tests/<suite>/``, counted before any deselection, so a renderer or
a screen that deselects some does not move the figure), the test goldens (``tests/golden/screen/*.png``) and the
hands-on goldens (``tools/handson/goldens.json``'s entries). Below the figures, every lowering ever made, one line each,
oldest first: ``lowered <figure> from <old> to <new>: <why>``.

Every ``gate.py`` level but a docs-only quick (whose change holds no test or golden) measures the counts and fails when
one falls under its figure. A figure goes down only in a commit that lowers it with its line saying why. A lowering is
read from where the change starts (``start_of``): the highest figure the file held at the base (the branch's last pushed
commit) or in a commit since, raised to any count a full gate kept for those trees (``.gate/records``, the very count a
pass writes as its rise, so a fall inside a rise not yet committed is caught); a chain of lowering lines added since the
base must run from there to the figure, and a count under it with no such chain fails even where the file was never
raised. A lowering line once made is never taken out. A figure goes up only at an item's pass
(``tools/items.py pass`` writes the full gate's measured counts where they rose), never by hand: a figure above the count
the gate measures fails the level. ``tools/verify_report.py`` lists every lowering since the session's base for the
planner chat. The floors that were there first (the replay check's ``FLOOR`` and groups, the untyped list,
``test_one_way_through.py``, ``test_errors.py``) stay as they are.

As a pytest plugin (``-p tools.gate_counts``, in the collection ``measure`` starts) it counts each collected test by its
suite and writes the counts to the file ``JJCAD_GATE_COUNTS`` names; with no path given it writes nothing.

As a command:

    python tools/gate_counts.py [check] [--base REV]     the measured counts against the file (and the base's file)
    python tools/gate_counts.py lower <figure> --why "..."  the figure set to the measured count, its line added
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
COUNTS_FILE = "tests/rising_counts.txt"  # repo-relative, as git names it
SUITES = ("unit", "golden", "regen", "ui")
GOLDENS = ("test_goldens", "handson_goldens")
FIGURES = SUITES + GOLDENS
SCREEN_GOLDENS = Path("tests") / "golden" / "screen"
HANDSON_MANIFEST = Path("tools") / "handson" / "goldens.json"
ENV_VAR = "JJCAD_GATE_COUNTS"
MIN_WHY_WORDS = 3  # a reason, not a word
COLLECT_TIMEOUT = 600  # seconds: the whole suite's collection takes about 11; a hang fails the level with words
_FIGURE = re.compile(r"^(?P<name>[a-z_]+) (?P<value>\d+)$")
_LOWERED = re.compile(r"^lowered (?P<name>[a-z_]+) from (?P<old>\d+) to (?P<new>\d+): (?P<why>\S.*)$")
LOWER_HINT = 'python tools/gate_counts.py lower {name} --why "..."'


class CountError(Exception):
    """The counts could not be measured or read: the level fails with this sentence."""


# ---------------------------------------------------------------------------- the plugin
_COLLECTED: dict[str, int] = {}


def suite_of(nodeid: str) -> str:
    """The suite of a test by its node id (``tests/unit/test_x.py::test_y`` is ``unit``); ``other`` outside them."""
    parts = nodeid.split("::", 1)[0].replace("\\", "/").split("/")
    return parts[1] if len(parts) > 2 and parts[0] == "tests" and parts[1] in SUITES else "other"


def pytest_itemcollected(item) -> None:
    """Every test as it is collected, before any ``pytest_collection_modifyitems`` deselects one."""
    suite = suite_of(item.nodeid)
    _COLLECTED[suite] = _COLLECTED.get(suite, 0) + 1


def pytest_collection_finish(session) -> None:
    path = os.environ.get(ENV_VAR)
    if not path:
        return
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"suites": dict(sorted(_COLLECTED.items())), "errors": session.testsfailed}), encoding="utf-8")


# ---------------------------------------------------------------------------- measuring
def golden_counts(repo: Path) -> dict[str, int]:
    """The test goldens (the approved screen images) and the hands-on goldens (the committed manifest's entries)."""
    manifest = repo / HANDSON_MANIFEST
    try:
        handson = len(json.loads(manifest.read_text(encoding="utf-8"))) if manifest.is_file() else 0
    except ValueError as exc:
        raise CountError(f"{HANDSON_MANIFEST.as_posix()} cannot be read as JSON: {exc}") from exc
    return {"test_goldens": len(list((repo / SCREEN_GOLDENS).glob("*.png"))), "handson_goldens": handson}


def measure(repo: Path) -> dict[str, int]:
    """Every figure as the working tree holds it: a pytest collection of ``tests`` (about 11 s on the whole suite) with
    this plugin, and the goldens counted on disk. A collection that fails (an import error) raises ``CountError``."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "counts.json"
        env = dict(os.environ, **{ENV_VAR: str(out)})
        env.pop("PYTEST_ADDOPTS", None)
        command = [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
            "-p",
            "tools.gate_counts",
            "--basetemp",
            str(Path(tmp) / "basetemp"),
            "tests",
        ]
        try:
            proc = subprocess.run(command, cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=COLLECT_TIMEOUT)
        except subprocess.TimeoutExpired as exc:
            raise CountError(f"the collection of tests/ ran past {COLLECT_TIMEOUT} s, so the counts could not be measured") from exc
        if proc.returncode not in (0, 5) or not out.is_file():
            tail = " | ".join(line.strip() for line in (proc.stdout + proc.stderr).strip().splitlines()[-6:])
            raise CountError(f"the collection of tests/ failed (exit {proc.returncode}), so the counts could not be measured: {tail}")
        found = json.loads(out.read_text(encoding="utf-8"))
    if found.get("errors"):
        raise CountError(f"the collection of tests/ had {found['errors']} error(s), so the counts could not be measured")
    suites = found.get("suites", {})
    return {**{suite: int(suites.get(suite, 0)) for suite in SUITES}, **golden_counts(repo)}


# ---------------------------------------------------------------------------- the file
class Figures(NamedTuple):
    values: dict[str, int]
    lowered: list[str]  # the lowering lines as written
    problems: list[str]  # the lines the file cannot read, each with its number


def parse(text: str) -> Figures:
    """The file's figures and lowering lines; ``#`` starts a comment line, blank lines are skipped, and any other line
    the grammar does not read, or a figure given twice or not one of ``FIGURES``, is a problem."""
    values: dict[str, int] = {}
    lowered: list[str] = []
    problems: list[str] = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        low = _LOWERED.match(line)
        if low:
            lowered.append(line)
            continue
        fig = _FIGURE.match(line)
        if fig and fig.group("name") in FIGURES and fig.group("name") not in values:
            values[fig.group("name")] = int(fig.group("value"))
            continue
        why = "a figure given twice" if fig and fig.group("name") in values else ("not one of the figures" if fig else "not a figure or a lowering line")
        problems.append(f"line {number} ({why}): {line}")
    return Figures(values, lowered, problems)


def read_lowered(line: str) -> tuple[str, int, int, str] | None:
    m = _LOWERED.match(line.strip())
    return (m.group("name"), int(m.group("old")), int(m.group("new")), m.group("why").strip()) if m else None


def _git(repo: Path, *args: str) -> str | None:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stdout if proc.returncode == 0 else None


def base_text(repo: Path, base: str | None) -> str | None:
    """The file as the change's base holds it; None when the base has none or there is no base."""
    return _git(repo, "show", f"{base}:{COUNTS_FILE}") if base else None


def read_text(path: Path) -> str:
    """The file's text; a byte order mark (PowerShell's Out-File writes one) is not part of it."""
    return path.read_bytes().decode("utf-8-sig")


class Start(NamedTuple):
    """Where a change starts, figure by figure: the highest figure the file held at the base or in a commit since
    (``files``), the highest count a full gate recorded for the base's tree or a tree since (``counts``, what
    ``tools/items.py pass`` writes as its rise), and the base file's lowering lines."""

    files: dict[str, int]
    counts: dict[str, int]
    lowered: list[str]

    def top(self, name: str, figure: int) -> int:
        """The figure a lowering is read from: the higher of the two, or the file's own figure where neither has one."""
        return max(self.files.get(name, figure), self.counts.get(name, figure if name not in self.files else 0))


def recorded_counts(repo: Path, tree: str) -> dict[str, int]:
    """The counts a full gate kept for ``tree`` (``.gate/records``), empty when it kept none."""
    try:
        counts = json.loads((repo / ".gate" / "records" / f"{tree}.json").read_text(encoding="utf-8"))["levels"]["full"]["counts"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    return {name: int(value) for name, value in counts.items() if name in FIGURES and isinstance(value, int)} if isinstance(counts, dict) else {}


def start_of(repo: Path, base: str | None) -> Start | None:
    """The change's start (``Start``) read from the base, each commit since it and their trees' full records; None
    when the base holds no file."""
    before = base_text(repo, base)
    if before is None:
        return None
    files = dict(parse(before).values)
    counts: dict[str, int] = {}
    revisions = [base, *((_git(repo, "rev-list", "--reverse", f"{base}..HEAD") or "").split())]
    for revision in revisions:
        if revision != base:
            for name, value in parse(_git(repo, "show", f"{revision}:{COUNTS_FILE}") or "").values.items():
                files[name] = max(files.get(name, value), value)
        tree = (_git(repo, "rev-parse", f"{revision}^{{tree}}") or "").strip()
        for name, value in (recorded_counts(repo, tree) if tree else {}).items():
            counts[name] = max(counts.get(name, value), value)
    return Start(files, counts, parse(before).lowered)


def chain(top: int, lines: list[str], name: str) -> tuple[int, list[str]]:
    """Walk the added lowering lines of ``name`` in the file's order from ``top``: each line that starts where the last
    one ended (and says why) moves on. Returns the figure reached and the lines used."""
    reached, used = top, []
    for line in lines:
        got = read_lowered(line)
        if got and got[0] == name and got[1] == reached and len(got[3].split()) >= MIN_WHY_WORDS:
            reached, used = got[2], [*used, line]
    return reached, used


def check(repo: Path, base: str | None, measured: dict[str, int]) -> tuple[bool, list[str]]:
    """The measured counts against the file, and the file against where the change starts (``start_of``): (passed,
    the lines to print). A count under its figure fails; so does a figure or a count under the change's starting figure
    that no chain of lowering lines added since the base explains, a figure raised past both that figure and the
    count, a lowering line taken out, and the file removed."""
    path = repo / COUNTS_FILE
    start = start_of(repo, base)
    if not path.is_file():
        if start is None:
            return True, [f"counts: no {COUNTS_FILE} here or at the base: nothing compared"]
        return False, [f"counts: {COUNTS_FILE} is gone though the base holds it: the counts that only rise are not given up (item M-R11)"]
    now = parse(read_text(path))
    lines = [f"counts: {COUNTS_FILE} cannot be read at {p}" for p in now.problems]
    lines += [f"counts: {COUNTS_FILE} has no figure for {name}" for name in FIGURES if name not in now.values]
    added = now.lowered if start is None else [line for line in now.lowered if line not in start.lowered]
    if start is not None:
        lines += [f"counts: a lowering line was taken out of {COUNTS_FILE}: {line}" for line in start.lowered if line not in now.lowered]
    explained: set[str] = set()
    for name in FIGURES:
        figure, count = now.values.get(name), measured.get(name)
        if figure is None or count is None:
            continue
        top = start.top(name, figure) if start is not None else figure
        if count < figure:
            if start is not None and figure > top:
                lines.append(
                    f"counts: the figure for {name} was raised from {start.files.get(name, top)} to {figure} by hand, past the {count} measured: "
                    "a figure is raised only by tools/items.py pass, from the full gate's count"
                )
            else:
                lines.append(
                    f"counts: {name} fell to {count} under its figure {figure}: a commit may lower the figure only with a line saying "
                    f"why ({LOWER_HINT.format(name=name)})"
                )
            continue
        if start is None or (count >= top and figure >= start.files.get(name, figure)):
            continue
        reached, used = chain(top, added, name)
        if reached == figure:
            explained.update(used)
        elif figure < start.files.get(name, figure):
            lines.append(
                f"counts: the figure for {name} was lowered from {reached} to {figure} with no line saying why: add "
                f'"lowered {name} from {reached} to {figure}: <why, in at least {MIN_WHY_WORDS} words>" ({LOWER_HINT.format(name=name)})'
            )
        else:
            lines.append(
                f"counts: {name} fell to {count} under {top}, the count a full gate measured on the base's tree or since: a commit may "
                f"lower it only with a line saying why ({LOWER_HINT.format(name=name)})"
            )
    lines += [f"counts: a new lowering line names no fall of its figure in this change: {line}" for line in added if line not in explained]
    ok = not lines
    shown = ", ".join(f"{name} {measured.get(name, '?')}/{now.values.get(name, '?')}" for name in FIGURES)
    rose = [name for name in FIGURES if name in now.values and measured.get(name, 0) > now.values[name]]
    lines.append(
        f"counts: {'passed' if ok else 'FAILED'} (measured/figure: {shown})" + (f"; risen, written at the item's pass: {', '.join(rose)}" if rose else "")
    )
    return ok, lines


def _rewrite(path: Path, edit) -> list[str]:
    """Each line of the file through ``edit(line) -> line``, its own line end and a byte order mark kept as written;
    the file is written only when a line changed."""
    raw = path.read_bytes().decode("utf-8")
    out = []
    for line in raw.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        out.append(edit(body) + line[len(body) :])
    if "".join(out) != raw:
        path.write_bytes("".join(out).encode("utf-8"))
    return out


def rise(repo: Path, measured: dict[str, int]) -> list[str]:
    """Each figure the measured counts rose past, written up to them (``tools/items.py pass``, from the full gate's
    record of HEAD's tree); a figure is never lowered here. Returns what rose, as "ui 782 to 790"."""
    path = repo / COUNTS_FILE
    if not path.is_file():
        return []
    rose: list[str] = []

    def edit(body: str) -> str:
        m = _FIGURE.match(body.strip().lstrip("\ufeff"))
        if m and m.group("name") in FIGURES and measured.get(m.group("name"), -1) > int(m.group("value")):
            name = m.group("name")
            rose.append(f"{name} {m.group('value')} to {measured[name]}")
            return body.replace(m.group(0), f"{name} {measured[name]}")
        return body

    _rewrite(path, edit)
    return rose


def lower(repo: Path, name: str, why: str, measured: dict[str, int], base: str | None = None) -> str:
    """The figure set to the measured count with its line, for a commit that removes tests or goldens on purpose. The
    line runs from where the change's lowering lines reach (``start_of`` and ``chain``: the starting figure, the full
    gate's count or a pass's rise included), so the gate takes it."""
    if name not in FIGURES:
        raise CountError(f"{name} is not one of the figures ({', '.join(FIGURES)})")
    if len(why.split()) < MIN_WHY_WORDS:
        raise CountError(f"the reason must say why, in at least {MIN_WHY_WORDS} words")
    path = repo / COUNTS_FILE
    figures = parse(read_text(path))
    figure, count = figures.values.get(name), measured[name]
    if figure is None:
        raise CountError(f"{COUNTS_FILE} has no figure for {name}")
    start = start_of(repo, base)
    top = start.top(name, figure) if start is not None else figure
    added = figures.lowered if start is None else [line for line in figures.lowered if line not in start.lowered]
    reached, _used = chain(top, added, name)
    if count >= reached:
        raise CountError(f"{name} did not fall: {count} measured, and the change starts from {reached}")
    line = f"lowered {name} from {reached} to {count}: {' '.join(why.split())}"
    out = _rewrite(path, lambda body: f"{name} {count}" if (m := _FIGURE.match(body.strip().lstrip("\ufeff"))) and m.group("name") == name else body)
    ending = "\r\n" if any(item.endswith("\r\n") for item in out) else "\n"
    tail = "" if not out or out[-1].endswith(("\n", "\r")) else ending
    path.write_bytes(("".join(out) + tail + line + ending).encode("utf-8"))
    return line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate_counts.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")
    c = sub.add_parser("check", help="the measured counts against the file")
    c.add_argument("--base", help="the revision the change starts from (default: gate.py's, the branch's last pushed commit)")
    low = sub.add_parser("lower", help="a figure set to the measured count, with its line saying why")
    low.add_argument("figure", choices=FIGURES)
    low.add_argument("--why", required=True)
    args = parser.parse_args(argv)
    try:
        measured = measure(REPO)
        if args.command == "lower":
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from gate import base_of

            print(f"written: {lower(REPO, args.figure, args.why, measured, base_of(REPO))}")
            return 0
        base = getattr(args, "base", None)
        if base is None:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from gate import base_of

            base = base_of(REPO)
        ok, lines = check(REPO, base, measured)
        print("\n".join(lines))
        return 0 if ok else 1
    except CountError as exc:
        print(f"gate_counts.py: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
