# Build session PL21 report (chunk 6b, 2026-11-10 to 2026-11-11)

Build session PL21, the twenty-first of chunk 6b, on `phase-2-chunk-6b` from PL20's closing commit `16f5490`. Model and effort: Opus 5.5 by Dwayne's paste; the session tool's `get_session` on `self` read "model": "claude-opus-5-5", "effort": "high" (not the "xhigh" of `.claude/settings.json`'s `modelSettings` line: an open point below). Decision 269 recorded; M-L, N23 and N25 built and passed; N26 built in part (`b285054`) and blocked on Q16, Preferences' place. No red run.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `git remote -v` the origin on GitHub, `git worktree list` the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `16f5490` level with origin after the fetch, its subject PL20's hand-off, its parent `f39e4cd` the prompt's header sha. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- PL20's closing run 739 (42936510075), attempt 1, green: `python tools/run_count.py 42936510075`: "2560 passed (headless 1919 in 240.34 s, ui 641 in 1624.11 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, exit 0. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 9.5 s". No full gate at setup: PL20's closing tree has its full record `1cb6910c6a53` (2578 passed in 893.21 s, S78) and its green run.

## Step 0

- The planner chat's file numbered decision 269 (a pasted session and the scheduled task never work in the folder together; M-L): recorded verbatim ("Decisions 1 to 269 stand."), with its edits: M-L first among the todo items, its SPEC section, the rule of (a) in `docs/testing/build-task.md`. STATUS.md's PL20 hand-off row filled from run 739. S127: the planner chat's note on the `modelSettings` quote: settings-reference carries "Keep a saved effort level or auto-compact window per model" in its table's row (read through a web-fetch subagent), so nothing was corrected.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 269, M-L added, run 739's counts, S127 | `2b9db32` | quick: 13 passed in 9.47 s | 740 (42945613868), attempt 1, green, 1919 passed in 416.23 s, ui skipped |
| M-L: the start check stops while another session works in the folder | `bb51a69` | quick: 200 passed in 163.48 s; full: 2593 passed in 909.54 s | 741 (42946957642), attempt 1, green, 1934 passed in 455.2 s, ui skipped |
| M-L review: a task run that stops takes its own mark | `c8178bd` | quick: 81 passed in 86.21 s; full: 2595 passed in 910.78 s | 742 (42949631810), attempt 1, green, 1936 passed in 348.2 s, ui skipped |
| M-L passed: round 2's notes, S130 | `59e2822` | quick: 13 passed in 9.54 s | 743 (42951553411), attempt 1, green, 1936 passed in 473.29 s, ui skipped |
| N23: Symmetric on a V joined at its apex | `df6a1e0` | quick: 1685 passed in 713.55 s; full: 2598 passed in 912.14 s | 744 (42953845493), attempt 1, green, 1939 passed in 487.21 s, ui skipped |
| N23 review: an apex held on the axis any way a snap writes it; step 27 | `c36ebad` | quick: 1702 passed in 717.24 s; full: 2601 passed in 913.12 s | 745 (42958636787), attempt 1, green, 1942 passed in 469.05 s, ui skipped |
| N25: the pattern dialogs' Suppress setting | `63cdbe7` | quick: 1246 passed in 660.07 s; full: 2603 passed in 916.95 s; screen: 661 passed in 635.55 s | 746 (42971791726), attempt 1, green, 1942 passed in 368.53 s, ui skipped |
| N25 review: a refusal Suppress answers goes, Circular's row tested | `9acf518` | quick: 246 passed in 171.97 s; full: 2605 passed in 919.77 s | 747 (42975883792), attempt 1, green, 1942 passed in 355.97 s, ui skipped |
| N26 (part): Centimeter, Meter and Foot, Set as Default | `b285054` | quick: 2218 passed in 804.55 s | 748 (42982134900), attempt 1, green, 1945 passed in 476.71 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

`items.py pass` recorded: "M-L passed: bb51a69, c8178bd; full 2595 passed in 910.78 s"; "N23 passed: df6a1e0, c36ebad; full 2601 passed in 913.12 s"; "N25 passed: 63cdbe7, 9acf518; full 2605 passed in 919.77 s". `items.py block N26`: "N26 blocked on Q16; the builder moves to the next unblocked item".

What was built:

- M-L (decision 269; S128 to S130): `tools/session_mark.py --hook`, a second SessionStart hook in exec form that never blocks, writes `.gate/sessions/<session id>.json`; the start check's eleventh stop reads the marks; the asking run's own is known by `CLAUDE_CODE_SESSION_ID` (Claude Code's env-vars page: the hook input's `session_id`); a mark stops counting once a hand-off after it is HEAD or after 12 hours; an unreadable mark stops; the task's command is `tools/session_start.py --task`, which takes the asking run's own mark away on a STOP; the nightly releases its own mark. 15 new headless tests plus two after the review, each seen failing first against a STUB (the commit messages say what each failed on).
- N23 (P27, U73; S131, S132): a joint between a point and its own mirror image about a line is held in the solver by that point on the axis while the Symmetry exists, or by nothing when the apex is held on the axis already (its joined set holding an axis end, or a point of it on the axis by a point-on-line coincident or a Midpoint); the model keeps the joint. Measured first by a spike: before, the joint named redundant (`redundant ['K3']`); after, none. Six headless cases; p2c6b step 27 by real input.
- N25 (P29, decisions 73 and 127, U103; S133, S134): the pattern dialogs' Suppress row, ticked at the opening (Confirm row U103), unticked the copies' boxes leave the canvas and no copy is suppressed, ticked again the boxes come back as they were; the copy check box drawn by the app, its square and tick light on a dark edge; four UI tests on pixels; p2c6b step 28 by real input; Autodesk's words read by a research subagent (the Tips: "Uncheck the Suppress setting to turn off suppression for the pattern. The check boxes are removed from the canvas.").
- N26 in part (P33; S135): `Unit` gains cm, m and ft; shown decimals per unit; Change Active Units lists Fusion's five in Fusion's order and gains Set as Default, which writes the preference a new design starts in. Blocked on Q16: Fusion opens Preferences from a profile menu JJ CAD lacks.

## Real-input runs

- p2c6b step 27 (`--steps 27`): run 1 FAIL ("the upright line and the V's two lines to pick (lines ['L1', 'L2'])": a click snapping onto existing geometry ends the line chain, reference 5.1; the script drew the V as one chain), run 2 FAIL with a view of the drawing added, run 3 "step 27: PASS", both views new and promoted, run 4 "step 27: PASS" against them.
- p2c5 and p2c6b whole after N25: p2c5 "20 PASS, 0 FAIL" steps with views "224 PASS, 46 FAIL", p2c6b views "103 PASS, 5 FAIL, 5 NEW-VIEW"; three script readings failed on the new box (p2c5 steps 7, 15, 16's `copy_tick_state` crop; p2c6b step 28's exact centre), each fixed in the script; the 56 views read and promoted; then p2c5 "20 PASS, 0 FAIL, 0 NEEDS-HUMAN steps", "Views: 270 PASS, 0 FAIL, 0 NEW-VIEW" and p2c6b "28 PASS, 0 FAIL, 0 NEEDS-HUMAN steps", "Views: 113 PASS, 0 FAIL, 0 NEW-VIEW".
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written". The one trace of the session (`.gate\trace\20261111-021939.log`) held only a quick gate's failure of `tests/unit/test_api_1_6.py` on the preferences file's key list, fixed before the commit.

## Goldens promoted

- `tests/golden/screen/pattern_rectangular` (decision 127, on purpose): the far copy's tick over the light part now drawn; read at full size.
- Hands-on, read at full size and promoted with `golden.py read --handson`, `review --handson`, `promote --handson`: p2c6b `step_27_drawn` and `step_27_symmetric` (new, N23; then again from the whole run, whose framing differs: step 24 leaves snap to grid on, the Grids and Snaps button lit, the Command panel shorter); p2c6b step 28's five views (new, N25); p2c5 steps 7, 8, 15 and 16 and p2c6b steps 9 and 10, 49 views (the pattern dialogs' Suppress row and the new copy box). Four reader subagents read the 56: all PASS. The replaced goldens are kept in `handson_golden/.replaced/` for the planner chat's check.

## Reviewer rounds (decision 138)

- M-L: round 1 on `2b9db32..bb51a69`: FINDINGS, 1 blocker (a task run that stopped left its mark, holding every later tick), fixed in `c8178bd` with a test seen failing first; 6 notes: 3 taken, 3 answered (S129). Round 2 on the fix alone: PASS, 0 findings, 4 notes: 3 taken in `59e2822`, 1 answered (S130). Two rounds.
- N23: one round on `59e2822..df6a1e0`: 0 blockers, 1 major (an apex held on the axis by the axis's end, the origin or a Midpoint took one equation too many), fixed in `c36ebad`; 4 notes: 2 taken, 2 answered (S132).
- N25: one round on `c36ebad..63cdbe7`: 0 blockers, 2 majors (a refusal Suppress answers stayed; Circular's row untested), fixed in `9acf518`; 4 notes: 2 taken, 2 answered (S134).
- N26: no round yet; the item is blocked before its routine.

## Session-settled entries

- S127: step 0's edits and the `modelSettings` quote. S128: M-L as built. S129: M-L's round 1. S130: M-L's round 2. S131: N23 as built. S132: N23's round. S133: N25 as built. S134: N25's round. S135: N26 as built so far, and Q16.

## Method changes

- None this session.

## Open points

- Q16 for Dwayne (N26): where Preferences goes; recommended: a profile button at the app bar's right end with Preferences, Fusion's place.
- For the planner chat: this session's effort read `high` under `.claude/settings.json`'s `modelSettings` `xhigh` for `claude-opus-5-5`; Claude Code's order puts a level picked in the session before the settings, so the desktop app's own effort control may be what set it.
- For the planner chat: `CLAUDE_CODE_SESSION_ID` in a scheduled run is still to be seen (set-up step 3 of `docs/testing/build-task.md`).
- For the planner chat: 57 goldens changed on purpose, listed above (S133).
- N26's finishing work once Q16 is answered: Preferences as decided, the API's minor version 1.15.0, a p2c6b step for the five units and Set as Default, the Change Active Units views of p2c6 and p2c6b re-read for the Set as Default row.
- The next prompt: `python tools/make_prompt.py` on `b285054` (run 748 green): "18 claims checked, 0 FAIL", 1184 words, session PL22 with N27, N28 and N29.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `bb41b00efb03`, S78): "full: 2609 passed in 924.9 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl21-report.md --branch phase-2-chunk-6b` on this report before its commit: "55 claims checked, 0 FAIL".
