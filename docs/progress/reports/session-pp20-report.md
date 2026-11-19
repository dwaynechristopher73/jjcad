# Session PP20's report: Phase 2.5, E20 passed, 2026-11-19

Model: Fable 5.2 (`claude-fable-5-2`) at effort medium as read from the session at its start (`mcp__ccd_session_mgmt__get_session` on `self`, 2026-11-19: model `claude-fable-5-2`, effort `medium`), route F under decision 318, the level the prompt's header names; no other model or level.

Usage: session claude-fable-5-2 at medium: 186 requests, peak context 548244 tokens, cached re-reads 68123266 tokens, output 209673 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 175 requests, peak context 213150 tokens, cached re-reads 20445849 tokens, output 175000 tokens (python tools/usage_report.py --session PP20; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\a7bd4fb9-0fd3-4391-af91-d289ca1e5981.jsonl)

M-R4's figures (decision 352): the first request held 99,045 tokens (9.9 percent; the transcript's first request, read by a scratch script); `get_usage` once, after setup and the Read first list (`.gate/read-first.md`, the KB index and the tricky-code index) and before the planner file, 128,127 tokens (12.8 percent): 29,082 tokens (2.9 percent) between the two. Setup's end was not read apart from the list (decision 340's one reading), so the list's own share is not separated in this session.

## For Dwayne first: the build wrote into your JJ CAD data folder (S129)

| What | The line |
|---|---|
| Where | `C:\Users\dwayn\AppData\Local\JJCAD\journal`, JJ CAD's records of commands: at most 200 files, the oldest removed past that |
| What is there now | 200 records, every one written by a build process, none by your own JJ CAD (each file's header and stamp read by script: 113 numbered 88 to 200 stamped 20261118-194050; 9 from scripts later that evening; 78 from this session's test) |
| Before this session | one process wrote records 1 to 200 between 19:40:50 and 19:45:48 on 2026-11-18 (the random-order census run as a script, outside pytest). 200 is the folder's cap, so it pushed out every older record, whatever your own JJ CAD had recorded; whether there were any can no longer be read from the folder |
| This session's fault | `tests/unit/test_save_failures.py` (commit `2128603`) undid the shared patcher, lost its own data folder and wrote 78 records there over the gate runs of `2128603`, `fbd0b65` and `d8376fa` (03:47 to 05:31). They pushed out build records only. Found by the reviewer's round 1 |
| Not touched | `preferences.json` (2026-10-23 05:02) and `layout.json` (2026-11-03 06:26) keep their dates; no design file is in that folder |
| Closed | the test uses a patcher of its own; `tests/conftest.py` gives the whole run the build's `.gate/appdata/pytest`; the hands-on package, the tests package and the three spikes that make a session set `.gate/appdata`; `tests/unit/test_app_data_guard.py` holds all three (commits `e54e719`, `cb65218`) |
| Proof it holds | the folder's newest record was `20261119-051341-1766.jsonl` before the fix and after every later run: five runs of the whole suite, the deep property, random-order and fuzz steps; `.gate/appdata` held 0 files after the suite (no test fell back) |
| Nothing deleted | the fix changed and deleted nothing in your folder |
| Yours to say | (1) delete the 200 build records or leave them (they roll off as designs are opened; I recommend leaving them); (2) whether a build session's own `python -m jjcad` should get a data folder of its own: today it writes to yours, as your own use does |

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; the main checkout on `phase-2-5` at `b4d9804`, and a second worktree, detached at `b1910ec`, in an earlier session's scratchpad folder (not this session's; left as found); `tools/stream.py where`: main checkout, exit 0 |
| The tree | `git status -sb` clean, no stash; the Agent tool offered `reviewer`; the prompt's last line was there |
| HEAD | level with origin at `b4d9804`, "P2.5: session PP19 hand-off: ..."; its parent `46e9cc3`, the header's branch sha |
| HEAD's run | 957 (44474532011), attempt 1, green, 3411 passed (headless 2648 in 591.84 s, ui 763: shard 1 256 in 523.18 s, shard 2 256 in 667.02 s, shard 3 251 in 577.45 s), read with `python tools/run_count.py 44474532011` |
| Install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| Renderer | `python -m pytest tests/ui/test_benchmark.py -s -q`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 6.97 s |
| Gate | `python tools/gate.py quick`: 13 passed in 11.26 s; no full gate at setup (PP19's closing commit has its full-gate record, tree `d254727`, 3429 passed in 1165.7 s, and its green run) |
| The planner chat's file | decisions 350 to 352, recorded verbatim at step 0 with their edits |

## The commits, their gates and their runs

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 350 to 352 and their edits; run 957's counts | `ddee900` | quick (docs): 13 passed in 11.29 s | 958 (44489364756), attempt 1, green, 2648 passed in 454.90 s, ui skipped |
| E20: the importer fuzz, the save's safe replace, the create operations' property, the count | `2128603` | quick: 2217 passed in 1001.66 s | 959 (44495459621), attempt 1, green, 2711 passed in 631.58 s, ui skipped |
| E20: the fuzz's kept files kept byte for byte | `fbd0b65` | quick: 2218 passed in 1003.47 s | 960 (44498251865), attempt 1, green, 2712 passed in 630.60 s, ui skipped |
| M18 recorded | `58a6ae4` | quick (docs): 13 passed in 12.98 s; full: 3493 passed in 1176.28 s, no trace, the pointer where it was | 961 (44498340763), attempt 1, green, 2712 passed in 568.52 s, ui skipped |
| E20: tests that kill the mutation step's survivors | `d8376fa` | quick: 55 passed in 37.8 s; full: 3496 passed in 1189.21 s, no trace, the pointer where it was | 962 (44503634840), attempt 1, green, 2715 passed in 612.61 s, ui skipped |
| E20: the review's round 1 | `e54e719` | the whole suite (the shared setup changed): 3500 passed in 1180.96 s, the pointer where it was | 963 (44512667226), attempt 1, green, 2719 passed in 672.89 s, ui skipped |
| E20: the review's round 2 | `cb65218` | the whole suite: 1 failed, 3503 passed in 1180.91 s (`test_the_raise_sites_with_only_a_general_code_or_none_are_counted_and_may_only_fall`: 381 for 380, fixed before the commit); then 3504 passed in 1179.83 s, the pointer where it was | 964 (44520866480), attempt 1, green, 2723 passed in 609.52 s, ui skipped |
| E20: the review's round 3, its notes; S133 | `98dc813` | full: 3504 passed in 1183.94 s, no trace, the pointer where it was | 965 (44529496745), attempt 1, green, 2723 passed in 607.82 s, ui skipped |
| The closing commit | the closing commit | full on its tree before the report's copy: 3504 passed in 1182.47 s (.gate/records, tree 8d21b39), no trace, the pointer where it was; quick on the closing tree | read after the push, in the session's reply |

No run was red, cancelled or failed to start. No golden was promoted or changed. No hands-on run (the item changes no UI).

## The items and jobs

### Step 0: decisions 350 to 352

Recorded verbatim from the planner chat's file ("Decisions 1 to 352 stand."), S117, S118 and S121 marked answered; item E14's fourth cost (decision 350); the new item E22 and its SPEC section just before E14 (decision 351). Commit `ddee900`.

### E20: files that fail, and properties below the window (passed)

| Part | What was built | Evidence |
|---|---|---|
| (a) the importer fuzz | `tests/unit/test_dxf_fuzz.py`, `tests/unit/test_svg_fuzz.py` and `tests/fuzzing.py` (the mutations; a reader process a hang or a hard crash cannot take the run with; a 20 s limit a file); 20 files kept under `tests/data/fuzz` and read again every run | on the importers as they stood: 22 failed (the 20 kept files and both fuzz tests); after the fix: 22 passed, and 3,000 changed files a kind from each of seeds 1, 7 and 11 with no fault |
| (a) what the fuzz found | ezdxf's `DXFAttributeError`, `DXFValueError` and an `AttributeError` raised past `read_dxf`; `LookupError` past `read_svg`; coordinates read as infinity or not-a-number. Fixed: a damaged entity is skipped and counted, anything else is the importer's one-sentence refusal (S123, S128) | `tests/unit/sketch/test_import_damaged.py`; with the fix stubbed out 29 failed |
| (b) the save | `fileformat.save` makes every entry before it writes, syncs the archive to the disk, then replaces; a failed save removes its temporary file (S124) | `tests/unit/test_save_failures.py`: 12 failures and 13 stops, the file the old one or the new one each time; with the safe replace stubbed to a plain write 22 failed |
| (b) autosave | no autosave exists until E13; its writer joins the test's `WRITERS` there (S122) | E13's SPEC test |
| (c) the property | `tests/unit/sketch/test_create_properties.py` over the 24 create operations | deep profile: 400 examples passed, no fault; stubbed to change the design before a refusal, 2 failed |
| (d) the count | `tools/assert_count.py`; `docs/research/core-assertions.md` with three options for the planner chat (S127) | `python tools/assert_count.py`: "all 75 26080 3 424 20 6 3 1700 1401" |
| S110's notes | two lines of `core/journal.py` tested below the window (S126) | `tests/unit/test_journal_held.py`, 2 failed with each line stubbed |

The deep steps by event (decision 333):

| Step | Why it ran | Result |
|---|---|---|
| mutation, `2128603`'s core lines | the item changes `jjcad/core` | 33 mutants: 21 killed, 12 survived, 486.9 s; 5 killed by tests in `d8376fa`, 7 answered (log wording, equivalent code) |
| property (deep) | the file format changed | 4 passed in 229.54 s |
| fuzz (deep) | an importer changed | 22 passed in 31.85 s |
| mutation, `e54e719`'s core lines | the importer's log line and count | 2 mutants: 1 killed, 1 survived (log wording), 151.2 s |
| random order | the shared fixture `tests/conftest.py` changed | 1 failed at seed 187868 (S132); after the fix 3 passed in 970.39 s (seeds 187813 to 188012) |
| fuzz (deep), again | the importer changed again | 22 passed in 33.59 s |
| mutation, `cb65218`'s core lines | the Fillet fix | 22 mutants: 11 killed, 11 survived, 912.5 s; 1 killed by the test's pin in `98dc813`, 10 answered (the refinement's lines moved unchanged, S133) |
| property (deep), again | the sketch's geometry changed | 4 passed in 156.91 s |

The review (decision 138, three rounds under decision 323):

| Round | On | Findings | Outcome |
|---|---|---|---|
| 1 | `ddee900..d8376fa` | 1 blocker (a test wrote to the user's data folder), 1 major (four create operations with no accepted case) | both fixed in `e54e719`, each test seen failing first (S129, S130) |
| 2 | the blocker's fix | 1 blocker (build scripts outside pytest wrote there too), 1 major (S129's account wrong on who removed what) | both fixed in `cb65218` (S129 rewritten, S131) |
| 3 | that fix | PASS, no blocker or major | notes taken in `98dc813` or answered (S133) |

### The random-order step's finding (S132; Q21)

Seed 187868, step 34: Fillet at 8 mm between a 1 mm arc and the line that leaves its end tangent to it raised `TypeError: cannot unpack non-iterable NoneType object` in `geometry2d.fillet`. Root cause, from a probe of the call: the only crossing of the offsets on the picked side is the centre of a circle that would enclose the arc; the refinement took the arc's nearest point for the contact, its two normals lay along one line, and its step left for y = -2e8. Now the refinement stops where a curve has no nearest point and a circle that does not touch both curves within 0.000001 mm of its radius is refused in the tool's existing words. Older than Phase 2.5. Q21, the queue row the failed step made, is answered: no question for Dwayne.

## Minors decided

- Round 1 (S130): (1) a damaged DXF entity's log line carries its traceback: taken; (2) the number check is piece by piece, the words corrected: answered; (3) a dropped entity's rational splines not counted as approximated: taken; (4) "math domain error." in an SVG refusal, older than the item: answered, for E6b's builder; (5) the fuzz fails when it did not exercise the importer, its reader on `-X utf8`: taken; (6) the reader's stderr dropped: answered; (7) a refused operation leaves the changed mark: taken; (8) the archive's close is a step the save test fails and stops at: taken; (9) a `.tmp` not the save's own: answered (S124).
- Round 2 (S131): (1) the run's fallback folder inside the build's own `.gate/appdata`: taken; (2) the guard test reads the variable at import: taken; (3) `desktop_lock.json` by design: answered; (4) no plugin before the conftest touches the folder: answered.
- Round 3 (S133): (1) a build session's own launch of the app: put to Dwayne (S129); (2) S129's 87 is 9 and 78: taken; (3) the guard test is a text scan: answered; (4) the Fillet test in both orders, the tolerance pinned: taken; (5) only the best crossing refined: answered; (6) whether Fusion makes a wrap-around fillet: answered, for the planner chat; (7) the seed block's rerun cited: taken; (8) a spike copied elsewhere: answered.

## Open points

- For Dwayne: S129's two questions, above.
- For Dwayne: the scheduled task `jjcad-nightly` is switched on though decision 333 retired it (carried).
- For the planner chat: S127, three options for the core's own checks; S133 (6), the wrap-around fillet; decision 352's figures, above.
- Session-settled entries of this session: S122 to S133 in `docs/status/phase-2-5-decisions.md`.
- A slip of the session's own, corrected in it: the first account given to Dwayne in the session's replies said the test's records pushed out his; the folder shows they pushed out build records, and the earlier census pushed out whatever was his (S129).

## Method changes

- M18 (`2128603`): the deep property step runs the editor's property file and the create operations' in one call.
