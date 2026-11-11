# Build session PL20 report (chunk 6b, 2026-11-10)

Build session PL20, the twentieth of chunk 6b, on `phase-2-chunk-6b` from PL19's closing commit `31c7e1f`. Model and effort: Dwayne set `claude-fable-5-2` with `/model` before pasting the prompt (decision 264); the session tool's `get_session` on `self` read "model": "claude-fable-5-2", "effort": "medium". The prompt named one item, M-K (decision 266), and the planner chat's notes gave the same order; M-K is built and passed. N23 and N25 to N30 are the next session's: the hand-off came with the prompt's items done, the context at about 25 percent. No real-input script ran; no golden changed. No red run.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `git remote -v` the origin on GitHub, `git worktree list` the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `31c7e1f` level with origin (`git rev-parse origin/phase-2-chunk-6b` after the fetch), its subject PL19's hand-off, its parent `e43b488` the prompt's header sha. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- PL19's closing run 735 (42920253687), attempt 1, green: `python tools/run_count.py 42920253687`: "2538 passed (headless 1897 in 401.24 s, ui 641 in 1584.38 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, exit 0. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 56.2 fps".
- Quick gate at setup: "quick: 13 passed in 9.47 s". No full gate at setup: PL19's closing tree has its full record `8dd14d68d59d` (2556 passed in 859.38 s, S78) and its green run.

## Step 0

- `docs/research/planner-decisions.md` numbered no decision above 268 ("there is no new decision, so your first docs commit records none"): nothing recorded. STATUS.md's PL19 hand-off row filled from run 735.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: run 735's counts | `4419d94` | quick: 13 passed in 9.48 s | 736 (42926474178), attempt 1, green, 1897 passed in 418.96 s, ui skipped |
| M-K: the scheduled task's start check | `8313a46` | quick: 173 passed in 92.96 s; full: 2578 passed in 894.57 s | 737 (42927694358), attempt 1, green, 1919 passed in 378.47 s, ui skipped |
| M-K review: the index untouched, STOP after any list mark, a broken lock stops; M-K passed | `f39e4cd` | full: 2578 passed in 892.12 s | 738 (42933303631), attempt 1, green, 1919 passed in 370.05 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

M-K, what was built (S125, S126):

- `python tools/session_start.py` prints one line, `GO: ...` (exit 0) or `STOP: ...` with its reason (exit 1); standard library, `git` and `gh` only; it changes nothing (no fetch, no file written, every git call with `--no-optional-locks`). Its ten stops in decision 266's order: the tree not clean or a stash held; the branch not the chunk's (the prompt's header names it after `Step:`); HEAD not level with origin (`git ls-remote`); HEAD's subject not a session's hand-off; the prompt's header sha not HEAD's parent; HEAD's run of `tests.yml` not green at attempt 1 (every listed run completed, success, attempt 1); `.gate/run.lock` held by a live process; three items blocked; `docs/progress/handoff.md` saying STOP (a line that starts with the word in capitals after any list, heading, quote or emphasis mark); the one-ahead cap (`.gate/planner-ok`, read stripped, names neither HEAD nor the hand-off commit before it on the first-parent line). A part it cannot read (no `gh`, no prompt, a broken record, an argument) is a STOP saying so.
- On this folder with M-K's work uncommitted it printed "STOP: the working tree is not clean: 6 changed or untracked file(s), the first `.claude/settings.json`" and exited 1. It is not run on the closing commit by this session: `.gate/planner-ok` is the planner chat's to write, so it would stop on the cap.
- The tests: `tests/unit/test_session_start.py`, 22, headless, on a temporary repository with a bare origin and recorded `gh` output. Seen failing first (`.gate/pl20-mk-stub.log`): with no stop checked, "18 failed, 4 passed", each stop's test on "the check let a session start: GO: ..."; with the check always answering STOP, "19 failed, 3 passed", the GO test on "nothing stops this repository, yet the check said: STOP: stubbed"; the page-and-settings test before the page was written, on 'docs/testing/build-task.md lacks: "modelSettings"'. Each stub restored ("restored: True"); `git grep -n --untracked STUB -- jjcad tests tools` empty after each.
- `docs/testing/build-task.md`: the task's one fixed instruction, the check's stops, how a note says STOP, the one-ahead cap, the set-up steps for the planner chat. The effort without a typed step: `.claude/settings.json` gains `"modelSettings": {"claude-opus-5-5": {"effortLevel": "xhigh"}}`, the per-model key of Claude Code's settings reference (code.claude.com/docs/en/settings-reference and /model-config, read through two research subagents, whose quotes are excerpts and are on the page). Not proved on an Opus run: this session ran on Fable. The instruction's step 3 therefore reads the session's model and effort first and ends a run that is not `claude-opus-5-5` at `xhigh`: an addition to decision 266's instruction (S125 (7)).
- `CLAUDE.md`'s command table gains the check's row.
- Does the page need a step it lacks (the planner chat's question)? One: step (1) of its set-up, the planner chat writing `.gate/planner-ok` before the first run, since a missing file stops every start. It is on the page.

## Real-input runs

- None: M-K is a method item with headless tests. The three full gates ran the UI tests under the idle-input check; none was stopped.

## Goldens promoted

- None. Every full gate compared the 18 screen goldens ("goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared").

## Reviewer rounds (decision 138)

- M-K, one round on `4419d94..8313a46` (`.gate/review/M-K.diff`): VERDICT PASS, 0 blockers, 0 majors, 6 notes. It found none of the states asked about printing GO (a detached HEAD, a merge commit as HEAD, an abbreviated or wrong-case sha in `.gate/planner-ok`, an unpushed or diverged branch, two runs, a `gh` answer of another shape), each stop's test failing with that one stop removed, and the committed hooks still loading with the `modelSettings` line in the file (its own guard hook fired at `8313a46`).
- Taken in `f39e4cd`, each with a test seen failing first: (1) `git status` could refresh `.git/index`: every git call carries `--no-optional-locks`, the test compares the index's bytes (with the flag taken out: "the start check rewrote .git/index (git runs with --no-optional-locks)", `.gate/pl20-mk-review-stub.log`); (2) a `+` or numbered list item starting with STOP did not stop ('+ STOP why' not read); (3) a `run.lock` whose pid is not a number read as free: now a STOP; (4) the cap's sentence with no earlier hand-off read "neither HEAD aab5c02;".
- Answered (S126): (5) the instruction's model-and-effort read rests on `get_session` giving `effort` in a scheduled run: first seen on Dwayne's watched run; a missing field ends the run without harm; (6) no test runs the real `gh`: the check's own command answered with the `attempt` field twice this session (runs 735 and 737).
- No second round: no blocker.

## Session-settled entries

- S125: M-K as built, and what decision 266 left to the session (eight points: the chunk's branch from the header; `ls-remote`; every listed run; the STOP line's form; the hand-off before HEAD; failing closed; the effort by `modelSettings` in the project's settings; the session after a STOP).
- S126: M-K's review, one round.

## Method changes

- None this session.

## Open points

- For the planner chat: `.claude/settings.json`'s `modelSettings` line is not proved on an Opus run, and the instruction's step 3 ends a run that is not Opus 5.5 at xhigh, an addition to decision 266's instruction (S125 (7)).
- For the planner chat: `.gate/planner-ok` is written before the task is switched on (S125 (5)).
- The planner chat's note on p2c6 step 20 (its line drawn in no run until N22, no check noticing) is in `docs/progress/handoff.md`'s "For a later script pass" list.
- Next: N23, then N25 to N30. `items.py pass M-K` recorded "M-K passed: 8313a46, f39e4cd; full 2578 passed in 892.12 s".
- The next prompt: `python tools/make_prompt.py` on `f39e4cd` (run 738 green): "18 claims checked, 0 FAIL", 1107 words, session PL21 with N23 and N25 to N28.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `1cb6910c6a53`, S78): "full: 2578 passed in 893.21 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (-291, 772) before and (-291, 772) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl20-report.md --branch phase-2-chunk-6b` on this report before its commit: "25 claims checked, 0 FAIL".
