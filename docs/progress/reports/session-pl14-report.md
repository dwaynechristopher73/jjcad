# Build session PL14 report (chunk 6b, 2026-11-09)

Opus 5.5, on `phase-2-chunk-6b` from PL13's closing commit `d73fc31` (run 686 (42575488164) green, 2409 passed). Step 0 recorded decision 258 and Confirm row U97's sources. Items: M-H and M-I passed, each with two reviewer rounds (a blocker in round 1, its fix reviewed alone in round 2). Hand-off at the item boundary at about 66 percent of the context: N16 with its gates would not fit before 70. No red run, no stop-list point, no queue row.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, Windows-11-10.0.26300-SP0, `stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-chunk-6b"; status clean, no stash; HEAD `d73fc31` level with origin, `HEAD^` = `7d3ca28`; the reviewer agent offered.
- Run 686 (42575488164): `python tools/run_count.py 42575488164`: "2409 passed (headless 1799 in 374.54 s, ui 610 in 1233.41 s)".
- Renderer check: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32): orbit 59.9 fps"; 3 passed in 8.65 s.
- Quick gate at setup: 13 passed in 9.07 s. No full gate at setup: the closing tree's full record `f1469a6f054b` (2427 passed in 772.79 s) and run 686 green.
- Planner file: decision 258 (step 0, below); its notes that the planner chat cleared all 486 kept hands-on goldens, and U97's two Autodesk quotations.

## Step 0: decision 258

Copied verbatim into `docs/status/phase-2-chunk-6b-decisions.md` ("Decisions 1 to 258 stand."); its edits: none. Confirm row U97 gained the planner chat's two quotations from Autodesk's page Dimension sketch geometry; it stands as built. Commit `ca6a17f`.

## Items

| Item | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 258, U97's sources, run 686's counts, M-H started | `ca6a17f` | quick: 13 passed in 9.04 s | 687 (42586793086), attempt 1, green, 1799 passed in 421.56 s, ui skipped |
| M-H: the idle-input check in place of the countdowns | `bc582cf` | quick: 335 passed in 130.6 s; full: 2445 passed in 772.33 s | 688 (42589737955), attempt 1, green, 1817 passed in 420.58 s, ui skipped |
| M-H review: no option skips the idle-input wait | `5b26013` | quick: 193 passed in 76.79 s | 689 (42593475377), attempt 1, green, 1824 passed in 237.96 s, ui skipped |
| M-H review: held input let go, one title-bar click, waits in every report | `491b6d2` | quick: 204 passed in 79.21 s; full: 2463 passed in 772.97 s | 690 (42594520006), attempt 1, green, 1835 passed in 385.22 s, ui skipped |
| M-H passed, S101; M-I started | `7a733e0` | quick: 13 passed in 10.09 s | 691 (42596484209), attempt 1, green, 1835 passed in 340.85 s, ui skipped |
| M-I: the weekly upstream digest and the tests-only run readers | `b50830d` | quick at the full level: 2488 passed in 773.97 s; full: 2488 passed in 774.68 s | 692 (42599600733), attempt 1, green, 1860 passed in 254.22 s, ui skipped |
| M-I review: watched projects read against their records | `f477870` | quick: 61 passed in 30.41 s | 693 (42603046901), attempt 1, green, 1861 passed in 363.66 s, ui skipped |
| M-I review: the five majors, the setup's run lists | `02723dd` | quick at the full level: 2496 passed in 775.0 s | 694 (42605377531), attempt 1, green, 1868 passed in 376.17 s, ui skipped |

`python tools/items.py pass`: "M-H passed: bc582cf, 5b26013, 491b6d2; full 2463 passed in 772.97 s" and "M-I passed: b50830d, f477870, 02723dd; full 2496 passed in 775.0 s".

M-H, as built (S101): `tools/idle_input.py` reads Windows' last-input time (`GetLastInputInfo` on the `GetTickCount` clock) and waits until `.gate/dwayne-here` is absent and the last input is 300 s old. `gate.py full` and `screen` wait on it in place of the 30-second countdown, inside both locks, and hold each test while the file is there. The hands-on driver's first app launch waits in place of the five-second countdown. Every later input (pointer moves too) and launch pauses for the file or for input stamped more than 250 ms after the run's own. Held buttons and keys are let go first, the app is brought back by one title-bar click, and each wait is a line of the run's own notes. The prompt template's 30-second line became the idle-input line, which the linter checks. The live wait: M-I's full gate waited 1.5 minutes ("the last input 3 min 31 s ago") before it started.

M-I, as built (S102): `.github/workflows/upstream-digest.yml` (weekly and on dispatch, ubuntu-latest, `issues: write` and `contents: read`, never a commit) runs `tools/upstream_digest.py --post`. It reads every pin's PyPI JSON and OSV advisories, each watched project in `tools/upstream_watch.toml` against its recorded values, and four reference projects' kernel lessons mapped to the challenge ladder, and it keeps one issue current, cut to GitHub's 65,536 characters. The six run readers and every `gh run list` a session runs read the `tests` workflow alone. CLAUDE.md gained "Upgrades"; `docs/kb/licences.md` and `docs/kb/kernel-lessons.md` were created. A dry run on this PC against the real sources read all 42 pins, 27 projects and the four repositories.

Each new test was seen failing first against a STUB, the file restored from its copy (untracked files too) and `git grep -n --untracked STUB -- jjcad tests tools` empty after each run:
- M-H: test_idle_input.py's 9 (for example "assert 300.0 == 500.0" with the age read once at the start); test_gate.py's new test ("[('pointer',), ('suite',), ('pointer',)]" with no wait); test_handson_guard.py's launch, outside-input, own-input, move, hold and guard-off tests (for example "DID NOT RAISE OutsideApp"); the eight chunks' start tests; the refusal tests ("DID NOT RAISE SystemExit"); the majors' tests ("(['click', 'click'], [('wait',)])", "(['mouseDown', 'press'], [])", no "Idle-input check at" in p2c5's and p2c6's reports).
- M-I: test_upstream_digest.py's tests (for example "assert 'v1.0.9' == 'v1.0.10'", "ConnectionResetError" escaping, "(134174, 134174)" with no cut, "'OCCT' == 'FILLET'"); the six run readers ("read past the refusal", "run 442 on 3eb88f8 is failure, not green"); the watched-project blocker test (nothing bold); the linter's run-list fault.

## Real-input runs

- p2c1 whole on `491b6d2`, after M-H's two review rounds: "Totals: 10 PASS, 0 FAIL, 8 NEEDS-HUMAN" (the Confirm rows), "Views: 28 PASS, 0 FAIL, 0 NEW-VIEW"; its notes hold one wait, "Idle-input check at 04:48:09 (the run's start, before the sample app's launch): real input went on after 0.0 min", and none for input from outside across the run, so the run's own input stays within the 250 ms slack on real Windows. No view to read or promote.

## Reviewer rounds (decision 138)

- M-H, round 1 on `bc582cf`: 1 blocker, 3 majors. The blocker: `--no-countdown` and `--all --no-countdown` skipped the start wait: fixed in `5b26013` (the flag gone from every script, `--all` refusing it). Majors: a step raising mid-press left the run holding input and no pause came after it; a pause inside `App.activate` gave two title-bar clicks within the double-click time; p2c5, p2c6 and p2c6b reports got no waits: fixed in `491b6d2`. Notes: input within the slack unseen (answered: the guard keeps it in the app); coordinates read before a pause (answered: the click stays in the app, the wait is in the notes); the fakes and real stamping (taken: p2c1's real run read for false pauses, none); the gate's minutes include the wait (answered: they measure how long the level held the PC); the quick gate's UI tests have no wait (answered, an open point); the file per checkout (answered: streams paused); the plugin holds the next test only (answered: by design); a lock screen within 5 minutes (answered: the full gates after 25 and 76 minutes idle passed with goldens compared).
- M-H, round 2 on `5b26013` alone: no findings, the blocker closed. Notes: the held count (fixed in `491b6d2`); the refusal test's exit code and the `--all` half (taken); the KB's driver line range (taken).
- M-I, round 1 on `b50830d`: 1 blocker, 5 majors. The blocker: watched projects never read for a changed licence or requires-python: fixed in `f477870` (values recorded, differences bold). Majors: reset connections stopped the run; no bound on the issue body; dropped items unsaid; the setup's `gh run list` read every workflow; an unmapped head hid the title's class: fixed in `02723dd`. Notes taken in `02723dd` (tag order, title capitals, a concurrency group, SEAM and TRIM, the winrt pins' extra, the test's pin, CLAUDE.md's wording); a digest run cited as a run fails verify_report (answered: by design).
- M-I, round 2 on `f477870` alone: no findings, the blocker closed. Notes answered (S102): GitHub-only projects have no licence field; the tag order (fixed in `02723dd`); a licence first line cut at 60 characters; watched rows unescaped; the docstring's sentence; the untested equal-values path.

## Session-settled entries

S101 (M-H as built, its rounds), S102 (M-I as built, its rounds, the `contents: read` departure).

## Method changes

- None this session. M-H and M-I are method items built to their decisions, so there is no M-entry.

## Open points

- For the planner chat: Pillow 12.3.0 has 59 OSV advisories (published from 2026-10-21) and 13.0.0 is out; a pin move under decision 236.
- For the planner chat, licences (`docs/kb/licences.md`): the cadquery-ocp wheel ships no OCCT notice; the PySide6 wheels ship only a Qt-Commercial licence file; pywin32's PyPI field disagrees with its parts.
- After the merge into `main`: dispatch the digest once (`gh workflow run upstream-digest.yml`) and read its issue.
- For the planner chat: the quick gate's UI tests run with no idle-input wait (S101).
- S66, S68 carried.

## Hand-off gate

`python tools/gate.py full` on the closing commit's tree but its report copy (record `ff513ab9ad14`, S78): "full: 2496 passed in 776.08 s", goldens 18 compared, no trace written, "started once 5 minutes passed with no mouse or keyboard input (decision 215; waited 0.0 min)", "the real pointer at (-508, 615) before and (-508, 615) after". The report copy is then added under a quick gate (S78).
