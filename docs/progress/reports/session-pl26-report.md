# Build session PL26 report (chunk 6b, 2026-11-12)

Build session PL26, the twenty-sixth of chunk 6b, on `phase-2-chunk-6b` from `6e67a27`. Model and effort: Fable 5.2 (decision 264); the session tool's `get_session` on `self` gave "model": "claude-fable-5-2", "effort": "medium". Step 0 recorded decisions 282 to 284 with their edits. Four items passed, in the prompt's order: M-N, F16, M-M, F23. F15, F20, F21 and F22 are left. No red run. The context was never summarised.

Context readings (`mcp__ccd_session_mgmt__get_usage`, `percentUsed`): 12 at setup; 22 at F16's start; 34 before F16's confirming hands-on runs; 35 at M-M's start; 38 at F23's start; 43 before F23's full gate; 46 at the hand-off. Decision 284 bound the session from its setup: no item was started past 40 percent and none passed 50. From 22 percent on no turn ended on a wait longer than a full gate or a whole p2c6b run (about 30 minutes), M-N's caution (S160).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, "Windows-11-10.0.26300-SP0", the origin on GitHub, the main checkout alone (`tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b", exit 0), status clean, no stash. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- The HEAD check did not hold as written, and that was settled, not a stop (S159): HEAD was `6e67a27`, a docs-only commit, not a closing commit, and `python tools/session_start.py` printed "STOP: HEAD's subject is not a session's hand-off". The planner chat's file for PL26 names this in its first lines; `git rev-parse HEAD^` was the header's `ea9895e`, HEAD level with origin.
- HEAD's run 776 (43266227935), attempt 1, green: `python tools/run_count.py 43266227935`: "2007 passed in 471.76 s", ui skipped; in STATUS.md's PL25 table since step 0.
- Install by `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 9.99 s". No full gate at setup: `ea9895e` has its full gate in STATUS.md's row and its green run 775 (43260246814) with the ui job, and HEAD added five docs files to it (S159).

## Step 0

- Decisions 282 to 284 recorded word for word in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 284 stand."), with their edits: items M-N, F23, F21 and F22 placed in `docs/progress/items.json` and the chunk's SPEC; Confirm row U108 gains decision 283's line; backlog rows P70 and P71; decision 284's context line in CLAUDE.md's hand-off rule (outside the invariants block) and in `docs/prompt-template.md`; in `2868ef9`.
- PL25's report names M4 under "Method changes", as the planner chat's file asked: `python tools/verify_report.py docs/progress/reports/session-pl25-report.md --branch phase-2-chunk-6b` read "43 claims checked, 1 FAIL" before and "43 claims checked, 0 FAIL" after.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 282 to 284, four items placed, run 776's counts | `2868ef9` | quick: 13 passed in 9.81 s | 777 (43271579938), attempt 1, green, 2007 passed in 447.52 s, ui skipped |
| M-N: the app's two summarising points, a context line proposed (docs only) | `a748d2a` | quick: 13 passed in 10.47 s; full: 2728 passed in 972.64 s | 778 (43273312395), attempt 1, green, 2007 passed in 489.88 s, ui skipped |
| F16: the Value column in the design's unit | `46322d4` | quick: 1397 passed in 763.38 s | 779 (43279685579), attempt 1, green, 2007 passed in 484.6 s, ui skipped |
| F16: 30 hands-on goldens promoted on purpose | `72a9d1a` | full: 2729 passed in 976.01 s; screen: 722 passed in 693.95 s | 780 (43292750027), attempt 1, green, 2007 passed in 442.26 s, ui skipped |
| F16 review: the notes taken, exact Value checks in p2c3 and p2c4 | `f9d14e6` | full: 2729 passed in 985.14 s | 781 (43307589991), attempt 1, green, 2007 passed in 445.55 s, ui skipped |
| M-M: p2c3's dimension texts checked by the app's own text and its glyphs | `b0fb16a` | full: 2730 passed in 977.38 s | 782 (43313374787), attempt 1, green, 2008 passed in 386.9 s, ui skipped |
| F23: the probe's question no longer leaves an origin plane lit | `309391e` | full: 2731 passed in 977.17 s | 783 (43317244178), attempt 1, green, 2008 passed in 513.39 s, ui skipped |
| F23 review: a test for the scene with no pointer place | `b69c1e0` | full: 2732 passed in 981.23 s | 784 (43331197410), attempt 1, green, 2008 passed in 287.28 s, ui skipped |

What each item is:

- **M-N** (S160; `items.py pass`: "M-N passed: a748d2a; full 2728 passed in 972.64 s"). Claude Code's model-config page: "Models running with a native 1M window compact before the window fills, at about 967K tokens by default"; `get_usage` reads `autoCompactsAtPercent: 97`. Its settings reference, `idleCompaction`, on by default: a conversation whose context "has reached the token threshold, which you can change from its default of 200,000" and for which "about an hour has passed since the last request" is summarised at the next message. The folder's transcripts hold three summaries in all, each marked `"trigger": "auto"` and `"precomputed": true`, each written 55 minutes after the session's last request while it waited on a background task: an Opus 5.5 session on 2026-10-24 at 573,613 tokens, PL24 at 482,318, PL25 at 592,608. None was near the window's point, so the 70 percent line was never the fault. No setting and no rule changed; the proposal is an open point below. The figures are in `docs/testing/build-task.md` too.
- **F16** (S162, S163, Confirm row U110; "F16 passed: 46322d4, 72a9d1a, f9d14e6; full 2729 passed in 985.14 s"). `value_label` in `jjcad/plugins/sketch/parameters_panel.py` writes a length in the design's unit and an angle in degrees through `value_text`, the number alone. New test `test_the_value_column_reads_in_the_designs_unit_whatever_the_rows_own_unit`, seen failing on the code before the change on "assert '1 in' == '1'". X17's older test asserted the opposite outcome and is rewritten under a new name; 31 older expectations in four test files follow, and the words and checks of p2c3 steps 4 and 5, p2c4 step 4, p2c6 step 20 and p2c6b steps 1 and 2.
- **M-M** (S164; "M-M passed: b0fb16a; full 2730 passed in 977.38 s"). `SketchRun.reads` in `tools/handson/p2c3.py` calls the new `views.label_verdict`: the probe's text for the dimension must be the expected one exactly and glyphs must be drawn in its text rectangle. New test `test_a_dimension_labels_verdict_is_the_states_text_and_its_glyphs_never_a_human_reading`, seen failing against a STUB on "assert (not True)". The first real-input run with the exact check failed step 8 on the script's own expectation (an angle's label is drawn with its degree sign); corrected.
- **F23** (S165, S166; "F23 passed: 309391e, b69c1e0; full 2732 passed in 981.23 s"). Root cause by measurement: the hands-on probe asks `Scene.origin_plane_pixel` for a pixel on each origin plane every 100 ms; the question went through `detect`, which moves OCCT's pick point, so the squares were left in their hover colour at the next frame drawn, the pointer resting elsewhere: 108 pixels on an empty design's launch view (S116 measured 102), 0 after a pointer move, 108 after the next probe reading. A user never meets it (the probe runs in a hands-on run only). `origin_plane_pixel` puts the pick point back. Two tests, each seen failing: on the code before the fix, "108 pixels of the canvas changed after the probe read the origin planes"; and, with the no-pointer branch a STUB, the same 108 "with no pointer on the canvas".

`git grep -n --untracked STUB -- jjcad tests tools` was empty after each stub run.

## Real-input runs

- F16: p2c3, p2c4, p2c6 and p2c6b whole, twice each: before the promote (30 views changed, every functional check passing) and after it: p2c3 42 views PASS, p2c4 106, p2c6 60, p2c6b 139, 0 FAIL.
- M-M: p2c3 whole twice. The first: step 8 FAIL on the script's own expectation. The second: "Totals: 11 PASS, 0 FAIL, 10 NEEDS-HUMAN." (the 10 are Confirm rows, by design), "Views: 42 PASS, 0 FAIL, 0 NEW-VIEW".
- F23: p2c6b whole three times in a row on the fix (17:09, 17:32 and 17:55 on 2026-11-12): each "34 PASS, 0 FAIL, 0 NEEDS-HUMAN steps" and "Views: 139 PASS, 0 FAIL, 0 NEW-VIEW". Across the session p2c6b ran whole five times with no lit square; that alone would not be evidence (one run in three), the measurement is.
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written". S153's slip (p2c6 step 4) did not show in p2c6's two runs.

## Goldens promoted

Hands-on, 30, on purpose, each replacing a golden, the cause of each F16's Value cells (the number alone in the design's unit where the golden had the row's unit after it); each read at full size against its golden by three read-only readers (30 PASS, 0 DOUBT; only the Value cells differ, each the right number), the readings recorded with `golden.py read --handson`, then `review --handson` and `promote --handson`; in `72a9d1a`:

- p2c3: `step_04_panel`, `step_04_width_row`, `step_04_model_row`, `step_05_width_row`.
- p2c4: `step_04_parameters_deg`, `step_04_parameters_sixty`, `step_15_table_before`, `step_15_renamed`, `step_15_expression_follows`, `step_15_row_clicked`, `step_15_l_pressed`.
- p2c6: `step_09_parameters`, `step_20_parameter_w`, `step_20_parameter_w_inch`, `step_20_parameter_v_inch`.
- p2c6b: `step_01_new_row_inch`, `step_01_unit_cm`, `step_01_text_row`, `step_01_text_typed`, `step_01_no_unit`, `step_01_text_first`, `step_02_cm_row`, `step_02_expression`, `step_02_angle`, `step_02_new_row`, `step_05_delete_refused`, `step_05_rename_refused`, `step_08_table_refused`, `step_08_table_8_s`, `step_08_table_taken`.

The replaced goldens are kept in `handson_golden/.replaced/` for the planner chat's check. No screen golden of `tests/golden/screen` changed: every gate "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared". M-M and F23 moved no view.

## Reviewer rounds (decision 138)

- M-N: no round (docs only; the item's SPEC says so).
- F16: one round on `46322d4` and `72a9d1a`: PASS, 0 blockers, 0 majors, 11 notes (S163). Nine taken in `f9d14e6`: U110's wording, U84's and U86's rows, the manual's two sentences, backlog row P36, a test file's docstring, exact Value checks in p2c3 and p2c4 (the loose match passed 50.8 against 50.8 mm), p2c4 step 4's words, the dimension row judged on pixels, p2c6b step 1's note. Two answered in S163.
- M-M: no round (a test-only change: a hands-on script's checks, their unit test, one comment).
- F23: one round on `309391e`: FINDINGS, 0 blockers, 2 majors, 9 notes (S166); the root cause held. Major 1, fixed in `b69c1e0`: no test ran the branch with no pointer place; a second test, seen failing against a STUB. Major 2, fixed: the new UI tests' run at `JJCAD_TEST_SCREEN=1024x728` was not on record; both run at that size: "2 passed, 4 deselected in 5.32s". Two notes taken (the grab polled; the wrong words about the camera), the rest answered in S166.

## Session-settled entries

- S159: the setup's HEAD check and why no full gate ran at setup. S160: M-N's figures, measurements and proposal. S161: run 774's five ERROR lines have no text in its log. S162: what F16's Value cell writes and what it replaces. S163: F16's review. S164: M-M, and what the exact check found. S165: F23's root cause by measurement. S166: F23's review.

## Method changes

- None made by this session. M4 is PL25's (the hosted ui step's limit, 30 to 50 minutes), recorded in `6e67a27` after PL25's closing commit, which is why this report's check counts it here; this session added a dated note under it (S161: "no test failed before the cut" does not hold as written).
- Decision 284's context line (Dwayne's, through the planner chat) is in CLAUDE.md and the prompt template since step 0.

## Open points

- For Dwayne, M-N's proposal (S160): (a) add `"idleCompaction": false` to `C:\Users\dwayn\.claude\settings.json`; (b) the hand-off line at 80 percent of the window's point, 774,000 tokens or 77 percent in `get_usage`, in place of decision 284's 40 and 50; (c) until (a) is in and seen to hold, a session over 20 percent of context ends no turn on a wait longer than 40 minutes. Not checked: that the setting holds in the desktop app (the page says so; no session here has run with it).
- For Dwayne and the planner chat, F16: the Value cell reads 25.4 where decision 278's example reads 25.40. Autodesk's guide ties the digits to Fusion's preferences; JJ CAD has no decimals preference and no backlog row for one (Confirm row U110; a finding logged).
- For the planner chat, three findings logged with `items.py finding`, none built: (1) a hover's highlight outlives the pointer's leaving the canvas (a user can meet it; what Fusion does is not quoted; clearing it would move hands-on views); (2) p2c4's own OCR `reads`, which p2c5 uses too, can still leave a dimension's text to a human; (3) no decimals preference.
- For the planner chat: run 774 (43247781572), red, PL25's: its five ERROR lines in `tests/ui/test_selection.py` have no text in the log (the cut came before pytest's summary) and no picture in its artifact; a dated note under M4 corrects "no test failed before the cut" (S161).
- Before the close-out: an `--all` run; an earlier chunk's view of Create Sketch waiting on an empty design may have been promoted with a lit square from before F23's fix (S166).
- F20's ITEM line in the SPEC had the word the prompt's linter refuses ("no idle session"); reworded to "the Command panel with no command running", the outcome unchanged, so that the next prompt passes its check.
- For Dwayne: session marks of parked sessions make `python tools/session_start.py` print STOP; his to delete.
- Items left: F15, F20, F21, F22. The next prompt is made by `python tools/make_prompt.py` on `b69c1e0` (run 784 green): "18 claims checked, 0 FAIL", 1050 words, session PL27 (F15, F20, F21).

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `23894e656f55`, S78): "full: 2732 passed in 981.66 s", "full: goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (-564, 486) before and (-564, 486) after". The report copy is then added under a quick gate (S78). The closing commit's run, with the ui job, is read by the next session's setup.

`python tools/verify_report.py .gate\session-pl26-report.md --branch phase-2-chunk-6b` on this report before its commit: "55 claims checked, 0 FAIL".
