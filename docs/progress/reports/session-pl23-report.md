# Build session PL23 report (chunk 6b, 2026-11-11)

Build session PL23, the twenty-third of chunk 6b, on `phase-2-chunk-6b` from PL22's closing commit `ad3adc5`. Model and effort: Fable 5.2 by Dwayne's paste (decision 264): the harness names the model `claude-fable-5-2` from the paste on. The session was opened parked on Opus 5.5, and the session tool's `get_session` on `self` still read "model": "claude-opus-5-5", "effort": "high"; the effort Fable ran at was not read anywhere else. The planner chat's file numbered no decision above 270. N29 built and passed. N30's research done ahead; the item not started. No red run.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `git remote -v` the origin on GitHub, `git worktree list` the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `ad3adc5` level with origin after the fetch, its subject PL22's hand-off, its parent `0304388` the prompt's header sha. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- PL22's closing run 760 (43080510267), attempt 1, green: `python tools/run_count.py 43080510267`: "2641 passed (headless 1982 in 470.28 s, ui 659 in 1401.02 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, exit 0. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 9.61 s". No full gate at setup: PL22's closing commit has its full-gate record (`.gate/records/d8d99ceeb942...`: 2659 passed in 935.83 s, on its tree but the report copy) and its green run.

## Step 0

- The planner chat's file of 2026-11-11 numbers nothing above 270: no decision recorded ("Decisions 1 to 270 stand." unchanged). Its edits made in `4dbc3e5`: backlog row P65 (Extend joining two elliptical arcs of one ellipse; decision 217 rule 2, not built) and "(backlog P65)" in Confirm row U106; STATUS.md's PL22 hand-off row filled from run 760; S145 answers its look point: the status bar's whole message is the bar's tooltip when the bar cuts it (`jjcad/ui/main_window.py`, `StatusBar.showMessage`; `tests/ui/test_status_bar.py` holds it), so no finding was logged for that.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: run 760's counts, backlog P65, S145 | `4dbc3e5` | quick: 13 passed in 9.56 s | 761 (43107130728), attempt 1, green, 1982 passed in 473.8 s, ui skipped |
| N29: Offset round the outside of a corner next to a spline meets at a sharp corner; step 32 | `7dd8828` | quick: every test passed (2115 passed in 811.12 s), the static checks failed, fixed before the commit; full: 2664 passed in 928.49 s | 762 (43113768518), attempt 1, green, 1986 passed in 473.32 s, ui skipped |
| N29 review: a spline beside an arc tested, a long tail stepped from the curve's spacing, step 32's two goldens promoted | `f3d651c` | full: 2671 passed in 927.94 s; screen: 678 passed in 646.85 s | 763 (43122250066), attempt 1, green, 1993 passed in 467.82 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

`items.py pass` recorded: "N29 passed: 7dd8828, f3d651c; full 2671 passed in 927.94 s".

One quick gate failed before a commit: N29's, "static checks: FAILED: ruff 0 new, format 2 added file(s) checked, contract kept, pyright 8 new" (the new tail fields were untyped; both of its test stages had passed: "2115 passed in 811.12s (0:13:31)" and the new UI test again at 1024x728, "1 passed in 3.33s"). After the fix `python tools/static_checks.py check` read "static checks: passed: ruff 0 new, format 2 added file(s) checked, contract kept, pyright 0 new" and the full gate ran on that tree; the quick gate was not run again, the full gate's record standing for the commit. The review commit was gated by the full gate alone the same way, with the static checks run by hand before it (the same "passed" line).

What was built:

- N29 (P25, decision 213; S146 to S148). Research first: a read-only reader fetched Autodesk's pages (help SKT-OFFSET; the API's OffsetCornerTypes, OffsetConstraintInput and its isTopologyMatched, OffsetConstraint, GeometricConstraints.createOffsetInput, addOffset2 and addOffset, Sketch.offset; the API pages answer under `files/fusion_*.htm`). None says what a sketch offset does at a corner; OffsetCornerTypes is the wire-body offset's; nothing contradicts decision 213, so the item is built to its Confirm row, now U107. A spike measured first: before, every outside corner was refused ("The chain cannot be offset that way: the corner at the line and the spline does not meet (offset the curve on its own)"); after, each meets, e.g. "line-spline d=4.0 side=+1: line (0.0, -4.0)->(41.6582, -4.0) | curve fit=97 tails=[1.6582] corner_start=(41.6582, -4.0) corner_end=None worst=4.61e-04 mm". Built in `jjcad/core/sketch/offset.py`: `raw_offset` reads each joint's turn; on the outside of a corner `_meet` tries `_meet_outside` first: a curve piece carried straight on along its end tangent from its own end, a line continued, an arc completed, the crossing nearest the joint; the copy stays one fit-point spline per source, its straight tail sampled with the rest (`_samples_with_tails`, `_graded`). Where the carried-on curves do not meet, the offset curves' own crossing is used as before; with none the old refusal stands. An elliptical arc follows the spline's rule. The preview, the commit, the offset dimension's edit and the after-solve refit all go through the same code. p2c6b step 32.
- N30's research, done ahead (S149): Autodesk's "Insert a DXF file" (`help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-INS-DXF.htm`, read whole by the reader), step 3: "The DXF displays in the canvas and the DXF origin is placed at the sketch origin."; step 5 is the OK. The item's condition is met: it is to be built. Not started: N29 took the context from 13 to 50 per cent and N30 is the larger item (decision 141).

Every new test was seen failing first against a STUB; both commit messages say what each failed on. `tests/unit/sketch/test_offset_spline_corner.py` (11 tests) and `tests/ui/sketch/test_chunk6b_offset_spline_corner.py` (1 test, QTest input on the real window, the verdict from pixels, run at 1024x728 too). The stubs: `_meet_outside` never called (10 of the 12 fail on the old refusal or "no preview: the corner is refused"); `_meet_outside` claiming a meet it had not found, and a crossing behind the curve's end accepted (the refusal test); the circle crossing returning nothing, the far crossing taken, the wrong end moved (the arc tests); the outside case refusing instead of falling back (the fallback test); even tail steps (the hairpin test). `git grep -n --untracked STUB -- jjcad tests tools` empty after each.

## Real-input runs

- p2c6b step 32 alone (2026-11-11 18:00): "step 32: PASS (the script's first pass; 2 views to read)". Its view after OK showed no offset badge: the badge lies under the offset dimension's text (measured headless: badge anchor (-10.0, -14.0), the dimension from (-10.0, -10.0) to (-10.0, -18.0), with the line drawn either way and for the same corner offset inwards, so older than N29). The step's words were corrected to what is seen and the finding logged.
- The whole p2c6b script after that (2026-11-11 18:24): 32 steps PASS, no step not PASS; views: 117 PASS and 2 NEW-VIEW (step 32's), read from `handson_out/p2c6b/views.json`.
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written".

## Goldens promoted

- Hands-on, 2 (S148): `p2c6b.step_32_preview` and `p2c6b.step_32_offset`, new, each read at full size from the whole run (the second's corner and dimension at 8 times too), the readings recorded with `golden.py read --handson` ("readings recorded (2): p2c6b.step_32_offset PASS, p2c6b.step_32_preview PASS"), then `review --handson` and `promote --handson` ("promoted into handson_golden (2)"). Nothing replaced.
- No screen golden of `tests/golden/screen` changed: every gate "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared".

## Reviewer rounds (decision 138)

- N29: one round on `4dbc3e5..7dd8828`: FINDINGS, 0 blockers, 1 major, 6 notes. The major (no test made `_meet_outside`'s arc branch succeed) fixed in `f3d651c` with four spline-and-arc cases held to the hand answer within 1e-9 mm, each seen failing; a major's fix is not reviewed again. Notes: 1 (the fallback untested), 2 (no reversed piece or closed loop), 4 (a hairpin's long tail) and 6 (step 32's words) taken in `f3d651c`; 3 and 5 answered in S147. Note 4 found a real gap: a 176 degree turn with a 115 mm tail strayed 9.5e-3 mm with even steps, over the 1e-3 mm the tests and U107 state; stepped from the curve's own spacing outwards it holds 6.0e-4 mm ("a 176 degree turn, 4 mm: a tail of 114.5 mm, the copy within 6.01e-04 mm of the ideal path"). One round.

## Session-settled entries

- S145: step 0, the planner chat's notes. S146: N29 as built. S147: N29's review. S148: step 32 by real input, its two goldens, the offset badge finding. S149: N30's research.

## Method changes

- None this session.

## Open points

- For Dwayne, a look finding older than N29, logged with `items.py finding`, not fixed unasked: an offset's badge lies under its offset dimension's text when the chain has two or more curves and only one of them is a line (`offset._pair` prefers a line pair for both, U54). Recommended as an item of its own: the badge a quarter along that line, as a lone curve's is; it would move the hands-on views that show such an offset.
- For Dwayne, a finding older than N29, logged the same way: a sketch that holds an open spline whose two ends are joined to each other cannot be rebuilt (the spike committed an unrelated line there: "A line elsewhere was not done, so nothing changed: the model could not be rebuilt with"); whether the Coincident tool lets a user make that joint was not tried.
- For the planner chat: 2 hands-on goldens promoted on purpose, listed above; Confirm row U107 and backlog row P65 are new.
- For the planner chat: N29 changes one kind of earlier result (S147 note 3): an outside corner that used to be cut where the neighbour's extension crossed the spline's offset far from the joint is now carried on to the sharp corner, and a saved link of that kind is re-fitted at its next solve. Nothing that offset before is refused now.
- For the planner chat: the KB's hand-written sentences that still call this corner refused (`03-command-reference-b.md` section 13, `06-user-manual-b.md`, `08-fusion-parity.md`) are left for the chunk close-out's KB pass (S146), as N28's were.
- For the planner chat: N30's research (S149) names what Autodesk's page does not say: that the shown DXF follows X and Y Distance, Units or the ticked layers, and no manipulator is named. The Insert DXF reference page ([A2] of the chunk 6 spec) answered 404 to the reader.
- For the planner chat: the model and effort line above (the session tool's reading against the paste).
- Items left: N30; then the chunk's close-out.
- The next prompt: `python tools/make_prompt.py` on `f3d651c` (run 763 green): "18 claims checked, 0 FAIL", 1176 words, session PL24.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `a937004e0c42`, S78): "full: 2671 passed in 927.93 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl23-report.md --branch phase-2-chunk-6b` on this report before its commit: "25 claims checked, 0 FAIL".
