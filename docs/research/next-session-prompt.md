# Next session prompt

Written by chunk 5 session 1 at its hand-off on 2026-10-24. Session 1 recorded Dwayne's approval of the chunk 5 build order, finished item 0 (housekeeping) and item 1 (spikes F to J), and **stopped at spike J's stop rule**: the build order's mirror form for two arcs (chunk 2's Symmetric: both end pairs mirrored plus equal radius) names a false redundancy at exactly a 180 degree sweep, so a mirrored slot's half-turn end caps are named redundant (`STATUS.md`, "Chunk 5 spikes", J; `tools/spikes/sketch_pattern_mirror.py`). Item 2 was not started. `STATUS.md`, chunk 5, "Session 1 hand-off", has the table and the decisions needed.

**No session runs until Dwayne has decided** the questions in `STATUS.md`'s hand-off (the arc mirror form; a pattern copy's size; the copy cap; a filleted line's length dimension; the latent Symmetric defect). The Project review chat writes the next prompt from his answers. Item 2 does not depend on those answers, so a draft for it follows; the review chat completes the DECISIONS block (or replaces the whole draft) before Dwayne pastes it. `HANDOFF_SHA`, `HANDOFF_RUN` and `HANDOFF_COUNT` stand for the hand-off commit's sha, its Actions run and its pass count, which a file cannot hold for the commit that adds it; session 1's report gives the prompt with them filled in.

---

[From: Project review chat | Step: Phase 2 chunk 5, session 1b (item 2) | phase-2-chunk-5 @ HANDOFF_SHA, run HANDOFF_RUN green HANDOFF_COUNT]

WHERE YOU RUN. This session must run on Dwayne's Windows PC in C:\Users\dwayn\Documents\jjcad. Before anything else, print the output of `pwd`, `python -c "import platform; print(platform.platform())"` and `git remote -v`. If the platform is not Windows, or you are in a cloud container or a fresh clone, STOP and say so. Do nothing else. No other Claude Code session may be working in this folder; if `git status` shows work in progress on any branch, STOP.

DECISIONS (Dwayne, from the Project review chat): TO BE FILLED. If this line still reads "TO BE FILLED", STOP: the prompt is a draft.

SETUP (show the output of each command):
1. `git status -sb` and `git stash list`: no modified or untracked files, no stash; otherwise STOP and list them.
2. `git checkout phase-2-chunk-5`, `git pull --ff-only`; `git rev-parse HEAD` must start with `HANDOFF_SHA`; `git branch --show-current` printed before the first commit.
3. `gh run list --branch phase-2-chunk-5 --limit 3` shows run HANDOFF_RUN on `HANDOFF_SHA` as success; `gh run view <its id> --log | findstr "passed"` reads `HANDOFF_COUNT passed`.
4. `pip install -e ".[dev]"` inside `.venv` (spike F pinned `pyclipr==0.1.8`; check `python -c "import pyclipr"`).
5. Full local pytest, traced (`-p trace_diag` from `tools/spikes/canvas_grab/trace_diag.py`), `.venv\Scripts\python.exe -m pytest`, nothing else running; tell Dwayne first to leave the mouse and keyboard alone and keep the Claude window off the test monitor. Expected HANDOFF_COUNT passed, zero skips, no trace written. Any failure: STOP and report.
6. Read docs/kb/INDEX.md, docs/kb/07-tricky-code-solutions.md and 07-tricky-code-solutions-a.md, the chunk 5 section of docs/PHASE2-PLAN.md (the approved build order and its "Approval" corrections), STATUS.md's chunk 5 section (the spike notes F to J and the hand-off), and the docstrings of tools/spikes/sketch_trim.py and sketch_offset.py.

SESSION 1b: item 2 as the approved build order gives it, with spike G's findings: an `ellipse_arc` entity type (PlaneGCS's arc of ellipse, 7 degrees of freedom) for a cut ellipse, in schema 6 with `Constraint.params`; a trimmed fit-point spline keeps its segment's poles and knots (never interpolated again); the extended-crossing search per hovered curve, made on its first hover after a commit and kept until the next (its timed test from spike G's 9.4 ms at 400 entities, two tiers); a crossing within 1e-6 mm of an end is at the end. Headless tests only, every new test seen failing first; `tests/data/*_v5.jjcad` written by the old code before the bump (KB A15's method); solver cases from 141. Hand-off after item 2.

STANDING RULES (CLAUDE.md applies in full). Every commit pushed alone, its Actions run green before the next push (work on locally meanwhile; never idle); a red run fixed by the next commit, which names the run; every new test seen failing first via a stub script with the STUB markers checked gone before the commit; no new test moves the real pointer; every new UI test also run at `JJCAD_TEST_SCREEN=1024x728` before its commit; timing limits in the two renderer tiers with the figure printed; `python tools/kb_gen.py` before every commit that touches code or tests (the module map counts lines, the test inventory counts tests); commit messages through a file, checked for placeholders; Fusion-first: a behaviour that cannot be built as the reference says stops the session and is reported, never worked round. Edit files with the Edit tool or a Python script, never PowerShell Get-Content/Set-Content.

HAND-OFF. After item 2 (or earlier at an item boundary if your context passes about half its limit): record the hand-off table in STATUS.md, commit, push, wait for green; then write the next session's prompt here for session 2 (items 3, 4, 5) and put it in your report, with this prompt's WHERE YOU RUN guard, a SETUP block with the new HEAD sha, run id and count, the STANDING RULES and the END line. Do not continue past the hand-off in this session.

REPORT (plain words, short): every commit with its run (number, attempt, result, "N passed" from the log); what item 2 delivered; the hand-off table; the next-session prompt.

END OF PROMPT. If this line did not reach you, STOP.
