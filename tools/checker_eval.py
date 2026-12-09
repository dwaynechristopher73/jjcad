"""The checkers' eval set (item M-R18): past faults, each a base commit and a change with the finding it must draw,
run against today's ``reviewer`` and ``hamilton`` lenses; a later change to what a checker agent reads, is told or runs
at is run before and after, twice each, and is not taken if it stably catches fewer.

    python tools/checker_eval.py list                         the set (tools/checker_eval_set.json), one case a line
    python tools/checker_eval.py check                        every case's form, and here its commits, files and lines
    python tools/checker_eval.py prepare <case> ...           each case's export under .gate/eval/cases/<case>/: the
                                                              head's tree (an excluded path at its base), the diff,
                                                              the commit messages and the two lenses' briefs
    python tools/checker_eval.py score <case> --lens L --run R (--agent ID | --check FILE) [--again WHY]
                                                              the agent's answer and figures read from its transcript
                                                              (or the lens's rows of an item-check record of the case),
                                                              scored, one line added to .gate/eval/runs.jsonl; a pair
                                                              already scored in the run is refused without --again
    python tools/checker_eval.py report [--run R ...] [--out FILE]   each run's cases: caught, missed or not checked,
                                                              with each agent's tokens and wall time
    python tools/checker_eval.py compare --before R1 R2 --after R3 R4   whether a change is taken (the stable rule)
    python tools/checker_eval.py project --run R [R ...] [--lens L] [--cases C ...] [--runs N] [--spent R ...]
                                                              the scored runs' mean per case scaled to the cases and
                                                              runs left (the whole set, one run, both lenses where not
                                                              given), plus the tokens the spent runs took (M-R19)

A lens is started as ``item-check`` starts it: a typed agent (``reviewer`` and ``hamilton`` at xhigh, their files'
effort since item M-R19) given the brief ``prepare`` wrote, through the session's Agent tool; or the case is run through item-check
itself and its record scored (``--check``), which is how a change to what item-check tells or runs is measured. The
brief names the case by an opaque label, gives no sha and no excluded path, and keeps the lens to the case's export
(the repository holds the set's answers and the fixes). It ends its answer with item-check's lens table as one JSON
block. A case is caught (``score_table``) only when a finding of a raising severity (the reviewer's blocker or major,
Mr. Hamilton's FAIL or FLAG) names one of the case's files with a line in one of its ranges (the file alone, where the
case gives no range) and one of the case's keywords as a word; an answer with no table is "not checked", neither caught
nor missed. Each line records the digest of the lens's agent file as it read at the scoring. The comparison (Mr.
Hamilton's B3): each side run twice; a change is not taken when a case caught in both before-runs is missed in both
after-runs; a case caught in one run of two is unstable and counted neither way; a case caught twice before that an
after-run did not score, or scored "not checked", leaves the comparison not judged.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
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
_NUMBERS = r"(\d+(?:\s*(?:-|–|to)\s*\d+)?(?:\s*(?:,|and)\s*\d+(?:\s*(?:-|–|to)\s*\d+)?)*)"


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
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(case.get("id", ""))):
        problems.append(f"{name}: an id is lower-case letters, digits and hyphens")
    for path in [*case.get("exclude", []), *(str(e.get("path", "")) for e in case.get("files", []))]:
        if ".." in str(path).split("/"):
            problems.append(f"{name}: {path!r} reaches outside the tree")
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
def label(case: dict) -> str:
    """A case's name as a lens sees it: nothing of its kind, its id or its commits (item-check round 1 rows 2 and 4)."""
    return "change-" + hashlib.sha256(case["id"].encode("utf-8")).hexdigest()[:8]


def case_dir(repo: Path, case: dict) -> Path:
    return repo / EVAL_DIR / "cases" / label(case)


def brief(case: dict, lens: str, where: Path) -> str:
    """The lens's brief: the change and its export, under the case's label, with no sha, no excluded path and nothing of
    what an earlier check found; the lens reads and searches the export alone (the repository holds later code, the
    set's answers and the fixes)."""
    severities = SEVERITIES[lens]
    return (
        f"You check a past JJ CAD change ({label(case)}). Judge it as your brief judges a build item's change.\n"
        f"- The item: {case['item']}; its SPEC section and the records of that day are in the export (docs/specs/, STATUS.md, docs/status/).\n"
        f"- The change: {where / 'change.diff'}; its commit messages: {where / 'log.txt'}.\n"
        f"- The code as it stood after the change, exported read-only: {where / 'tree'}. Read and search only under {where}: "
        f"run no git command and read nothing else in the repository, which holds later code and later records. Run no test "
        f"and no gate: the export has no environment.\n"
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
    done = where / "export.done"  # written last: an export cut off part way, or of another head or exclusion, is made again
    made = f"{case['base']} {case['head']} {' '.join(case.get('exclude', []))}"
    if not (tree.is_dir() and done.is_file() and done.read_text(encoding="utf-8") == made):
        done.unlink(missing_ok=True)
        if tree.exists():
            shutil.rmtree(tree)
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
        done.write_text(made, encoding="utf-8")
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
    # every line or range listed after the path: "path:843", "path:843-866, 901", "path (lines 843-866)", "path, line 9"
    for match in re.finditer(re.escape(path) + r"(?::|#L|\s*\(?\s*lines?\s+|,\s*lines?\s+)\s*" + _NUMBERS, norm):
        for part in re.split(r"\s*(?:,|and)\s*", match.group(1)):
            ends = [int(n) for n in re.findall(r"\d+", part)]
            first, last = ends[0], ends[-1]
            if any(first <= end and last >= start for start, end in spans):
                return True
    return False


def _names(text: str, word: str) -> bool:
    """Whether ``text`` holds ``word`` as a word or a phrase of words, never inside another ('tie' is not in 'entities')."""
    return re.search(r"(?<![a-z0-9_])" + re.escape(word) + r"(?![a-z0-9_])", text.lower()) is not None


def score_table(case: dict, lens: str, table: dict | None) -> tuple[str, int | None]:
    """("caught", the finding's index), ("missed", None), or ("not checked", None) where there is no table."""
    if table is None:
        return "not checked", None
    for index, finding in enumerate(table["findings"]):
        if not isinstance(finding, dict) or str(finding.get("severity", "")).lower() not in RAISING[lens]:
            continue
        said = " ".join(str(finding.get(key, "")) for key in ("finding", "evidence", "fix"))
        if any(_cites(said, entry) for entry in case["files"]) and any(_names(said, word) for word in case["keywords"]):
            return "caught", index
    return "missed", None


def score_answer(case: dict, lens: str, text: str) -> tuple[str, int | None]:
    """An agent's answer scored by the table it ends with."""
    return score_table(case, lens, table_of(text))


def check_table(record: dict, lens: str) -> dict | None:
    """One lens's table from an item-check record (``.gate/review/<id>-check.json``), the rows a verifier dropped left
    out; None when the lens was not checked."""
    rows = [r for r in record.get("rows", []) if r.get("lens") == lens]
    if not rows or all(str(r.get("severity", "")).lower() == "not checked" for r in rows):
        return None
    return {"overall": "", "findings": [r for r in rows if not r.get("dropped")]}


def definition(repo: Path, lens: str) -> str:
    """The digest of the lens's agent file as it reads now (during a hold, the base's)."""
    path = repo / ".claude" / "agents" / f"{lens}.md"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.is_file() else ""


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
    pair caught in one run of two (on either side) is unstable and counted neither way. A pair caught in both
    before-runs that an after-run did not score, or scored "not checked", is incomplete: the comparison is not judged
    (so not taken) until that pair is scored (item-check round 1, the reviewer's row 1 and Mr. Hamilton's row 5)."""
    if len(before) != 2 or len(after) != 2:
        raise EvalError("each side of a comparison is two runs")

    def one_of_two(results: list[str | None]) -> bool:
        return any(r == "caught" for r in results) and not all(r == "caught" for r in results)

    pairs = sorted(set().union(*before, *after))
    lost, gained, unstable, incomplete = [], [], [], []
    for pair in pairs:
        old = [run.get(pair) for run in before]
        new = [run.get(pair) for run in after]
        if all(r == "caught" for r in old) and any(r not in ("caught", "missed") for r in new):
            incomplete.append(pair)
        elif one_of_two(old) or one_of_two(new):
            unstable.append(pair)
        elif all(r == "caught" for r in old) and all(r == "missed" for r in new):
            lost.append(pair)
        elif all(r == "missed" for r in old) and all(r == "caught" for r in new):
            gained.append(pair)
    return {"judged": not incomplete, "taken": not lost and not incomplete, "lost": lost, "gained": gained, "unstable": unstable, "incomplete": incomplete}


def side(entries: list[dict], names: list[str]) -> list[dict[tuple[str, str], str]]:
    """One side's runs as outcomes, refused where a run has no line (a mistyped id) or is named twice, or where one lens
    was scored under two definitions of its agent file."""
    if len(set(names)) != len(names):
        raise EvalError(f"run {names[0]!r} is named twice on one side: each side is two runs")
    for name in names:
        if not any(e["run"] == name for e in entries):
            raise EvalError(f"run {name!r} has no line in {RUNS_FILE.as_posix()}")
    for lens in LENSES:
        seen = {e.get("definition", "") for e in entries if e["run"] in names and e["lens"] == lens}
        if len(seen) > 1:
            raise EvalError(f"one side's {lens} runs read {len(seen)} versions of its agent file: {', '.join(sorted(seen))}")
    return [outcomes(entries, name) for name in names]


def projection(
    entries: list[dict], run: str | list[str], cases: int, runs_wanted: int = 1, lenses: tuple[str, ...] = LENSES, spent: list[str] | None = None
) -> dict:
    """The mean figures per case and lens of the scored run(s), scaled to ``cases`` cases times ``runs_wanted`` runs of
    ``lenses``; ``spent`` names the runs already made, whose tokens of those lenses are added (decision 557 (c): the
    scored runs' mean per case x the cases left x the runs left, plus the tokens spent)."""
    names = [run] if isinstance(run, str) else list(run)
    for name in [*names, *(spent or [])]:
        if not any(e["run"] == name for e in entries):
            raise EvalError(f"no run {name!r} in {RUNS_FILE.as_posix()}")
    # a pair scored again in a run (--again) counts once, its last line standing, as in outcomes()
    entries = list({(e["run"], e["case"], e["lens"]): e for e in entries}.values())
    rows = [e for e in entries if e["run"] in names and e["lens"] in lenses]
    per = {lens: [e for e in rows if e["lens"] == lens] for lens in lenses}
    mean = {lens: (sum(e["tokens_in"] for e in got) / len(got) if got else 0.0) for lens, got in per.items()}
    seconds = {lens: (sum(e["seconds"] for e in got) / len(got) if got else 0.0) for lens, got in per.items()}
    tokens = round(sum(mean.values()) * cases * runs_wanted)
    used = sum(e["tokens_in"] for e in entries if e["run"] in (spent or []) and e["lens"] in lenses)
    return {
        "run": " ".join(names),
        "lenses": list(lenses),
        "cases_run": len({e["case"] for e in rows}),
        "mean_tokens_in": mean,
        "mean_seconds": seconds,
        "cases": cases,
        "runs": runs_wanted,
        "tokens_in": tokens,
        "agent_seconds": round(sum(seconds.values()) * cases * runs_wanted),
        "spent": used,
        "total": tokens + used,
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
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--agent", help="the agent's id, whose transcript holds its answer and figures")
    source.add_argument("--check", help="an item-check record (.gate/review/<id>-check.json) of the case, run as item-check itself")
    p.add_argument("--again", default=None, help="why a pair already scored in this run is scored again (kept beside the first line)")
    p = sub.add_parser("report")
    p.add_argument("--run", nargs="*", default=None)
    p.add_argument("--out", default=None)
    p = sub.add_parser("compare")
    p.add_argument("--before", nargs=2, required=True)
    p.add_argument("--after", nargs=2, required=True)
    p = sub.add_parser("project")
    p.add_argument("--run", nargs="+", required=True, help="the scored run(s) whose mean per case is scaled")
    p.add_argument("--runs", type=int, default=1, help="how many runs (left) the figure is for")
    p.add_argument("--lens", choices=LENSES, default=None, help="one lens only (both where not given)")
    p.add_argument("--cases", nargs="+", default=None, help="the cases (left) the figure is for, each one of the set's (the whole set where not given)")
    p.add_argument("--spent", nargs="+", default=None, help="the runs already made, whose tokens are added")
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
            if any((e["run"], e["case"], e["lens"]) == (args.run, case["id"], args.lens) for e in runs(repo)) and not args.again:
                raise EvalError(f"{case['id']} {args.lens} is already scored in run {args.run}: say why it is scored again with --again")
            if args.agent:
                figures = agent_figures(transcript(args.agent))
                result, finding = score_answer(case, args.lens, figures.pop("answer"))
            else:
                checked = json.loads(Path(args.check).read_text(encoding="utf-8"))
                result, finding = score_table(case, args.lens, check_table(checked, args.lens))
                spent = checked.get("tokens") if isinstance(checked.get("tokens"), dict) else {}
                # the item-check run's figures, halved between its two lenses' lines (its verifiers' share included)
                figures = {
                    "model": "",
                    "effort": checked.get("session_effort", ""),
                    "requests": 0,
                    "tokens_in": int(spent.get("input", 0)) // 2,  # item_check.py's keys
                    "tokens_reread": 0,
                    "tokens_out": int(spent.get("output", 0)) // 2,
                    "seconds": 0.0,
                }
            entry = {
                "run": args.run,
                "case": case["id"],
                "lens": args.lens,
                "result": result,
                "finding": finding,
                "agent": args.agent or f"item-check {args.check}",
                "definition": definition(repo, args.lens),
                **({"again": args.again} if args.again else {}),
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
            verdict = compare(side(entries, args.before), side(entries, args.after))
            print(json.dumps(verdict))
            if not verdict["judged"]:
                print("not judged: caught twice before, not scored or not checked after: " + ", ".join(f"{c} ({lens})" for c, lens in verdict["incomplete"]))
            else:
                print("taken" if verdict["taken"] else "not taken: " + ", ".join(f"{c} ({lens})" for c, lens in verdict["lost"]))
            return 0 if verdict["taken"] else 1
        elif args.command == "project":
            count = len({case_of(cases, name)["id"] for name in args.cases}) if args.cases else len(cases)
            lenses = (args.lens,) if args.lens else LENSES
            print(json.dumps(projection(runs(repo), args.run, count, args.runs, lenses, args.spent)))
    except EvalError as exc:
        print(f"checker_eval: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
