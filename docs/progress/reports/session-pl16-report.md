# Build session PL16 report (chunk 6b, 2026-11-09)

Build session PL16 (Opus 5.5), the sixteenth of chunk 6b, on `phase-2-chunk-6b` from PL15's closing commit `6914b52`. N18 and N19 passed; N20 begun, in progress at its first commit `6210cb9`.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `6914b52` level with origin, `HEAD^` = `52283d1`, the header's branch sha; the reviewer agent offered (the session was parked at `d73fc31`; `.claude/agents/` unchanged since, only the item-done skill's text).
- Run 708 (42669677179): `python tools/run_count.py 42669677179`: "2489 passed (headless 1870 in 251.53 s, ui 619 in 1242.75 s)".
- Renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.9 fps"; 3 passed in 7.03 s.
- Quick gate at setup: 13 passed in 9.19 s. No full gate at setup: PL15's closing tree's full record `cb0f5caa30da` (2507 passed in 803.84 s) and run 708 green.
- Planner file: no decision above 262; its note that PL15's three kept hands-on goldens were checked and cleared.

## Step 0

No decision to record. STATUS.md's PL15 closing row took run 708's counts; N18 started (`0e7ba98`).

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: run 708's counts, N18 started | `0e7ba98` | quick: 13 passed in 9.17 s | 709 (42677599508), attempt 1, green, 1870 passed in 389.67 s, ui skipped |
| N18: the tangent circles' plain refusal | `9655162` | quick: 1208 passed in 599.25 s; full: 2509 passed in 796.54 s; screen: 639 passed in 576.75 s | 710 (42680087989), attempt 1, green, 1870 passed in 405.18 s, ui skipped |
| N19: the Midpoint snap and constraint on arcs | `1881d7f` | quick: 2024 passed in 743.41 s; full: 2520 passed in 799.02 s; screen: 642 passed in 576.41 s | 711 (42688140000), attempt 1, green, 1878 passed in 388.95 s, ui skipped |
| N19 review: Shift's yield, a Midpoint over a point-on-arc | `cdc695e` | quick: 538 passed in 440.85 s; full: 2524 passed in 799.74 s | 712 (42694202837), attempt 1, green, 1882 passed in 335.26 s, ui skipped |
| N18 and N19: p2c6b steps 22 and 23's views promoted | `4566067` | quick: 155 passed in 55.12 s | 713 (42699373481), attempt 1, green, 1882 passed in 382.44 s, ui skipped |
| N20 (in progress): Grid Settings, the 18 screen goldens | `6210cb9` | quick: 1498 passed in 716.27 s | 714 (42706982002), attempt 1, green, 1885 passed in 418.97 s, ui skipped |

- **N18** (decision 211): 2-Tangent and 3-Tangent Circle refuse an arc, a circle or another curve with "<tool> takes lines only, not a Sketch Arc: pick a line", in Fusion's object names (`not_a_line`), nothing picked; departure 13 and backlog P4 closed in the plan, reference 5.3 settled, the KB and manual (S106). Test `tests/ui/sketch/test_chunk6b_tangent_circles.py`, both tools, failed against a STUB putting back "<tool>: pick a line". Passed with `items.py pass N18`: "N18 passed: 9655162; full 2509 passed in 796.54 s".
- **N19** (backlog P5, reference 9.2): an arc's middle (half way round its sweep) is a midpoint snap Shift forces; Midpoint takes a point and an arc; the solver's form (the point on the arc, its angle a parameter half way between the arc's two angles) measured in a spike first: dof 0 on a fixed arc within 3.3e-10 mm for sweeps past a half turn, negative and across 2 pi, dof 5 free (S107). Line's N16 press-drag starts from an arc's midpoint too. Tests: test_snaps (two), test_constraints (three), solver cases 180 to 183, `tests/ui/sketch/test_chunk6b_arc_midpoint.py` (three); each failed against a STUB of its part (the commit messages list each). Passed: "N19 passed: 1881d7f, cdc695e; full 2524 passed in 799.74 s".
- **N20** (backlog P14, reference 2.2; Autodesk's "How to edit your grid spacing in Fusion"): Grid Settings in the navigation bar's Grids and Snaps menu, Adaptive or Fixed with Major Grid Spacing and Minor Subdivisions, app-wide preferences; Fixed draws major and fainter minor lines and Snap to grid takes the minor step; the grid's scale read along an orbited view's foreshortened axis (S189 note 2). Tests `tests/unit/sketch/test_grid_settings.py` (three) and `tests/ui/sketch/test_chunk6b_grid_settings.py` (two), each failed against a STUB of its part (the commit message lists each). In progress (S109): the new button widens the navigation bar, which stands in nearly every hands-on view; its full gate, review, step 24 and the `--all` run go to the next session.

## Real-input runs

- `handson_check.py --chunk p2c6b --steps 22` on `9655162` (N18): step 22 PASS; 7 views read at full size, all PASS.
- `--steps 23` on `1881d7f` (N19): step 23 PASS; its Shift view read zoomed showed the on-curve marker: the script's move with Shift held was 0.2 mm, under a pixel, so no move reached the app (the click wrote the Midpoint); the script now moves along the arc (S108).
- p2c6b whole on `cdc695e`: every step's first pass PASS, "Views: 79 PASS, 0 FAIL, 10 NEW-VIEW"; the 10 (steps 22 and 23) read at full size by a read-only subagent, all PASS, step 23's Shift view confirmed enlarged (the midpoint marker on the arc's middle, the Midpoint glyph by it); `golden.py read --handson` recorded 10 PASS; `promote --handson` the 10, all new (`4566067`).

## Goldens promoted

- Hands-on, `4566067`: `p2c6b.step_22_dropdown_2tangent`, `step_22_dropdown_3tangent`, `step_22_two_arc`, `step_22_two_circle`, `step_22_two_line`, `step_22_three_arc`, `step_22_three_circle` (N18's refusals), `step_23_shift_marker`, `step_23_shift_placed`, `step_23_tool` (N19's snap and constraint); all new, none replaced.
- Screen, `6210cb9` (N20): all 18 (`fillet_result`, `mirror_result`, `move_manipulator`, `offset_preview`, `part_box_selected`, `part_face_selected`, `part_home`, `pattern_circular`, `pattern_rectangular`, `sketch_constraint_badges`, `sketch_curves`, `sketch_dimensions`, `sketch_driven_dimension`, `sketch_entered_xy`, `sketch_feedback_colours`, `sketch_profiles`, `sketch_text`, `trim_highlight`). Cause: the navigation bar wider by the Grids and Snaps button and re-centred, 1777 pixels in the bar's rows (read enlarged, before and after); in the 15 with a sketch grid 8 more pixels where a grid line crosses the ViewCube's Y and Z letters, the letters now over the line (read enlarged; cause not traced, the navigation bar's change the only one near). For the planner chat's check (decision 185).

## Reviewer rounds (decision 138)

- N18: no round, the code change being the refusal's wording alone with its test and docs (S106).
- N19, round 1 on `1881d7f`: 2 majors, fixed in `cdc695e` with tests seen failing first, not reviewed again: Shift's yield to Line's tangent taken where no tangent exists (from inside the arc's circle, over an ellipse beside a line's middle); the Midpoint refused on a point already held on the arc (now replacing that point-on-curve coincident). Notes: case 183 (a sweep past a half turn) taken; the Tangent badge after a press-drag from an arc's middle is N21's; the line form not recorded on its line and a fixed point moved by the tool answered as before N19; the Shift reading on an arc recorded as Confirm row U100 (S108).
- N20: its round comes after its full gate, next session.

## Session-settled entries

S106 (N18 as built, no round), S107 (N19 as built), S108 (N19's review and step 23's script fix), S109 (N20 as built and why it stops at its first commit).

## Method changes

- None this session.

## Open points

- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: the rollback tag `pin/pillow-12.3.0` is local only (S103).
- For the planner chat: Confirm rows U100 and U101; backlog P62; the 18 screen goldens `6210cb9` promoted.
- S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `f597d2970880`, S78): "full: 2529 passed in 797.62 s", goldens 18 compared, no trace written, "started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "the real pointer at (-303, -119) before and (-303, -119) after". The report copy is then added under a quick gate (S78).
