# Session PP3's report: Phase 2.5, group 1's end and group 2's start (E6a, E2), 2026-11-14 to 2026-11-15

Model: Fable 5.2 (`claude-fable-5-2`) at its default effort for the whole session (decision 294); the three reviewer rounds are the item routine's own subagent. Branch `phase-2-5`. Two build items passed (E6a, E2); E7, E3a and E3b, the prompt's third to fifth, were not started: the context reading stood at 66 percent after E2 (no new item past 60, decision 285). No merge. No summary of the context.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout ... on phase-2-5" |
| `git status` | clean at the start, no stash; the `reviewer` agent offered; the prompt's last line reached the session |
| HEAD | `dcb2078` ("session PP2 hand-off"), level with `origin/phase-2-5` after `git fetch origin`; its parent `44c8c84`, the header's sha |
| HEAD's run | 838 (43653000917), attempt 1, green, 2881 passed (headless 2146 in 472.41 s, ui 735: shard 1 244 in 558.11 s, shard 2 249 in 653.1 s, shard 3 242 in 464.87 s) |
| The install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| The renderer check | `tests/ui/test_benchmark.py`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti", 3 passed in 7.03 s |
| `gate.py quick` at setup | 13 passed in 10.18 s (docs only) |
| The planner chat's file | decisions 306 and 307 above 305, both the planner chat's answers under decision 295 |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed.

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 306 and 307 recorded, their edits (the SPEC's M-Q and E4, Confirm row U128), run 838's counts | `608bcc6` | quick: 13 passed in 10.12 s | 839 (43655563586), attempt 1, green, 2146 passed in 443.94 s, ui skipped |
| E6a: the error object, the catalogue, the 18 classes' codes, API 1.19.0 | `2dfdd98` | full: 2911 passed in 1021.34 s | 840 (43660317215), attempt 1, green, 2155 passed in 467.55 s, ui skipped |
| E6a: the review's two blockers and four majors | `11c6e6c` | full: 2917 passed in 1023.3 s | 841 (43663603359), attempt 1, green, 2159 passed in 344.99 s, ui skipped |
| E2: the ids, schema 11, the handles, API 1.20.0 | `2d83796` | full: 2927 passed in 1025.44 s | 842 (43669206629), attempt 1, green, 2169 passed in 398.91 s, ui skipped |
| E2: the review's majors | `7e88a05` | full: 2930 passed in 1032.59 s | 843 (43672356770), attempt 1, green, 2172 passed in 496.42 s, ui skipped |
| E2: 332 hands-on state goldens promoted; M2, S27; the progress files | `1ef251b` | quick: 1756 passed in 879.74 s | 844 (43678930217), attempt 1, green, 2172 passed in 321.53 s, ui skipped |
| E2: the p2c5 script's step 6 reads its mirror line from the Symmetry | `9d15816` | quick: 1756 passed in 879.28 s | 845 (43685997682), attempt 1, green, 2172 passed in 502.51 s, ui skipped |
| The closing commit | made after this report | full on its tree before this report's copy (record `d80a905c8931`): 2930 passed in 1030.56 s, the pointer where it was; quick on the closing tree | read after the push, in the session's reply |

Two local full gates failed and were mended before their commit; neither tree was pushed. E6a's first: 1 failed, 2910 passed in 1021.83 s, `tests/ui/sketch/test_state_writer.py` still naming API 1.18.0 (a version string the session's search of `tests/unit` had missed). E2's first: 1 failed, 2926 passed in 1025.98 s, `test_a_centerline_splits_the_fill_and_a_click_selects_the_smallest_profile`: a split profile's id wrote a piece as `L1#2`, and the sketch's press handling reads `#` as a spline's handle, so the click selected nothing; a piece is written `L1/2` and a headless test guards it. Each passing full gate's last lines: "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "no trace written", the pointer "before and after" equal. The two small-screen gates (`gate.py screen`): 758 passed in 723.37 s after E6a, where the pointer line read (-1584, -164) before and (-1583, -162) after, "moved during the run"; 758 passed in 730.11 s after E2, the pointer where it was.

## The two items

| Item | What it leaves | Its tests, each seen failing first | The reviewer |
|---|---|---|---|
| E6a | `jjcad/core/errors.py`: `CommandError` (code, message, params, ids, fixes, detail, severity), `Fix`, the catalogue of dotted codes (26 at E6a, exported in the registry's `errors`), `error_of`, `coded`, `carry`, `worded`, `plain_words`. Each of the 18 error classes carries its class's code; `RegenError` takes its cause's code and no longer copies an uncoded cause's text ("Fillet1 could not be rebuilt: the geometry kernel could not make its shape."); the six refusals on a regeneration's path are coded so their words stay; the two text matches read codes; Export DXF and SVG, the 3D view's label and a crashed STEP reader's sentence no longer carry the kernel's or the reader's own text; 18 places a window shows a caught exception go through `plain_words`, which writes the detail to the log. `tests/unit/test_errors.py` holds 382 raise sites with only a general code and 98 raises of a built-in exception with no code: neither may rise. API 1.19.0. | `tests/unit/test_errors.py` (13 tests), `tests/ui/sketch/test_p25_error_words.py` (5), one line each in `test_command_records.py`, `test_step.py` and `test_sketch_chunk3_value_box.py`: each against a stub in five stub runs, or on the code as it was (the Browser's `TypeError: 'bool' object is not callable`; the view's label with the marker word) | two rounds. Round one: 2 blockers (the Browser's parameter `shown` hid the new function, so a refusal there raised inside the handler; the dimension box lost its advice for `Name=foo` because the table of errors dropped the code), 4 majors (the detail logged nowhere at 12 windows; Export SVG untested; the failed command's box judged from a stand-in; OCCT's text in the 3D view's label), all fixed test first in `11c6e6c`; 8 notes taken (S24). Round two on the fix alone: PASS; 2 notes taken in `2d83796`, 3 answered |
| E2 | `Document.id_marks` (each sketch's highest number by prefix, outside the params an undo restores, saved); `Feature.body_ids` given once by `RegenContext.new_body` and saved as `"bodies"`; the feature name counters and `body_counter` saved; `regions.profile_keys` and `SketchResult.profile_ids` (`profile:L1+L2+L3+L4`); file schema 11 with `migrate_v10_to_v11`, the sample `tests/data/ids_v10.jjcad` written by `make_ids_v10.py` at `11c6e6c` before the bump; `jjcad/core/handles.py`: `Handle`, `Resolution`, `resolve` (exact, several, suppressed, gone, invalid; four `handle.*` codes), which `selection.still_there` uses. API 1.20.0. | `tests/unit/sketch/test_ids.py` (13 tests), two UI lines in `test_sketch_chunk2_profiles.py`, one in `test_constraints.py`: each against a stub in five stub runs, or on the code as it was (a profile renamed `L1/1+L1/2+L2+L3+L4`; `Resolution` with no kind) | one round: no blocker, 5 majors. Four fixed test first in `7e88a05` (a handle's kind read from its spelling: the origin, the axes, add-on prefixes; a profile renamed when a line met its edge from outside; the saved marks' read untested; the Fix test no longer reaching its clause); one answered and put to Dwayne (a layer-named sketch's name given again after an undo, S26); 4 notes taken, 6 answered |

## The hands-on scripts and the goldens

| Check | Result |
|---|---|
| `python tools/handson_check.py --all`, by real input, after E2's review fix (2026-11-14 23:24) | 7 of 7 chunks in 57.7 min; steps 105 PASS, 19 FAIL, 50 NEEDS-HUMAN by design; views 368 PASS, 332 FAIL, 0 NEW-VIEW; no stop. Every FAIL is a view's state alone: p2c2 10, p2c4 75, p2c5 245, p2c6b 2; the 19 steps failed on their views, no step on a check of its own |
| The cause | E2's first behaviour: the scripts undo and draw again, and what is drawn after an undo now takes ids never given before, so the saved states name other lines and constraints (`K1` became `K19`); two views hold a selected profile, named by its boundary since E2 |
| The reading (M2) | `docs/progress/reports/session-pp3-state-renaming.py` over `golden_pending\handson`: 332 views with 0 differing pixels whose new state is the approved one under an order-keeping renaming of the sketch's ids (330) or a profile's name alone (2); 0 views anything else. One picture opened at full size as a sample: `p2c2.step_07_left_half` (the rectangle's left half filled, "1 Sketch Profile selected") |
| Promoted | the 332 views' state hashes in `tools/handson/goldens.json` (`golden.py read --handson`, `review --handson`, `promote --handson`), commit `1ef251b`; no picture golden changed; the replaced goldens kept in `handson_golden/.replaced` for the planner chat's check |
| The run after the promotion (`--all`, 2026-11-15 00:54) | 7 of 7 chunks in 57.5 min; views 700 PASS, 0 FAIL, 0 NEW-VIEW; steps 123 PASS, 1 FAIL, 50 NEEDS-HUMAN by design. The one FAIL is a step's own check: p2c5 step 6 looked its mirror line up by the literal id `L1`, which after the earlier steps' undos is another line's (E2); "0.19 of 48 points round that place" |
| The script's fix and p2c5 run whole again | `tools/handson/p2c5.py` takes the mirror line from the Symmetry's own references (`9d15816`); `handson_check.py --chunk p2c5`: steps 20 PASS, 0 FAIL; views 270 PASS, 0 FAIL, 0 NEW-VIEW; step 6 reads "1.00 of 48 points round that place; the probe's copy centre 0.0 mm from it" |
| Image goldens | none promoted, none changed (every full gate: 18 compared, 0 NEW-VIEW) |
| `tests/golden/registry.json` | remade on purpose three times, on an empty data folder each time: `2dfdd98` (the catalogue's 26 rows, API 1.19.0), `11c6e6c` (four catalogue meanings), `2d83796` (API 1.20.0, the four handle codes) |
| A first `--all` run | started after E2's first commit and stopped by the session 11 minutes in (its own four processes ended, none left): the review's second major changed how a split profile is named, so its states would have been stale |
| UI item steps | none: E6a's SPEC has "No new step"; E2 is not a UI item; `p25c1.py` is not yet written |

## The S-entries (`docs/status/phase-2-5-decisions.md`)

| Entry | What it settles |
|---|---|
| S22 | step 0: decision 307's Confirm row is U128 (U127 was taken); how the two SPEC edits were made |
| S23 | E6a's open points: codes on the exception itself; `internal.error` beside the SPEC's `internal.kernel`; a kernel exception known by its package (measured); `RegenError`'s strict reading with six raise sites coded; `plain_words`; the Export sentences; the severity field; the recorded figures; the catalogue's export |
| S24 | E6a's review round: each blocker and major, the notes taken and answered |
| S25 | E2's open points: the marks, the body ids, the name counters, the profile id's form, the migration, the handle's shape, what `still_there` keeps |
| S26 | E2's review round: four majors fixed, one answered and put to Dwayne (the layer-named sketch) |
| S27 | what E2 moved in the hands-on scripts: 332 states, their cause and their reading; corrects S25 (h) |

## Method changes

| Entry | Before | After | Evidence | Risk and the guard |
|---|---|---|---|---|
| M2 | a hands-on view that fails its golden is read by opening its picture at full size, each one (decision 216) | a view whose picture is its golden's (0 differing pixels) and whose state alone differs is read by its state, by a script that accepts only an order-keeping renaming of the sketch's ids (and a profile's name); every other view is still opened one by one | the `--all` run of 2026-11-14 23:24: 332 state-only failures, all found pure renamings, 0 others | a state change that is more than a renaming passing as one: the script compares the whole state after the renaming; `golden.py` still wants a recorded reading and a review; the replaced goldens are kept for the planner chat |

## Minors and notes

| From | Note | Decided |
|---|---|---|
| E6a round one | `plain_words` dropped a `KeyError`'s quotes | taken: `str(exc)` as before |
| E6a round one | "16 places" was 14 | taken: 18 with the export dialogs and the view, S23 (f) corrected |
| E6a round one | the counter read `carry` as finer and failed on a one-argument `coded()` | taken: `carry` round a class is a general site |
| E6a round one | four catalogue meanings narrower than their classes | taken, the golden remade |
| E6a round one | `api.ERROR_CODES` could be added to | taken: a read-only view |
| E6a round one | a `Fix` could not be hashed | taken |
| E6a round one | a crashed STEP reader's last line of output in the on-screen sentence | taken: the detail and the log |
| E6a round one | a local `shown` in the Browser's menu handler | taken by the rename |
| E6a round two | the 382's split is 373 plain raises and 9 carry sites | taken in `2d83796` |
| E6a round two | a `Fix`'s hash could disagree with its equality | taken in `2d83796` |
| E6a round two | three `carry` calls nothing reads yet | answered: they keep the code for E3a's result |
| E6a round two | one failure logged twice | answered: harmless |
| E6a round two | the `Wide=foo` lines read the status bar's text, not its pixels | answered: as the lines above them in that test |
| E2 | bodies counted by a feature's name | taken: by the feature itself |
| E2 | a dead branch in the handles test; the migrations test's name and reach; the unused-code check widened | taken (three) |
| E2 | a full circle's pieces numbered from angle 0, so a chord's end dragged across it swaps the halves' names | answered: the split's own numbering; Phase 4's naming |
| E2 | no text parses to kind `feature` | answered: `Handle("feature", name)` resolves |
| E2 | a provisional feature's name count and a removed sketch's marks stay in the file | answered: they only ever stop a reuse |
| E2 | after an undo the working copy's counters stand above the params' | answered: no caller commits with nothing else changed |
| E2 | the four hands-on state hashes not updated in the item's commit | answered: promoted after the `--all` run (S27) |
| E2 | `Session.sketch_selection`'s profile form changed in a minor version | answered: API 1.20.0's note states it |
| The planner chat | a severity field in the error object | taken: `CommandError.severity` (S23 h) |

## What was not done, not verified, or went otherwise than planned

| What | Detail |
|---|---|
| E7, E3a, E3b | not started: 66 percent of the context after E2 |
| The 332 hands-on pictures | not opened one by one: each has 0 differing pixels by the tool's compare and its state was read by script (M2); one was opened as a sample |
| The planner chat's notes | E3a's and E3b's sources and E1a's flags (Fusion's `Command` and `CommandDefinition` pages) were not reached; Onshape's and SolidWorks' severity levels were not opened |
| E2's reach into the hands-on scripts | the SPEC called E2 "Not a UI item"; it moved 332 states (S27) |
| A refused commit's ids | used up, since the marks are raised before a feature is built; nothing reads the gap (S27) |
| "OCCT could not interpolate the fit points" | JJ CAD's own sentence, kept word for word; E6b's (S23 g) |
| The reviewer's reading | each round read the diff and the code; round two of E6a did not run the tests |

## For Dwayne and the planner chat

| For | Point |
|---|---|
| Dwayne | S26: Insert DXF's and Insert SVG's One Sketch per Layer name a sketch after its layer, so a layer inserted, undone and inserted again gives the new sketch the old name. Left so: the name is what he sees. A second insert named apart (`Walls (2)`) would be a departure for him to decide |
| The planner chat | the 332 promoted hands-on states and their kept goldens (`python tools/golden.py kept --handson`); M2 |
| The planner chat | E3a, E3b and E5a to E5f may move hands-on states again wherever a script undoes; a line in their SPEC sections would say so |
| The planner chat | E6a's departures from the SPEC's wording: `internal.error` beside `internal.kernel`, the severity field (S23) |
| E4's builder | decision 307's two cases and their tests are in the SPEC's E4; Confirm row U128 |
| E6b's builder | 382 raise sites with only a general code and 98 uncoded built-in raises, held by `tests/unit/test_errors.py` |
