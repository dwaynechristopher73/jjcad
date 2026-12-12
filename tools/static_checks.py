"""The static checks (chunk 6 item B9, ``docs/specs/phase-2-chunk-6.md``): ruff, import-linter's layers contract and
pyright on ``jjcad/core``, with a baseline so the findings the code already has do not block and new ones do. Since
Phase 2.5 item E18 import-linter holds a second contract, the kernel boundary (OCP is imported only under
``jjcad/kernel``, decision 234); "the contract" below is both, and ``tests/unit/test_kernel_boundary.py`` counts what
import-linter cannot.

    python tools/static_checks.py check [--base REV]   every check, for a code change's ``tools/gate.py quick``: a
                                                      fail-first stub's marker left under jjcad, tools or tests
                                                      (check S1, item M-R34), ruff's lint on jjcad, tools and tests
                                                      and its format check on the Python files added since REV
                                                      (default HEAD~1), the contract, pyright; exit 1 on a new
                                                      finding
    python tools/static_checks.py check --format-only  the format check alone, for the headless CI job, whose pytest
                                                      step runs the other three (tests/unit/test_static_checks.py)
    python tools/static_checks.py hook                the PostToolUse hook (exec form, ``.claude/settings.json``):
                                                      reads the hook's JSON on stdin, runs ruff on the edited
                                                      Python file and the contract, and reports a new finding to
                                                      Claude as ``hookSpecificOutput.additionalContext``; always
                                                      exit 0, so it reports and never blocks
    python tools/static_checks.py baseline            rewrites ``tools/static_baseline.json`` from today's findings
                                                      (after a fix lowers them, or with Dwayne's word for a new one)

The baseline counts findings, not lines: ruff's by file and rule, pyright's by file, rule and message, so an edit
that moves a finding to another line does not count as new; a count above the baseline's is new. The format check
takes only added files, since formatting an existing file rewrites lines the change never touched (S26, decision 121).
The SPEC's other import rule, third-party plugins through ``jjcad.api`` only, is checked when a plugin loads, with the
Phase 2.5 plugin refactor (decision 122): there is no third-party plugin in the repository to check here. The tools
are pinned in ``pyproject.toml``'s ``dev`` extra and configured there (``[tool.ruff]``, ``[tool.importlinter]``,
``[tool.pyright]``).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import sysconfig
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BASELINE = REPO / "tools" / "static_baseline.json"
SCRIPTS = Path(sysconfig.get_path("scripts"))  # the running interpreter's console scripts: the .venv's here, the runner's Scripts in CI
LINT_PATHS = ["jjcad", "tools", "tests"]
# the fail-first stub's marker (CLAUDE.md's Tests rule, M1), built in two parts so the rules' own `git grep -n --untracked`
# for it finds nothing in this file (item M-R34, check S1)
MARKER = "ST" + "UB"


def _tool(name: str) -> str:
    """A tool's console script from the running interpreter's scripts folder, else its name on PATH."""
    exe = SCRIPTS / f"{name}.exe"
    return str(exe) if exe.is_file() else name


def _run(args: list[str], repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _rel(path: str, repo: Path = REPO) -> str:
    p = Path(path)
    try:
        return (p if not p.is_absolute() else p.resolve().relative_to(repo.resolve())).as_posix()
    except ValueError:
        return p.as_posix()


# ---------------------------------------------------------------------------- the three tools
def ruff_findings(paths: list[str], repo: Path = REPO) -> Counter:
    """ruff's lint findings counted by (file, rule)."""
    proc = _run([_tool("ruff"), "check", "--output-format", "json", "--no-cache", *paths], repo)
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"ruff could not run: {proc.stderr.strip() or proc.stdout.strip()}")
    return Counter(f"{_rel(f['filename'], repo)}|{f['code']}" for f in json.loads(proc.stdout or "[]"))


def pyright_findings(repo: Path = REPO) -> Counter:
    """pyright's errors and warnings on ``[tool.pyright]``'s include, counted by (file, rule, message); imports resolved
    through the interpreter running this check, the same one on this PC and on the runner. A run that analysed no file
    (an include that names nothing, a moved folder) is an error, never a clean result: pyright itself exits 0 then."""
    proc = _run([_tool("pyright"), "--outputjson", "--pythonpath", sys.executable], repo)
    try:
        report = json.loads(proc.stdout)
    except ValueError:
        raise RuntimeError(f"pyright could not run: {proc.stderr.strip() or proc.stdout.strip()[:300]}") from None
    if not report.get("summary", {}).get("filesAnalyzed"):
        raise RuntimeError("pyright analysed no file: check [tool.pyright]'s include in pyproject.toml")
    return Counter(
        f"{_rel(d['file'], repo)}|{d.get('rule', '')}|{d['message'].splitlines()[0]}"
        for d in report.get("generalDiagnostics", [])
        if d.get("severity") in ("error", "warning")
    )


def contract(repo: Path = REPO) -> tuple[bool, str]:
    """import-linter's contracts (``[tool.importlinter]``): kept, and the broken contract's report when not."""
    proc = _run([_tool("lint-imports"), "--no-cache"], repo)
    text = proc.stdout + proc.stderr
    broken = text[text.find("Broken contracts") :] if "Broken contracts" in text else text[-1500:]
    return proc.returncode == 0, broken.strip()


def format_check(files: list[str], repo: Path = REPO) -> list[str]:
    """The files among ``files`` that ``ruff format`` would change: judged by each file's exit code (1), since ruff
    0.17 reports them as diagnostics whose text is not a stable interface."""
    changed = []
    for path in files:
        proc = _run([_tool("ruff"), "format", "--check", "--no-cache", path], repo)
        if proc.returncode == 1:
            changed.append(path)
        elif proc.returncode != 0:
            raise RuntimeError(f"ruff format could not check {path}: {proc.stderr.strip() or proc.stdout.strip()}")
    return changed


def stubs_left(repo: Path = REPO) -> list[str]:
    """Each ``<file>:<line>`` under jjcad, tools or tests that holds the stub marker: git's own view, the files it tracks
    and those it does not ignore, as the rules' ``git grep -n --untracked`` reads them (binary files left out). A grep
    that cannot run is an error, never an empty list that passes."""
    proc = _run(["git", "grep", "-n", "-I", "--untracked", "-e", MARKER, "--", *LINT_PATHS], repo)
    if proc.returncode == 1:  # git grep: nothing found
        return []
    if proc.returncode != 0:
        raise RuntimeError(f"the static checks could not look for a {MARKER} left behind: {proc.stderr.strip() or proc.stdout.strip()}")
    return [":".join(line.split(":", 2)[:2]) for line in proc.stdout.splitlines() if line.strip()]


def added_python_files(base: str, repo: Path = REPO) -> list[str]:
    """The Python files added since ``base``, committed or not (git's own view; untracked files count). A base git
    cannot read (a shallow checkout, a mistyped revision) is an error, never an empty list that passes."""
    found = []
    for args in (["git", "diff", "--name-only", "--diff-filter=A", base, "--", "*.py"], ["git", "ls-files", "--others", "--exclude-standard", "--", "*.py"]):
        proc = _run(args, repo)
        if proc.returncode != 0:
            raise RuntimeError(f"the static checks could not list the Python files added since {base}: {proc.stderr.strip() or proc.stdout.strip()}")
        found += proc.stdout.split()
    return sorted({p for p in found if (repo / p).is_file()})


# ---------------------------------------------------------------------------- the baseline
def load_baseline(path: Path = BASELINE) -> dict:
    if not path.is_file():
        return {"ruff": {}, "pyright": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def new_findings(found: Counter, baseline: dict) -> list[str]:
    """Each finding counted above the baseline's count, with how many more."""
    return [f"{key} (+{n - baseline.get(key, 0)})" for key, n in sorted(found.items()) if n > baseline.get(key, 0)]


def write_baseline(repo: Path = REPO, path: Path = BASELINE) -> dict:
    data = {"ruff": dict(sorted(ruff_findings(LINT_PATHS, repo).items())), "pyright": dict(sorted(pyright_findings(repo).items()))}
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return data


# ---------------------------------------------------------------------------- the commands
def check(base: str = "HEAD~1", repo: Path = REPO, baseline_path: Path = BASELINE, format_only: bool = False) -> int:
    """All four checks (``format_only``: the format check alone, for the headless CI job, whose pytest step already
    runs the other three through ``tests/unit/test_static_checks.py``); exit code 1 on any problem."""
    baseline = load_baseline(baseline_path)
    problems: list[str] = []
    added = added_python_files(base, repo)
    problems += [f"ruff format: an added file is not formatted: {path} (run `ruff format {path}`)" for path in format_check(added, repo)]
    lint: list[str] = []
    types: list[str] = []
    stubs: list[str] = []
    kept = True
    if not format_only:
        stubs = stubs_left(repo)
        problems += [
            f"{MARKER} left in `{place}`: restore the file from the copy kept before the stub (git cannot restore an untracked one), then gate again."
            for place in stubs
        ]
        lint = new_findings(ruff_findings(LINT_PATHS, repo), baseline.get("ruff", {}))
        problems += [f"ruff: a new finding: {item}" for item in lint]
        kept, report = contract(repo)
        if not kept:
            problems.append(f"import-linter: a contract is broken:\n{report}")
        types = new_findings(pyright_findings(repo), baseline.get("pyright", {}))
        problems += [f"pyright: a new finding in jjcad/core: {item}" for item in types]
    for line in problems:
        print(line)
    summary = (
        f"format {len(added)} added file(s) checked"
        if format_only
        else (
            f"{MARKER.lower()} {len(stubs)} left, ruff {len(lint)} new, format {len(added)} added file(s) checked, "
            f"contract {'kept' if kept else 'broken'}, pyright {len(types)} new"
        )
    )
    print(f"static checks: {'FAILED' if problems else 'passed'}: {summary}")
    return 1 if problems else 0


def hook(stdin: str, repo: Path = REPO, baseline_path: Path = BASELINE) -> str:
    """The PostToolUse hook's stdout: a JSON report of the edited file's new findings, or "" when there are none.
    Any error is reported the same way; nothing here raises or blocks."""
    target = "the edited file"
    try:
        payload = json.loads(stdin or "{}")
        tool_input = payload.get("tool_input") or {}
        target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not target.endswith(".py"):
            return ""
        path = Path(target) if Path(target).is_absolute() else repo / target
        if not path.resolve().is_relative_to(repo.resolve()) or not path.is_file():
            return ""  # a file outside the repository (a scratch script) is not the repository's to check
        rel = _rel(str(path), repo)
        notes = []
        baseline = {k: v for k, v in load_baseline(baseline_path).get("ruff", {}).items() if k.startswith(rel + "|")}
        notes += [f"ruff: a new finding: {item}" for item in new_findings(ruff_findings([rel], repo), baseline)]
        if rel.startswith("jjcad/"):
            kept, report = contract(repo)
            if not kept:
                notes.append(f"import-linter: a contract is broken:\n{report}")
    except Exception as exc:  # noqa: BLE001 - a reporting hook never fails the tool call
        notes = [f"the static-check hook could not run: {exc}"]
    if not notes:
        return ""
    text = f"Static checks on {target} (tools/static_checks.py, B9):\n" + "\n".join(notes)
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="ruff, the format check on added files, the contract, pyright")
    c.add_argument("--base", default="HEAD~1")
    c.add_argument("--format-only", action="store_true", help="the format check alone (the headless CI job's step)")
    sub.add_parser("hook", help="the PostToolUse hook: reads the hook JSON on stdin, always exits 0")
    sub.add_parser("baseline", help="rewrite tools/static_baseline.json from today's findings")
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.base, format_only=args.format_only)
    if args.command == "hook":
        try:
            out = hook(sys.stdin.read())
        except BaseException as exc:  # noqa: BLE001 - the hook reports and never blocks: exit 0 whatever happens
            out = json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"the static-check hook could not run: {exc!r}"}})
        if out:
            print(out)
        return 0
    data = write_baseline()
    print(f"baseline written: {BASELINE.relative_to(REPO)}: ruff {sum(data['ruff'].values())} findings, pyright {sum(data['pyright'].values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
