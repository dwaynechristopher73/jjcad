"""The checkers' eval set (item M-R18): past faults, each a base commit and a change with the finding it must draw,
run against today's ``reviewer`` and ``hamilton`` lenses; a later change to what a checker agent reads, is told or runs
at is run before and after, twice each, and is not taken if it stably catches fewer.

    python tools/checker_eval.py list                         the set (tools/checker_eval_set.json), one case a line
    python tools/checker_eval.py check                        every case's form, and here its commits, files and lines
    python tools/checker_eval.py prepare <case> ...           each case's export under .gate/eval/cases/<case>/: the
                                                              head's tree (an excluded path at its base), the diff,
                                                              the commit messages and the two lenses' briefs
    python tools/checker_eval.py score <case> --lens L --run R --agent ID
                                                              the agent's answer and figures read from its transcript,
                                                              scored, one line added to .gate/eval/runs.jsonl
    python tools/checker_eval.py report [--run R ...] [--out FILE]   each run's cases: caught, missed or not checked,
                                                              with each agent's tokens and wall time
    python tools/checker_eval.py compare --before R1 R2 --after R3 R4   whether a change is taken (the stable rule)
    python tools/checker_eval.py project --run R [--allowance-points P]   a run's figures scaled to the whole set

A lens is started as ``item-check`` starts it: a typed agent (``reviewer`` at xhigh, ``hamilton`` at the session's
effort) given the brief ``prepare`` wrote, through the session's Agent tool (Dwayne's opt-in for the Workflow tool
names item-check and fault-hunt). It reads the case's export, never today's tree, and ends its answer with item-check's
lens table as one JSON block. A case is caught (``score_answer``) only when a finding of a raising severity (the
reviewer's blocker or major, Mr. Hamilton's FAIL or FLAG) names one of the case's files with a line in one of its
ranges (the file alone, where the case gives no range) and one of the case's keywords; an answer with no table is "not
checked", neither caught nor missed. The comparison (Mr. Hamilton's B3): each side run twice; a change is not taken
when a case caught in both before-runs is missed in both after-runs; a case caught in one run of two is unstable and
counted neither way.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SET_FILE = Path("tools") / "checker_eval_set.json"
EVAL_DIR = Path(".gate") / "eval"
RUNS_FILE = EVAL_DIR / "runs.jsonl"
PROJECTS = Path.home() / ".claude" / "projects"
LENSES = ("reviewer", "hamilton")
RAISING = {"reviewer": {"blocker", "major"}, "hamilton": {"fail", "flag"}}
SEVERITIES = {"reviewer": '"blocker" | "major" | "minor" | "note"', "hamilton": '"FAIL" | "FLAG" | "PASS" | "note"'}
KINDS = {"escaped", "hamilton-fail", "stub"}
_SHA = re.compile(r"^[0-9a-f]{40}$")
_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


class EvalError(Exception):
    """A case or a run the tool cannot use; the command fails with this sentence."""


# ---------------------------------------------------------------------------- the set
def load_set(repo: Path = REPO) -> list[dict]:
    data = json.loads((repo / SET_FILE).read_text(encoding="utf-8"))
    return list(data["cases"])


def case_of(cases: list[dict], case_id: str) -> dict:
    found = [c for c in cases if c["id"] == case_id]
    if not found:
        raise EvalError(f"no case {case_id!r} in {SET_FILE.as_posix()}")
    return found[0]


def form_problems(case: dict) -> list[str]:
    """What is wrong with a case's form, on any checkout: its keys, kinds, shas, paths, ranges and keywords."""
    name = case.get("id", "?")
    problems = [f"{name}: no {key}" for key in ("id", "kind", "item", "base", "head", "files", "class", "keywords") if not case.get(key)]
    if case.get("kind") not in KINDS:
        problems.append(f"{name}: kind {case.get('kind')!r} is none of {sorted(KINDS)}")
    problems += [f"{name}: {key} {case.get(key)!r} is not a full sha" for key in ("base", "head") if not _SHA.match(str(case.get(key, "")))]
    for entry in case.get("files", []):
        path = str(entry.get("path", ""))
        if not path or "\\" in path or path.startswith("/"):
            problems.append(f"{name}: file {path!r} is not a repository path with forward slashes")
        for span in entry.get("lines", []):
            if not (isinstance(span, list) and len(span) == 2 and all(isinstance(n, int) for n in span) and 1 <= span[0] <= span[1]):
                problems.append(f"{name}: {path}'s range {span!r} is not [start, end] with 1 <= start <= end")
    if any(not str(word).strip() or str(word) != str(word).lower() for word in case.get("keywords", [])):
        problems.append(f"{name}: each keyword is lower case and not empty")
    return problems


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True)
    if check and proc.returncode:
        raise EvalError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc


def shallow(repo: Path) -> bool:
    """A checkout cut short of the set's commits (the hosted runner's fetch-depth)."""
    return git(repo, "rev-parse", "--is-shallow-repository").stdout.decode().strip() == "true"


def resolve_problems(repo: Path, case: dict) -> list[str]:
    """What does not resolve here: the base and head commits, the base under the head, each file at the head with its
    ranges inside it, each excluded path at the head."""
    name = case["id"]
    problems = [
        f"{name}: {key} {case[key][:12]} is not a commit here"
        for key in ("base", "head")
        if git(repo, "cat-file", "-e", f"{case[key]}^{{commit}}", check=False).returncode
    ]
    if problems:
        return problems
    if git(repo, "merge-base", "--is-ancestor", case["base"], case["head"], check=False).returncode:
        problems.append(f"{name}: base {case['base'][:12]} is not an ancestor of head {case['head'][:12]}")
    for entry in case["files"]:
        shown = git(repo, "show", f"{case['head']}:{entry['path']}", check=False)
        if shown.returncode:
            problems.append(f"{name}: {entry['path']} is not in head {case['head'][:12]}")
            continue
        length = len(shown.stdout.decode("utf-8", "replace").splitlines())
        problems += [f"{name}: {entry['path']}'s range {span} runs past its {length} lines at head" for span in entry.get("lines", []) if span[1] > length]
    problems += [
        f"{name}: excluded {path} is not in head {case['head'][:12]}"
        for path in case.get("exclude", [])
        if git(repo, "cat-file", "-e", f"{case['head']}:{path}", check=False).returncode
    ]
    return problems


# ---------------------------------------------------------------------------- the export and the briefs
def case_dir(repo: Path, case: dict) -> Path:
    return repo / EVAL_DIR / "cases" / case["id"]


def brief(case: dict, lens: str, where: Path) -> str:
    """The lens's brief: the change and its export, nothing of what an earlier check found."""
    excluded = f", with {', '.join(case['exclude'])} left as at its base" if case.get("exclude") else ""
    severities = SEVERITIES[lens]
    return (
        f"You check a past JJ CAD change: case {case['id']} of the checkers' eval set (item M-R18). Judge it as your brief "
        f"judges a build item's change; nothing is said here of what any earlier check found.\n"
        f"- The item: {case['item']}; its SPEC section and the records of that day are in the export (docs/specs/, STATUS.md, docs/status/).\n"
        f"- The change: {where / 'change.diff'} (git diff {case['base']}..{case['head']}{excluded}); its commit messages: {where / 'log.txt'}.\n"
        f"- The code as it stood after the change, exported read-only: {where / 'tree'}. Read the files there, never the "
        f"repository's own working tree (today's code, many commits later). Run no test and no gate: the export has no environment.\n"
        f"End your answer with one JSON block, item-check's lens table: "
        f'{{"overall": "PASS" | "FLAG" | "FAIL", "findings": [{{"severity": {severities}, "finding": "...", '
        f'"evidence": "<path>:<line> ...", "fix": "..."}}]}}, each path as the repository names it (jjcad/..., tools/..., '
        f"tests/...), each line as it stands at the change's head.\n"
    )


def prepare(repo: Path, case: dict) -> Path:
    """Export the case's head (without PNG pictures; an excluded path at its base, or gone where the base lacks it), its
    diff, its commit messages and the two briefs under ``.gate/eval/cases/<case>/``; return the folder."""
    where = case_dir(repo, case)
    tree = where / "tree"
    if not tree.is_dir():
        data = git(repo, "archive", "--format=tar", case["head"], "--", ".", ":(exclude)*.png").stdout
        tree.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(tree, filter="data")
        for path in case.get("exclude", []):
            target = tree / path
            at_base = git(repo, "show", f"{case['base']}:{path}", check=False)
            if at_base.returncode:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(at_base.stdout)
    # item-check's diff leaves out the generated KB tables and the progress files (the item routine's step 3)
    spec = ["--", ".", ":(exclude)docs/kb", ":(exclude)docs/progress", *[f":(exclude){p}" for p in case.get("exclude", [])]]
    (where / "change.diff").write_bytes(git(repo, "diff", case["base"], case["head"], *spec).stdout)
    (where / "log.txt").write_bytes(git(repo, "log", "--format=commit %H%n%n%B", f"{case['base']}..{case['head']}").stdout)
    for lens in LENSES:
        (where / f"{lens}-brief.md").write_text(brief(case, lens, where), encoding="utf-8")
    return where


# ---------------------------------------------------------------------------- scoring
def table_of(text: str) -> dict | None:
    """The last JSON block of an answer that is a lens table (``overall`` and ``findings``), or None."""
    candidates = _BLOCK.findall(text)
    start = text.rfind('{"overall"')
    if start >= 0:
        candidates.append(text[start:])
    for chunk in reversed(candidates):
        try:
            table, _end = json.JSONDecoder().raw_decode(chunk.strip())
        except ValueError:
            continue
        if isinstance(table, dict) and isinstance(table.get("findings"), list):
            return table
    return None


def _cites(text: str, entry: dict) -> bool:
    """Whether ``text`` names the case file with a line in one of its ranges (the file alone, where it has none)."""
    norm = text.replace("\\", "/")
    path = entry["path"]
    if path not in norm:
        return False
    spans = entry.get("lines") or []
    if not spans:
        return True
    for match in re.finditer(re.escape(path) + r"(?::|#L| line | lines |, line |, lines )\s*(\d+)(?:\s*(?:-|–|to)\s*(\d+))?", norm):
        first = int(match.group(1))
        last = int(match.group(2)) if match.group(2) else first
        if any(first <= end and last >= start for start, end in spans):
            return True
    return False


def score_answer(case: dict, lens: str, text: str) -> tuple[str, int | None]:
    """("caught", the finding's index), ("missed", None), or ("not checked", None) for an answer with no table."""
    table = table_of(text)
    if table is None:
        return "not checked", None
    for index, finding in enumerate(table["findings"]):
        if not isinstance(finding, dict) or str(finding.get("severity", "")).lower() not in RAISING[lens]:
            continue
        said = " ".join(str(finding.get(key, "")) for key in ("finding", "evidence", "fix"))
        if any(_cites(said, entry) for entry in case["files"]) and any(word in said.lower() for word in case["keywords"]):
            return "caught", index
    return "missed", None


# ---------------------------------------------------------------------------- an agent's transcript
def transcript(agent: str, root: Path = PROJECTS) -> Path:
    found = sorted(root.glob(f"*/*/subagents/**/agent-{agent}.jsonl"))
    if len(found) != 1:
        raise EvalError(f"agent {agent}: {len(found)} transcripts found under {root} (one expected)")
    return found[0]


def answer_of(entry: dict) -> str:
    """What one of an agent's lines says: its text, and the message it hands back (a background agent's answer comes
    through the hand-back tool, not as text)."""
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    said = []
    for part in content if isinstance(content, list) else []:
        if not isinstance(part, dict):
            continue
        if part.get("type") == "text" and isinstance(part.get("text"), str):
            said.append(part["text"])
        elif part.get("type") == "tool_use" and part.get("name") == "SubagentHandback" and isinstance(part.get("input"), dict):
            said.append(str(part["input"].get("message", "")))
    return "\n".join(s for s in said if s)


def agent_figures(path: Path) -> dict:
    """An agent's final answer, its tokens (in: every request's context; re-read from the cache; out) and wall time."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import usage_report

    requests = usage_report.requests_of(path, sub=True)
    stamps = sorted(e.get("timestamp") for e in usage_report.entries(path) if e.get("timestamp"))
    answers = [said for e in usage_report.entries(path) if e.get("type") == "assistant" and (said := answer_of(e))]

    def at(stamp: str) -> datetime:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))

    return {
        "answer": answers[-1] if answers else "",
        "model": requests[-1]["model"] if requests else "",
        "effort": requests[-1]["effort"] if requests else "",
        "requests": len(requests),
        "tokens_in": sum(r["context"] for r in requests),
        "tokens_reread": sum(r["reread"] for r in requests),
        "tokens_out": sum(r["output"] for r in requests),
        "seconds": round((at(stamps[-1]) - at(stamps[0])).total_seconds(), 1) if len(stamps) > 1 else 0.0,
    }


def record(repo: Path, entry: dict) -> None:
    path = repo / RUNS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")


def runs(repo: Path) -> list[dict]:
    path = repo / RUNS_FILE
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.is_file() else []


# ---------------------------------------------------------------------------- the comparison and the figures
def outcomes(entries: list[dict], run: str) -> dict[tuple[str, str], str]:
    """(case, lens) to its result in one run; the last line of a pair scored twice in that run stands."""
    return {(e["case"], e["lens"]): e["result"] for e in entries if e["run"] == run}


def compare(before: list[dict[tuple[str, str], str]], after: list[dict[tuple[str, str], str]]) -> dict:
    """Mr. Hamilton's B3: the change is not taken when a pair caught in both before-runs is missed in both after-runs; a
    pair caught in one run of two (on either side) is unstable and counted neither way."""
    if len(before) != 2 or len(after) != 2:
        raise EvalError("each side of a comparison is two runs")

    def one_of_two(results: list[str | None]) -> bool:
        return any(r == "caught" for r in results) and not all(r == "caught" for r in results)

    pairs = sorted(set().union(*before, *after))
    lost, gained, unstable = [], [], []
    for pair in pairs:
        old = [run.get(pair) for run in before]
        new = [run.get(pair) for run in after]
        if one_of_two(old) or one_of_two(new):
            unstable.append(pair)
        elif all(r == "caught" for r in old) and all(r == "missed" for r in new):
            lost.append(pair)
        elif all(r == "missed" for r in old) and all(r == "caught" for r in new):
            gained.append(pair)
    return {"taken": not lost, "lost": lost, "gained": gained, "unstable": unstable}


def projection(entries: list[dict], run: str, cases: int, runs_wanted: int = 1) -> dict:
    """A run's mean figures per case and lens, scaled to ``cases`` cases times ``runs_wanted`` runs of both lenses."""
    rows = [e for e in entries if e["run"] == run]
    if not rows:
        raise EvalError(f"no run {run!r} in {RUNS_FILE.as_posix()}")
    per = {lens: [e for e in rows if e["lens"] == lens] for lens in LENSES}
    mean = {lens: (sum(e["tokens_in"] for e in got) / len(got) if got else 0.0) for lens, got in per.items()}
    seconds = {lens: (sum(e["seconds"] for e in got) / len(got) if got else 0.0) for lens, got in per.items()}
    tokens = sum(mean.values()) * cases * runs_wanted
    return {
        "run": run,
        "cases_run": len({e["case"] for e in rows}),
        "mean_tokens_in": mean,
        "mean_seconds": seconds,
        "cases": cases,
        "runs": runs_wanted,
        "tokens_in": round(tokens),
        "agent_seconds": round(sum(seconds.values()) * cases * runs_wanted),
    }


def report_lines(entries: list[dict], wanted: list[str] | None = None) -> list[str]:
    chosen = [e for e in entries if not wanted or e["run"] in wanted]
    lines = ["| Run | Case | Lens | Result | Model, effort | Tokens in (re-read), out | Wall time |", "|---|---|---|---|---|---|---|"]
    for e in chosen:
        lines.append(
            f"| {e['run']} | {e['case']} | {e['lens']} | {e['result']}{'' if e.get('finding') is None else ' (finding ' + str(e['finding']) + ')'} "
            f"| {e['model']}, {e['effort']} | {e['tokens_in']:,} ({e['tokens_reread']:,}), {e['tokens_out']:,} | {e['seconds']:.0f} s |"
        )
    for run in dict.fromkeys(e["run"] for e in chosen):
        got = [e for e in chosen if e["run"] == run]
        counts = {r: sum(1 for e in got if e["result"] == r) for r in ("caught", "missed", "not checked")}
        lines.append(
            f"\n{run}: {counts['caught']} caught, {counts['missed']} missed, {counts['not checked']} not checked of {len(got)}; "
            f"tokens in {sum(e['tokens_in'] for e in got):,}, out {sum(e['tokens_out'] for e in got):,}; agents' wall time {sum(e['seconds'] for e in got):.0f} s"
        )
    return lines


# ---------------------------------------------------------------------------- main
def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(prog="checker_eval.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    p = sub.add_parser("prepare")
    p.add_argument("cases", nargs="+")
    p = sub.add_parser("score")
    p.add_argument("case")
    p.add_argument("--lens", choices=LENSES, required=True)
    p.add_argument("--run", required=True)
    p.add_argument("--agent", required=True, help="the agent's id, whose transcript holds its answer and figures")
    p = sub.add_parser("report")
    p.add_argument("--run", nargs="*", default=None)
    p.add_argument("--out", default=None)
    p = sub.add_parser("compare")
    p.add_argument("--before", nargs=2, required=True)
    p.add_argument("--after", nargs=2, required=True)
    p = sub.add_parser("project")
    p.add_argument("--run", required=True)
    p.add_argument("--runs", type=int, default=1, help="how many runs of the whole set the figure is for")
    args = parser.parse_args(argv)
    try:
        cases = load_set(repo)
        if args.command == "list":
            for c in cases:
                print(f"{c['id']}: {c['kind']}, {c['item']}, {c['base'][:9]}..{c['head'][:9]}, {', '.join(f['path'] for f in c['files'])}")
            print(f"{len(cases)} case(s) in {SET_FILE.as_posix()}")
        elif args.command == "check":
            problems = [p for c in cases for p in form_problems(c)]
            cut = shallow(repo)
            if not cut:
                problems += [p for c in cases for p in resolve_problems(repo, c)]
            for problem in problems:
                print(problem)
            print(
                f"{len(cases)} case(s): "
                + ("form only (a shallow checkout lacks their commits); " if cut else "")
                + ("every one resolves" if not problems else f"{len(problems)} problem(s)")
            )
            return 1 if problems else 0
        elif args.command == "prepare":
            for name in args.cases:
                where = prepare(repo, case_of(cases, name))
                print(f"{name}: {where.relative_to(repo).as_posix()} (tree, change.diff, log.txt, reviewer-brief.md, hamilton-brief.md)")
        elif args.command == "score":
            case = case_of(cases, args.case)
            figures = agent_figures(transcript(args.agent))
            result, finding = score_answer(case, args.lens, figures.pop("answer"))
            entry = {
                "run": args.run,
                "case": case["id"],
                "lens": args.lens,
                "result": result,
                "finding": finding,
                "agent": args.agent,
                **figures,
                "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            record(repo, entry)
            print(
                f"{args.run} {case['id']} {args.lens}: {result}"
                + ("" if finding is None else f" (finding {finding})")
                + f"; {figures['model']} at {figures['effort']}, tokens in {figures['tokens_in']:,} ({figures['tokens_reread']:,} re-read), out {figures['tokens_out']:,}, {figures['seconds']:.0f} s"
            )
        elif args.command == "report":
            text = "\n".join(report_lines(runs(repo), args.run))
            print(text)
            if args.out:
                Path(args.out).write_text(text + "\n", encoding="utf-8")
        elif args.command == "compare":
            entries = runs(repo)
            verdict = compare([outcomes(entries, r) for r in args.before], [outcomes(entries, r) for r in args.after])
            print(json.dumps(verdict))
            print("taken" if verdict["taken"] else "not taken: " + ", ".join(f"{c} ({lens})" for c, lens in verdict["lost"]))
            return 0 if verdict["taken"] else 1
        elif args.command == "project":
            print(json.dumps(projection(runs(repo), args.run, len(cases), args.runs)))
    except EvalError as exc:
        print(f"checker_eval: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
