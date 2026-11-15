# Session PP4's report: Phase 2.5, group 2's start (E7, E3a), 2026-11-15

Model: Fable 5.2 (`claude-fable-5-2`) at its default effort for the whole session (decision 294); the three reviewer rounds are the item routine's own subagent. Branch `phase-2-5`. Two build items passed (E7, E3a); E3b, E4 and E1b, the prompt's third to fifth, were not started: the context reading stood at 59 percent after E3a and E3b is of E3a's size (S34). No merge. No summary of the context.

## Setup (decision 140)

| Check | Result |
|---|---|
| WHERE YOU RUN | `pwd` C:\Users\dwayn\Documents\jjcad; platform Windows-11-10.0.26300-SP0; one remote, github.com/dwaynechristopher73/jjcad; one worktree, the main checkout; `tools/stream.py where` exit 0, "main checkout ... on phase-2-5" |
| `git status` | clean at the start, no stash; the `reviewer` agent offered; the prompt's last line reached the session |
| HEAD | `310847a` ("session PP3 hand-off"), level with `origin/phase-2-5` after `git fetch origin`; its parent `9d15816`, the header's sha |
| HEAD's run | 846 (43688305513), attempt 1, green, 2912 passed (headless 2172 in 419.04 s, ui 740: shard 1 250 in 663.61 s, shard 2 247 in 456.22 s, shard 3 243 in 643.89 s) |
| The install | `.venv\Scripts\python.exe -m pip install -e ".[dev,handson]"`: "Successfully installed jjcad-0.0.1" |
| The renderer check | `tests/ui/test_benchmark.py`: "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti", 3 passed in 7.15 s |
| `gate.py quick` at setup | 13 passed in 10.46 s (docs only) |
| The full gate at setup | not run: the closing commit's row in STATUS.md records its full gate and run 846 is green |
| The planner chat's file | decision 308 above 307, the planner chat's answer under decision 295 |

## The commits, their gates and their runs

Each commit was pushed alone by its full sha after its local gate; every run is attempt 1 and green; no run failed.

| What | Commit | Local gate | Actions run |
|---|---|---|---|
| Step 0: decision 308 recorded, its listed edits, run 846's counts | `7cad6ea` | quick: 13 passed in 10.36 s | 847 (43696614656), attempt 1, green, 2172 passed in 493.49 s, ui skipped |
| E7: the four query commands, `Session.execute`, API 1.21.0 | `48196ba` | full: 2944 passed in 1025.18 s | 848 (43699148811), attempt 1, green, 2186 passed in 474.12 s, ui skipped |
| E7: the review's three majors | `ad87ec3` | full: 2947 passed in 1025.18 s | 849 (43703179745), attempt 1, green, 2189 passed in 383.98 s, ui skipped |
| E3a: transactions, previews, the three commands' `execute`, `p25c1.py`, API 1.22.0 | `1fde62e` | full: 2964 passed in 1029.43 s | 850 (43706469576), attempt 1, green, 2205 passed in 498.17 s, ui skipped |
| E3a: the review's blocker and two majors | `2bfb3fe` | full: 2970 passed in 1026.96 s | 851 (43710583304), attempt 1, green, 2211 passed in 417.19 s, ui skipped |
| E3a: round two's major; step 15's two checks; four hands-on goldens promoted | `a9dc227` | full: 2971 passed in 1034.55 s | 852 (43712915424), attempt 1, green, 2212 passed in 399.20 s, ui skipped |
| The closing commit | made after this report | full on its tree before this report's copy: 2971 passed in 1030.66 s (record `d26cf672de5f`), the pointer where it was, (-311, 711) before and after; quick on the closing tree | read after the push, in the session's reply |

Other gates on the same trees: E7's first commit, quick 2439 passed in 892.07 s before the commit and the small-screen gate 758 passed in 725.09 s after its full gate; E3a's first commit, quick 2530 passed in 931.27 s and the small-screen gate 759 passed in 721.94 s. No local gate failed. Two things read oddly and are said here: the full gates of `48196ba` and `ad87ec3` both print 1025.18 s (each read from its own record, `.gate\records\fae79cd5...` and `d0632eda...`, with counts 2944 and 2947); and the full gate of `a9dc227` printed "the real pointer at (683, 20) before and (-1010, 729) after (moved during the run)": the first place is where the hands-on run had parked the pointer, the second is on the other monitor where no test puts it, and that gate had waited 2.7 minutes for input to stop, so a hand was on the mouse. Every other gate of the session printed the pointer where it was; the closing gate is on the same code.

## The two items

| Item | What it leaves | Its tests, each seen failing first | The reviewer |
|---|---|---|---|
| E7 | A fifth built-in plugin, `query` (headless, its commands hidden from the search): `query.summary`, `query.measure`, `query.snapshot`, `query.diff`, class read. `jjcad/core/execute.py`: `Session.execute(id, params, preview, source)` checks the command, its record, the values against its schema (defaults filled), what it needs and its availability, calls `execute(ctx, params)` and answers a `Result`; nothing is raised. `jjcad/kernel/measure.py`: volume, area and centre by `BRepGProp`'s adaptive forms at 1e-6, the box by `BRepBndLib.AddOptimal_s` with no mesh and no tolerance, a body with no solid measured as a surface. `jjcad.core.state.diff`: the places added, removed and changed, a list's record by its id. The snapshot's `model` part only when asked. The schema format `data`. Eight codes in the catalogue. API 1.21.0 | `tests/unit/test_query.py`, 17 tests. Seven STUB runs before the first commit (no query registered; the snapshot dropping `undo`; the diff's walk out; records read as plain values; no checks in execute; the quick box and no model part; no data format, an uncoded refusal, a gone handle skipped), each test failing as the commit message of `48196ba` says. The review's tests were written and run before their fixes (`ad87ec3`'s message) | one round: 0 blockers, 3 majors, each fixed test first in `ad87ec3` (a body with no solid measured as a solid; a fault inside a command not logged; a record that is not whole made `execute` raise); eleven notes: seven taken, four answered (S30) |
| E3a | `Session.transaction(label)`, `Session.batch(label, steps)`, `preview=True`: an edit command is one undo step whose `Result.changed` names the ids added, removed and modified; a preview, a refused or failed command, or an exception takes every step back, with the redo list, the changed mark, the selection and the id counters as they were; events are kept back while a transaction is open; a file command inside one, or as a preview, is `transaction.not_allowed`. `UndoStack.mark`, `since`, `rollback`, `fold`, `hold`, `release`; `Group`. `jjcad.core.state.entity_keys` (a body by `measure.fingerprint`, nothing integrated). `jjcad/core/values.py`. `solid.box` (defaults 40 x 20 x 10 mm), `solid.fillet`, `parameters.set` (a sixth built-in plugin, `design`) each with an `execute`; `Session.invoke` executes such a command at once, so Box from the S search makes a box. A refusal through `invoke` goes to the status bar. `tools/handson/p25c1.py` with step 15. Three codes in the catalogue. API 1.22.0 | `tests/unit/test_transactions.py`, 18 tests; `tests/ui/test_command_search.py::test_box_picked_in_the_search_makes_a_box_and_marks_the_design_changed`. Ten STUB runs before the first commit (the commit message of `1fde62e` lists each and what failed); the two review rounds' tests were written and run before their fixes (`2bfb3fe`, `a9dc227`) | two rounds. Round one: 1 blocker, 2 majors, each fixed test first in `2bfb3fe` (a transaction that crosses the undo list's limit of 200 was not taken back whole and gave an id twice; an angle parameter's bare name taken as a length; every edit measuring every body twice); twelve notes: six taken, six answered (S32). Round two, on the blocker's fix alone: the blocker fixed; 1 major (the hold on the undo list leaked when a transaction could not open), fixed test first in `a9dc227`; two notes answered (S33) |

The spike for E7's measure, run before its tests (`cadquery-ocp` 7.8.1): a 40 x 20 x 10 box, the sample's rounded box, a sphere of radius 10 and a cylinder each came back within 2e-12 of the analytic volume and area at a relative accuracy of 1e-6, in under a millisecond, OCCT's own error estimate between 0 and 7e-16; `BRepBndLib.Add_s` gave the box as -1e-07 to 40.0000001 and `AddOptimal_s(shape, box, False, False)` as 0.0 to 40.0 exactly.

## The hands-on script and the goldens

| Check | Result |
|---|---|
| `tools/handson/p25c1.py` | new: the phase's script, the SPEC's step numbers kept; step 15 written (E3a); registered in `tools/handson/driver.py` (`--chunk p25c1`, and `--all` after p2c6b), `regions.py`'s sentinels and `tests/unit/test_handson_guard.py` (the guard-on tests run against it). The reviewer checked its start, close and guard against `p2c6b.py` before any real-input run and called it safe |
| `python tools/handson_check.py --chunk p25c1`, first run (2026-11-15 06:47) | step 15 FAIL on its first pass: two of the script's own checks, not the app. An empty view holds 1227 pixels of the model's grey-blue, the ViewCube's faces, where the script expected none ("27624 model-coloured pixels sampled; 1227 before"; "1227 model-coloured pixels" after the Undo). Two views read at full size: the box in the view with the title `Untitled*`, and the empty design |
| The script's fix and the second run (2026-11-15 06:52) | the two checks judge against the empty view's count; step 15 PASS on its first pass; 4 views, each NEW-VIEW |
| The four views, each read at full size | `step_15_empty` (an empty design, the title Untitled, Bodies (0), Empty history): PASS. `step_15_search` (the search open, its field reading box, the Box row lit): PASS. `step_15_box` (one shaded box in the view, the title and the app bar's name `Untitled*`, Bodies (1) with Body1, one feature in the timeline, no message box): PASS. `step_15_undone` (the view empty again, Bodies (0), Empty history, Redo lit): PASS |
| Promoted | the four views (`golden.py read --handson`, `review --handson`, `promote --handson`), commit `a9dc227`: `p25c1.step_15_empty`, `p25c1.step_15_search`, `p25c1.step_15_box`, `p25c1.step_15_undone`. Each is a new view: no earlier golden was replaced |
| A run against the new goldens | not made: the step was not run a third time after the promotion; the close-out's whole run compares them |
| `--all` | not run this session: no change of the session moves an earlier chunk's view (E7 and E3a add hidden commands and change no toolbar, menu or dock; the full gate's 18 screen goldens compared equal each time) |
| Image goldens | none promoted, none changed (every full gate: 18 compared, 0 NEW-VIEW) |
| `tests/golden/registry.json` | remade on purpose four times, on an empty data folder each time: `48196ba` (four commands, seven codes, API 1.21.0), `ad87ec3` (`command.record.invalid`, `needs.view`'s meaning, the measure's accuracy), `1fde62e` (the three commands' parameters, `parameters.set`, three codes, API 1.22.0), and unchanged by `2bfb3fe` and `a9dc227` |

## The S-entries (`docs/status/phase-2-5-decisions.md`)

| Entry | What it settles |
|---|---|
| S28 | step 0: how decision 308's listed edits were made; run 846's row; S26 closed by the planner chat's note |
| S29 | E7's open points: `Session.execute`'s read path built ahead of E3a; the plugin `query`, hidden; the format `data`; the diff's places; the codes; the measure from the spike; the summary's extras |
| S30 | E7's review round: three majors fixed, the notes taken and answered |
| S31 | E3a's open points: what fails a transaction; a command's own step keeps its name; a preview puts the id counters back; the changed ids; a value's forms; Box's defaults and where a refusal shows; the plugin `design`; the Phase 0 callbacks kept; `p25c1.py`; no vendor page opened |
| S32 | E3a's first review round: the blocker and two majors fixed, the notes taken and answered; corrects S31 (d) and (e) |
| S33 | E3a's second review round and the hands-on step's two runs |
| S34 | the hand-off: decision 308's method fix not done (corrects S28 (e)); E3b not started; the moved pointer of one gate |

## Method changes

None. The fail-first runs were made with a scratch runner (a JSON list of edits, each marked STUB, and the tests each must fail; the files restored from copies in a `finally`, `git grep STUB` checked after), kept in the session's scratch folder and not committed.

## Minors and notes

| From | Note | Decided |
|---|---|---|
| E7 | what a command needs should be checked before its availability | taken: the finer code first |
| E7 | a stated default was handed over as the schema's own object | taken: a copy |
| E7 | a face's accuracy named a volume never computed | taken: left out |
| E7 | the `needs.view` sentence said there is no window | taken: "and there is none" |
| E7 | the diff read true as 1 | taken: compared as JSON holds them |
| E7 | exact floats on OCCT's box in the tests | taken: within 1e-12 |
| E7 | "out of the search" asserted a flag only | taken: the test ranks the registry |
| E7 | a non-read command with an `execute` ran outside a transaction | answered: E3a, the next item, gave it one |
| E7 | `needs.design` can never fire | answered: kept so each need has its code |
| E7 | the box's 1e-7 mm for a free-form surface is OCCT's documented distance, not measured | answered: stated so in `measure.py` |
| E7 | the measure's time on a large free-form import is unmeasured | answered: E11's Job class puts large reads in a worker |
| E3a round one | an interrupt leaving a transaction kept it half done | taken |
| E3a round one | keys that cannot be read skipped the rollback | taken: the transaction fails and is taken back |
| E3a round one | "selection" sent before "history" at a transaction's close | taken: history first (decision 205) |
| E3a round one | a previewed batch told its commands they were not previews | taken |
| E3a round one | Box from the search ran while a sketch was edited | taken: refused in a sentence, the row not greyed |
| E3a round one | `rollback`'s and `fold`'s handling of the redo list untested | taken: a withdrawn group brings it back |
| E3a round one | a group whose undo and whose mending both fail | answered: the lone step's own case in `_take_back`, logged |
| E3a round one | nothing guards `do_undo`, `withdraw`, `save` or a new document inside an open transaction | answered: no window path reaches it; for E1b's and E5's builders |
| E3a round one | a `Group` is never provisional | answered: for E5f's builder |
| E3a round one | `invoke` skips the callback of a command with an `execute` | answered: API 1.22.0's history says so |
| E3a round one | Box's "more than 0" is in words only | answered: the feature's own refusal, tested; the schema's minimum is inclusive |
| E3a round one | the title read from the window, not pixels | answered: OS-drawn; the hands-on step reads the real one |
| E3a round two | `release` stops at zero and would hide an unmatched release | answered: every hold and release is the transaction's own pair |
| E3a round two | no test makes `rollback` or `fold` raise to hold `release` in its `finally` | answered: left so |

## What was not done, not verified, or went otherwise than planned

| What | Detail |
|---|---|
| E3b, E4, E1b | not started: 59 percent of the context after E3a, and E3b is of E3a's size (S34 (b)) |
| Decision 308's method fix | not done (S34 (a)): the digest's OCCT and OCP lessons sources, solidcore's `known_failing.json` path, the latest-tag read, the line in `docs/testing/upstream-digest.md`. S28 (e) had said it would be made before the closing |
| The vendor pages | none opened (the planner chat's note on E3a's sources): no test or message of E3a leans on a quote's words |
| Fusion's `Command` and `CommandDefinition` member lists | not read (the planner chat's note on E1a's flags): E1b and E4 were not reached |
| A third run of step 15 | not made after the promotion; its goldens are first compared by the close-out's whole run |
| `--all` | not run; argued above, not shown by a run |
| The fingerprint | `measure.fingerprint` is a key, not a measure: two shapes with the same counts, box and corner sums read as unchanged. A change that moves no corner and keeps the box (none of today's features makes one) would not be named in `Result.changed` |
| The reviewer's reading | each round read the diff and the code; rounds one and two of E3a ran no tests |
| One gate's pointer line | the full gate of `a9dc227` read a moved pointer (a hand on the mouse); the closing gate's line is the check |
| The metrics | two items passed, where three is the target, the second miss in a row: E3a took a second review round on a blocker, and the phase's hands-on script, its registration and two real-input runs fell inside it |

## For Dwayne and the planner chat

| For | Point |
|---|---|
| Dwayne | nothing is open for him. S26 (the layer-named sketch) is closed by the planner chat's note: left so |
| The planner chat | the four hands-on goldens of `p25c1` step 15 promoted this session, all new views (`python tools/golden.py kept --handson` holds nothing of theirs) |
| The planner chat | decision 308's method fix is not done: the next session's, as its own commit with its M-entry, or a session of its own |
| The planner chat | S31's choices where the SPEC was open: a preview and a failed transaction put the id counters back; Box's default sizes until Phase 4; a refusal through `Session.invoke` in the status bar until E6b; `parameters.set` in a sixth built-in plugin, `design`; a command's own undo step keeps its name |
| The planner chat | the metrics: a second session of two items |
| E3b's builder | `Transaction.changed` and `Result.changed` hold the ids; a transaction's close in `Transaction.__exit__` is where a journal line is due |
| E1b's and E5's builders | nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction; Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed |
| E5f's builder | a `Group` is never provisional |
