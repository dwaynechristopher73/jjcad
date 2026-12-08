"""The scheduled task's start check, ``tools/session_start.py`` (chunk 6b item M-K, decision 266), headless, on a
temporary git repository with recorded ``gh`` output: GO on a checked hand-off, each of the ten stops with its plain
sentence, a part that cannot be read failing closed, and the task's page and the effort setting it names."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
sys.path.insert(0, str(TOOLS))
BRANCH = "phase-9-chunk-1"
RUN = {"number": 12, "databaseId": 4100, "status": "completed", "conclusion": "success", "attempt": 1}


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


start = load("session_start", TOOLS / "session_start.py")
import session_mark  # noqa: E402 - the same module object tools/session_start.py imports
import model_out  # noqa: E402 - item M-R2's marks, the module tools/session_start.py imports


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def prompt_text(sha: str, chunk: str = BRANCH, route: str = "") -> str:
    """The header make_prompt.py writes; ``route`` its route part (item M-R1), as ``| Route F: /model ..., /effort ... |``."""
    return (
        "Dwayne: I opt in to the Workflow tool in this session for item-check and fault-hunt.\n"
        f"[From: tools/make_prompt.py, 2026-11-10, body 0123456789ab | Step: {chunk}, session A3: K1, K2 {route or '|'} main @ 1111111, {chunk} @ {sha[:7]} "
        f'("P9: chunk 1 A2 the item", run 11 (4099) on {sha[:7]} green) plus the closing commit on top of it, which carries this prompt and whose own '
        "run the setup reads]\n\nWHERE YOU RUN. The body.\n\nEND OF PROMPT. If this line did not reach you, STOP.\n"
    )


def items_text(blocked: int = 0) -> str:
    items = [{"id": "K1", "chunk": BRANCH, "title": "one", "status": "todo"}]
    items += [{"id": f"X{n}", "chunk": BRANCH, "title": "held", "status": "blocked"} for n in range(blocked)]
    return json.dumps({"schema": 1, "items": items, "findings": []})


def commit(repo: Path, subject: str) -> str:
    # the made repository sets git's own hooks as jjcad does (the fourteenth stop) but has no venv for its shims to run
    git(repo, "add", "-A")
    if (repo / "tools" / "githooks").is_dir():
        git(repo, "add", "--chmod=+x", "tools/githooks")
    git(repo, "commit", "-q", "--no-verify", "--allow-empty", "-m", subject)
    return git(repo, "rev-parse", "HEAD")


def push(repo: Path) -> None:
    git(repo, "push", "-q", "--no-verify", "origin", f"HEAD:refs/heads/{git(repo, 'rev-parse', '--abbrev-ref', 'HEAD')}")


class Made:
    """The temporary repository as the last session left it: an earlier hand-off, an item's commit, then the closing
    commit that carries the prompt made on the item's commit, pushed, with the planner chat's note on the earlier one."""

    def __init__(self, tmp_path: Path, route: str = ""):
        self.repo = tmp_path / "jjcad"
        self.runs: list[dict] = [dict(RUN)]
        self.asked: list[list[str]] = []
        write(self.repo / ".gitignore", ".gate/\n")
        git(self.repo, "init", "-q", "-b", BRANCH)
        bare = tmp_path / "origin.git"
        git(tmp_path, "init", "-q", "--bare", str(bare))
        git(self.repo, "remote", "add", "origin", str(bare))
        shutil.copytree(TOOLS / "githooks", self.repo / "tools" / "githooks")  # git's own hooks, as jjcad holds them
        shutil.copy2(TOOLS.parent / ".gitattributes", self.repo / ".gitattributes")
        git(self.repo, "config", "core.hooksPath", "tools/githooks")
        commit(self.repo, "P9: the first commit")
        self.earlier = commit(self.repo, "P9: chunk 1 session A1 hand-off: K0 passed")
        self.item = commit(self.repo, "P9: chunk 1 A2 the item")
        write(self.repo / "docs" / "research" / "next-session-prompt.md", prompt_text(self.item, route=route))
        write(
            self.repo / "docs" / "progress" / "handoff.md",
            "# Hand-off note: session A2\n\n## State\n\n- K0 passed; the report ends with its tables and STOP.\n",
        )
        write(self.repo / "docs" / "progress" / "items.json", items_text())
        self.head = commit(self.repo, "P9: chunk 1 session A2 hand-off: the item passed")
        push(self.repo)
        write(self.repo / ".gate" / "planner-ok", self.earlier + "\n")

    def copy(self, tmp_path: Path) -> Made:
        """The same repository and origin copied into ``tmp_path``: every commit, sha and file as built, the copy the
        test's own to change (item M-R8: building one took about a second, 38 times a run)."""
        shutil.copytree(self.repo, tmp_path / "jjcad")
        shutil.copytree(self.repo.parent / "origin.git", tmp_path / "origin.git")
        git(tmp_path / "jjcad", "remote", "set-url", "origin", str(tmp_path / "origin.git"))
        other = copy.copy(self)
        other.repo, other.runs, other.asked = tmp_path / "jjcad", [dict(run) for run in self.runs], []
        return other

    def gh(self, args: list[str]) -> str:
        self.asked.append(args)
        return json.dumps(self.runs)

    def check(self) -> tuple[bool, str]:
        return start.check(self.repo, gh=self.gh)

    def stop(self) -> str:
        go, line = self.check()
        assert not go, f"the check let a session start: {line}"
        assert line.startswith("STOP: ") and "\n" not in line, f"a stop is one line starting with STOP: {line!r}"
        return line


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """``built(tmp_path, route="")``: a copy of the repository for that route, each route's built once a module (item
    M-R8); a test changes only its own copy."""
    cache: dict[str, Made] = {}

    def made_at(tmp_path: Path, route: str = "") -> Made:
        if route not in cache:
            cache[route] = Made(tmp_path_factory.mktemp("made"), route=route)
        return cache[route].copy(tmp_path)

    return made_at


@pytest.fixture
def made(built, tmp_path) -> Made:
    return built(tmp_path)


def test_a_checked_hand_off_with_a_green_run_is_go(made, capsys):
    go, line = made.check()
    assert go, f"nothing stops this repository, yet the check said: {line}"
    assert line == f"GO: session A3's prompt (docs/research/next-session-prompt.md) on `{BRANCH}` at HEAD {made.head[:7]}."
    assert made.asked == [["run", "list", "--workflow", "tests.yml", "--commit", made.head, "--json", "number,databaseId,status,conclusion,attempt"]], (
        "gh is asked for the tests workflow's runs on HEAD's full sha, with the attempt"
    )
    assert start.main([], repo=made.repo, gh=made.gh) == 0, "GO exits 0"
    assert capsys.readouterr().out == line + "\n", "main prints the one line"
    # the planner chat has checked HEAD itself: also GO
    write(made.repo / ".gate" / "planner-ok", made.head)
    assert made.check()[0], "a planner note naming HEAD is within the one-ahead cap"


def test_the_check_changes_nothing(made):
    before = (git(made.repo, "status", "--porcelain", "--ignored"), git(made.repo, "rev-parse", "HEAD"), git(made.repo, "for-each-ref"))
    note = made.repo / "docs" / "progress" / "handoff.md"
    os.utime(note, (note.stat().st_atime, note.stat().st_mtime + 5))  # same content, a newer time: a plain `git status` would refresh the index
    index = (made.repo / ".git" / "index").read_bytes()
    assert made.check()[0]
    assert (made.repo / ".git" / "index").read_bytes() == index, "the start check rewrote .git/index (git runs with --no-optional-locks)"
    after = (git(made.repo, "status", "--porcelain", "--ignored"), git(made.repo, "rev-parse", "HEAD"), git(made.repo, "for-each-ref"))
    assert after == before, "the start check wrote a file or moved a ref"


def test_a_tree_that_is_not_clean_stops(made, capsys):
    write(made.repo / "notes.txt", "left behind\n")
    assert made.stop() == (
        "STOP: the working tree is not clean: 1 changed or untracked file(s), the first `notes.txt`; a session is working in the folder or left work behind."
    )
    assert start.main([], repo=made.repo, gh=made.gh) == 1, "STOP exits 1"
    assert capsys.readouterr().out.startswith("STOP: the working tree is not clean"), "main prints the stop's sentence"
    (made.repo / "notes.txt").unlink()
    write(made.repo / "docs" / "progress" / "handoff.md", "changed\n")
    assert "the first `docs/progress/handoff.md`" in made.stop(), "a modified tracked file stops it too"


def test_a_stash_stops(made):
    write(made.repo / "docs" / "progress" / "handoff.md", "set aside\n")
    git(made.repo, "stash", "-q")
    assert "the repository holds 1 stash(es)" in made.stop()


def test_a_branch_that_is_not_the_chunks_stops(made):
    git(made.repo, "checkout", "-q", "-b", "main")
    push(made.repo)
    assert f"the branch is `main`, not the chunk's branch `{BRANCH}`" in made.stop()


def test_a_head_not_level_with_origin_stops(made):
    write(made.repo / "docs" / "research" / "next-session-prompt.md", prompt_text(made.head))
    ahead = commit(made.repo, "P9: chunk 1 session A3 hand-off: not pushed")
    assert f"HEAD {ahead[:7]} is not level with origin's `{BRANCH}`, which is at {made.head[:7]}" in made.stop()
    git(made.repo, "checkout", "-q", "-b", "phase-9-chunk-2")
    write(made.repo / "docs" / "research" / "next-session-prompt.md", prompt_text(made.head, "phase-9-chunk-2"))
    commit(made.repo, "P9: chunk 2 session B1 hand-off: on a branch origin lacks")
    assert "origin has no branch `phase-9-chunk-2`" in made.stop()


def test_a_head_that_is_not_a_hand_off_stops(made):
    commit(made.repo, "P9: chunk 1 A3 step 0: session A2's hand-off row")
    push(made.repo)
    assert "HEAD's subject is not a session's hand-off (\"P9: chunk 1 A3 step 0: session A2's hand-off row\")" in made.stop()


def test_a_prompt_made_for_another_commit_stops(made):
    write(made.repo / "docs" / "progress" / "handoff.md", "# Hand-off note: session A3\n")
    newer = commit(made.repo, "P9: chunk 1 session A3 hand-off: the old prompt kept")
    push(made.repo)
    write(made.repo / ".gate" / "planner-ok", made.head)
    line = made.stop()
    assert f"header names {made.item[:7]}, not HEAD's parent {made.head[:7]}" in line, line
    assert newer[:7] not in line
    # and a prompt with no header at all
    write(made.repo / "docs" / "research" / "next-session-prompt.md", "WHERE YOU RUN. A prompt written by hand.\n")
    commit(made.repo, "P9: chunk 1 session A4 hand-off: a prompt without its header")
    push(made.repo)
    assert "does not carry the header tools/make_prompt.py writes on its second line" in made.stop()


@pytest.mark.parametrize(
    ("runs", "words"),
    [
        ([], "gh lists no run of tests.yml on HEAD"),
        ([{**RUN, "status": "in_progress", "conclusion": ""}], "run 12 on HEAD {head} is not finished (in_progress)"),
        ([{**RUN, "conclusion": "failure"}], "run 12 on HEAD {head} is not green (failure)"),
        ([{**RUN, "conclusion": "cancelled"}], "run 12 on HEAD {head} is not green (cancelled)"),
        ([{**RUN, "attempt": 2}], "run 12 on HEAD {head} is green at attempt 2, not attempt 1: a rerun is not evidence"),
        ([dict(RUN), {**RUN, "number": 13, "conclusion": "failure"}], "run 13 on HEAD {head} is not green (failure)"),
    ],
)
def test_a_head_whose_run_is_not_green_at_attempt_1_stops(made, runs, words):
    made.runs = runs
    assert words.format(head=made.head[:7]) in made.stop()


def test_a_gh_that_cannot_answer_stops(made):
    def broken(args):
        raise start.Stop("`gh` could not be started (no such file), so the start check cannot finish.")

    go, line = start.check(made.repo, gh=broken)
    assert (go, line) == (False, "STOP: `gh` could not be started (no such file), so the start check cannot finish.")
    go, line = start.check(made.repo, gh=lambda args: "<html>not json</html>")
    assert not go and "gh's list of HEAD's runs is not JSON" in line, line
    go, line = start.check(made.repo, gh=lambda args: json.dumps({"message": "Bad credentials"}))
    assert not go and line.startswith("STOP: the start check failed on its own fault"), f"an answer of another shape fails closed: {line}"


def test_a_live_gate_run_stops_and_a_stale_lock_does_not(made):
    lock = made.repo / ".gate" / "run.lock"
    write(lock, json.dumps({"pid": os.getpid(), "level": "full", "start": "2026-11-10T09:00:00"}))
    assert f"a gate run holds .gate/run.lock (level full, pid {os.getpid()}, started 2026-11-10T09:00:00)" in made.stop()
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    write(lock, json.dumps({"pid": gone.pid, "level": "full", "start": "2026-11-10T09:00:00"}))
    assert made.check()[0], "a lock left by a process that has ended holds nothing"
    write(lock, "{half a record")
    assert ".gate/run.lock is there and cannot be read" in made.stop()
    write(lock, json.dumps({"pid": str(os.getpid()), "level": "full"}))
    assert ".gate/run.lock is there and cannot be read" in made.stop(), "a record whose pid is not a number is a broken record, not a free lock"


def test_three_blocked_items_stop_and_two_do_not(made):
    items = made.repo / "docs" / "progress" / "items.json"
    for blocked, subject in ((2, "two blocked"), (3, "three blocked")):
        write(items, items_text(blocked))
        write(made.repo / "docs" / "research" / "next-session-prompt.md", prompt_text(git(made.repo, "rev-parse", "HEAD")))
        write(made.repo / ".gate" / "planner-ok", git(made.repo, "rev-parse", "HEAD"))
        commit(made.repo, f"P9: chunk 1 session A{blocked + 1} hand-off: {subject}")
        push(made.repo)
        if blocked == 2:
            assert made.check()[0], f"two blocked items are under the limit: {made.check()[1]}"
    assert "3 items are blocked (X0, X1, X2)" in made.stop()


def test_a_hand_off_note_that_says_stop_stops(made):
    note = made.repo / "docs" / "progress" / "handoff.md"
    write(
        note,
        note.read_text(encoding="utf-8")
        + "\n## Open points for Dwayne\n\n- **STOP**: the canvas-grab fault came back in step 4; no session before Dwayne reads it.\n",
    )
    write(made.repo / "docs" / "research" / "next-session-prompt.md", prompt_text(made.head))
    write(made.repo / ".gate" / "planner-ok", made.head)
    commit(made.repo, "P9: chunk 1 session A3 hand-off: stopped on the fault")
    push(made.repo)
    assert 'docs/progress/handoff.md says STOP: "- **STOP**: the canvas-grab fault came back in step 4; no session before Dwayne reads it."' in made.stop()


def test_the_one_ahead_cap_stops_a_second_unchecked_session(made):
    note = made.repo / ".gate" / "planner-ok"
    first = git(made.repo, "rev-list", "--max-parents=0", "HEAD")
    write(note, first + "\n")  # a commit of the branch, but two hand-offs back
    line = made.stop()
    assert f'the one-ahead cap: .gate/planner-ok names "{first}", neither HEAD {made.head[:7]} nor the hand-off before it, {made.earlier[:7]}' in line, line
    write(note, made.item + "\n")  # HEAD's parent is not a hand-off commit
    assert "the one-ahead cap" in made.stop()
    write(note, "\n")
    assert '.gate/planner-ok names "nothing"' in made.stop()
    note.unlink()
    assert ".gate/planner-ok is missing: the planner chat has not recorded the last hand-off it checked" in made.stop()
    # a branch whose only hand-off is HEAD: the sentence names HEAD alone
    write(note, made.item)
    answers = {"rev-parse": made.head, "log": f"{made.head}\0P9: chunk 1 session A2 hand-off: x\n{made.item}\0P9: chunk 1 A2 the item"}
    with pytest.raises(start.Stop) as stopped:
        start.planner_has_checked_all_but_the_last(made.repo, lambda args: answers[args[0]], made.gh)
    assert str(stopped.value).startswith(
        f'the one-ahead cap: .gate/planner-ok names "{made.item}", not HEAD {made.head[:7]}, the only hand-off on the branch; '
    )


def test_gits_own_hooks_not_set_stop_with_the_command_dwayne_runs(made):
    """The fourteenth stop (item M-R31's amendment (j), decisions 576 and 577): core.hooksPath unset or another folder,
    or a shim that differs from HEAD's, stops the start, naming the install command."""
    git(made.repo, "config", "--unset", "core.hooksPath")
    line = made.stop()
    assert "git's own hooks are not set" in line and "is unset" in line and "python tools/public_guard.py hooks install" in line, line
    git(made.repo, "config", "core.hooksPath", "elsewhere")
    assert "reads another folder" in made.stop()
    git(made.repo, "config", "core.hooksPath", "tools/githooks")
    (made.repo / "tools" / "githooks" / "commit-msg").write_bytes(b"#!/bin/sh\nexit 0\n")
    assert "the working tree is not clean" in made.stop()  # the first stop already holds a changed shim
    with pytest.raises(start.Stop, match="tools/githooks/commit-msg differs from HEAD's"):
        start.git_hooks_are_set(made.repo, made.gh, made.gh)
    git(made.repo, "checkout", "HEAD", "--", "tools/githooks")
    go, line = made.check()
    assert go, line


def test_a_missing_record_fails_closed(made, tmp_path, capsys):
    assert start.check(tmp_path / "nowhere", gh=made.gh) == (False, f"STOP: there is no folder {tmp_path / 'nowhere'}.")
    assert start.main(["--force"], repo=made.repo, gh=made.gh) == 1, "an argument is refused: the task never retries with different arguments"
    assert capsys.readouterr().out == (
        "STOP: tools/session_start.py takes --task, --route <B, C or F>, and --model <id> with --effort <level>, each once, and nothing else (got --force).\n"
    )
    # each record a stop reads, missing: that stop's own sentence (asked of the one check, the tree being changed here)
    for path, part, words in (
        ("docs/progress/items.json", start.fewer_than_three_blocked, "docs/progress/items.json (the items) is missing or cannot be read."),
        (
            "docs/progress/handoff.md",
            start.hand_off_note_does_not_say_stop,
            "docs/progress/handoff.md (the last session's hand-off note) is missing or cannot be read.",
        ),
        (
            "docs/research/next-session-prompt.md",
            start.branch_is_the_chunks,
            "docs/research/next-session-prompt.md (the next session's prompt) is missing or cannot be read.",
        ),
    ):
        (made.repo / path).unlink()
        with pytest.raises(start.Stop) as stopped:
            part(made.repo, lambda args: BRANCH, made.gh)
        assert str(stopped.value) == words
    write(made.repo / "docs" / "progress" / "items.json", '{"items": "none"}')
    with pytest.raises(start.Stop, match="cannot be read as the items' list"):
        start.fewer_than_three_blocked(made.repo, lambda args: BRANCH, made.gh)


def test_the_real_records_are_read_as_the_tools_write_them():
    verify = load("verify_report", TOOLS / "verify_report.py")
    assert start.HANDOFF_SUBJECT.pattern == verify.HANDOFF_SUBJECT.pattern, "the start check and the report check read a hand-off subject alike"
    first = start.header_line((REPO / "docs" / "research" / "next-session-prompt.md").read_text(encoding="utf-8"))
    found = start.HEADER.match(first)
    assert found, f"the committed prompt's header is not read: {first[:200]}"
    assert found["chunk"].startswith("phase-") and found["session"] and len(found["sha"]) >= 7
    assert not any(start.STOP_LINE.match(line) for line in prompt_text("abcdef1").splitlines()), "a sentence that ends with STOP is not a note saying STOP"
    for line in ("STOP", "- STOP: why", "* **STOP** why", "+ STOP why", "1. STOP: why", "  2) __STOP__: why", "## STOP", "> STOP"):
        assert start.STOP_LINE.match(line), f"a note's line starting with STOP after a list, heading, quote or emphasis mark says STOP: {line!r}"
    for line in ("- Stop: why", "- STOPPED by the guard", "- the run ended with STOP", "1.5 STOP"):
        assert not start.STOP_LINE.match(line), f"not a note saying STOP: {line!r}"


def test_the_build_tasks_page_holds_the_one_instruction_and_the_effort_setting():
    page = (REPO / "docs" / "testing" / "build-task.md").read_text(encoding="utf-8")
    for words in (
        "JJ CAD build session, route B (decisions 215, 266 and 318). One fixed instruction.",  # item M-R2: a task a route
        "Read this session's model and effort (the session tool's get_session on \"self\") and the plan's usage (its get_usage)",
        # M-R2's review, major 1: both windows are read, so a session on the other model marks an exhausted one
        "2. For each weekly window of that usage that reads 100 percent, mark its model out: \"Weekly · Fable\" is claude-fable-5-2's,"
        " \"Weekly · all models\" is claude-opus-5-5's.",
        ".venv\\Scripts\\python.exe tools/model_out.py mark <that model> --reset <that window's resetsAt>",
        "If a model you marked is this session's own: run .venv\\Scripts\\python.exe tools/session_mark.py release, print what was printed and end."
        " Otherwise go on to step 3.",
        # major 2: a fallback GO's model and level stand for the prompt's WHERE YOU RUN
        "The model and level the GO line names are the ones decision 318 gives this prompt now, the other model's while one's usage is"
        " out: read the prompt's WHERE YOU RUN against them.",
        # major 3: the two tasks' ticks apart, so one's session mark never stops the other's check
        "`jjcad-build` at minute 0 of each hour and `jjcad-build-fable` at minute 30",
        ".venv\\Scripts\\python.exe tools/session_start.py --task --route B --model <the model read> --effort <the effort read>",
        "run .venv\\Scripts\\python.exe tools/session_mark.py release",
        "If it prints STOP (exit code 1): print its sentence exactly as printed and end.",
        "If it prints GO (exit code 0): carry out docs/research/next-session-prompt.md",
        "`jjcad-build-fable`",
        '"modelSettings": {"claude-opus-5-5": {"effortLevel": "xhigh", "autoCompactWindow": 1000000}, "claude-fable-5-2": {"effortLevel": "medium", "autoCompactWindow": 1000000}}',
        "names its model and effort",
    ):
        assert words in page, f"docs/testing/build-task.md lacks: {words}"
    for stale in ("a GO run that ends at once on the wrong model releases it", "reads anything but `claude-opus-5-5` and `xhigh` ends there"):
        assert stale not in page, f"docs/testing/build-task.md still says: {stale} (M-R2's review)"
    template = (REPO / "docs" / "prompt-template.md").read_text(encoding="utf-8")
    assert "{{ROUTE}}, or the model and level a scheduled task's GO line names (decision 318)," in template, "M-R2's review, major 2"
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings.get("modelSettings") == {
        "claude-opus-5-5": {"effortLevel": "xhigh", "autoCompactWindow": 1000000},
        "claude-fable-5-2": {"effortLevel": "medium", "autoCompactWindow": 1000000},
    }, (
        "the project's settings set Opus 5.5's effort to xhigh (decisions 143, 266 and 318) and Fable 5.2's to medium, its default "
        "(decision 318, in place of decision 313's high), each without a typed step, and pin each build model's auto-compact window "
        "at 1M beside its effort (decision 551 (b), item M-R19)"
    )
    assert "effortLevel" not in settings, "a top-level effortLevel would set one level for every model, where each model has its own line (decisions 264 and 313)"
    # decision 551 (b): the top-level pin covers a later model version the per-model lines do not name
    assert settings.get("autoCompactWindow") == 1000000, "the project's settings do not pin the auto-compact window at 1M at the top level (decision 551 (b))"
    # decision 553 (e): automatic compaction is not switched off in the settings (decision 551 (b): only after measure M1)
    unset = [where for where, part in [("the top level", settings), *settings["modelSettings"].items()] if "autoCompactEnabled" in part]
    assert not unset, f"autoCompactEnabled is set at {unset}, which decision 553 (e) leaves unset"


# ---------------------------------------------------------------------------- the eleventh stop (item M-L, decision 269)

OTHER, OWN = "0f0e0d0c-aaaa-4bbb-8ccc-111111111111", "9a9b9c9d-eeee-4fff-8000-222222222222"


def head_time(made: Made) -> int:
    return int(git(made.repo, "log", "-1", "--format=%ct", "HEAD"))


def put_mark(made: Made, session: str, epoch: float) -> Path:
    path = session_mark.mark_path(made.repo, session)
    write(path, json.dumps({"session": session, "epoch": epoch, "start": "2026-11-10T21:19:09", "source": "startup"}))
    return path


def test_another_sessions_mark_newer_than_heads_hand_off_stops(made, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)
    epoch = head_time(made) + 60
    put_mark(made, OTHER, epoch)
    ends = session_mark.stamp(epoch + session_mark.MARK_HOURS * 3600)
    assert made.stop() == (
        f"STOP: another session is at work in the folder: session {OTHER} started {session_mark.stamp(epoch)} (its mark"
        f" .gate/sessions/{OTHER}.json) and no hand-off commit has followed it; the mark stops counting at {ends}, or once"
        " Dwayne deletes that file when that session is done."
    )
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")  # a run outside any Claude Code session has no mark of its own
    assert made.stop().startswith("STOP: another session is at work in the folder: ")


def test_the_asking_runs_own_mark_does_not_stop(made, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)
    put_mark(made, OWN, head_time(made) + 60)
    go, line = made.check()
    assert go, f"the asking run was stopped by its own mark: {line}"


def test_a_mark_that_heads_hand_off_follows_does_not_stop(made, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)
    put_mark(made, OTHER, head_time(made) - 60)  # that session started, then the hand-off commit at HEAD was made
    go, line = made.check()
    assert go, f"a mark the hand-off at HEAD followed still stopped the start: {line}"


def test_a_mark_older_than_its_hours_does_not_stop(made, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)
    # HEAD's hand-off made two days ago, a mark after it but MARK_HOURS and a minute old
    old = int(git(made.repo, "log", "-1", "--format=%ct", "HEAD")) - 2 * 86400
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--no-verify", "--amend", "--no-edit"],
        cwd=made.repo,
        check=True,
        env={**os.environ, "GIT_COMMITTER_DATE": f"@{old} +0000"},
    )
    git(made.repo, "push", "-q", "--no-verify", "-f", "origin", f"HEAD:refs/heads/{BRANCH}")
    put_mark(made, OTHER, time.time() - session_mark.MARK_HOURS * 3600 - 60)
    go, line = made.check()
    assert go, f"a mark past its {session_mark.MARK_HOURS} hours still stopped the start: {line}"
    put_mark(made, OTHER, time.time() - session_mark.MARK_HOURS * 3600 + 600)
    assert made.stop().startswith("STOP: another session is at work in the folder: "), "a mark within its hours counts"


@pytest.mark.parametrize("text", ["{not json", json.dumps({"session": OTHER}), json.dumps(["a list"]), ""])
def test_an_unreadable_mark_stops(made, monkeypatch, text):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)
    write(made.repo / ".gate" / "sessions" / "broken.json", text)
    line = made.stop()
    assert line.startswith("STOP: a session's mark .gate/sessions/broken.json cannot be read ("), line
    assert line.endswith("so another session may be at work in the folder; Dwayne deletes that file once no other session works there."), line


def test_a_task_run_that_stops_takes_its_own_mark_so_the_next_tick_is_not_held(made, monkeypatch, capsys):
    """M-L's review, blocker 1: each scheduled tick is a session of its own and leaves a mark at its start, so a tick
    that answered STOP and ended left a mark the next tick read as another session at work, and no tick answered GO
    again. With --task (the task's own command) a STOP takes the asking run's mark away: the run ends, it is not at
    work. A GO keeps it, and a check run by hand (no --task) still writes nothing."""
    planner_ok = made.repo / ".gate" / "planner-ok"
    planner_ok.unlink()  # stop 10 holds: the planner chat has not checked the earlier hand-off
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OTHER)  # tick 1
    first = session_mark.write_mark(made.repo, {"session_id": OTHER, "source": "startup"}, env={})
    assert start.main(["--task"], repo=made.repo, gh=made.gh) == 1
    assert capsys.readouterr().out.startswith("STOP: .gate/planner-ok is missing")
    assert not first.exists(), "a tick that stopped left its mark, which holds every later tick (stop 11)"
    write(planner_ok, made.earlier + "\n")  # the planner chat's check-in
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OWN)  # tick 2
    second = session_mark.write_mark(made.repo, {"session_id": OWN, "source": "startup"}, env={})
    assert start.main(["--task"], repo=made.repo, gh=made.gh) == 0, capsys.readouterr().out
    assert second.exists(), "a tick that answered GO is at work: its mark stays"
    # a check by hand writes nothing, even on STOP
    planner_ok.unlink()
    assert start.main([], repo=made.repo, gh=made.gh) == 1 and second.exists()
    assert start.main(["--other"], repo=made.repo, gh=made.gh) == 1
    assert capsys.readouterr().out.endswith("each once, and nothing else (got --other).\n")


# ---------------------------------------------------------------------------- the twelfth stop: the route (item M-R2, decision 318)

ROUTE_B = "| Route B: /model claude-opus-5-5, /effort xhigh |"
ROUTE_F = "| Route F: /model claude-fable-5-2, /effort medium |"
NOW = datetime.now(timezone.utc)


def go_line(made: Made, words: str) -> str:
    return f"GO: session A3's prompt (docs/research/next-session-prompt.md) on `{BRANCH}` at HEAD {made.head[:7]}; {words}."


def test_the_task_starts_a_prompt_of_its_own_route_on_the_model_and_effort_its_header_names(built, tmp_path):
    """Item M-R2: with --route the check stops on a prompt of another route, and with --model and --effort (the
    session's own readings) on a model or level that is not the header's; the GO line names what the session runs on."""
    made = built(tmp_path, route=ROUTE_F)
    assert start.check(made.repo, gh=made.gh, route="B") == (
        False,
        "STOP: the prompt is route F (claude-fable-5-2 at medium), not this task's route B: the route F task starts it (decision 318).",
    )
    assert start.check(made.repo, gh=made.gh, route="F") == (True, go_line(made, "route F: run on claude-fable-5-2 at medium"))
    assert start.check(made.repo, gh=made.gh, route="F", model="claude-fable-5-2", effort="medium")[0]
    for model, effort in (("claude-fable-5-2", "high"), ("claude-opus-5-5", "xhigh")):
        go, line = start.check(made.repo, gh=made.gh, route="F", model=model, effort=effort)
        assert not go and line == (
            f"STOP: this session runs {model} at {effort}, where the prompt (route F) asks claude-fable-5-2 at medium: the task's model or"
            " the settings' level is not the prompt's, so it ends here."
        ), line
    # a check by hand, without --route, names the route in its GO line too
    assert start.check(made.repo, gh=made.gh) == (True, go_line(made, "route F: run on claude-fable-5-2 at medium"))


def test_a_prompt_whose_header_names_no_route_or_two_stops_the_task(built, tmp_path):
    """Item M-R2: a prompt made before item M-R1 names no route, so the task cannot tell which model starts it; a check
    by hand without --route is as it was."""
    made = built(tmp_path)
    go, line = start.check(made.repo, gh=made.gh, route="B")
    assert not go and line == (
        "STOP: docs/research/next-session-prompt.md names no route in its header (a prompt made before item M-R1), so the task cannot tell"
        " which model starts it."
    )
    assert start.check(made.repo, gh=made.gh) == (True, f"GO: session A3's prompt (docs/research/next-session-prompt.md) on `{BRANCH}` at HEAD {made.head[:7]}.")
    two = built(tmp_path / "two", route=ROUTE_B + " Route F: /model claude-fable-5-2, /effort medium |")
    assert start.check(two.repo, gh=two.gh, route="B")[1] == "STOP: docs/research/next-session-prompt.md's header names 2 routes; a prompt names one (item M-R1)."
    odd = built(tmp_path / "odd", route="| Route F: /model claude-opus-5-5, /effort medium |")
    assert start.check(odd.repo, gh=odd.gh, route="F")[1] == (
        "STOP: docs/research/next-session-prompt.md's header names route F on claude-opus-5-5, not a route of decision 318 with its model (B, C or F)."
    )


def mark_out(made: Made, name: str, hours: float) -> None:
    """A mark whose reset is ``hours`` from the moment it is written: the checks that read it take the clock's time, so a
    mark dated from the module's ``NOW`` (its collection) went under a day away when a full gate held its tests for
    hours between the collection and this test (session PP59's closing gate, held 7 hours; S312)."""
    reset = datetime.now(timezone.utc) + timedelta(hours=hours)
    write(made.repo / ".gate" / f"{name}-out", json.dumps({"model": name, "reset": reset.isoformat()}))


def test_a_model_out_of_usage_passes_its_route_to_the_other_model_or_makes_it_wait(built, tmp_path):
    """Item M-R2 (decision 318): while .gate/fable-out stands a route F prompt runs on Opus 5.5 at xhigh if the reset is
    a day or more away and otherwise waits; while .gate/opus-out stands a route B prompt runs on Fable 5.2 at medium; a
    mark past its reset is gone; both out, or a mark that cannot be read, stops."""
    made = built(tmp_path, route=ROUTE_F)
    mark_out(made, "fable", 30)
    reset = model_out.standing(made.repo)["fable"].isoformat(timespec="minutes")
    go, line = start.check(made.repo, gh=made.gh, route="F")
    assert not go and line == (
        f"STOP: the prompt is route F, which runs on claude-opus-5-5 at xhigh while Fable 5.2's usage is out until {reset}; this task is"
        " route F's, and the route B task starts it (decision 318)."
    ), line
    assert start.check(made.repo, gh=made.gh, route="B", model="claude-opus-5-5", effort="xhigh") == (
        True,
        go_line(made, f"route F: run on claude-opus-5-5 at xhigh while Fable 5.2's usage is out until {reset}"),
    )
    mark_out(made, "fable", 5)
    reset = model_out.standing(made.repo)["fable"].isoformat(timespec="minutes")
    for route in ("B", "F"):
        assert start.check(made.repo, gh=made.gh, route=route)[1] == (
            f"STOP: the prompt is route F and Fable 5.2's usage is out until {reset}, under a day away: route F waits for the reset (decision 318)."
        )
    mark_out(made, "fable", -1)  # its reset has passed: the mark is gone
    assert start.check(made.repo, gh=made.gh, route="F")[0]
    # the day's edge (M-R2's review): a reset 24 hours away runs on Opus, a minute under waits
    write(made.repo / ".gate" / "fable-out", json.dumps({"model": "fable", "reset": (NOW + timedelta(hours=24)).isoformat()}))
    assert start.check(made.repo, gh=made.gh, route="B", now=NOW)[0]
    assert "under a day away" in start.check(made.repo, gh=made.gh, route="B", now=NOW + timedelta(minutes=1))[1]
    (made.repo / ".gate" / "fable-out").unlink()
    b = built(tmp_path / "b", route=ROUTE_B)
    mark_out(b, "opus", 2)
    reset = model_out.standing(b.repo)["opus"].isoformat(timespec="minutes")
    assert start.check(b.repo, gh=b.gh, route="B")[1] == (
        f"STOP: the prompt is route B, which runs on claude-fable-5-2 at medium while Opus 5.5's usage is out until {reset}; this task is"
        " route B's, and the route F task starts it (decision 318)."
    )
    assert start.check(b.repo, gh=b.gh, route="F", model="claude-fable-5-2", effort="medium") == (
        True,
        go_line(b, f"route B: run on claude-fable-5-2 at medium while Opus 5.5's usage is out until {reset}"),
    )
    mark_out(b, "fable", 40)
    assert start.check(b.repo, gh=b.gh, route="F")[1].startswith("STOP: both models' usage is out: Opus 5.5's until ")
    write(b.repo / ".gate" / "opus-out", "{")
    assert start.check(b.repo, gh=b.gh, route="B")[1].startswith("STOP: .gate/opus-out cannot be read (")


def test_the_command_line_takes_the_route_and_the_sessions_readings(built, tmp_path, capsys):
    made = built(tmp_path, route=ROUTE_B)
    assert start.main(["--task", "--route", "B", "--model", "claude-opus-5-5", "--effort", "xhigh"], repo=made.repo, gh=made.gh) == 0
    assert capsys.readouterr().out == go_line(made, "route B: run on claude-opus-5-5 at xhigh") + "\n"
    for args in (
        ["--route", "A"],
        ["--route"],
        ["--model", "claude-opus-5-5"],
        ["--route", "B", "--route", "F"],
        ["--task", "--task"],
        ["--task", "--route", "B"],  # M-R2's review: a route's task passes the session's readings, or the model check is skipped
    ):
        assert start.main(args, repo=made.repo, gh=made.gh) == 1, args
        assert capsys.readouterr().out.startswith("STOP: tools/session_start.py takes --task, --route <B, C or F>"), args


# ---------------------------------------------------------------------------- the thirteenth stop: the planner's answers (item M-R6, decision 311)


def answers(made: Made, *lines: str) -> None:
    write(made.repo / ".gate" / "planner-answers.md", "# The planner's answers\n\n" + "".join(f"{line}\n" for line in lines))


def test_the_build_stops_three_sessions_past_an_unread_answer(made):
    """Item M-R6 (decision 311): the start check refuses a fourth session while an answer is unread."""
    first = git(made.repo, "rev-list", "--max-parents=0", "HEAD")
    answers(made, f"- [ ] A1 2026-11-10 21:00 on {first[:7]}: decision 320: q? a. (reason: r; not taken: n)")
    assert made.check()[0], "two hand-offs since the answer: a third session may start"

    def gitfn(args):
        return start.run_command(["git", *args], made.repo)

    commit(made.repo, "P9: chunk 1 session A3 hand-off: K2 passed")
    with pytest.raises(start.Stop) as stopped:
        start.answers_are_read(made.repo, gitfn, made.gh)
    assert str(stopped.value) == (
        f"3 sessions have handed off since answer A1 (2026-11-10 21:00, on {first[:7]}), which Dwayne has not marked read in"
        " .gate/planner-answers.md: the build waits until he has (decision 311)."
    )
    answers(made, f"- [x] A1 2026-11-10 21:00 on {first[:7]}: decision 320: q? a. (reason: r; not taken: n)")
    start.answers_are_read(made.repo, gitfn, made.gh)  # read: no stop


def test_a_point_kept_for_dwayne_stops_at_once_and_an_unreadable_answers_file_fails_closed(made):
    """Item M-R6 (decision 311): what decision 295 keeps for Dwayne stops the build at once, read or not by a later
    session; a file the check cannot read stops it too."""
    answers(made, f"- [ ] K1 2026-11-15 20:00 on {made.head[:7]}: kept for Dwayne (money): Buy a second monitor?")
    assert made.stop() == (
        "STOP: .gate/planner-answers.md holds K1, not marked read: kept for Dwayne (money): Buy a second monitor? A point decision 295"
        " keeps for Dwayne stops the build until he has read it (decision 311)."
    )
    answers(made, "- [?] broken line")
    assert made.stop().startswith("STOP: .gate/planner-answers.md holds a line it cannot read")
    answers(made, f"- [x] K1 2026-11-15 20:00 on {made.head[:7]}: kept for Dwayne (money): Buy a second monitor?")
    assert made.check()[0]


def test_a_route_c_prompt_is_started_by_hand_and_a_raised_level_by_dwayne(built, tmp_path):
    """M-R2's review notes: no task runs route C, so its STOP says Dwayne starts it; a route F item's raised level is
    typed, so a task session at the settings' medium stops naming the /effort Dwayne types."""
    c = built(tmp_path, route="| Route C: /model claude-sonnet-5-5, /effort high |")
    assert start.check(c.repo, gh=c.gh, route="B")[1] == (
        "STOP: the prompt is route C (claude-sonnet-5-5 at high), not this task's route B: no task runs route C, so Dwayne starts it by hand (decision 318)."
    )
    raised = built(tmp_path / "raised", route="| Route F: /model claude-fable-5-2, /effort high |")
    line = start.check(raised.repo, gh=raised.gh, route="F", model="claude-fable-5-2", effort="medium")[1]
    assert line.endswith("so it ends here; a raised level is typed, so Dwayne starts this prompt by hand with /effort high."), line
