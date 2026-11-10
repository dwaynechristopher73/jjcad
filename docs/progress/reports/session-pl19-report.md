# Build session PL19 report (chunk 6b, 2026-11-10)

Build session PL19, the nineteenth of chunk 6b, on `phase-2-chunk-6b` from PL18's closing commit `c40d746`. Model: Dwayne set `claude-opus-5-5` with `/model` before pasting the prompt; the session's own system information named Fable 5.2 until the session was resumed at about 16:54 and Opus 5.5 after it. Decisions 266 to 268 recorded with their edits; N22 finished and passed (it came in progress from PL18). M-K, N23 and N25 to N27 were not reached: N22's three whole real-input runs and their reading took the session to about 72 percent of its context (decision 155: a hand-off at an item boundary, never a compaction). No red run.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `git remote -v` the origin on GitHub, `git worktree list` the main checkout alone, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `c40d746` level with origin, its subject PL18's hand-off, its parent `515de4d` the prompt's header sha. The `reviewer` agent type was offered and used.
- PL18's closing run 728 (42807133174), attempt 1, green: `python tools/run_count.py 42807133174`: "2534 passed (headless 1897 in 419.85 s, ui 637 in 1616.02 s)".
- Install: `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`, "Successfully installed jjcad-0.0.1". Renderer check: "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 57.9 fps".
- Quick gate at setup: "quick: 13 passed in 9.35 s". No full gate at setup: PL18's closing tree has its full record `52deb788318e` (2552 passed in 858.0 s) and its green run.

## Step 0

- `docs/research/planner-decisions.md` numbered decisions 266 to 268: recorded verbatim in `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 268 stand.") with their edits: M-K first among the todo items in `docs/progress/items.json` and its section in the SPEC; `docs/testing/build-task.md` holding the scheduled task's instruction; N22's SPEC line for decision 268, the backlog's F7 row, Confirm row U102's Select clause. `.gate/` was already ignored whole, so `.gitignore` is unchanged. Decision 267 makes no repository edit.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 266 to 268, run 728's counts | `5f1a487` | quick: 13 passed in 9.3 s | 729 (42823663357), attempt 1, green, 1897 passed in 396.05 s, ui skipped |
| N22: the Select panel (decision 268) | `dbb567c` | quick: 2064 passed in 805.95 s; full: 2553 passed in 854.99 s; screen: 656 passed in 629.96 s | 730 (42827358160), attempt 1, green, 1897 passed in 387.51 s, ui skipped |
| N22 review: Select disarms a navigation mode, the app bar's height tested, step 26's words | `874b60f` | quick: 185 passed in 91.37 s | 731 (42832127992), attempt 1, green, 1897 passed in 391.87 s, ui skipped |
| N22: a dialog's message line asks for its room; the scripts after the first whole runs | `d69e3f1` | quick: 466 passed in 387.23 s | 732 (42871119294), attempt 1, green, 1897 passed in 216.66 s, ui skipped |
| N22: p2c3 step 8's line back, p2c6b step 23's hover | `6851b07` | quick: 446 passed in 364.46 s | 733 (42877087806), attempt 1, green, 1897 passed in 340.57 s, ui skipped |
| N22: the 652 hands-on views promoted; N22 passed | `e43b488` | full: 2556 passed in 867.49 s | 734 (42916536140), attempt 1, green, 1897 passed in 386.71 s, ui skipped |
| Hand-off | this closing commit | full on its tree (below) | read by the next session |

N22, what this session added (S121 to S124):

- Decision 268's Select panel: the Sketch row's last panel, one icon (Select, lit while no sketch tool runs), Select and Window Selection in its drop-down; a click on either ends a running tool as Esc does and disarms an armed navigation mode, and with no tool running changes nothing, the selection included (Confirm row U102). Plugin API 1.14's `add_to_panel(..., lit=)`. The Solid tab's panel left to Phase 4 (S121).
- The new tests and what each failed on against its stub (each stub restored, `git grep -n --untracked STUB -- jjcad tests tools` empty after each): the Select test on lit() ignored ("0.00 of it in the accent colour"), no re-mark after a click, the command doing nothing ("'trim' in ('', None)"), the panel not registered, and Select leaving Orbit armed ("'orbit' is None"); the app bar's height test on the scroll bar's height asked for again ("the app bar is 49 px tall; its buttons need 39"); the dialog-fit test on the message line asking for no room ("these rows are not wholly in view: ['Direction Type 2']"); the probe test on a cut palette box listed ("[('show_profile', [1086, 601, 254, 24])]").
- The whole runs' faults and the scripts' changes: S123.

## Real-input runs

All by `python tools/handson_check.py`, the input guard on, the idle-input check before each; none stopped by the guard, and Google Drive's window did not come up.

- `--all` 2026-11-10 10:09 on `874b60f`, 54.5 min, 7 of 7 chunks: 43 steps PASS, 69 FAIL, 53 NEEDS-HUMAN; views 7 PASS, 643 FAIL, 8 NEW-VIEW. Ten functional checks failed, each rooted (S123).
- `--all` 11:14 with the first script fixes, 51.2 min: 47 PASS, 64 FAIL, 54 NEEDS-HUMAN; one functional check failed (p2c6b step 23, rooted to a jump onto the Length box, S123).
- `--all` 12:50 on the tree of `d69e3f1`, 55.2 min: 47 PASS, 64 FAIL (views not yet approved only), 54 NEEDS-HUMAN; no functional check failed.
- p2c3 and p2c6b whole on the tree of `6851b07`: no functional check failed.
- The final `--all` 14:29 on `6851b07` with the promoted goldens, 51.4 min: 110 steps PASS, 1 FAIL, 54 NEEDS-HUMAN; views 658 PASS, 1 FAIL, 0 NEW-VIEW. The FAIL: `p2c6b.step_19_new_again`, a 108-pixel cluster in a 10 x 16 px box: the origin plane squares drawn hover-lit, the step's own checks passing ("the squares cover 244 pixels round (682.5, 366.5)"), S116's timing point, not N22's.
- p2c6b whole at 17:15 on `6851b07` with the promoted goldens: 26 of 26 steps PASS, 106 views PASS, no candidate.
- The NEEDS-HUMAN steps: the Confirm rows and the 12 px labels the OCR cannot read; each label read in its picture by the readers ("60", "Ø8", "R10", "3.5375").

## Goldens promoted

- Hands-on: 652 views read at full size and promoted by `python tools/golden.py read --handson`, `review --handson` and `promote --handson --all` (644 replaced, each kept in `handson_golden/.replaced`; 8 new: `p2c6b.step_15_row` and step 26's seven). Each changed cluster's cause is S124's list: N22's row; the canvas 27 px taller and the drawing about 6 per cent larger; N20's wider navigation bar; the overlay on its geometry (S118); N21's badge places; S112's and S113's dialog looks; p2c5's own fit zoom a notch further out; `frame` reaching its aim above the navigation bar; S123's script places. Six were passed by the session over a reader's FAIL or DOUBT, each with its reason in its recorded reading (S124).
- Screen goldens: none changed; every gate compared the 18.

## Reviewer rounds (decision 138)

- N22, one round on `b0c578b..dbb567c` (`.gate/review/N22.diff`, 4905 lines): VERDICT PASS, 0 blockers, 0 majors, 7 notes. Taken in `874b60f`: step 26's words; Select disarming a navigation mode; the app bar's 39 px tested; a missing space. Answered: the row cut below about 630 px; a spike reading a removed probe key; p2c4's checks resting partly on Select's light (S122). It found nothing that would stop a real click on a family's entry from opening its submenu; the whole runs confirmed it by real input.
- No second round: no blocker.

## Session-settled entries

- S121: the Select panel as built (decision 268).
- S122: N22's review, one round.
- S123: N22's whole runs: the app fault, the probe fault, the scripts' changes.
- S124: the 652 hands-on views read and promoted, by cause; the planner's `step_18` note checked.

## Method changes

- None this session.

## Open points

- For the planner chat: the Solid tab's Select panel left to Phase 4 (S121).
- For the planner chat: `p2c5.step_12_reopened` (the seed circle's rim under the navigation bar's right end) and `p2c6.step_16_broken` (the top Tangent badge over the short line's Horizontal badge), each promoted with its reading (S123, S124).
- For the planner chat: `p2c6b.step_18_on_face`'s 26 px status-bar box is the same in its approved picture before N22 (S124); the 644 kept goldens wait for the check.
- S116's lit origin squares came back in one whole run of two (`p2c6b.step_19_new_again`).
- Next: M-K (decision 266), then N23, N25 to N30. `items.py pass N22` recorded "N22 passed: 515de4d, dbb567c, 874b60f, d69e3f1, 6851b07, e43b488; full 2556 passed in 867.49 s"; PL19 added to N22's sessions beside PL18 (`items.py start` refuses a second start of an item in progress).
- The next prompt: `python tools/make_prompt.py` on `e43b488` (run 734 green): "18 claims checked, 0 FAIL", 1194 words, M-K alone (its words and the open points fill the 1200). The first make, with longer open points, was 1286 words and failed its check; the hand-off note's open points were shortened and the prompt made again.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `8dd14d68d59d`, S78): "full: 2556 passed in 859.38 s", goldens 18 compared, "full: no trace written", "full: started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "full: the real pointer at (931, 654) before and (931, 654) after". The report copy is then added under a quick gate (S78). The closing commit's own run is read by the next session.

`python tools/verify_report.py .gate\session-pl19-report.md --branch phase-2-chunk-6b` on this report before its commit: "40 claims checked, 0 FAIL".
