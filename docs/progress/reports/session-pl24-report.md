# Build session PL24 report (chunk 6b, 2026-11-12)

Build session PL24, the twenty-fourth of chunk 6b, on `phase-2-chunk-6b` from PL23's closing commit `b5c753e`. Model and effort: Fable 5.2 (decision 264). How it was read: Dwayne ran `/model claude-fable-5-2` before the paste; the harness names the model `claude-fable-5-2` from then on, and the session tool's `get_session` on `self`, read at the hand-off, gave "model": "claude-fable-5-2", "effort": "medium". The session was opened parked ("session for later just wait") before that. The planner chat's file numbered no decision above 270 and said: no close-out and no merge in this session. N30 built and passed; every item of the chunk has passed. No red run.

A method note, stated plainly: the app summarised this session's context once (after the readers of the changed views, before the confirming runs; the last reading before it was 44 per cent of the 1M window, the next 13 per cent). The rule against it (decision 155) was not kept. The work after it was carried from the summary and checked against the tree, the gate records and the runs; the lines quoted below from before it were read back from the session's transcript file.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows 11, the origin on GitHub, the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean; HEAD `b5c753e` level with origin after the fetch, its subject PL23's hand-off. The `reviewer` agent type was offered and used. The prompt's last line reached the session.
- `python tools/session_start.py` printed STOP on the mark 410f621e of another session. Its process (pid 3908) and the process of a second mark 91d22958 (pid 32260) were gone, and the one other session in the app was not running; the pasted prompt's own guard passed, so the session went on. The two marks were left for Dwayne to delete.
- PL23's closing run 764 (43125975775), attempt 1, green: `python tools/run_count.py 43125975775`: "2653 passed (headless 1993 in 439.74 s, ui 660 in 1243.51 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1". Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 57.9 fps".
- Quick gate at setup: "quick: 13 passed in 9.9 s". No full gate at setup: PL23's closing commit has its full-gate record and its green run.

## Step 0

- The planner chat's file of 2026-11-11 numbers nothing above 270: no decision recorded. STATUS.md's PL23 hand-off row filled from run 764, in `ab9391a`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: run 764's counts | `ab9391a` | quick: 13 passed in 9.83 s | 765 (43130463993), attempt 1, green, 1993 passed in 441.66 s, ui skipped |
| N30: Insert DXF shows the drawing on the canvas before OK; step 33 | `26908e2` | quick: 1312 passed in 691.45 s; full: 2686 passed in 946.36 s | 766 (43134140902), attempt 1, green, 1993 passed in 463.7 s, ui skipped |
| N30 review: Enter on the canvas and a second file tested, the status bar's refit, 34 hands-on goldens promoted | `dc43339` | full: 2690 passed in 949.78 s; screen: 697 passed in 665.78 s | 767 (43161760664), attempt 1, green, 1993 passed in 466.15 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

`items.py pass` recorded: "N30 passed: 26908e2, dc43339; full 2690 passed in 949.78 s".

What was built:

- N30 (KG23; S150, Confirm row U108). The condition was met (S149; the planner chat's note quotes the same words): Autodesk's "Insert a DXF file", step 3, "The DXF displays in the canvas and the DXF origin is placed at the sketch origin.", before step 5's OK. Built in `jjcad/plugins/sketch/insert_tools.py` to Insert SVG's pattern: `InsertDxfTool`, a sketch tool with no grips, holds the display while the dialog is open. The display is what OK inserts: it follows Units, X Distance, Y Distance and the ticked layers by the one function OK places with. With a sketch active it shows there; with none, in a sketch made on the picked plane, which OK keeps (Single Sketch) or replaces (one per layer) and Cancel, Esc, the panel's close, another dialog, Ctrl+Z, Finish Sketch or another tool take away, leaving no step. Enter on the canvas is OK, Esc is Cancel. No manipulator and no fit to the view before OK. What Autodesk's page does not say is Confirm row U108, performed by p2c6b step 33. Nothing that inserted before is refused or lands differently on OK.
- Timing (the two-tier test, a 2000-line file): "rebuild 5.9 ms, a frame 36.5 ms (slowest sample 37.2 ms); limit 250 ms each".
- The status bar (S152), a fault the whole p2c6 run found: a message cut short while a sketch's label was on the bar kept its cut when the label left. Root cause in `StatusBar` (`jjcad/ui/main_window.py`): it fitted its message only when set or resized. It now fits again after a layout request.

Every new test was seen failing first. `tests/ui/sketch/test_insert_dxf_preview.py`, 19 cases, QTest input on the real window, verdicts from pixels and the document, run at 1024x728 too. Before the feature: "15 failed in 18.41s" (the 15 cases of the first commit). The stub runs on the final file, every stub line marked STUB, the file restored each time, `git grep -n --untracked STUB -- jjcad tests tools` empty after: no preview tool started, "19 failed in 24.91s"; the preview ignoring the layers, the unit and the distances, "1 failed, 18 passed in 18.38s"; the preview's sketch never taken away, "13 failed, 6 passed in 15.37s"; the preview not rebuilt when a value changes, "1 failed, 18 passed in 18.42s"; Enter not taken by the tool, "2 failed, 17 passed in 16.48s"; no rebuild on a second file, "1 failed, 18 passed in 18.59s". The status bar assertion failed before its fix on "the bar shows 'Inserted 11 entities from r12_bracket.dxf.'" alone.

No quick gate failed. The review commit was gated by the full gate and the screen gate on its tree (record `e136668be530`), with `python tools/static_checks.py check` run by hand before it: "static checks: passed: ruff 0 new, format 1 added file(s) checked, contract kept, pyright 0 new".

## Real-input runs

- While N30 was built and reviewed: p2c6b step 33 by real input, and the whole p2c6 script, whose step 10 failed its status check (the bar read "Inserted 11 entities from r12_bracket.dxf." alone), which led to S152's fix.
- Every script, `python tools/handson_check.py --all` (2026-11-12, first): no stop line; p2c1 28 PASS, p2c2 46 PASS 1 FAIL, p2c3 42 PASS, p2c4 106 PASS, p2c5 263 PASS 7 FAIL, p2c6 39 PASS 21 FAIL, p2c6b 130 PASS 5 NEW-VIEW. The 34 FAIL and NEW views were read at full size by three read-only readers (21, 8 and 5 views), every one PASS, and promoted (below).
- Every script again against the promoted goldens (2026-11-12, second): no stop line; p2c1 28, p2c2 47, p2c3 42, p2c4 106, p2c5 270 views PASS, p2c6b "33 PASS, 0 FAIL" steps and 135 views PASS. p2c6: 17 steps PASS, 3 FAIL (steps 4, 5, 6), 57 views PASS, 3 FAIL: step 4 drew the card holder with one inferred constraint missing ("the outline, filleted, has 8 degrees of freedom left (9)"), which carried into steps 5 and 6.
- p2c6 alone straight after: "20 PASS, 0 FAIL" steps, "Views: 60 PASS, 0 FAIL, 0 NEW-VIEW". The slip was not seen again; its cause was not found and nothing was changed for it (S153). No golden was promoted from the slipped run.
- No run was stopped by the input guard; no canvas-grab fault; every full gate "no trace written" and "the real pointer at (683, 20) before and (683, 20) after".

## Goldens promoted

Hands-on, 34, on purpose, each read at full size, the readings recorded with `golden.py read --handson` ("readings recorded (34)"), then `review --handson` and `promote --handson`. 29 replaced, each old golden kept in `handson_golden/.replaced/` (added to PL22's, as the planner chat's note says); 5 new. The causes:

- N30's display before OK: the dialog views of p2c6 steps 3, 10 and 19 (the drawing in the preview blue, the display's sketch, the camera square onto XY).
- The Command panel with no command left 28 to 136 px taller after a dialog shared the right column with the Sketch Palette (older than N30; the same after Insert SVG; logged as a finding, not fixed): the other views of p2c6 steps 3, 4, 7, 8, 9, 19 and 20, the canvas and every text pixel for pixel as before.
- The status bar's refit (S152), a message shown whole where it was cut: `p2c2.step_08_fixed` and seven p2c5 step 10 views.
- New: p2c6b step 33's five views (`step_33_shown`, `step_33_moved`, `step_33_layer_out`, `step_33_cancelled`, `step_33_inserted`).

No screen golden of `tests/golden/screen` changed: every gate "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared".

## Reviewer rounds (decision 138)

- N30: one round on the diff from `ab9391a` to `26908e2`: FINDINGS, 0 blockers, 3 majors, 7 notes (S151). It traced every way the dialog closes and found none that leaves a sketch, a step, a tool or the origin planes behind, and none that inserts other than what was shown. Majors, fixed in `dc43339`, each test seen failing first, not reviewed again: (1) no test pressed Enter on the canvas: two cases; (2) no test chose a second file while the first was shown: one case; (3) the camera's turn square onto the picked plane was not in U108: recorded there and in the p2c6 views' words. Notes: (a) the display's sketch step clears the redo list and (b) a save during the dialog keeps an empty sketch on disk, both Insert SVG's too: logged as one finding; (c) Finish Sketch by its button's click, (d) a line tool case, (e) p2c6 step 19's wait: taken in `dc43339`; (f) a later file with no geometry and (g) a later file that fails to read: answered in S151. One round.

## Session-settled entries

- S150: N30 as built, its nine calls. S151: N30's review. S152: the status bar's root cause and fix; the Command panel's extra height, logged and not fixed. S153: the confirming runs, p2c6 step 4's slip, the model line.

## Method changes

- None this session.

## Open points

- For Dwayne, four findings logged with `items.py finding` for N30, none built: (1) the display before OK is not fitted to the view: in a new design's launch view a 60 mm drawing is a speck at the origin until the user zooms; recommended as an item of its own, a fit to the drawing's box. (2) The display's sketch step clears the redo list, and a document saved while that sketch exists keeps an empty sketch on disk if the dialog is then cancelled; Insert SVG's too. (3) and (4) The Command panel with no command is left 28 to 136 px taller after such a dialog shared the column with the Sketch Palette; older than N30; a layout call.
- For Dwayne: two stale session marks make `python tools/session_start.py` print STOP; their processes are gone; his to delete.
- For the planner chat: 34 hands-on goldens promoted on purpose, listed above; Confirm row U108 is new; S150 to S153.
- For the planner chat: the context summary named at the top, against decision 155.
- For the planner chat: p2c6 step 4's slip in one run of three (S153), open by timing.
- The check box finding (S137), the offset badge (S148) and the self-joined spline (S147 note 5) were not built, as the notes say.
- Items left: none. The next prompt is the close-out's, made by `python tools/make_prompt.py` on `dc43339` (run 767 green): "18 claims checked, 0 FAIL", 1130 words, session PL25; the planner chat holds it until its Phase 2 close checks are done. No close-out and no merge in this session.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `85ad33ff2680`, S78): "full: 2690 passed in 949.57 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl24-report.md --branch phase-2-chunk-6b` on this report before its commit: "24 claims checked, 0 FAIL".
