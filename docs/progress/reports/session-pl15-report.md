# Build session PL15 report (chunk 6b, 2026-11-09)

Opus 5.5, on `phase-2-chunk-6b` from PL14's closing commit `2ff838d` (run 695 (42608591789) green, 2478 passed). Step 0 recorded decisions 259 to 262 and added items UP1 and M-J (decision 259 and 261). Items: UP1, M-J, N16 and N17 passed; M-J and N16 each with one reviewer round (majors fixed), N17 with two (a blocker in round 1, and in round 2 a blocker in its fix). Hand-off at the item boundary at about 80 percent of the context, past 70: N18 not started. No red run, no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `2ff838d` level with origin, `HEAD^` = `02723dd`; the reviewer agent offered.
- Run 695 (42608591789): `python tools/run_count.py 42608591789`: "2478 passed (ui 610 in 1520.16 s, headless 1868 in 416.3 s)".
- Renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.8 fps"; 3 passed in 6.89 s.
- Quick gate at setup: 13 passed in 9.02 s. No full gate at setup: PL14's closing tree's full record `ff513ab9ad14` (2496 passed in 776.08 s) and run 695 green.
- Planner file: decisions 259 to 262 (step 0); its note that no hands-on goldens were kept after PL14.

## Step 0: decisions 259 to 262

Copied verbatim into `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 262 stand."). Their edits: `items.json` gained UP1 and M-J first among the todo items; the SPEC gained `### UP1. Pillow 13.0.0` and `### M-J. The quick gate's idle-input wait`; ROADMAP's Phase 14 gained decision 262's notices-file line; decision 260 needs none. Commit `c25e0c7`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 259 to 262, UP1 and M-J added, run 695's counts, UP1 started | `c25e0c7` | quick: 13 passed in 9.02 s | 696 (42616342468), attempt 1, green, 1868 passed in 383.4 s, ui skipped |
| UP1: Pillow 12.3.0 to 13.0.0 | `ffee2e4` | quick at the full level: 2496 passed in 774.17 s | 697 (42618829354), attempt 1, green, 1868 passed in 378.96 s, ui skipped |
| UP1 review notes | `02152fa` | quick: 13 passed in 11.86 s | 698 (42620171413), attempt 1, green, 1868 passed in 425.86 s, ui skipped |
| UP1: p2c6b step 14's views, F14's marker | `6bbb139` | quick at the full level: 2496 passed in 775.87 s | 699 (42628975583), attempt 1, green, 1868 passed in 222.95 s, ui skipped |
| M-J: the quick gate's idle-input wait | `db4018f` | quick: 302 passed in 116.56 s; full: 2497 passed in 778.82 s | 700 (42629720717), attempt 1, green, 1869 passed in 378.66 s, ui skipped |
| M-J review: the desktop lock, the smoke set, the wait logged apart | `de5d186` | quick: 241 passed in 110.27 s; full: 2498 passed in 780.96 s | 701 (42634316454), attempt 1, green, 1870 passed in 409.21 s, ui skipped |
| N16: Line's press-drag from a line or an arc | `c5db568` | quick: 1166 passed in 580.33 s; full: 2501 passed in 781.69 s; screen: 631 passed in 560.8 s | 702 (42639102830), attempt 1, green, 1870 passed in 343.5 s, ui skipped |
| N16 review: the midpoint, the click, the chain | `728abfb` | quick: 424 passed in 336.97 s; full: 2503 passed in 783.26 s | 703 (42646713008), attempt 1, green, 1870 passed in 378.16 s, ui skipped |
| N17: Setup Curvature Display | `a5f4030` | quick: 2008 passed in 733.27 s; full: 2505 passed in 787.99 s; screen: 635 passed in 566.58 s | 704 (42652710328), attempt 1, green, 1870 passed in 386.41 s, ui skipped |
| N17 review round 1: every close but OK takes it back | `c8c7959` | quick: 169 passed in 88.36 s | 705 (42657541586), attempt 1, green, 1870 passed in 343.33 s, ui skipped |
| N17 review round 2: a second spline's dialog | `43d0547` | quick: 171 passed in 93.38 s | 706 (42659240084), attempt 1, green, 1870 passed in 305.7 s, ui skipped |
| N17: step 21's check, its views promoted | `52283d1` | quick: 181 passed in 83.27 s; full: 2507 passed in 792.56 s | 707 (42664804470), attempt 1, green, 1870 passed in 382.39 s, ui skipped |

`python tools/items.py pass`: "UP1 passed: ffee2e4, 02152fa, 6bbb139; full 2496 passed in 775.87 s", "M-J passed: db4018f, de5d186; full 2498 passed in 780.96 s", "N16 passed: c5db568, 728abfb; full 2503 passed in 783.26 s" and "N17 passed: a5f4030, c8c7959, 43d0547, 52283d1; full 2507 passed in 792.56 s".

UP1, as built (S103): Pillow 13.0.0 in the `dev` and `handson` extras. Decision 236's steps: (1) decision 259's OSV reading stands for the digest, whose first run follows the merge; (2) PyPI's License-Expression MIT-CMU, the wheel's METADATA the same, the LICENSE at tag 13.0.0 (its commit in docs/kb/licences.md) MIT-CMU, the same twelve bundled libraries at patch versions; (3) the `cp312-cp312-win_amd64` wheel installed clean in a fresh venv on Python 3.12.10, and run 697 installed "Pillow-13.0.0" on windows-latest; (4) the annotated tag `pin/pillow-12.3.0` on `c25e0c7`, local only (S103); (6) the full level 2496 passed with 18 goldens compared, and `handson_check.py --all` on 13.0.0: 7 of 7 chunks, "Views: 619 PASS, 3 FAIL, 0 NEW-VIEW", the three FAILs p2c6b step 14's centre point marker drawn whole since F14 (an 11 x 11 px box), read PASS and promoted; (8) a root `CHANGELOG.md` and the Pillow row of `docs/kb/licences.md`.

M-J, as built: `gate.py quick` takes the desktop lock, builds its run's environment inside it and waits for decision 215's idle-input check before a pytest run that reaches a UI test (a `tests/ui` file or folder among its targets: reached, changed or in the smoke set, so every code change's quick gate); each such run loads the `tools.idle_input` plugin; one that reaches none does not wait and says so. Each run's log entry carries the minutes waited; `items.py metrics` judges decision 113's mean without them. The prompt template's idle-input sentence names the quick gate and the long timeout.

N16, as built (S104, Confirm row U98): Line's first press on the inside of a line (its midpoint too) or on an arc, dragged past the click slop, draws along the line's normal or the arc's tangent at the press, the glyph beside the cursor, and the release writes a point-on-curve coincident (a Midpoint at the midpoint) and a Perpendicular or Tangent; the chain goes on from its end. A click, a drag under 2 px off the line, a crossing, Ctrl, a circle, an ellipse or a spline start a line as before.

N17, as built (S105, Confirm row U99): Toggle Curvature Display turning a comb on opens Autodesk's Setup Curvature Display in the Command panel: Density (teeth along the spline, 2 to 100, starting at the comb's old count) and Scale (times the 40 px longest tooth, 0.1 to 10, starting at 1), shown at once; OK keeps; Cancel, Esc, the panel's x, another dialog, Finish Sketch and the spline's deletion take the command back. A comb with no settings draws as before (the goldens unchanged).

Each new test was seen failing first, the file restored after each stub run and `git grep -n --untracked STUB -- jjcad tests tools` empty after each:
- UP1: the pin test against the 12.3.0 pin ("Extra items in the left set: 'Pillow==13.0.0'").
- M-J: the gate test with the wait stubbed ("[('suite',), ('suite',)]"); the review's tests on the code before their fix ("('wait', ..., True, None)": no holder at the wait; the log line without the wait).
- N16: the perpendicular and tangent tests with the press-drag stubbed ("the preview does not run along the line's normal", "... the arc's tangent"); the review's four, each with its change stubbed ("the preview does not run down the normal", "a click drew a line", "the Perpendicular glyph stays after the release", the chain's next line missing).
- N17: four stubs (the dialog not opened: "Toggle Curvature Display opened no Setup Curvature Display"; Density ignored: "Density 10: 19 teeth"; Scale ignored: "Scale 2 does not draw the longest tooth twice as long"; Cancel not taking the comb back); round 1's test on the code before its fix ("Esc from the canvas kept the comb as previewed"), its hooks each stubbed (the Move/Copy case, "Finish Sketch: Setup Curvature Display still open"; the x's own connection alone left the test passing, the panel's title change taking it back); round 2's test on the code before its fix ("opened no working dialog for B"), and the deletion branch stubbed ("stayed open on a deleted spline").

## Real-input runs

- `handson_check.py --all` on Pillow 13.0.0 (`ffee2e4`): 51.6 min, "Views: 619 PASS, 3 FAIL, 0 NEW-VIEW", 103 steps PASS, 1 FAIL (p2c6b step 14, on its three views alone), 54 NEEDS-HUMAN. The three read at full size: the only change, x 189-200, y 206-216, the Center Rectangle's centre point marker drawn whole (F14, PL13's `a9fdef7`); PASS, promoted in `6bbb139`.
- p2c6b whole on `c5db568` (N16): "Views: 69 PASS, 0 FAIL, 4 NEW-VIEW"; step 20's four views read at full size PASS (the tangent line's foot enlarged: its point-on-curve badge half under a Tangent badge, N21's placement), promoted in `728abfb`.
- p2c6b whole on `43d0547` (N17): step 21 FAILed on its own check ("352 violet pixels, 345 at the start"); the view read at full size showed the comb right, so the check now measures the comb's reach. p2c6b whole again: "Views: 73 PASS, 0 FAIL, 6 NEW-VIEW", 21 steps PASS; step 21's six views read at full size PASS, promoted in `52283d1`.

## Reviewer rounds (decision 138)

- UP1, round 1 on `ffee2e4`: no blocker or major. Notes: S103's rollback wording, three KB citations into `pyproject.toml`, the changelog named in licences.md, the changelog's two sentences, `getdata()`'s deprecation (taken in `02152fa`); the gate's record names no Pillow version (answered: run 697's install line).
- M-J, round 1 on `db4018f`: 3 majors, fixed in `de5d186`: the wait outside the desktop lock; the smoke set's path untested; the wait inflating decision 113's mean. Notes taken: NO_WAIT in the other quick calls, a folder holding `tests/ui`, the prompt template's line, the KB row's timeout advice; the S101 open point closes here.
- N16, round 1 on `c5db568`: 3 majors, fixed in `728abfb`: the midpoint snap left out (S104); a click test that could not fail; the chain going on untested. Notes taken: the too-short fallback's band and glyph, the glyph's kind and a clean solve asserted, the other side of the normal, U98's and 5.1's words; answered: a circle stays as before (decision 210 names an arc).
- N17, round 1 on `a5f4030`: 1 blocker (the panel's x and Esc from the window kept the preview), 2 majors (Finish Sketch and a replacing dialog; the after-OK check), fixed in `c8c7959`. Notes taken: U99, the KB, the plan's P3 row, step 21's check; answered in S105: the 100-teeth clamp, a closed spline's seam, Enter in a box, the older comb test.
- N17, round 2 on `c8c7959` alone: 1 blocker (the fix's own regression: a dialog replaced by another spline's cleared that one's spline) and 1 major (the deletion's take-back untested), fixed in `43d0547`; no third round. Notes: the x connection's comment (taken); the Finish Sketch case judges the closed dialog only (answered: all a user sees there); step 21's Scale check (taken in `52283d1`).

## Session-settled entries

S103 (UP1: the local rollback tag, the root changelog, steps 1 and 3), S104 (N16: which presses start the press-drag), S105 (N17 as built, both review rounds).

## Method changes

- None this session. M-J is a method item built to its decision, so there is no M-entry.

## Open points

- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: the rollback tag `pin/pillow-12.3.0` is local only (S103).
- For the planner chat: Confirm rows U98 and U99; the three hands-on goldens UP1's promotion replaced, kept in `handson_golden/.replaced`.
- S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `cb0f5caa30da`, S78): "full: 2507 passed in 803.84 s", goldens 18 compared, no trace written, "started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "the real pointer at (683, 20) before and (683, 20) after". The report copy is then added under a quick gate (S78).
