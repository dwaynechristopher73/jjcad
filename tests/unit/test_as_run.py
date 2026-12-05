"""The as-run hook (Phase 2.5 method item M-R19, Mr. Hamilton's H7), headless: ``tools/hooks/as_run.py`` records the
model and effort each session and agent ran at, writes to ``.gate`` only, never blocks (exit 0 and nothing printed,
whatever its input or its own fault), and ``.claude/settings.json`` runs it for SubagentStop, SessionStart and
PostModelSwitch with no ``"onFailure": "block"``."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "tools" / "hooks" / "as_run.py"
SETTINGS = REPO / ".claude" / "settings.json"


def _load():
    spec = importlib.util.spec_from_file_location("as_run", HOOK)
    module = importlib.util.module_from_spec(spec)
    sys.modules["as_run"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


as_run = _load()


def planted(tmp_path: Path) -> Path:
    """A copy of the hook at its place in a repository of its own, so its ``.gate`` is the test's."""
    repo = tmp_path / "repo"
    (repo / "tools" / "hooks").mkdir(parents=True)
    shutil.copy2(HOOK, repo / "tools" / "hooks" / "as_run.py")
    (repo / "elsewhere").mkdir()
    return repo


def files_of(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def run_hook(repo: Path, data: bytes, env_effort: str | None = "medium") -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_EFFORT"}
    if env_effort:
        env["CLAUDE_EFFORT"] = env_effort
    return subprocess.run(
        [sys.executable, str(repo / "tools" / "hooks" / "as_run.py")], input=data, capture_output=True, timeout=60, cwd=repo / "elsewhere", env=env
    )


def record_of(repo: Path) -> list[dict]:
    path = repo / ".gate" / "as-run.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


DEEP = b"[" * 100_000  # json's reader gives up on it with a RecursionError, which is no ValueError


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not json",
        b"[]",
        b'"a string"',
        b"null",
        DEEP,
        b'{"effort": "high"}',
        b'{"hook_event_name": 5, "effort": {"level": 3}}',
        b"\xff\xfe\x00 not utf-8",
    ],
    ids=lambda data: data[:24].decode("latin-1"),
)
def test_malformed_input_leaves_the_next_tool_call_running(tmp_path, data):
    """Exit 0 with nothing on stdout or stderr is the hooks page's "success" with no decision: the session, or the agent
    that is stopping, goes on as if no hook ran; and the input writes nothing outside the repository's ``.gate``."""
    repo = planted(tmp_path)
    before = files_of(tmp_path)
    proc = run_hook(repo, data)
    assert proc.returncode == 0, f"the hook answered exit {proc.returncode} on a malformed input, which would block or show an error: {proc.stderr!r}"
    assert proc.stdout == b"" and proc.stderr == b"", (
        f"the hook printed {proc.stdout!r} / {proc.stderr!r}: a SessionStart hook's output enters the session's context"
    )
    new = files_of(tmp_path) - before
    assert all(path.startswith("repo/.gate/") for path in new), f"the hook wrote outside .gate: {sorted(new)}"


def test_a_fault_of_its_own_leaves_the_next_tool_call_running(tmp_path):
    """No ``.gate`` folder can be made (a file stands in its place): still exit 0, nothing printed, nothing written."""
    repo = planted(tmp_path)
    (repo / ".gate").write_text("a file where the folder would be", encoding="utf-8")
    before = files_of(tmp_path)
    payload = {"hook_event_name": "SubagentStop", "agent_type": "hamilton", "effort": {"level": "xhigh"}}
    proc = run_hook(repo, json.dumps(payload).encode("utf-8"))
    assert proc.returncode == 0 and proc.stdout == b"" and proc.stderr == b"", proc
    assert files_of(tmp_path) == before


def test_a_subagent_stop_writes_its_agent_type_and_effort(tmp_path):
    repo = planted(tmp_path)
    payload = {
        "session_id": "s-1",
        "hook_event_name": "SubagentStop",
        "stop_hook_active": False,
        "agent_id": "a1b2c3",
        "agent_type": "verifier",
        "agent_transcript_path": "C:/x/agent-a1b2c3.jsonl",
        "last_assistant_message": "the agent's whole answer, which the record never keeps",
        "effort": {"level": "xhigh"},
    }
    proc = run_hook(repo, json.dumps(payload).encode("utf-8"), env_effort="medium")
    assert proc.returncode == 0 and proc.stdout == b"", proc
    lines = record_of(repo)
    assert len(lines) == 1, lines
    line = lines[0]
    assert (line["event"], line["agent_type"], line["agent_id"], line["effort"], line["env_effort"]) == (
        "SubagentStop",
        "verifier",
        "a1b2c3",
        "xhigh",
        "medium",
    ), line
    assert line["agent_transcript_path"] == "C:/x/agent-a1b2c3.jsonl"
    assert "whole answer" not in json.dumps(line), "the record keeps nothing of the agent's text"


def test_a_subagent_stop_with_non_ascii_text_is_recorded_whatever_the_console_code_page(tmp_path):
    """item-check round 1, Mr. Hamilton's row 3: the input is read as UTF-8 bytes, so a last message holding characters
    Windows' ANSI code page cannot decode (U+0141 is C5 81 in UTF-8; 0x81 has no cp1252 character) is still recorded."""
    repo = planted(tmp_path)
    payload = {"hook_event_name": "SubagentStop", "agent_type": "hamilton", "effort": {"level": "xhigh"}, "last_assistant_message": "Łódź ”← Ø"}
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env["PYTHONIOENCODING"] = "cp1252"  # the code page a piped stdin gets on this PC without a UTF-8 setting
    proc = subprocess.run(
        [sys.executable, str(repo / "tools" / "hooks" / "as_run.py")],
        input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        capture_output=True,
        timeout=60,
        cwd=repo / "elsewhere",
        env=env,
    )
    assert proc.returncode == 0 and proc.stdout == b"", proc
    lines = record_of(repo)
    assert [(line.get("agent_type"), line.get("effort")) for line in lines] == [("hamilton", "xhigh")], lines


def test_the_settings_command_answers_exit_0_where_the_hook_file_is_missing(tmp_path):
    """item-check round 1, Mr. Hamilton's row 4: python on a missing script exits 2, which a SubagentStop hook reads as
    "keep the agent from stopping"; the settings' own command, run where tools/hooks/as_run.py is gone (base_judge's
    hold removes it before the watcher reloads the settings), answers exit 0 with nothing printed."""
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    (hook,) = [h for entry in hooks["SubagentStop"] for h in entry["hooks"] if "as_run.py" in json.dumps(h)]
    repo = tmp_path / "repo"
    repo.mkdir()
    args = [str(a).replace("${CLAUDE_PROJECT_DIR}", repo.as_posix()) for a in hook["args"]]
    proc = subprocess.run([sys.executable, *args], input=b'{"hook_event_name": "SubagentStop"}', capture_output=True, timeout=60, cwd=repo)
    assert proc.returncode == 0, f"the settings' command answered exit {proc.returncode} with the hook file missing: {proc.stderr!r}"
    assert proc.stdout == b"" and proc.stderr == b"", proc
    assert not (repo / ".gate").exists()


@pytest.mark.parametrize(
    "payload, wanted",
    [
        ({"hook_event_name": "SessionStart", "source": "startup", "model": "claude-opus-5-5"}, {"model": "claude-opus-5-5", "source": "startup"}),
        ({"hook_event_name": "SessionStart", "source": "resume"}, {"source": "resume", "effort": None}),
        (
            {
                "hook_event_name": "PostModelSwitch",
                "from_model": "claude-fable-5-2",
                "to_model": "claude-opus-5-5",
                "source": "command",
                "effort": {"level": "high"},
            },
            {"from_model": "claude-fable-5-2", "to_model": "claude-opus-5-5", "source": "command", "effort": "high"},
        ),
    ],
    ids=["session-start-model", "session-start-no-model", "model-switch"],
)
def test_the_session_and_switch_lines_record_the_model(tmp_path, payload, wanted):
    repo = planted(tmp_path)
    assert run_hook(repo, json.dumps(payload).encode("utf-8"), env_effort="xhigh").returncode == 0
    (line,) = record_of(repo)
    assert {key: line.get(key) for key in wanted} == wanted, line
    assert line["event"] == payload["hook_event_name"] and line["env_effort"] == "xhigh"


def test_the_settings_file_runs_the_hook_for_three_events_and_never_blocks():
    hooks = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]
    for event in ("SubagentStop", "SessionStart", "PostModelSwitch"):
        found = [(entry, hook) for entry in hooks.get(event, []) for hook in entry["hooks"] if "as_run.py" in json.dumps(hook)]
        assert len(found) == 1, f"one {event} hook runs tools/hooks/as_run.py, not {len(found)}"
        entry, hook = found[0]
        assert entry.get("matcher", "") in ("", "*"), f"the {event} entry's matcher {entry.get('matcher')!r} leaves some out"
        assert hook["type"] == "command" and hook["command"] == "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe", "exec form on the project's own python"
        # a guarded loader with the hook's path as its argument: a missing file answers exit 0, never python's exit 2
        assert hook["args"][0] == "-c" and "os.path.isfile(p)" in hook["args"][1], hook["args"]
        assert hook["args"][2:] == ["${CLAUDE_PROJECT_DIR}/tools/hooks/as_run.py"], hook["args"]
        assert hook.get("onFailure") != "block", f"the {event} hook is set to block (H7: never)"


def transcript(path: Path, efforts: list[str]) -> str:
    rows = [
        {
            "type": "assistant",
            "effort": {"level": e},
            "requestId": f"r{n}",
            "message": {"id": f"m{n}", "model": "claude-opus-5-5", "usage": {"input_tokens": 1, "output_tokens": 1}},
        }
        for n, e in enumerate(efforts)
    ]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(path)


def test_show_sets_each_agents_record_beside_its_transcript(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".gate").mkdir(parents=True)
    lines = [
        {
            "at": "2026-12-05T10:00:00+00:00",
            "event": "SubagentStop",
            "agent_type": "hamilton",
            "agent_id": "h",
            "effort": "xhigh",
            "env_effort": "medium",
            "agent_transcript_path": transcript(tmp_path / "h.jsonl", ["xhigh", "xhigh"]),
        },
        {
            "at": "2026-12-05T10:01:00+00:00",
            "event": "SubagentStop",
            "agent_type": "verifier",
            "agent_id": "v",
            "effort": "xhigh",
            "env_effort": "medium",
            "agent_transcript_path": transcript(tmp_path / "v.jsonl", ["medium"]),
        },
        {
            "at": "2026-12-05T10:02:00+00:00",
            "event": "SubagentStop",
            "agent_type": "reviewer",
            "agent_id": "r",
            "effort": "xhigh",
            "env_effort": "medium",
            "agent_transcript_path": str(tmp_path / "gone.jsonl"),
        },
        {"at": "2026-12-05T09:00:00+00:00", "event": "SubagentStop", "agent_type": "reader", "agent_id": "old", "effort": "low"},
        {"at": "2026-12-05T10:03:00+00:00", "event": "SessionStart", "model": "claude-opus-5-5"},
    ]
    (repo / ".gate" / "as-run.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines) + "not json\n", encoding="utf-8")
    shown = as_run.show(repo, "2026-12-05T09:30:00")
    assert len(shown) == 3, shown
    assert "hamilton h: recorded xhigh, transcript xhigh (matches)" in shown[0]
    assert "verifier v: recorded xhigh, transcript medium (differs)" in shown[1]
    assert "reviewer r: recorded xhigh, transcript - (transcript not read)" in shown[2]
