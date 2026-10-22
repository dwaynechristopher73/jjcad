# Next session prompt (copy-paste)

Written by session 4c at its hand-off on 2026-10-22. Session 4c delivered Fix A (`1513b26`, tangent from an existing arc's end) and Fix B root 1 (`ff31540`, a Command-panel dialog scrolls inside its dock), held Fix B root 2 as a patch, and stopped early inside Fix B with two faults open (the canvas-grab fault and the real-cursor fault). The next session is **4d**.

```
[From: Session 4c hand-off | Step: Phase 2 chunk 4, session 4d (two open faults, then the rest of the p2c4 fixes, rerun, checklist) | phase-2-chunk-4 @ the session 4c hand-off commit]

WHERE YOU RUN. This session must run on Dwayne's Windows PC in C:\Users\dwayn\Documents\jjcad. Before anything else, print the output of `pwd`, `python -c "import platform; print(platform.platform())"` and `git remote -v`. If the platform is not Windows, or you are in a cloud container or a fresh clone, STOP and say so. Do nothing else.

SETUP (show the output of each command):
1. `git status -sb` and `git stash list`. Expected: on phase-2-chunk-4, nothing modified or untracked, no stash. If anything is, STOP and list it. Do not discard, stash or commit it.
2. `git pull --ff-only`, then `git rev-parse HEAD`: it must be the last commit on origin/phase-2-chunk-4, the run 181 fix ("P2: run 181 fix, ...") right after the session 4c hand-off commit. If the pull is not a fast-forward, STOP and report.
3. `git branch --show-current` must print phase-2-chunk-4.
4. Confirm the Actions run on the hand-off commit is green and read its "N passed" from the log (`gh run view <id> --log`); record it in STATUS.md.
5. Run the full local pytest with .venv\Scripts\python.exe -m pytest and nothing else while it runs. Expected: 1194 passed, no skip. Fix B root 2 is NOT applied yet (it is a patch). If anything fails, STOP and report it with the failure lines.
6. Read CLAUDE.md, STATUS.md (chunk 4: the session 4c decisions, the build table's session 4c rows, the session 4c runs, the known-issue entry, the session 4c hand-off), tools/spikes/canvas_grab/README.md, handson_out/p2c4/REPORT.md, docs/research/fusion-parity-backlog.md, and reference sections 9.3 and 5.11.

ORDER OF WORK (Dwayne's decisions, 2026-10-22):

1. THE CANVAS-GRAB FAULT (one fault, not three flakes). The three tests: test_sketch_chunk3_dimension_tool.py::test_one_line_by_cursor_zone_with_the_preview_and_the_tool_repeats_until_escape_or_enter, test_sketch_chunk4_arcs.py::test_center_point_arc_sweep_follows_the_cursor_both_ways, test_sketch_chunk4_arcs.py::test_the_parameters_table_takes_a_sweep_as_an_angle. Session 4c's findings and the tools are in STATUS.md and tools/spikes/canvas_grab/. It is not reproduced on demand yet. Before more runs, give Dwayne a short summary of what was ruled out and ask how to catch it (session 4c's suggestion: keep the trace plugin on for local full runs until it catches a failure with its two PNGs). Then: find whether the grab is taken before the canvas repainted after the change (a test-side race) or the app does not redisplay; prove it on demand (old code failing, the fix passing); fix the shared helper once (in its own commit) or the app's redisplay path (test first, its own commit). The tests come off the open list only if the root cause covers them; record which.

2. THE REAL-CURSOR FAULT (tests/ui/test_e2e_window.py::test_window_survives_navigation_dock_and_resize_interactions, failed twice in session 4c; the stop rule applies). Prove the cause on demand with tools/spikes/canvas_grab/interfere.py (move the pointer, or bring another window to the front, during the 3 s wait at test_e2e_window.py:113). Fix the cause: if something else took the pointer or the foreground, the test detects it and fails with a plain message saying so ("the pointer was moved outside the test", "another window took the foreground"), never a silent timeout (a draft: tools/spikes/canvas_grab/real_pointer_draft.py); if the canvas does not see a real hover, fix the app. Each fix in its own commit, test first.

3. FIX B ROOT 2: `git apply tools/spikes/canvas_grab/session4c_fix_b2.patch` (the command-line prompt shortened to its room), check it, rerun the full suite, and commit it with the message recorded in STATUS.md's session 4c decisions (seen failing first: the prompt a plain QLabel again gave frame (8, 8, 1813, 704)). Delete the patch file in that commit.

4. FIX B ROOT 3: side-dock minimums never add up past the screen (the strip and Parameters shown: 706 > 689 px measured). Plan in STATUS.md. Test: the third case in tests/ui/sketch/test_sketch_window_fits_screen.py at 1366x768 and 1024x728; the whole UI suite at 1024x728 (a dock changes).

5. FIX C (two commits): exploded text joined (badge-less point-to-point coincidents between piece ends that meet; joints between two fixed pieces satisfied by construction in the backend, so the pieces stay solver constants; the "JJ CAD 42" timing test stays under 50 ms on this PC, else STOP and report); then the stale selection label after Explode (editor.py:151 prunes without notifying). Tests: no hollow-dot pixels along the exploded letters, the profile fill unchanged, the timing test, the label after Explode. Mark backlog P18 built.

6. FIX D: no palette message on Finish Sketch; a "Sketch Palette" View menu entry with its tick; a palette closed with its X stays closed until the View menu turns it on (a tool starting or ending does not reopen it); the automatic show on entering a sketch and hide on Finish stay. One test, real input: close it, start and end a tool, it stays closed; the View menu entry brings it back; Finish Sketch shows no palette message.

7. Rerun p2c4 in full with tools/handson_check.py (steps 0 to 16 and the Confirm rows; steps 2, 12, 14 and 15 expected to PASS; step 12 also checks the exploded letters show no rings and the label refreshes). Review the report screenshot by screenshot, update STATUS.md, give Dwayne the short numbered p2c4 checklist with expected results, and STOP. A new FAIL is reported with its root cause and the Fusion behaviour it should match; not fixed unless Dwayne says so. Do not merge.

RULES FOR THE WHOLE SESSION:
- Every commit is pushed alone, and its run must be green before the next push. Keep working locally while a run goes.
- Every new test is seen failing first (feature stubbed or reverted by a script, then restored and `git diff --stat` checked; match CRLF line endings), and the commit message says how. Right-sized tests; new UI tests also at JJCAD_TEST_SCREEN=1024x728, the WHOLE UI suite there when a menu, dock or panel changes.
- A red run gets its fix in its own commit naming the run, with the cause from `gh run view <id> --log-failed` recorded in STATUS.md.
- Fusion-first; anything not in the reference or departures 1 to 35 is labelled departure 36 or higher; a Fusion behaviour found missing goes into the parity backlog; a new defect found on the way is reported to Dwayne before it is fixed.
- Edit files with the Edit tool or a Python script file; never PowerShell Get-Content/Set-Content, long quoted heredocs or quoted python -c one-liners. Commit messages through a file (`git commit -F`), checked for placeholder text.

HAND-OFF: after the checklist, or earlier at an item boundary if your context passes about half its limit: record it in STATUS.md, update CLAUDE.md's "Next step", write the next prompt here if you stop early, commit, push, wait for the run, and report: branch, final sha, `git status -sb`, the local pytest count, the p2c4 PASS / FAIL / NEEDS-HUMAN counts (if rerun), and a table of every run of the session (number, commit, attempt, result, "N passed" from the log). If you stopped early, end the report with the next-session prompt in a fenced code block.
```
