"""The usage report (Phase 2.5 method item M-R5, decision 312), headless on a small transcript fixture
(``tests/data/usage_transcripts``, made-up figures in the shape Claude Code keeps on this PC): a session's requests,
peak context, cached re-reads and output by model and effort, its subagents' apart, in one line that names its source;
which transcript a name means; the tool writes nowhere but the repository's ``.gate/``; ``tools/verify_report.py`` wants
the line in a report's first lines."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))

import usage_report  # noqa: E402
import verify_report  # noqa: E402

ROOT = REPO / "tests" / "data" / "usage_transcripts"
FOLDER = ROOT / "C--Users-x-Documents-jjcad"
ID = "0a1b2c3d-0000-4000-8000-00000000000"  # the fixture's five sessions end in 1 to 5
ONE, TWO = FOLDER / f"{ID}1.jsonl", FOLDER / f"{ID}2.jsonl"

LINE = (
    "Usage: session claude-fable-5-2 at high: 2 requests, peak context 2020 tokens, cached re-reads 3000 tokens, new input 230 tokens, output 120 tokens; "
    "session claude-fable-5-2 at xhigh: 1 request, peak context 5105 tokens, cached re-reads 5000 tokens, new input 105 tokens, output 30 tokens; "
    "subagents claude-haiku-5-5 at low (2 agents): 3 requests, peak context 604 tokens, cached re-reads 1000 tokens, new input 48 tokens, output 22 tokens "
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
        "Usage: session claude-fable-5-2 at an unstated effort: 1 request, peak context 777 tokens, cached re-reads 70 tokens, new input 707 tokens, output 3 tokens; "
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


# ---------------------------------------------------------------------------- item M-R16 (e) and (f)
def _said(at: str, text: str) -> str:
    return json.dumps({"type": "user", "timestamp": at, "message": {"role": "user", "content": text}})


def _asked(at: str, name: str, read: int, out: int, model: str = "claude-opus-5-5", sub: bool = False) -> str:
    usage = {"input_tokens": 10, "cache_read_input_tokens": read, "cache_creation_input_tokens": 5, "output_tokens": out}
    return json.dumps(
        {"type": "assistant", "timestamp": at, "requestId": f"req-{name}", "isSidechain": sub, "effort": "xhigh", "message": {"id": name, "model": model, "usage": usage}}
    )


def _local(at: str) -> str:
    """A UTC time as this machine's log.md writes it (local, to the minute), so the test reads alike in any time zone."""
    return datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")


def test_a_sessions_usage_is_split_by_its_items_windows(capsys, tmp_path):
    """Item M-R16 (f), Franklin's M3: the session's requests, its subagents' with them, split by each item's window as
    ``docs/progress/log.md``'s start and pass lines give it; a request outside every window is counted apart."""
    folder = tmp_path / "root" / "C--x-Documents-jjcad"
    sid = "0f0f0f0f-0000-4000-8000-000000000001"
    (folder / sid / "subagents").mkdir(parents=True)
    (folder / f"{sid}.jsonl").write_text(
        "\n".join(
            [
                _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ1."),
                _asked("2026-12-04T13:00:00Z", "a1", 100, 5),  # before any item: setup
                _asked("2026-12-04T13:30:00Z", "a2", 200, 7),
                _asked("2026-12-04T13:50:00Z", "a3", 300, 9),
                _asked("2026-12-04T15:10:00Z", "a4", 400, 11),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (folder / sid / "subagents" / "agent-s1.jsonl").write_text(_asked("2026-12-04T13:40:00Z", "s1", 1000, 13, "claude-haiku-5-5") + "\n", encoding="utf-8")
    log = tmp_path / "log.md"
    log.write_text(
        f"- {_local('2026-12-04T13:20:00Z')} start I1: started in session QQ1\n"
        f"- {_local('2026-12-04T13:21:00Z')} start I7: started in session QQ0\n"  # another session's item: not this one's
        f"- {_local('2026-12-04T14:00:00Z')} pass I1: c1; full 3 passed\n"
        f"- {_local('2026-12-04T15:00:00Z')} start I2: started in session QQ1\n",  # no pass yet: open to the session's end
        encoding="utf-8",
    )
    code = usage_report.main(["--root", str(tmp_path / "root"), "--session", "QQ1", "--by-item", "--log", str(log)], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    lines = {line.split(":", 1)[0]: line for line in out.splitlines() if line.startswith(("I1:", "I2:", "outside"))}
    assert set(lines) == {"I1", "I2", "outside the items' windows"}, out
    # I1: a2, a3 and the subagent's s1; tokens in = input + cached re-reads + cache writes of each request
    assert "3 requests (2 the session's, 1 its subagents')" in lines["I1"] and "tokens in 1545" in lines["I1"], lines["I1"]
    assert "cached re-reads 1500" in lines["I1"] and "output 29" in lines["I1"], lines["I1"]
    assert "1 request (1 the session's, 0 its subagents')" in lines["I2"] and "tokens in 415" in lines["I2"] and "output 11" in lines["I2"], lines["I2"]
    assert "1 request" in lines["outside the items' windows"] and "output 5" in lines["outside the items' windows"]
    # a session named by its id, whose title and first message do not say its name (this PC's parked sessions): --name
    code = usage_report.main(["--root", str(tmp_path / "root"), "--session", sid[:8], "--by-item", "--name", "QQ1", "--log", str(log)], repo=REPO)
    assert code == 0 and [line for line in capsys.readouterr().out.splitlines() if line.startswith("I1:")] == [lines["I1"]]


def test_a_workflow_runs_agents_each_give_their_tokens_and_wall_time(capsys, tmp_path):
    """Item M-R16 (e): each item-check lens's and verifier's tokens and wall time, by the label its run gave it."""
    run = tmp_path / "root" / "C--x-Documents-jjcad" / "0f0f0f0f-0000-4000-8000-000000000002" / "subagents" / "workflows" / "wf_test-1"
    run.mkdir(parents=True)
    journal = [
        {"type": "launched"},
        {"type": "started", "agentId": "aaa", "label": "reviewer I1", "phase": "Lenses"},
        {"type": "started", "agentId": "bbb", "label": "verify hamilton 0", "phase": "Verify"},
    ]
    (run / "journal.jsonl").write_text("\n".join(json.dumps(j) for j in journal) + "\n", encoding="utf-8")
    (run / "agent-aaa.jsonl").write_text(
        _asked("2026-12-04T13:00:00Z", "r1", 100, 5, sub=True) + "\n" + _asked("2026-12-04T13:02:30Z", "r2", 200, 7, sub=True) + "\n", encoding="utf-8"
    )
    (run / "agent-bbb.jsonl").write_text(_asked("2026-12-04T13:05:00Z", "v1", 50, 3, "claude-opus-5-5", sub=True) + "\n", encoding="utf-8")
    code = usage_report.main(["--root", str(tmp_path / "root"), "--workflow", "wf_test-1"], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    rows = {line.split(":", 1)[0]: line for line in out.splitlines() if line.startswith(("reviewer I1", "verify hamilton 0"))}
    assert "2 requests" in rows["reviewer I1"] and "tokens in 330" in rows["reviewer I1"] and "output 12" in rows["reviewer I1"], out
    assert "wall 150 s" in rows["reviewer I1"] and "wall 0 s" in rows["verify hamilton 0"], out


def test_a_blocked_item_and_the_item_after_it_each_keep_their_own_requests(capsys, tmp_path):
    """Item M-R16 (f), item-check rows 2 and 8: only one item runs at a time, so a window ends at its item's block line and
    at the session's next start of another item; a blocked item taken up again has a second window, both counted as its."""
    folder = tmp_path / "root" / "C--x-Documents-jjcad"
    sid = "0f0f0f0f-0000-4000-8000-000000000003"
    folder.mkdir(parents=True)
    (folder / f"{sid}.jsonl").write_text(
        "\n".join(
            [
                _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ2."),
                _asked("2026-12-04T13:05:00Z", "a1", 100, 1),  # A, before its block
                _asked("2026-12-04T13:20:00Z", "b1", 200, 2),  # B
                _asked("2026-12-04T13:30:00Z", "b2", 300, 4),  # B
                _asked("2026-12-04T13:50:00Z", "a2", 400, 8),  # A, taken up again
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    log = tmp_path / "log.md"
    log.write_text(
        f"- {_local('2026-12-04T13:00:00Z')} start A: started in session QQ2\n"
        f"- {_local('2026-12-04T13:10:00Z')} block A: a product question\n"
        f"- {_local('2026-12-04T13:11:00Z')} start B: started in session QQ2\n"
        f"- {_local('2026-12-04T13:40:00Z')} pass B: c2; full 3 passed\n"
        f"- {_local('2026-12-04T13:41:00Z')} start A: started in session QQ2\n"
        f"- {_local('2026-12-04T14:00:00Z')} pass A: c1; full 3 passed\n",
        encoding="utf-8",
    )
    code = usage_report.main(["--root", str(tmp_path / "root"), "--session", "QQ2", "--by-item", "--log", str(log)], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    lines = {line.split(":", 1)[0]: line for line in out.splitlines() if line.startswith(("A:", "B:", "outside"))}
    assert set(lines) == {"A", "B"}, out
    assert "2 requests" in lines["A"] and "output 9" in lines["A"], lines["A"]
    assert "2 requests" in lines["B"] and "output 6" in lines["B"], lines["B"]


# ---------------------------------------------------------------------------- item M-R27 (b) and (g)
def _lines(path: Path, *lines: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _check_run(session: Path, run: str, agents: dict[str, tuple[str, str]]) -> None:
    """An item-check run beside the session's transcript as the Workflow tool keeps it: a journal naming each agent's label
    and a transcript for each ({agent id: (label, its one request's line)})."""
    folder = session / "subagents" / "workflows" / run
    _lines(folder / "journal.jsonl", *(json.dumps({"type": "started", "agentId": agent, "label": label}) for agent, (label, _) in agents.items()))
    for agent, (_, line) in agents.items():
        _lines(folder / f"agent-{agent}.jsonl", line)


def _staged(tmp_path: Path, last: str) -> tuple[Path, list[str]]:
    """A session of one item with two item-check rounds, ``last`` its last request's line: the transcripts' root, and the
    log's start and pass lines."""
    folder = tmp_path / "root" / "C--x-Documents-jjcad"
    sid = "0f0f0f0f-0000-4000-8000-000000000004"
    _lines(
        folder / f"{sid}.jsonl",
        _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ3."),
        _asked("2026-12-04T13:00:00Z", "a1", 85, 5),
        _asked("2026-12-04T13:30:00Z", "a2", 185, 7),
        _asked("2026-12-04T13:43:00Z", "a3", 285, 9),  # the session's own, while round 1 runs
        _asked("2026-12-04T13:50:00Z", "a4", 385, 11),
        _asked("2026-12-04T14:10:00Z", "a5", 485, 4),
        last,
    )
    _lines(folder / sid / "subagents" / "agent-s1.jsonl", _asked("2026-12-04T13:31:00Z", "s1", 50, 2, "claude-haiku-5-5", sub=True))
    _check_run(
        folder / sid,
        "wf_one-1",
        {
            "r1": ("reviewer I1", _asked("2026-12-04T13:40:00Z", "r1", 1000, 13, sub=True)),
            "h1": ("hamilton I1", _asked("2026-12-04T13:41:00Z", "h1", 2000, 17, sub=True)),
            "v1": ("verify hamilton 0", _asked("2026-12-04T13:45:00Z", "v1", 500, 3, sub=True)),
        },
    )
    _check_run(
        folder / sid,
        "wf_two-2",
        {
            "r2": ("reviewer I1", _asked("2026-12-04T14:00:00Z", "r2", 100, 1, sub=True)),
            "h2": ("hamilton I1", _asked("2026-12-04T14:02:00Z", "h2", 200, 2, sub=True)),
        },
    )
    log = [f"- {_local('2026-12-04T13:20:00Z')} start I1: started in session QQ3", f"- {_local('2026-12-04T14:20:00Z')} pass I1: c1; full 3 passed"]
    return tmp_path / "root", log


def _stages(capsys, root: Path, log: Path) -> tuple[str, list[str]]:
    code = usage_report.main(["--root", str(root), "--session", "QQ3", "--stages", "--window", "1000", "--log", str(log)], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    # a table copied while the session still runs stops there: it says where (item-check round 1, row 16)
    assert out.splitlines()[-1].startswith("Read up to the request of 2026-12-04 14:30Z; the stages add up to the session's usage line"), out
    return out.splitlines()[0], [line for line in out.splitlines() if line.startswith("| ") and not line.startswith("| Stage")]


def test_the_stages_give_each_stages_figures_and_add_up_to_the_sessions_usage_line(capsys, tmp_path):
    """Item M-R27 (g), decision 579 (a): setup, the item's build, each item-check round with its agents' tokens, each fix
    stretch and the hand-off, each request in one stage, so the rows add up to the usage line, which counts a workflow's
    agents too."""
    root, log = _staged(tmp_path, _asked("2026-12-04T14:30:00Z", "a6", 585, 6))
    _lines(tmp_path / "log.md", *log)
    line, rows = _stages(capsys, root, tmp_path / "log.md")
    assert rows == [
        "| setup | 1 (1, 0) | 85 | 15 | 5 | 10 % |",
        "| I1: build | 2 (1, 1) | 235 | 30 | 9 | 20 % |",
        "| I1: item-check round 1 (wf_one-1) | 4 (1, 3) | 3785 | 60 | 42 | 30 % |",
        "| I1: after round 1 (fixes) | 1 (1, 0) | 385 | 15 | 11 | 40 % |",
        "| I1: item-check round 2 (wf_two-2) | 2 (0, 2) | 300 | 30 | 3 | - |",
        "| I1: after round 2 (fixes) | 1 (1, 0) | 485 | 15 | 4 | 50 % |",
        "| the hand-off | 1 (1, 0) | 585 | 15 | 6 | 60 % |",
        "| all stages | 12 (6, 6) | 5860 | 180 | 80 | |",
    ], "\n".join(rows)
    figures = (r"(\d+) requests?,", r"cached re-reads (\d+)", r"new input (\d+)", r"output (\d+)")
    assert [sum(int(n) for n in re.findall(figure, line)) for figure in figures] == [12, 5860, 180, 80], line
    session = usage_report.read_session(next((root / "C--x-Documents-jjcad").glob("*.jsonl")))
    _, wrong = usage_report.stage_table(session, [{"stage": "setup", "requests": 1, "own": 1, "sub": 0, "reread": 85, "fresh": 15, "output": 5, "context": 100}])
    assert wrong and "requests 1 against 12" in wrong, "a table whose rows miss requests is not called whole"


@pytest.mark.parametrize(
    "call",
    [
        {"name": "Write", "input": {"file_path": "C:\\x\\docs\\progress\\handoff.md"}},
        {"name": "PowerShell", "input": {"command": ".venv\\Scripts\\python.exe tools/make_prompt.py --session PP61"}},  # the note written by a script, as PP60's
        {"name": "Bash", "input": {"command": "& 'C:\\x\\.venv\\Scripts\\python.exe' C:\\x\\jjcad\\tools\\make_prompt.py"}},
    ],
)
def test_a_hand_off_inside_an_open_item_begins_at_its_note_or_its_prompt(capsys, tmp_path, call):
    """Item M-R27 (g): a session that hands off mid-item has no pass line to end the item's work."""
    last = json.loads(_asked("2026-12-04T14:30:00Z", "a6", 585, 6))
    last["message"]["content"] = [{"type": "tool_use", **call}]
    root, log = _staged(tmp_path, json.dumps(last))
    _lines(tmp_path / "log.md", log[0])
    _, live = _stages(capsys, root, tmp_path / "log.md")  # as the session reads it
    later = [f"- {_local('2026-12-04T17:00:00Z')} start I1: continued in session QQ9", f"- {_local('2026-12-04T18:00:00Z')} pass I1: c1; full 3 passed"]
    _lines(tmp_path / "log.md", log[0], *later)  # and as it is read once the next session passed the item (PP60's, PP61's pass)
    _, rows = _stages(capsys, root, tmp_path / "log.md")
    assert rows[-3:-1] == ["| I1: after round 2 (fixes) | 1 (1, 0) | 485 | 15 | 4 | 50 % |", "| the hand-off | 1 (1, 0) | 585 | 15 | 6 | 60 % |"], "\n".join(rows)
    assert live == rows, "\n".join(live)


def test_an_items_row_covers_its_windows_since_its_last_earlier_pass(capsys, tmp_path):
    """Item M-R27 (b): what a pass records: an item blocked and taken up again is one row over both windows; a fix after a
    pass is a row of its own, so no request is in two rows."""
    _lines(
        tmp_path / "root" / "C--x-Documents-jjcad" / "0f0f0f0f-0000-4000-8000-000000000005.jsonl",
        _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ4."),
        _asked("2026-12-04T13:05:00Z", "a1", 100, 1),
        _asked("2026-12-04T13:25:00Z", "a2", 200, 2),
        _asked("2026-12-04T13:45:00Z", "a3", 400, 4),
    )
    words = ["13:00 start I1: started in session QQ4", "13:10 block I1: Q1, a question", "13:20 start I1: started in session QQ4", "13:30 pass I1: c1; full 3 passed",
             "13:40 start I1: reopened for a fix in session QQ4"]
    lines = [f"- {_local(f'2026-12-04T{word[:5]}:00Z')}{word[5:]}" for word in words]

    def row(upto: int) -> str:
        _lines(tmp_path / "log.md", *lines[:upto])
        args = ["--root", str(tmp_path / "root"), "--session", "QQ4", "--by-item", "--item", "I1", "--log", str(tmp_path / "log.md")]
        assert usage_report.main(args, repo=REPO) == 0
        (found,) = [line for line in capsys.readouterr().out.splitlines() if line.startswith(("I1:", "outside"))]
        return found

    assert "2 requests (2 the session's, 0 its subagents')" in row(4) and "cached re-reads 300, new input 30, output 3" in row(4), row(4)
    assert "1 request (1 the session's, 0 its subagents')" in row(5) and "cached re-reads 400, new input 15, output 4" in row(5), row(5)
    # the pass's row is read while its window is open: it says up to when, never "the session end" (row 7)
    assert row(5).startswith("I1: (2026-12-04 13:40Z to 13:45Z, the last request read) "), row(5)


def test_an_item_continued_from_an_earlier_session_says_whose_part_is_not_counted_and_whose_rounds_these_are(capsys, tmp_path):
    """Item M-R27, item-check round 1's rows 2 and 3: a session's transcript holds its own part alone, so M-R31's row, passed
    in PP61, would have left out PP60's three rounds without a word, and PP61's round, the item's fourth, read "round 1"."""
    root, log = _staged(tmp_path, _asked("2026-12-04T14:30:00Z", "a6", 585, 6))
    # QQ0's part ended in an earlier pass and is in that pass's row; QQ1's is in this stretch
    earlier = ["08:00 start I1: started in session QQ0", "09:00 pass I1: c0; full 3 passed", "10:00 start I1: reopened for a fix in session QQ1"]
    lines = [f"- {_local(f'2026-12-04T{word[:5]}:00Z')}{word[5:]}" for word in earlier]
    _lines(tmp_path / "log.md", *lines, log[0].replace("started in", "continued in"), log[1])
    _, rows = _stages(capsys, root, tmp_path / "log.md")
    assert [row.split(" | ")[0] for row in rows[2:6]] == [
        "| I1: item-check round 1 of this session (wf_one-1)",
        "| I1: after round 1 of this session (fixes)",
        "| I1: item-check round 2 of this session (wf_two-2)",
        "| I1: after round 2 of this session (fixes)",
    ], "\n".join(rows)
    args = ["--root", str(root), "--session", "QQ3", "--by-item", "--item", "I1", "--log", str(tmp_path / "log.md")]
    assert usage_report.main(args, repo=REPO) == 0
    (row,) = [line for line in capsys.readouterr().out.splitlines() if line.startswith("I1:")]
    assert row.endswith("; not counted here: the part of session QQ1"), row


# ---------------------------------------------------------------------------- item M-R34 (8)
def _ran(at: str, name: str, read: int, out: int, use: str, command: str, background: bool = False) -> str:
    """A request of the session whose message runs one command, as Claude Code keeps it: a tool use with its id."""
    line = json.loads(_asked(at, name, read, out))
    call = {"type": "tool_use", "id": use, "name": "PowerShell", "input": {"command": command, **({"run_in_background": True} if background else {})}}
    line["message"]["content"] = [call]
    return json.dumps(line)


def _result(at: str, use: str, text: str) -> str:
    return json.dumps({"type": "user", "timestamp": at, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use, "content": text}]}})


def test_each_gate_wait_and_run_wait_gives_the_requests_and_tokens_spent_while_it_lasted(capsys, tmp_path):
    """Item M-R34 (8): a gate run in the background lasts from its request to the task notification that names its tool
    use, a run watched in the foreground to its result; each wait's line gives the requests made after the one that
    started it, the session's and its subagents', and their tokens, and the last line their sum. A command that only
    names the gate's file is no wait."""
    folder = tmp_path / "root" / "C--x-Documents-jjcad"
    sid = "0f0f0f0f-0000-4000-8000-000000000009"
    notice = "<task-notification>\n<task-id>b1</task-id>\n<tool-use-id>toolu_g1</tool-use-id>\n<status>completed</status>\n</task-notification>"
    _lines(
        folder / f"{sid}.jsonl",
        _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ5."),
        _ran("2026-12-04T13:00:00Z", "a1", 100, 5, "toolu_g1", r".venv\Scripts\python.exe tools/gate.py full *> .gate\g.log", background=True),
        _result("2026-12-04T13:00:05Z", "toolu_g1", "Command running in background with ID: b1. Output is being written to: x.output"),
        _asked("2026-12-04T13:10:00Z", "a2", 200, 7),
        _asked("2026-12-04T13:20:00Z", "a3", 300, 9),
        json.dumps({"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-12-04T13:30:00Z", "content": notice}),
        _asked("2026-12-04T13:31:00Z", "a4", 400, 11),
        _ran("2026-12-04T13:40:00Z", "a5", 500, 13, "toolu_r1", "gh run watch 48869054829 --exit-status"),
        _result("2026-12-04T13:50:00Z", "toolu_r1", "run 1312 completed with 'success'"),
        _ran("2026-12-04T13:55:00Z", "a6", 600, 15, "toolu_x1", "Select-String -Path tools/gate.py -Pattern full"),
        _result("2026-12-04T13:55:02Z", "toolu_x1", "tools/gate.py:10: full"),
    )
    _lines(folder / sid / "subagents" / "agent-s1.jsonl", _asked("2026-12-04T13:15:00Z", "s1", 1000, 13, "claude-haiku-5-5", sub=True))
    _lines(folder / sid / "subagents" / "agent-s2.jsonl", _asked("2026-12-04T13:45:00Z", "s2", 50, 2, "claude-haiku-5-5", sub=True))
    code = usage_report.main(["--root", str(tmp_path / "root"), "--session", "QQ5", "--waits"], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    lines = out.splitlines()
    assert lines[0].startswith("Usage: ") and len(lines) == 4, out
    # a2, a3 and the subagent's s1: tokens in = input + cached re-reads + cache writes of each request
    assert lines[1] == (
        "gate wait 1 (background), 2026-12-04 13:00Z to 13:30Z (30.0 min): 3 requests (2 the session's, 1 its subagents'), tokens in 1545, "
        r"cached re-reads 1500, new input 45, output 29: .venv\Scripts\python.exe tools/gate.py full *> .gate\g.log"
    ), lines[1]
    assert lines[2] == (
        "run wait 1 (foreground), 2026-12-04 13:40Z to 13:50Z (10.0 min): 1 request (0 the session's, 1 its subagents'), tokens in 65, "
        "cached re-reads 50, new input 15, output 2: gh run watch 48869054829 --exit-status"
    ), lines[2]
    assert lines[3] == "1 gate wait(s) and 1 run wait(s): 4 requests (2 the session's, 2 its subagents'), tokens in 1610, cached re-reads 1550, new input 60, output 31"


def test_a_gate_run_with_an_interpreter_option_is_a_wait_and_a_notice_quoted_in_a_tool_result_ends_none(capsys, tmp_path):
    """Item M-R34, item-check round 1 (the reviewer's and Mr. Hamilton's notes): ``python -u tools/gate.py`` is a gate wait
    as the bare form is, and a tool result that quotes a task notification (a search of the transcripts, say) does not
    end the wait it names: only the notice itself does."""
    folder = tmp_path / "root" / "C--x-Documents-jjcad"
    sid = "0f0f0f0f-0000-4000-8000-00000000000a"
    notice = "<task-notification>\n<task-id>b2</task-id>\n<tool-use-id>toolu_g2</tool-use-id>\n<status>completed</status>\n</task-notification>"
    _lines(
        folder / f"{sid}.jsonl",
        _said("2026-12-04T12:59:00Z", "You are JJ CAD build session QQ6."),
        _ran("2026-12-04T13:00:00Z", "a1", 100, 5, "toolu_g2", r".venv\Scripts\python.exe -u tools/gate.py quick *> .gate\q.log", background=True),
        _result("2026-12-04T13:00:05Z", "toolu_g2", "Command running in background with ID: b2. Output is being written to: x.output"),
        _ran("2026-12-04T13:05:00Z", "a2", 200, 7, "toolu_s1", "Select-String -Path x.jsonl -Pattern task-notification"),
        _result("2026-12-04T13:05:02Z", "toolu_s1", "x.jsonl:9: " + notice),
        _asked("2026-12-04T13:10:00Z", "a3", 300, 9),
        json.dumps({"type": "queue-operation", "operation": "enqueue", "timestamp": "2026-12-04T13:20:00Z", "content": notice}),
    )
    code = usage_report.main(["--root", str(tmp_path / "root"), "--session", "QQ6", "--waits"], repo=REPO)
    out = capsys.readouterr().out
    assert code == 0, out
    assert out.splitlines()[1].startswith("gate wait 1 (background), 2026-12-04 13:00Z to 13:20Z (20.0 min): 2 requests (2 the session's, 0 its subagents')"), out
