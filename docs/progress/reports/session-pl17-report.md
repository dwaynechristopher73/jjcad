# Build session PL17 report (chunk 6b, 2026-11-09 to 2026-11-10)

Build session PL17, the seventeenth of chunk 6b, on `phase-2-chunk-6b` from PL16's closing commit `1a327da`. Model: Claude Fable 5.2 (`claude-fable-5-2`) at its default effort, as decision 264 sets for chunk 6b's build sessions (the session cannot read `/model` itself; the id is the one its own system prompt names). N20 and N21 passed; N22, N23 and N25 not started.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `1a327da` level with origin, `HEAD^` = `6210cb9`; the reviewer agent offered; the prompt's last line received.
- PL16's closing run 715 (42710795261), attempt 1, green: `python tools/run_count.py 42710795261`: "2511 passed (headless 1885 in 415.62 s, ui 626 in 1248.05 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, exit 0. Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2".
- Quick gate at setup: "quick: 13 passed in 9.41 s". No full gate at setup: PL16's closing tree's full record `f597d2970880` (2529 passed in 797.62 s) and its green run.

## Step 0

- `docs/research/planner-decisions.md` numbered decisions 263 and 264: both recorded verbatim in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 264 stand.") with their edits: the SPEC's N22 section, the backlog's P26 status, CLAUDE.md's Models rule (`cb8fd21`). STATUS.md's PL16 closing row filled.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 263 and 264, run 715's counts | `cb8fd21` | quick: 13 passed in 9.33 s | 716 (42719094511), attempt 1, green, 1885 passed in 330.52 s, ui skipped |
| N20: hands-on step 24, the Grids and Snaps menu named | `b034874` | quick: 765 passed in 602.2 s; full: 2529 passed in 804.58 s; screen: 644 passed in 577.98 s | 717 (42722458751), attempt 1, green, 1885 passed in 427.54 s, ui skipped |
| N20 review: minor lines round the view, the lines' gap as the scale | `5cb222e` | quick: 1366 passed in 706.9 s; full: 2533 passed in 809.8 s | 718 (42728683773), attempt 1, green, 1887 passed in 311.57 s, ui skipped |
| N20: the chosen mode's mark | `8d8e705` | full: 2534 passed in 809.05 s | 719 (42739009020), attempt 1, green, 1887 passed in 390.15 s, ui skipped |
| N20: a switched-off field drawn dim | `a930b9d` | full: 2535 passed in 809.26 s | 720 (42742787387), attempt 1, green, 1887 passed in 381.81 s, ui skipped |
| N20: p2c6b's 92 views promoted; N20 passed | `0230331` | quick: 1378 passed in 702.05 s | 721 (42748288712), attempt 1, green, 1887 passed in 401.29 s, ui skipped |
| N21: each badge near what it ties; three screen goldens | `3c5bb16` | full: 2545 passed in 811.7 s; screen: 2 failed, 648 passed | 722 (42752710526), attempt 1, green, 1895 passed in 420.81 s, ui skipped |
| N21 review: inside the line's length, neighbours only, the edge rule on the window | `f446aed` | screen: 651 passed in 584.82 s; full: 2548 passed in 812.21 s | 723 (42756759513), attempt 1, green, 1897 passed in 377.22 s, ui skipped |
| N21: p2c6b's 10 views promoted; N21 passed | `a798870` | quick: 2052 passed in 744.91 s | 724 (42763972685), attempt 1, green, 1897 passed in 363.33 s, ui skipped |

- **N20** (backlog P14, reference 2.2, U101): `python tools/items.py pass N20`: "N20 passed: 6210cb9, b034874, 5cb222e, 8d8e705, a930b9d; full 2535 passed in 809.26 s". Hands-on step 24 written (Grid Settings by real input: Fixed 20 mm and 4 subdivisions judged on the canvas's pixels, the snap, the refusal, Cancel, Adaptive again); the menu named `menu:view.grids_menu`. Each new test seen failing against a STUB (the commit messages hold what each failed on). S110: N20 reads and promotes p2c6b's views; the earlier chunks' moved views go with N22's `--all` run.
- **N21** (backlog P22 and P30, decisions 80, 127 and 212, reference 9.2): `python tools/items.py pass N21`: "N21 passed: 3c5bb16, f446aed; full 2548 passed in 812.21 s". Research: none needed beyond the reference's 9.2 and decision 212's Confirm row (S114). Six placement rules in `jjcad/core/sketch/badges.py`, 10 unit tests, 3 UI tests on pixels, hands-on step 25. The screen gate on `3c5bb16` failed on the item's two new UI tests (their geometry off the 1024 x 728 screen's 440 px canvas); refitted in `f446aed`, screen: 651 passed.

## Real-input runs

- Step 24 alone, a trial (`handson_check.py --chunk p2c6b --steps 24`): first pass PASS.
- p2c6b whole, first try: STOPPED by the input guard at step 8, "the window in front is 'Folder location changed' (process 43364)", Google Drive's (S112). Not the app.
- p2c6b whole on `5cb222e`: no stop, no failed check; 84 views FAIL on the golden, 5 NEW-VIEW. Read: 62 views differ in the navigation bar's box alone, 5 by one to three pixels more at its edge beside the Parameters window, 17 by 8 to 15 pixels on sketch point markers. Step 24's dialog view, read at full size, showed no mark on the chosen mode: fixed (`8d8e705`).
- The marker pixels' cause, by two A/B runs of the app's code before N20 (`git checkout 4566067 -- jjcad`, put back after; the tree clean after each): step 4 alone, "A (before N20) against B (HEAD): 2682 px differ, 0 outside the bar"; steps 1 to 4, "golden against A: 8 px differ, 8 outside the bar", the same 8 pixels as HEAD's. The code before N20 draws them the same today; 8 pixels is under the views' tolerance (P 0.1 percent, A 40), so they passed until the bar took the views over it (S112).
- p2c6b whole on `8d8e705`: the 84 moved views classified as in the run read ("views not classified as in the first whole run: []"); step 24's dialog view failed its words "greyed": the two fields measured text 216 on field 60 switched off and in use alike. Fixed (`a930b9d`).
- p2c6b whole on `a930b9d`: the 84 classified the same again; step 24's six views read at full size; 92 readings recorded and promoted (`0230331`). The run after: "Views: 95 PASS, 0 FAIL, 0 NEW-VIEW", all 24 steps PASS.
- Step 25 alone, a trial: FAIL on the script's own checks (a 1 px rounding at the mirror line's end, and a Tangent pair 32 px apart on a slanted side); the second was the app's: the clearing step along a slanted curve fixed before the item's first commit.
- p2c6b whole on `f446aed`: no stop, no failed check; 7 views FAIL on the golden (steps 14, 20, 23), 3 NEW-VIEW (step 25); read and promoted (`a798870`).
- After that promote: a complete run (2026-11-10 00:09), 24 of 25 steps PASS, "Views: 97 PASS, 1 FAIL, 0 NEW-VIEW": `step_19_new_design` with the origin plane squares drawn lit, "a cluster of 102+ differing pixels", its own check ok; then a run (00:26) STOPPED by the input guard after 21 steps, "the window in front is 'Folder location changed' (process 44968)", those 21 PASS, step 19 among them, "Views: 83 PASS, 0 FAIL, 0 NEW-VIEW" (S116). No third run.

## Goldens promoted

- Screen goldens, 3, on purpose with N21 (`3c5bb16`), each read golden beside candidate: `mirror_result` (782 pixels: the six badges beside slanted lines square to them by a pixel or two; the mirror line's three in their column as before), `sketch_curves` (1126 pixels, the slot: its left Equal badge no longer cut off by the canvas's edge, decision 127; its eight Tangent badges in pairs by its joints), `fillet_result` (84 pixels: the upper joint's two Tangent badges side by side).
- Hands-on, p2c6b, 92 with N20 (`0230331`): 84 moved by the wider navigation bar (N20's Grids and Snaps button; read on 12 distinct cuts of the bar, golden over candidate three times enlarged; the 17 with marker pixels as S112 explains), `step_21_list` and `step_21_list_again` (the bar under the right-click list), and step 24's six new views.
- Hands-on, p2c6b, 10 with N21: `step_14_center_badges`, `step_14_circle_box`, `step_14_profile_selected`, `step_14_table_header` (the Parallel badge at its line's middle), `step_20_tangent_placed` (the point-on-curve badge clear of the Tangent's), `step_23_shift_placed`, `step_23_tool` (the Midpoint badge beside the arc's middle), and step 25's three new views.
- The replaced hands-on goldens are kept in `handson_golden/.replaced` for the planner chat's check. No golden of p2c1 to p2c6 was touched (S110).

## Reviewer rounds (decision 138)

- N20: one round, FINDINGS, 0 blockers, 2 majors, 8 notes. Both majors fixed in `5cb222e`; notes 1, 2, 4, 6 taken, 3, 5, 7 answered, 8 corrected (S111).
- N21: one round, FINDINGS, 0 blockers, 3 majors, 5 notes. All three majors fixed in `f446aed`; the notes answered (S115).
- The two theme fixes that reading N20's views brought (`8d8e705`, `a930b9d`) had no round of their own: each is a stylesheet rule with a pixel test, made after the item's round.

## Session-settled entries

- S110: N20 promotes p2c6b's views; the earlier chunks' moved views go with N22's `--all` run (decision 209's reason).
- S111: N20's review. S112: the chosen mode's mark; the Google Drive stop; the marker pixels not N20's. S113: a switched-off field drawn dim.
- S114: N21 as built. S115: N21's review and the small screen. S116: the runs after N21's promote.

## Method changes

- None. (One practice within the rules: a full gate run on the uncommitted tree records the tree the commit will have, so it stood in for the quick gate before four commits.)

## Open points

- For Dwayne: Google Drive's "Folder location changed" window stopped two real-input runs; it needs answering, or Drive quiet, before the next session's runs.
- For the planner chat: decision 212's "never under the navigation bar" is built as the column staying inside the mirror line's length (S114); a line shorter than its badges shows them closed up and overlapping (S115).
- For the planner chat: the theme's two new looks apply in every dialog (S112, S113); U101's added clauses; the 102 hands-on and 3 screen goldens promoted; p2c1 to p2c6's hands-on goldens stand behind the code until N22's `--all` run (S110).
- Carried: the digest after the merge; Pillow's rollback tag on this PC only (S103); S66; S68; now S116 (`p2c6b.step_19_new_design`'s origin squares lit in one whole run of two).

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `f76fa0a25e67`, S78): "full: 2548 passed in 812.39 s", goldens 18 compared, no trace written, "started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "the real pointer at (787, 151) before and (787, 151) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.
