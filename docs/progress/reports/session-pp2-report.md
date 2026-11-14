# Session PP2's report: Phase 2.5, group 1 (M-Q, E18, E1a), 2026-11-14

Model: Fable 5.2 (`claude-fable-5-2`) at its default effort for the whole session (decision 294); the three reviewer rounds are the item routine's own subagent. Branch `phase-2-5`. Three build items passed (M-Q, E18, E1a); E6a and E2, the prompt's fourth and fifth, were not started: the context reading stood at 61 percent after E1a (no new item past 60, decision 285). No merge. No summary of the context.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout ... on phase-2-5" |
| `git status` | clean at the start, no stash; the `reviewer` agent offered; the prompt's last line reached the session |
| HEAD | `65a509f` ("session PP1 hand-off"), level with `origin/phase-2-5` after `git fetch origin`; its parent `047572e`, the header's sha |
| HEAD's run | 825 (43615598876), attempt 1, green, 2787 passed (headless 2052 in 380.86 s, ui 735 in 1862.64 s) |
| The install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| The renderer check | `tests/ui/test_benchmark.py`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti", 3 passed in 8.79 s |
| `gate.py quick` at setup | 13 passed in 10.05 s (docs only) |
| The planner chat's file | decisions 300 to 305 above 299; 305 is Dwayne's approval of the plan (2026-11-14 13:02 ET) |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed.

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decisions 300 to 305 recorded, their edits, ROADMAP's rows R1 to R16 | `68074b4` | quick: 13 passed in 9.92 s | 826 (43625149825), attempt 1, green, 2052 passed in 440.86 s, ui skipped |
| Step 0: the charter's stack-table line, `Invariants: decision 303` | `8de5905` | quick: 13 passed in 9.97 s | 827 (43625215769), attempt 1, green, 2052 passed in 385.32 s, ui skipped |
| M-Q: three shards, the gate job, the two tools, pytest-split pinned | `7c46648` | full: 2821 passed in 1010.97 s | 828 (43627606579), attempt 1, green, 2068 passed in 434.4 s, ui skipped |
| M-Q: the manual run that recorded the timings (on `7c46648`) | none | none | 829 (43627625061), attempt 1, green, 2803 passed (headless 2068 in 263.2 s, ui 735: shard 1 245 in 553.86 s, shard 2 245 in 514.95 s, shard 3 245 in 536.08 s) |
| M-Q: the timings file and its coverage test | `4bc956b` | full: 2822 passed in 1013.33 s | 831 (43630382112), attempt 1, green, 2069 passed in 394.12 s, ui skipped |
| M-Q: the evidence run, the shards dealt out by recorded time (on `4bc956b`) | none | none | 830 (43630382098), attempt 1, green, 2804 passed (headless 2069 in 291.58 s, ui 735: shard 1 244 in 673.06 s, shard 2 249 in 534.55 s, shard 3 242 in 666.55 s) |
| M-Q: its evidence, M1 and S16 | `d02ebee` | quick: 13 passed in 12.08 s; full on its tree: 2822 passed in 1012.23 s | 832 (43631761933), attempt 1, green, 2069 passed in 323.98 s, ui skipped |
| M-Q: the review's two majors and four notes | `c975c95` | full: 2824 passed in 1020.03 s | 833 (43635864523), attempt 1, green, 2071 passed in 378.15 s, ui skipped |
| E18: the contract and the counted list | `46f4430` | full: 2830 passed in 1017.47 s | 834 (43637915821), attempt 1, green, 2077 passed in 489.41 s, ui skipped |
| E18: the review's major and three notes | `aeb22ee` | full: 2831 passed in 1016.17 s | 835 (43640390283), attempt 1, green, 2078 passed in 503.92 s, ui skipped |
| E1a: the typed record and its export | `073e7f7` | full: 2878 passed in 1018.31 s | 836 (43643097513), attempt 1, green, 2125 passed in 458.66 s, ui skipped |
| E1a: the review's five majors and eleven notes | `44c8c84` | full: 2899 passed in 1016.05 s | 837 (43645819585), attempt 1, green, 2146 passed in 377.11 s, ui skipped |
| The closing commit | made after this report | full on its tree before this report's copy (record `f8ff05417927`): 2899 passed in 1037.16 s, the pointer where it was; quick on the closing tree | read after the push, in the session's reply |

Each full gate's last lines: "goldens: 18 collected, 0 deselected, 0 NEW-VIEW, 18 compared", "no trace written". The pointer line read "before and after" equal in every full gate but two: E1a's first (the PC was in use while it ran: "moved during the run") and E1a's last (one pixel, from -476 to -477 across). Both passed and wrote their records; neither is a test's doing that the session could find (four earlier gates of the day put the pointer back exactly).

## The three items

| Item | What it leaves | Its tests, each seen failing first | The reviewer (one round each) |
|---|---|---|---|
| M-Q | `.github/workflows/tests.yml`: the ui job is a matrix of three (fail-fast off), each leg its third of `tests/ui` by pytest-split's `least_duration` from `tests/ui/.test_durations`; the job `ui-gate` fails unless every shard passed; artifacts per shard; a shard's limit 30 minutes. `tools/run_count.py`: one fixed job order, the ui sum, the sharded count; exit 1 and no sum when a shard left no summary line. `tools/verify_report.py`: a sharded run's count passes only with every shard's line. `tools/ui_durations.py`. pytest-split 0.11.0 pinned (MIT, read in the wheel). | `test_ci_ui_rule.py`, `test_run_count.py`, `test_verify_report.py`, `test_ui_durations.py`: 13 failed on the tree before the change, the rest by stub; the coverage test failed first with no timings file | no blocker, 2 majors (one job's plain count passed for a sharded run; the exemption for a run called by its failed state had no test), fixed test first in `c975c95`; 4 notes taken, 1 answered (S17) |
| E18 | `pyproject.toml`: a second import-linter contract, OCP forbidden to all of `jjcad`, the kernel and the 18 listed files ignored. `tests/unit/test_kernel_boundary.py`: each listed file's count (135 in all), the list equal to the contract's, a design without its `bodies/` members opens to the same state and bodies, the sample's saved history holds no kernel index or hash. The count and the list run in every quick gate (`tools/gate_smoke.txt`). | the contract's tests on the tree before (no such contract); the count with an import planted in `jjcad/core/document.py`; the body-cache test with `Session.open` stubbed to read the cache; the history test with a planted key | no blocker, 1 major (one more import in a listed file passed `gate.py quick`), fixed test first in `aeb22ee`; 3 notes taken, 4 answered (S19) |
| E1a | `jjcad/core/schema.py`: the validator of decision 188's subset and JJ CAD's own formats. `CommandSpec`'s typed record; `Registry.validate`, `to_json`, `check_export`; the engine slot (`sketch_solver` / `planegcs`); four public listings. Each of the 126 commands given its class, kind and needs in its plugin's `records.py` (after the review: 68 operations of class edit, 14 of read, 4 external, 2 destructive; 38 of kind ui, 23 edit and 15 read). `python -m jjcad --export-registry` (1.08 s, no Qt application). `tests/golden/registry.json`. API 1.18.0. | `test_schema.py`, `test_command_records.py`: each against a stub (ten stubs, then six more in the review round); the golden test first on the missing golden | no blocker, 5 majors (Show Dimensions and Grid Settings classed read though they save; three ways round the subset check; the validator's table lacked a plain number; the ten-second test judged one sample), fixed test first in `44c8c84`; 11 notes taken, 3 answered, 2 carried to E4 (S21) |

M-Q's evidence beside the one job: run 825's ui job took 31 min 2 s of tests; the shards' jobs took 11 min 23 s, 10 min 23 s and 11 min 6 s from start to end in the run that dealt them out by count, and 12 min 55 s, 10 min 44 s and 12 min 59 s in the run by recorded time. 735 is the 753 collected less the runner's 18 deselected goldens. The split by recorded time was no more even than the split by count in these two runs (pytest-split estimated 522 s a shard): one run each on different hosted machines.

## The hands-on scripts and the goldens

| Check | Result |
|---|---|
| `python tools/handson_check.py --all`, by real input, after E1a | 7 of 7 chunks in 57.6 min; steps 124 PASS, 0 FAIL, 50 NEEDS-HUMAN by design; views 700 PASS, 0 FAIL, 0 NEW-VIEW; no stop |
| Image goldens | none promoted, none changed (every full gate: 18 compared, 0 NEW-VIEW) |
| `tests/golden/registry.json` | new in `073e7f7` (E1a's own golden, the export of the 126 commands); changed on purpose in `44c8c84`: `sketch.show_dimensions` and `view.grid_settings` from read to edit, `sketch.create` needs the view, `view.sketch_palette` needs a sketch. Made on an empty data folder both times |
| UI item steps | none: no item of this session is a UI item; `p25c1.py` is not yet written |

## The S-entries (`docs/status/phase-2-5-decisions.md`)

| Entry | What it settles |
|---|---|
| S15 | how the first docs commit's edits were made: the charter's line in its own commit (the invariants guard reads the decision from an earlier commit), ROADMAP's rows as additions, Confirm row U127 |
| S16 | M-Q's open points: the gate job's condition is the ui job's own behind `always()`; a shard's 30-minute limit; the pin is its row in the watch list; the sharded count's written form; how the timings file is made |
| S17 | M-Q's review; decision 289's question answered: pytest-split's default is `duration_based_chunks`, `least_duration` is built as the SPEC says, both keep the usual order inside a shard |
| S18 | E18's open points: the contract's source is all of `jjcad`; how "may only shrink" is held; what the two file-format tests read |
| S19 | E18's review: the count in the quick gate's smoke set; a `#n` name suffix is no kernel number; a corrected fail-first message of `46f4430` |
| S20 | E1a's open points: what each class means; one table a plugin; `Registry.validate` is the check, registration does not refuse; the export's fields; the engine slot's use |
| S21 | E1a's review: the two commands that save; the subset check's three holes; two points carried to E4 |

## Method changes

| Entry | Before | After | Evidence | Risk and guard |
|---|---|---|---|---|
| M1 (decision 137; commit `7c46648`) | a closing commit's hosted UI tests ran as one job of 27 to 33 minutes under a 50-minute limit | three parallel shards and a gate job; the tools want each shard's line | the two manual runs in the table above, each shard green | a test that leans on another's leftovers fails on the runner alone; the local full gate runs the whole suite in one process, the gate job and the tools fail on any shard that is not green |

## Minors and notes

| From | Note | Decided |
|---|---|---|
| M-Q's reviewer | a short sum printed with a shard cut off; a re-recording could never lower a time; fewer than three shard files accepted; a duplicate test | taken in `c975c95` |
| M-Q's reviewer | `least_duration` against decision 289's `duration_based_chunks` | answered in S17; for the planner chat at the next recording |
| E18's reviewer | an import made by a call; the ceilings; the `#n` suffix | taken in `aeb22ee` |
| E18's reviewer | `jjcad.kernel` itself not matched by the kernel's line; the layers test's name; the sample's scope; a fail-first message | answered in S19 |
| E1a's reviewer | three rows' needs; the unit words; `check_schema` raising; a default that does not fit; a nested problem's place; flag and class contradictions; an unknown keyword; no standard output; the import scan | taken in `44c8c84` |
| E1a's reviewer | the export does not check itself; a stale table row unloads a plugin; empty parameter schemas until E5 | answered in S21 |
| E1a's reviewer | Repeat Last and the command search can start any command; Save As and the exports can write over a file | carried to E4 (S21) |
| The planner chat | E1a's flags against Fusion's `Command` and `CommandDefinition` pages | the pages were not read; the flags stay a candidate, not a shown "better" (S20) |
| The planner chat | a severity on errors | E6a's to weigh; not started |

## What was not done, not verified, or went otherwise than planned

| Point | What happened |
|---|---|
| E6a and E2 | not started (the context line); they lead session PP3's prompt |
| The closing commit's run | its three ui shards and gate job are read after the push, in the session's reply, not in this report |
| pytest-split's install | a bare `pip install pytest-split==0.11.0` was refused by the session's permission check; the pin was written into `pyproject.toml` first and the documented install brought it in |
| E1a's stub of the export flag | with the flag stubbed out the test started the real app, whose window stood on the screen until the test's 60-second limit ended it |
| The quick gate | for a change to `pyproject.toml` or `.github` it runs the full level itself, so five of the session's commit gates were full gates |
| Fusion sources | no Autodesk page was opened this session; no item of the three states a Fusion behaviour beyond the SPEC's own quoted lines |
| The KB's hand-written pages | not updated (the close-out's pass, `docs/kb/UPDATE.md`); the generated tables are fresh |

## For Dwayne and the planner chat

| For | Point |
|---|---|
| Dwayne | nothing waits on you; decisions 303 and 304 answered the plan's two questions; the session marks in `.gate/sessions` are yours to delete |
| The planner chat | S17 (whether to try `duration_based_chunks`); S21's two points for E4's SPEC; a closing run's count is now written in the sharded form, as `python tools/run_count.py` prints it |
| Session PP3 | `docs/research/next-session-prompt.md`: E6a, E2, E7, E3a, E3b |
