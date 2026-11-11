# Build session PL22 report (chunk 6b, 2026-11-11)

Build session PL22, the twenty-second of chunk 6b, on `phase-2-chunk-6b` from PL21's closing commit `996f9fb`. Model and effort: Fable 5.2 by Dwayne's paste (decision 264); the session tool's `get_session` on `self` read "model": "claude-fable-5-2", "effort": "medium". Decision 270 recorded (Q16 answered); N26 finished and passed, N27 and N28 built and passed. N29 and N30 are left. No red run.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `git remote -v` the origin on GitHub, `git worktree list` the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `996f9fb` level with origin after the fetch, its subject PL21's hand-off, its parent `b285054` the prompt's header sha. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- PL21's closing run 749 (42985793211), attempt 1, green: `python tools/run_count.py 42985793211`: "2591 passed (headless 1945 in 450.45 s, ui 646 in 1561.42 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, exit 0. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps".
- Quick gate at setup: "quick: 13 passed in 9.53 s". No full gate at setup: PL21's closing commit has its gate record and its green run.

## Step 0

- The planner chat's file numbered decision 270 (Q16, N26: Preferences opens from a button at the app bar's right end, Fusion's place): recorded verbatim ("Decisions 1 to 270 stand."), with its edits: `python tools/items.py answer Q16 --decision 270` ("Q16 answered by decision 270"), the SPEC's N26 line, the backlog's A1 row. STATUS.md's PL21 hand-off row filled from run 749. The file's order of work was followed: N26 first, then N27 and N28.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 270 recorded, Q16 answered, run 749's counts | `8ef7d05` | quick: 13 passed in 9.6 s | 750 (42999332828), attempt 1, green, 1945 passed in 278.48 s, ui skipped |
| N26: Preferences from the profile button, Default Units > Design; API 1.15.0; step 29 | `46e682d` | quick: 1509 passed in 781.48 s; full: 2613 passed in 918.05 s; screen: 666 passed in 636.75 s | 751 (43004330702), attempt 1, green, 1947 passed in 469.88 s, ui skipped |
| N26 review: file schema 10, Set as Default greyed, a failed write said | `16461dd` | quick: 1528 passed in 796.46 s; full: 2621 passed in 922.95 s | 752 (43011180385), attempt 1, green, 1953 passed in 391.08 s, ui skipped |
| N26: 53 hands-on goldens promoted, round 2's notes | `9fa0650` | full: 2621 passed in 930.49 s | 753 (43032583883), attempt 1, green, 1953 passed in 488.9 s, ui skipped |
| N27: Create Sketch's plane picked in the Browser; API 1.16.0; step 30 | `ee25402` | quick: 1542 passed in 795.08 s; full: 2629 passed in 929.03 s | 754 (43037706151), attempt 1, green, 1955 passed in 325.4 s, ui skipped |
| N27 review: Insert SVG's selector tested, pixel lines, step 30's goldens | `5e0de21` | full: 2630 passed in 928.86 s; screen: 675 passed in 648.46 s | 755 (43047666607), attempt 1, green, 1955 passed in 290.15 s, ui skipped |
| N28: Extend joins a collinear line or same-circle arc; an arc that closes becomes a circle; API 1.17.0; step 31 | `42e3e28` | quick: 2127 passed in 827.12 s; full: 2644 passed in 932.76 s | 756 (43054606327), attempt 1, green, 1967 passed in 466.15 s, ui skipped |
| N28 review: the far end by its place round the circle, a lone Horizontal kept, every removal named | `cfb6e35` | quick: 297 passed in 177.17 s; full: 2653 passed in 933.38 s | 757 (43060233299), attempt 1, green, 1976 passed in 289.28 s, ui skipped |
| N28 review, round 2: a Horizontal between the two lines' points stays | `2983741` | quick: 127 passed in 98.55 s | 758 (43063446101), attempt 1, green, 1982 passed in 270.17 s, ui skipped |
| N28: step 31's five goldens promoted | `0304388` | full: 2659 passed in 932.86 s | 759 (43076410824), attempt 1, green, 1982 passed in 360.55 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

`items.py pass` recorded: "N26 passed: b285054, 46e682d, 16461dd, 9fa0650; full 2621 passed in 930.49 s"; "N27 passed: ee25402, 5e0de21; full 2630 passed in 928.86 s"; "N28 passed: 42e3e28, cfb6e35, 2983741, 0304388; full 2659 passed in 932.86 s".

One quick gate failed before a commit and was rerun after its fix: N27's first, "static checks: FAILED: ruff 0 new, format 2 added file(s) checked" (a one-line edit left a new test file unformatted; every test stage had passed), then "quick: 1542 passed in 795.08 s".

What was built:

- N26 (P33, decision 270; S136 to S138): a profile button, the last of the app bar's right end (panel `app.profile`, Tabler's `user-circle` icon added to the bundled set), whose menu holds Preferences alone; Preferences in the Command panel on one page, Default Units: Design, "Default units for a new design", Fusion's five unit types, Apply (writes, stays), OK (writes, closes), Cancel (closes); it writes `default_design_unit`, the preference Set as Default writes. API 1.15.0. After the review: file schema 10 (`migrate_v9_to_v10`, `tests/data/units_v9.jjcad` written at `46e682d` before the bump); Set as Default greyed while the chosen unit is the default already (Confirm row U104); a preferences file that cannot be written is said on the status bar and keeps Preferences open; the launch's empty design in the default unit tested by a real launch. p2c6b step 29.
- N27 (P34, decision 177; S139, S140): the Browser's origin plane rows hand a click to the canvas interaction's `take_plane` (API 1.16.0), so Create Sketch, a tool key outside a sketch and the Insert DXF and Insert SVG selectors take a plane from the Browser as from the canvas; with nothing waiting the row is only highlighted. Confirm row U105; backlog P64 for what Autodesk's words name and N27 does not build. p2c6b step 30.
- N28 (P24; S141 to S144): Autodesk's words read again from the API reference by a web-fetch subagent ("If the extend joins a curve to another, the two original curves are deleted and a new curve is returned"; "If an arc is extended so as to become a circle, the original arc is deleted and a new circle is returned"). A spike measured the build first: a collinear line ahead was run through to the next crossing ("extension end: Crossing(u=4.0, point=(40.0, 0.0), other='L3'"), two arcs of one circle found nothing, an arc never closed. Built: `geometry2d.join_ahead` and `closing`, `modify.merge_extend`, `close_arc`, `apply_extend`; the hover's preview runs to where the curve will end; the status bar says what happened. Confirm row U106. API 1.17.0. p2c6b step 31.

Every new test was seen failing first, against a STUB or, for the review fixes, on the committed code before the fix; each commit message says what each failed on. Not seen failing, said in the messages and S-entries: N26's Esc lines with the dialog's own Esc handler stubbed (the window's Esc closes any command dialog first, S136 (7)); N27's tests with the hand-over's zero timer taken out (S140); N28's redundancy test, which holds a measured behaviour (S142).

## Real-input runs

- `python tools/handson_check.py --all` on `16461dd`'s code (2026-11-11 07:30, 53.3 min, no stop): "Views: 621 PASS, 45 FAIL, 8 NEW-VIEW"; no functional check failed; all 45 on their golden alone, one cause (N26's profile button at the app bar's right end); step 29 "PASS (the script's first pass; 7 views to read)".
- A second `--all` on the promoted goldens (2026-11-11 08:28, 55.5 min): "| **all** | 114 | 0 | 54 | 674 | 0 | 0 | |", "Views: 674 PASS, 0 FAIL, 0 NEW-VIEW".
- p2c6b step 30 alone: "step 30: PASS (the script's first pass; 2 views to read)"; then the whole p2c6b script: 30 steps PASS, 110 views PASS, step 30's two NEW-VIEW.
- p2c6b step 31 alone on `42e3e28`: "step 31: FAIL": its line half PASS, its arc half "FAIL: the arc became a circle of the same radius ([('arc', 9.03)] -> [('arc', 9.03)])": the script's geometry, the two uprights' extensions crossing the circle (decision 7), not the app (S142); the circle moved clear. Then the whole p2c6b script on `2983741`'s code: 31 steps PASS, 112 views PASS, step 31's five NEW-VIEW.
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written".

## Goldens promoted

- Hands-on, each read and then promoted with `golden.py read --handson`, `review --handson`, `promote --handson`; the replaced ones kept in `handson_golden/.replaced/` for the planner chat's check. 60 in all.
- N26, 53 (S138): 45 views of all seven chunks (p2c1 6, p2c2 3, p2c3 3, p2c4 18, p2c5 4, p2c6 5, p2c6b 6), cause: the profile button after Help, the title one button's width left. A script measured each against its golden ("44 strips; views with pixels differing outside the strip: []"); that strip of each was read at 2x beside the golden's on three contact sheets; `p2c4.step_12_dialog_full_screen` and step 29's eight new views were read whole at full size.
- N27, 2 (S140): `p2c6b.step_30_waiting`, `p2c6b.step_30_sketch_on_xz`, new, read at full size, promoted from the whole run.
- N28, 5 (S144): `p2c6b.step_31_two_lines`, `step_31_join_preview`, `step_31_one_line`, `step_31_circle_preview`, `step_31_circle`, new, read at full size, promoted from the whole run.
- No screen golden of `tests/golden/screen` changed: every gate "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared".

## Reviewer rounds (decision 138)

- N26: round 1 on `9acf518..46e682d`: FINDINGS, 1 blocker (a cm, m or ft design saved under file schema 9) and 4 majors (Set as Default never greyed against Autodesk's picture; the launch's empty design untested; the default left alone when unticked untested; a failed preferences write silent), all fixed in `16461dd` with a failing test first; 8 notes decided (S137). Round 2 on the blocker's fix alone: PASS, 4 notes: 3 taken in `9fa0650`, 1 answered (S138). Two rounds.
- N27: one round on `9fa0650..ee25402`: PASS, 0 blockers, 0 majors, 5 notes: 3 taken in `5e0de21`, 2 answered (S140).
- N28: round 1 on `5e0de21..42e3e28`: FINDINGS, 2 blockers (the other arc's far end chosen by straight-line distance; the other line's lone Horizontal dropped without a word) and 2 majors (removed constraints not named; a dimension on the moved end kept), all fixed in `cfb6e35` with a failing test first; 7 notes: 4 taken, 3 answered (S142). Round 2 on the blockers' fixes alone: FINDINGS, 1 blocker (a Horizontal between two points, one of each line, still dropped) and 1 major (no arc joined at an arc's start in the tests), fixed in `2983741` with failing tests first; 4 notes: 3 taken, 1 answered (S143). Not reviewed again: decision 138 gives a blocker's fix one more round, whose findings are fixed or answered. Two rounds.

## Session-settled entries

- S136: N26's finish as built. S137: N26's round 1, and the check-box look finding. S138: N26's 53 goldens and round 2. S139: N27 as built. S140: N27's round and step 30's views. S141: N28 as built. S142: N28's round 1. S143: N28's round 2. S144: step 31 and its goldens.

## Method changes

- None this session.

## Open points

- For Dwayne, a look finding (S137), recommended as an item of its own: every check box of the app is unthemed: unticked, a near-black outline on the dark panel (RGB 24 on 43), greyed fainter still, ticked a bare tick with no box; a themed box like the radio button's would move every hands-on view that shows a check box. This confirms the planner chat's look point for every dialog, not Suppress alone.
- For the planner chat: 60 hands-on goldens changed on purpose, listed above.
- For the planner chat: Confirm rows U104 to U106 and backlog rows P63 and P64 are new; S135's "no file-format bump" is corrected by S137 (schema 10).
- For the planner chat: a constraint, not a dimension, on the end an Extend moves is kept and can hold the end, in a merge as in a plain Extend (S143, note 3).
- For the planner chat: the session ran on Fable 5.2 at effort `medium`, decision 264's "its default effort".
- Items left: N29 (research first, decision 213), N30; then the chunk's close-out.
- The next prompt: `python tools/make_prompt.py` on `0304388` (run 759 green): "18 claims checked, 0 FAIL", 1151 words, session PL23.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `d8d99ceeb942`, S78): "full: 2659 passed in 935.83 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (-270, 109) before and (-270, 109) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl22-report.md --branch phase-2-chunk-6b` on this report before its commit: "60 claims checked, 0 FAIL".
