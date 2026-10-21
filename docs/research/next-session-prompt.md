# Next session prompt (copy-paste)

Written by session 3d at its hand-off on 2026-10-21. Session 3d delivered the two review fixes (step 0(a), double-click Edit Text; step 0(b), fixed geometry held as solver constants) and item 13 (the command line), so the next session is **4 (items 14, 15, 16 and the `p2c4` checklist)**, the last of chunk 4.

```
[From: Session 3d hand-off | Step: Phase 2 chunk 4, session 4 (items 14, 15, 16 and the p2c4 checklist) | phase-2-chunk-4 @ the session 3d hand-off commit (after efabc67), the run on it to be checked green first]

WHERE YOU RUN. This session must run on Dwayne's Windows PC in C:\Users\dwayn\Documents\jjcad. Before anything else, print the output of `pwd`, `python -c "import platform; print(platform.platform())"` and `git remote -v`. If the platform is not Windows, or you are in a cloud container or a fresh clone, STOP and say so. Do nothing else.

SETUP (show the output of each command):
1. `git status -sb` and `git stash list`. Expected: on phase-2-chunk-4, no modified or untracked files, no stash. If anything is modified, untracked or stashed, STOP and list it. Do not discard, stash or commit it.
2. `git pull --ff-only`, then `git rev-parse HEAD`; it must be the session 3d hand-off commit (the commit after efabc67, message "P2: chunk 4 session 3d hand-off after item 13 (docs only)"). If the pull is not a fast-forward or HEAD is anything else, STOP and report.
3. `git branch --show-current`: phase-2-chunk-4.
4. Check the Actions run on the hand-off commit is green with `gh run list --branch phase-2-chunk-4 --limit 3` and read its count with `gh run view <id> --log | findstr "passed"`; record it in STATUS.md. If it is red, its fix is the first commit (its own commit naming the run, cause from `gh run view <id> --log-failed` in STATUS.md).
5. Run the full local pytest with .venv\Scripts\python.exe -m pytest. Expected: 1153 passed, zero skips. If anything fails, stop and report before writing any code.
6. Read CLAUDE.md, STATUS.md (chunk 4: the build-state table, "Session 3d hand-off", the session 3c and 3d decisions, the known issues), docs/PHASE2-PLAN.md (chunk 4 "Approved build order", items 14 to 16, the p2c4 hands-on steps and Confirm rows, departures 1 to 35 with 24 withdrawn) and docs/research/fusion-sketcher-reference.md sections 5.11 and 16.

OPEN REVIEW ITEMS (Dwayne decides; do not build on a guess): departure 32(j) (the Font field an editable list of the installed families) was not named in the 2026-10-21 review; departures 33, 34 and 35 (session 3d, item 13: typed points exact with no snap or constraint; @ from the last point placed, clicked or typed, else the origin, and only the three coordinate forms read; the strip's prompt, dock title, keyboard and alias list) are labelled for his review. If Dwayne's answers are in the prompt that starts the session, record them in the plan's departures list and STATUS.md in the first commit; a change he asks for is its own commit, test first, before item 14.

ITEM 14: Parameters carry-overs. One commit.
- Model parameters renamed: RenameParameter sets Dimension.name, the ID stays, every expression that refers to the old name follows; the Parameters table's Name cell is editable on model rows (real typing, Tab between cells); a name already used, or not a valid name, is refused in plain English.
- The table loses AnyKeyPressed: with a row selected (no cell being edited), a tool letter starts the tool (L starts Line) and no cell editor opens, judged on pixels; double-click and F2 still edit a cell.
- Tests: real-input UI tests (rename d1 to side, the expression d1 / 2 becomes side / 2 on screen; a row clicked then L starts Line with no cell editor), seen failing first; the text-entry check on a cell being edited still passes; run every new UI test at JJCAD_TEST_SCREEN=1024x728 too.

ITEM 15: tests/unit/test_api_1_9.py. One commit. Headless, as test_api_1_8.py was to chunk 3: register_sketch_entity (a toy entity picked, boxed, described; an unregistered type refused in plain English), EntitySpec.pieces, register_snap (a finder under a built-in's ID replaces it; an unknown group refused), register_tool_subtype, the count field, register_command_alias (any case; an unknown alias's plain message), SketchTool.typed_point and prompt, ConstraintSpec.explain, the text and B-spline sketch API (add_text, add_bspline). Each test seen failing against a stub.

ITEM 16: Hands-on p2c4. Probe additions where the steps need them, tools/handson/p2c4.py with the plan's p2c4 steps 0 to 16 and its Confirm rows exactly as approved, step 10 as changed on 2026-10-20 (a spline through four clicks ended by the check, Enter ends the tool, handles on selection and a clicked fit point's handle, a second spline dropped by Esc with nothing made, Close Spline from the list), step 12 covering departure 32 as accepted and changed on 2026-10-21 (s types an s and opens nothing, JJ read by OCR, holes in a surrounding rectangle's fill (U18), the frame drawn dashed with its corner points, a double-click on the letters opens Edit Text with the string, font and height filled in and OK changes the letters, the right-click Edit Text entry still there, Explode Text gives green fixed curves and a double-click on them opens nothing), step 14 the command line (View menu Command line with its tick and the strip above the timeline; L, 0,0, @40,0, @30<90, Esc; Enter on the empty strip repeats Line; s in the strip opens no search; an unknown alias reads a plain message). Run it with tools/handson_check.py, review the report in handson_out/ screenshot by screenshot, update STATUS.md, then give Dwayne the short numbered p2c4 checklist with expected results and STOP. Do not merge; the merge waits for his hands-on check.

RULES FOR THE WHOLE SESSION:
- Every commit is pushed alone, and its run must be green before the next push.
- Every new test is seen failing first (feature stubbed or reverted), and the commit message says how.
- Every new UI test also runs at JJCAD_TEST_SCREEN=1024x728 before its commit; a commit that changes the toolbar, a menu or a dock runs the WHOLE UI suite there.
- A red run gets its fix in its own commit naming the run, with the cause from `gh run view <id> --log-failed` recorded in STATUS.md.
- Anything not in the reference or in departures 1 to 35 (24 withdrawn) means stop and label it as departure 36 or higher. Never build it silently.
- Edit files with the Edit tool or a Python script file, never PowerShell Get-Content/Set-Content, and not long quoted bash heredocs (they break here). A fail-first stub is applied and restored by a script, then `git diff --stat` is checked.
- Commit messages go through a file (`git commit -F`): PowerShell splits a -m message with quotes in it.

HAND-OFF: at the end of the session (after the checklist), or earlier at an item boundary if your context passes about half its limit:
1. Record the hand-off in STATUS.md, and update CLAUDE.md's "Next step" line.
2. If you stop before the checklist, write the complete copy-paste prompt for the items left to docs/research/next-session-prompt.md, overwriting it.
3. Commit, push, and wait for that run to be green.
4. Report: branch, final sha, `git status -sb`, local Windows pytest count, and a table of every run this session (number, commit, attempt, result, "N passed" count read from the log).
5. If you stopped early, END THE REPORT WITH THE NEXT-SESSION PROMPT INSIDE A FENCED CODE BLOCK.
```
