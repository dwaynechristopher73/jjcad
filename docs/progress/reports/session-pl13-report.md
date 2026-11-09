# Build session PL13 report (chunk 6b, 2026-11-09)

Opus 5.5, on `phase-2-chunk-6b` from PL12's closing commit `272d03e` (run 675 (42547217232) green, 2406 passed). Step 0 recorded decisions 251 to 257 with their edits. Items: F13 and F14 passed, each with its views read and promoted. Hand-off at the item boundary at about 62 percent of the context: M-H, with its gates and real-input runs, would not fit before 70. Two red runs, 681 and 682, each fixed by its own commit naming it; no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `272d03e` level with origin, `HEAD^` = `8a836e1`; the reviewer agent offered.
- Run 675 (42547217232): `python tools/run_count.py 42547217232`: "2406 passed (headless 1798 in 371.0 s, ui 608 in 1063.33 s)".
- Renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps"; 3 passed in 7.10 s.
- Quick gate at setup: 13 passed in 9.06 s. No full gate at setup: the closing tree's full record `c8572bd1c23d` (2424 passed in 763.36 s) and run 675 green.
- Planner note: decisions 251 to 257 (step 0, below); its note that PL11's three kept goldens were cleared by the planner chat itself (decision 257).

## Step 0: decisions 251 to 257

Copied verbatim into `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 257 stand."), the research doc committed byte for byte at `docs/research/machine-control-architecture-2026-11.md`. Edits: ROADMAP's three tiers, Build order, Phase 2.5's E4 line, Phase 3's thin lane (JJ Control v0), Phase 5's printer send, Phase 5.5 split into 5.5a and 5.5b with the controller list and the `.jjjob` package, Phase 9 and part 2's streaming, Phase 12's row, Phase 14's installers, each in the additive way; the charter's section 4 platform sentence and a JJ Control and jjshop bullet outside the guarded stack bullet and table (`tests/unit/test_claude_md.py`: 3 passed); CLAUDE.md's first paragraph and Goldens rule; the KB's kept-goldens line. Commit `068f021`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 251 to 257, run 675's counts, F13 started | `068f021` | quick: 13 passed in 9.03 s | 676 (42551079276), attempt 1, green, 1798 passed in 365.76 s, ui skipped |
| F13: a driven row reads the design as it now stands | `4335459` | quick: 994 passed in 571.29 s; full: 2425 passed in 774.12 s | 677 (42552451897), attempt 1, green, 1798 passed in 250.04 s, ui skipped |
| F13 review: the replay keeps the stored values, S97 | `fbd5a08` | quick: 1040 passed in 614.07 s | 678 (42555626900), attempt 1, green, 1799 passed in 232.09 s, ui skipped |
| F13 review round 2: Confirm row U97, a driven value only, S97 | `19de811` | quick: 1402 passed in 676.72 s; full: 2426 passed in 773.65 s; screen: 627 passed in 558.16 s | 679 (42557466103), attempt 1, green, 1799 passed in 407.58 s, ui skipped |
| F13: p2c3's two step 5 views promoted, S98; F14 started | `42ec59f` | quick: 127 passed in 44.62 s | 680 (42560091700), attempt 1, green, 1799 passed in 308.22 s, ui skipped |
| F14: a sketch point's marker drawn whole | `f52a744` | quick: 1337 passed in 668.66 s | 681 (42563902799), attempt 1, red: headless 1 failed, 1798 passed in 416.35 s |
| Fix run 681: the import cases' runner tier six times the PC's | `346a3ad` | quick: 61 passed in 40.13 s | 682 (42566781647), attempt 1, red: ui 1 failed, 609 passed in 1246.83 s; headless 1799 passed in 387.28 s |
| F14 review: the marker program declares GLSL 1.20, S99 | `a9fdef7` | quick: 1359 passed in 683.25 s; full: 2427 passed in 773.66 s; screen: 628 passed in 557.01 s | 683 (42567951479), attempt 1, green, 1799 passed in 387.18 s, ui skipped |
| Fix run 682: Mesa's record, S99 | `29f348d` | quick: 13 passed in 9.2 s | 684 (42571279077), attempt 1, green, 2409 passed (headless 1799 in 318.37 s, ui 610 in 1430.26 s; the marker test passing on llvmpipe) |
| F14: p2c4's seven marker views promoted, S100 | `7d3ca28` | quick: 127 passed in 44.74 s | 685 (42571411792), attempt 1, green, 1799 passed in 430.81 s, ui skipped |

`python tools/items.py pass`: "F13 passed: 4335459, fbd5a08, 19de811; full 2426 passed in 773.65 s" and "F14 passed: f52a744, a9fdef7; full 2427 passed in 773.66 s".

F13's root cause: `SketchFeature.execute` solves a copy of the stored sketch and measures its driven dimensions there; the params' driven value is rewritten only by a sketch edit's commit, so a user parameter edited in the Parameters dialog left the driven row at the last sketch edit's value, the sketch open or finished. The fix: `as_measured` (`jjcad/core/parameters.py`) gives the Parameters table and the state query a driven dimension's value from the regenerated solved copy in `Document.sketches`; `model_parameters()`, which regeneration replays, keeps the stored values (S97).

F14's root cause, measured by `tools/spikes/sketch_point_marker.py`: a sketch point's markers are 13 x 13 px OCCT point sprites of 1 px strokes sampled from `gl_PointCoord` with no snapping; points at every hundredth of a pixel stayed whole (100 of 100, 45 lit pixels), but a clicked point lies exactly on the corner of the pixel clicked (`ConvertWithProj` at a whole pixel), where the sprite samples on texel edges: 35 of 45 pixels, the cross bar gone. OCCT's bitmap path draws nothing in the app's GLSL context. The fix: one custom OCCT program on the three sketch point aspects puts each sprite's centre on the pixel grid (`jjcad/ui/viewer/scene.py`, `_sketch_point_aspect`), GLSL 1.20 (S99).

Each new test was seen failing first against a STUB, the file restored from its copy and `git grep -n --untracked STUB -- jjcad tests tools` empty after each run (exit 1):
- F13's pixel test, the feature's measured value stubbed out: "Failed: the driven d2 reads '(25.4 mm)' beside the side drawn 38.1 mm long"; again with the table's reading stubbed out after the blocker's fix, the same words.
- F13's headless regression test on `4335459`'s feature code: "AssertionError: the undone width edit left the second line at another length" (38.099999999999994 against 25.4); its state-query assertion, the state query stubbed: "assert 25.4 == 38.1".
- F14's marker test, the program stubbed out of the aspect: "15 of 20 clicked points' markers are not whole"; with the version made unbuildable: "a shader program did not build: ... error C0201: unsupported version 999".

## Red runs

- Run 681 (42563902799) on `f52a744`: headless 1 failed, 1798 passed in 416.35 s; `test_pieces.py::test_an_imported_sketch_solves_and_diagnoses_within_the_spike_limits[400-fixed_slots]`: "solve_sketch 257.1 ms best of 2, 332.3 ms the slower (runner tier, limit 234 ms; spike 19.5 ms)". Cause: the runner tier, four times the PC's, too tight on a slow instance (this PC: 21.2 ms best of two). Fix `346a3ad` (fix run 681): six times the PC's, each pre-split cost still over its runner limit (S115's 2.6 s, 16.6 s, 52.7 s against 2.2 s, 8.8 s, 2.8 s).
- Run 682 (42566781647) on `346a3ad`: ui 1 failed, 609 passed in 1246.83 s; `test_chunk6b_point_marker.py`: "5 of 20 clicked points' markers are not whole: {'P4': '11 x 10 px, not 11 x 11', ...}", Mesa: "Failed to compile Fragment Shader [Graphic3d_ShaderProgram_5]", "error: `gl_PointCoord' undeclared". Cause: `f52a744`'s program set no GLSL version (F14's review major). Fix: `a9fdef7` (`#version 120`), pushed while run 682 went; `29f348d` (fix run 682) records it and its run's ui job ran the fixed program on llvmpipe: 684 (42571279077), attempt 1, green, 2409 passed (headless 1799 in 318.37 s, ui 610 in 1430.26 s; the marker test passing on llvmpipe).

## Real-input runs

- p2c3 whole on `19de811` (F13): 8 PASS, 0 FAIL, 13 NEEDS-HUMAN (the Confirm rows; steps 2, 3 and 8's 12 px labels the OCR cannot read); step 5: "ok: the driven d2 row's Value reads (38.1 mm) with it ('(38.1 mm)', F13)"; views 40 PASS, 2 FAIL.
- p2c4 whole on `a9fdef7` (F14): 17 PASS, 0 FAIL, 22 NEEDS-HUMAN (the Confirm rows); step 11's "each point's marker is whole" passes; views 99 PASS, 7 FAIL.

## Readings (decisions 47, 183, 186, 216)

- `p2c3.step_05_width_row` (the driven d2 greyed at (38.1 mm); the golden the docked table before F10) and `p2c3.step_05_three_inches` (pixel-identical; the state's d2 25.4 to 38.1), read by me at full size: PASS; "readings recorded (2)", promoted: "promoted into handson_golden (2)", causes F13, F10's dialog and layout, F12's framing (S98).
- p2c4's seven F14 views read at full size beside their goldens by one reader subagent, every marker enlarged: 7 PASS (each marker 45 px, both 11 px bars, symmetric; the step's words met); a pixel check of every isolated marker agreed; "readings recorded (7)", promoted: "promoted into handson_golden (7)", causes F14, F12's framing, F10's layout (S100).
- The 9 replaced goldens are kept for the planner chat (decision 257).

## Reviewer rounds (decision 138)

- F13, round 1 on `4335459`: 1 blocker, 0 major. The blocker: regeneration evaluated expressions through `model_parameters()`, which then gave the previous regeneration's measurement, so an undone width edit left a `d3 = d2` line at 38.1 mm: fixed in `fbd5a08` (seen failing on `4335459`). Notes: a driven entry's expression its measured number (taken, then withdrawn in `19de811`); a suppressed sketch's stale value (answered by the same reading); step 2's driven id for step 5 (taken).
- F13, round 2 on `fbd5a08` alone: the blocker closed; 1 major: S97 left the older dependent-expression question with the planner chat: routed to Confirm row U97 in `19de811`. Notes: the state query's measured reading tested (taken, seen failing); the state schema's line (taken); the measured expression misreads in an inch design and moves views (taken: withdrawn); the reopen check also passes on `4335459` (answered: the undo check catches the blocker).
- F14, round 1 on `f52a744`: 0 blocker, 1 major: no GLSL version, Mesa refuses `gl_PointCoord` in 1.10 and OCCT draws on silently: fixed in `a9fdef7` (`#version 120`, the test fails on any OCCT GLSL error, seen failing); run 682 confirmed the major on llvmpipe. Notes: OCCT's alpha set, not multiplied (taken); `.a` in the compatibility profile and no clip planes (answered in the code); a whole marker's 45 pixels (taken); TOM_BALL keeps OCCT's program (agreed); the desktop grab (answered: F10's precedent).

## Session-settled entries

S97 (F13, its rounds and the dependent question's route), S98 (F13's views), S99 (F14, its round, run 682's record), S100 (F14's views). Confirm row U97 added.

## Method changes

- None this session.

## Open points

- For the planner chat: the 9 hands-on goldens this session replaced (`python tools/golden.py kept --handson`), cleared by the planner chat (decision 257); Confirm row U97.
- Mesa is not on this PC; the marker program met llvmpipe in the hosted ui job only.
- Other chunks' goldens of clicked points may hold the broken marker: the next whole run reads any that move (S100).
- S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `f1469a6f054b`, S78): "full: 2427 passed in 772.79 s", goldens 18 compared, no trace written, "the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78).
