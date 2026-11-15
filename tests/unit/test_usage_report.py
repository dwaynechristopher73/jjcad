"""The usage report (Phase 2.5 method item M-R5, decision 312), headless on a small transcript fixture
(``tests/data/usage_transcripts``, made-up figures in the shape Claude Code keeps on this PC): a session's requests,
peak context, cached re-reads and output by model and effort, its subagents' apart, in one line that names its source;
which transcript a name means; the tool writes nowhere but the repository's ``.gate/``; ``tools/verify_report.py`` wants
the line in a report's first lines."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

import usage_report  # noqa: E402
import verify_report  # noqa: E402

ROOT = REPO / "tests" / "data" / "usage_transcripts"
FOLDER = ROOT / "C--Users-x-Documents-jjcad"
ID = "0a1b2c3d-0000-4000-8000-00000000000"  # the fixture's five sessions end in 1 to 5
ONE, TWO = FOLDER / f"{ID}1.jsonl", FOLDER / f"{ID}2.jsonl"

LINE = (
    "Usage: session claude-fable-5-2 at high: 2 requests, peak context 2020 tokens, cached re-reads 3000 tokens, output 120 tokens; "
    "session claude-fable-5-2 at xhigh: 1 request, peak context 5105 tokens, cached re-reads 5000 tokens, output 30 tokens; "
    "subagents claude-haiku-5-5 at low (2 agents): 3 requests, peak context 604 tokens, cached re-reads 1000 tokens, output 22 tokens "
    f"(python tools/usage_report.py --session ZZ9; transcript {ONE})"
)


def run(capsys, *args: str, repo: Path | None = REPO) -> tuple[int, str, str]:
    code = usage_report.main(["--root", str(ROOT), *args], repo=repo)
    out = capsys.readouterr()
    return code, out.out, out.err


def test_a_sessions_line_gives_its_totals_exactly_by_model_and_effort_its_subagents_apart(capsys):
    code, out, err = run(capsys, "--session", "ZZ9")
    assert code == 0 and err == "", err
    # the session ran at high and then at xhigh: two parts; a message written in two lines counts once, with its last
    # line's output (50, not 5 + 50); the subagents' three requests (two in a subagent's file, one line marked
    # isSidechain in the session's own) are in no session part. A later session with no title, whose first message
    # names ZZ9, is not taken for it: the title kept beside a transcript comes first.
    assert out == LINE + "\n", f"the usage line differs:\n{out}\nexpected:\n{LINE}"
    assert verify_report.USAGE_LINE.match(LINE), "the line is not of the form verify_report.py looks for"


def test_a_session_with_no_title_file_is_named_by_its_first_message_and_says_it_had_no_subagent(capsys):
    code, out, _ = run(capsys, "--session", "ZZ8")
    assert code == 0
    assert out == (
        "Usage: session claude-fable-5-2 at an unstated effort: 1 request, peak context 777 tokens, cached re-reads 70 tokens, output 3 tokens; "
        f"no subagent (python tools/usage_report.py --session ZZ8; transcript {TWO})\n"
    ), out


def test_two_transcripts_of_one_name_are_refused_and_an_id_names_one(capsys):
    code, out, err = run(capsys, "--session", "ZZ7")
    assert code == 1 and out == "", "a session started twice has two transcripts of one title: the name alone is refused, never the later one taken"
    assert f"{ID}4" in err and f"{ID}5" in err and "2 transcripts are called ZZ7" in err and "by its id" in err, err
    code, out, _ = run(capsys, "--session", f"{ID}4")
    assert code == 0 and "peak context 61 tokens" in out and f"{ID}4.jsonl" in out, out
    code, out, err = run(capsys, "--session", "0a1b2c3d")
    assert code == 1 and out == "" and "5 transcripts are called 0a1b2c3d" in err, "the start of an id that five transcripts share is refused too"
    code, out, err = run(capsys, "--session", "0a")
    assert code == 1 and "No session called 0a" in err, "a short name is never read as the start of an id (C6 and BC1 are session names)"


def test_a_session_nobody_knows_and_a_folder_with_no_transcript_are_said_in_a_sentence(capsys, tmp_path):
    code, out, err = run(capsys, "--session", "QQ1")
    assert code == 1 and out == "" and "No session called QQ1 among 5 transcripts" in err, err
    code = usage_report.main(["--root", str(tmp_path), "--session", "ZZ9"], repo=REPO)
    err = capsys.readouterr().err
    assert code == 1 and "No transcript in a project folder holding 'jjcad'" in err, err
    code, _, err = run(capsys, "--project", "nothing", "--session", "ZZ9")
    assert code == 1 and "holding 'nothing'" in err, err


def test_the_table_lists_each_session_and_a_csv_is_written_inside_the_repositorys_gate_folder_only(capsys, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / ".gate").mkdir(parents=True)
    outside = tmp_path / "usage.csv"
    code, out, err = run(capsys, "--min-requests", "1", "--csv", str(outside), repo=repo)
    assert code == 1 and not outside.exists() and "outside" in err and "Nothing was written" in err, err
    inside = repo / ".gate" / "usage.csv"
    code, out, err = run(capsys, "--min-requests", "1", "--csv", str(inside), repo=repo)
    assert code == 0, err
    rows = [line for line in out.splitlines() if line.startswith("0a1b2c3d")]
    assert len(rows) == 5 and " ZZ9 " in rows[0] and "high/xhigh" in rows[0], out
    assert " ZZ8? " in rows[1] and " ZZ9? " in rows[2], "a name read from a first message, with no title kept, is shown with its doubt"
    assert rows[0].split()[-6:] == ["3", "5", "1", "0.0", "0", "3"], f"requests, peak k, at 25% k, re-read M, out k, sub req: {rows[0]}"
    written = inside.read_text(encoding="utf-8").splitlines()
    assert written[0].startswith("session,name,start,model,effort,requests,peak_tokens") and len(written) == 6
    assert written[1].split(",")[5:] == ["3", "5105", "1210", "8000", "150", "3"], written[1]
    # a gate folder not there yet is made (it is inside the repository); the folder the tool is run from is not the
    # repository, so a .gate of its own is outside
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    code, _, err = run(capsys, "--min-requests", "1", "--csv", str(fresh / ".gate" / "u.csv"), repo=fresh)
    assert code == 0 and (fresh / ".gate" / "u.csv").is_file(), err
    monkeypatch.chdir(repo)
    code, _, err = run(capsys, "--min-requests", "1", "--csv", ".gate/elsewhere.csv", repo=None)
    assert code == 1 and "Nothing was written" in err and not (repo / ".gate" / "elsewhere.csv").exists(), err
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == ["u.csv", "usage.csv"], "the tool wrote nothing but the CSVs it was asked for"
    code, out, _ = run(capsys, "--min-requests", "1", "--since", "2026-11-16")
    assert code == 0 and not [line for line in out.splitlines() if line.startswith("0a1b2c3d")], "--since leaves out the sessions that started before the day"


def test_verify_report_wants_the_usage_line_in_the_reports_first_lines():
    claim = "the usage line in the report's first lines (item M-R5)"
    report = "# Session ZZ9's report\n\nModel: Fable 5.2 (`claude-fable-5-2`) at effort high, as read.\n\n" + LINE + "\n\n## Setup\n\nNothing ran.\n"
    row = verify_report.usage_row(report)
    assert row.claim == claim and row.ok and "2 requests" in row.detail, row
    bare = report.replace(LINE + "\n\n", "")
    row = verify_report.usage_row(bare)
    assert not row.ok and "python tools/usage_report.py --session" in row.detail, "a report without the usage line fails, and the row says how to make the line"
    late = bare + "\n".join(f"line {n}" for n in range(1, 30)) + "\n" + LINE + "\n"
    assert not verify_report.usage_row(late).ok, "the line belongs in the report's first lines, not at its end"
    assert verify_report.usage_row(report.replace(LINE, "- " + LINE)).ok, "the line may be a list item"
    hand = report.replace(LINE, "Usage: about 400 requests on Fable")
    assert not verify_report.usage_row(hand).ok, "a line written by hand, with no figures and no source, is not the tool's line"


def test_claude_mds_hand_off_rule_asks_for_the_usage_line():
    rules = [line for line in (REPO / "CLAUDE.md").read_text(encoding="utf-8").splitlines() if line.startswith("- **The hand-off")]
    assert len(rules) == 1 and "python tools/usage_report.py --session" in rules[0], "CLAUDE.md's hand-off rule does not ask for the report's usage line"


def test_verify_checks_the_usage_line_when_asked_as_the_command_line_does(monkeypatch, tmp_path, capsys):
    def quiet(args):  # no git, no GitHub: only the report's own text is judged here
        return None

    claim = "the usage line in the report's first lines (item M-R5)"
    assert claim in [r.claim for r in verify_report.verify("# A report\n", runner=quiet, usage=True) if not r.ok]
    assert claim not in [r.claim for r in verify_report.verify("# A report\n\n" + LINE + "\n", runner=quiet, usage=True) if not r.ok]
    assert claim not in [r.claim for r in verify_report.verify("# A report\n", runner=quiet)], "asked for by the command line alone"
    report = tmp_path / "report.md"
    report.write_text("# A report\n", encoding="utf-8")
    asked = {}
    monkeypatch.setattr(verify_report, "verify", lambda text, **more: asked.update(more) or [])
    assert verify_report.main([str(report)]) == 0 and asked.get("usage") is True, "the command line asks for the usage line's check"
    capsys.readouterr()
