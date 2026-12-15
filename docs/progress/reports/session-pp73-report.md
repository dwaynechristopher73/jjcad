# Build session PP73 report (Phase 2.5: E15b and E16 passed, decision 617), 2026-12-15

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the session's start, route B, as the prompt's header names.

Usage: session claude-opus-5-5 at xhigh: 363 requests, peak context 754858 tokens, cached re-reads 166217845 tokens, new input 1089586 tokens, output 333017 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 225 requests, peak context 228222 tokens, cached re-reads 29171227 tokens, new input 780822 tokens, output 283403 tokens; subagents claude-opus-5-5 at medium (1 agent): 2 requests, peak context 17443 tokens, cached re-reads 4413 tokens, new input 17445 tokens, output 2894 tokens; subagents claude-opus-5-5 at high (1 agent): 6 requests, peak context 34402 tokens, cached re-reads 146775 tokens, new input 34412 tokens, output 5959 tokens (python tools/usage_report.py --session 04e09030; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\04e09030-bdf5-404f-991b-0b80a8ed4568.jsonl)

**E15b is passed.** `python tools/items.py pass E15b` printed "E15b passed: 9f62979, 91b7008, 06f9feb, 639dadf, 276efff, 98a8c60; full 5706 passed in 1653.27 s". **E16 is passed.** `python tools/items.py pass E16` printed "E16 passed: b100759, bdd81d1, 279eec5; full 5711 passed in 1681.59 s"; run 1367 then went red on `279eec5` and its fix, `6764f1f`, is E16's commit after the pass (S348 (6)). M-R35 was not started: the context stood past 70 percent after E16's round.

## What was built

- **Setup** (`ac38f4b`): decision 617 recorded verbatim with its edits (E15b's item and SPEC section, M-R35 depending on E15b, Mr. Hamilton's J6 in E28's SPEC, STATUS.md's Next step); run 1357's counts in PP72's closing row.
- **E15b, the DXF reader's layer names** (S347): J3 and J5's records (`9f62979`: PP72's weight spike committed, S346 (6)'s unrecorded 9.48 s struck and measured again at 5.90 s, E15's own commits named); J1 (`91b7008`: each distinct layer folded once, one string per layer name in `ImportedDrawing.add`, 12.35 s to 216 ms for 19,800 lines on a layer of 200,000 characters), the same fault one step on in Insert DXF's filters (`held_layers`, `on_layers`), J2 (a cycle marked where it is found, a nest with no cycle refused as too many pieces); the search of the walk (`06f9feb`: ezdxf checks every string of an entity at each piece it makes of it; the read's copies now carry no strings, 12.14 s to 343 ms for one polyline of 20,000 sides on a long layer); the mutation survivors (`276efff`); item-check's round (`98a8c60`: a skipped kind spelled twice counted through one string, `imported.Spellings`; the preview's filter tested; a layer name AutoCAD would not allow read alike).
- **E16, the licensing rule's test** (S348): `tests/unit/test_licensing.py` (`b100759`, `279eec5`): no GPL or AGPL distribution in what jjcad's process loads or what its source imports at any depth, each with what it requires; Qt by module (`QT_LGPL`); failing closed; every installed distribution pinned or listed, every pin listed, versions checked; jjcad imports no pyautogui. 23 pins in `pyproject.toml`, a licence row for each of the 33 in `docs/kb/licences.md`, the 10 no pin requires listed and not pinned. Run 1365's fix (`bdd81d1`): the hosted runner's own tools set aside by name.

## Commits and gates

| Commit | Local gate |
|---|---|
| `ac38f4b` setup: decision 617 | quick (docs): 13 passed in 14.78 s |
| `9f62979` | quick: 58 passed in 40.96 s |
| `91b7008` | quick: 2910 passed in 313.47 s |
| `06f9feb` | quick: 2874 passed in 315.73 s |
| `639dadf` | quick (docs): 13 passed in 14.95 s; full on its tree (`bddcd9c`): 5702 passed in 1622.2 s |
| `276efff` | quick: 1079 passed in 146.11 s |
| `98a8c60` | quick: 3792 passed in 1513.27 s; full on its tree (`f4b44c9`): 5706 passed in 1653.27 s |
| `b100759` | full on its tree (`21968ac`): 5710 passed in 1687.31 s |
| `bdd81d1` fix run 1365 | quick: 1007 passed in 115.8 s |
| `279eec5` | full on its tree (`0f254d1`): 5711 passed in 1681.59 s |
| `6764f1f` fix run 1367 | quick: 1008 passed in 116.32 s |

Gates that stopped: E15b's first full gate stopped in phase one on S333's four UI tests (`.gate/pp73-gate-e15b-full.log`: "FAILED (phase one failed; the rest not run: 4 failed, 36 passed, 44 deselected in 38.55s)"; the trace's line "Windows' foreground window 'Claude' of another process (pid 11248)"; the front holder was not yet started), with four FOUND LATE lines naming those tests; its second was stopped at Dwayne's word ("pause when youre able need to use monitors for awhile"); E16's round's first full gate stopped in phase one on the gate's own `sitecustomize` (`.gate/pp73-gate-e16-full2.log`: "FAILED (phase one failed; the rest not run: 2 failed, 7 passed in 17.51s)", S348 (5)). Every full gate after them ran with `.gate/pp66/fronts.py keep` holding the front ("keep has the front: True").

## Actions runs

Read with `gh run list --workflow tests.yml --limit 12 --json number,databaseId,headSha,status,conclusion,attempt` and `python tools/run_count.py 49420305349` and so for each id:

| Run | Commit | Result |
|---|---|---|
| 1358 (49420305349) | `ac38f4b` | attempt 1, green, 4808 passed in 1631.43 s |
| 1359 (49422986255) | `9f62979` | attempt 1, green, 4808 passed in 1895.07 s |
| 1360 (49424442801) | `91b7008` | attempt 1, green, 4815 passed in 1560.85 s |
| 1361 (49427316930) | `06f9feb` | attempt 1, green, 4819 passed in 1987.33 s |
| 1362 (49427504369) | `639dadf` | attempt 1, green, 4819 passed in 1989.69 s |
| 1363 (49503035825) | `276efff` | attempt 1, green, 4820 passed in 1947.5 s |
| 1364 (49511909220) | `98a8c60` | attempt 1, green, 4823 passed in 1976.06 s |
| 1365 (49524381207) | `b100759` | attempt 1, red: 5691 passed, 1 failed (headless 4826 in 1694.41 s, ui 865: shard 1 287 in 679.82 s, shard 2 288 in 829.02 s, shard 3 290 in 784.11 s) |
| 1366 (49533012554) | `bdd81d1` | attempt 1, green, 5692 passed (headless 4827 in 2008.69 s, ui 865: shard 1 287 in 775.36 s, shard 2 288 in 852.09 s, shard 3 290 in 798.01 s) |
| 1367 (49538164304) | `279eec5` | attempt 1, red: 4827 passed, 1 failed |
| 1368 (49545261102) | `6764f1f` | attempt 1, green, 5693 passed (headless 4828 in 1598.37 s, ui 865: shard 1 287 in 798.15 s, shard 2 288 in 606.37 s, shard 3 290 in 592.29 s) |

Run 1365's cause (`gh run view 49524381207 --log-failed`): "FAILED tests/unit/test_licensing.py::test_every_installed_distribution_is_pinned_exactly_or_listed_and_every_pin_is_listed_with_its_licence", "installed, neither pinned nor listed", the runner's Python holding pipx, argcomplete, filelock and userpath beside pip; fixed by `bdd81d1`, its own commit naming the run; the round's commit was set aside (a soft reset and a stash) and put back over the fix. Run 1367's cause (`gh run view 49538164304 --log-failed`): "an installed version is not its pin's and its row's", "'platformdirs: installed 4.14.9, pinned None, row 4.14.0'": the round's version check held the distributions only listed, and the runner's pipx brings another platformdirs; fixed by `6764f1f`, its own commit naming the run, the check holding the pins.

## The items' checks

- **Fail first.** Each new test was seen failing on the code before it (`.gate/pp73-e15b-failfirst-1.log`, `-2.log`, `-4.log`, `.gate/pp73-e16-failfirst-1.log`) or by a `STUB` on its line with the file restored (`.gate/pp73-e15b-stubs.log`, `-stubs-2.log`, `-stubs-3.log`, `-stubs-4.log`, `.gate/pp73-e16-stubs.log`, `-stubs-2.log`, `-stubs-3.log`); `git grep -n --untracked STUB -- jjcad tests tools` printed nothing after each; each commit's message quotes what each test failed on.
- **E15b's mutation step** (`python tools/time_limit.py --limit 2400 --sample 5000 -- .venv\Scripts\python.exe tools\mutate_lines.py --base ac38f4b --item E15b --budget 1000000`): "24 mutant(s) ... 21 killed, 3 survived, 0 timed out, 0 error(s), 0 not run" in 1048.3 s; one survivor killed by a test (`276efff`), two answered as changing nothing (`.gate/review/E15b-mutants.md`). E16 changes no code under `jjcad/core` or `jjcad/solver`: no mutation step.
- **E15b's fuzz step** (`python tools/nightly.py --only fuzz`, `.gate/pp73-fuzz-e15b.log`): "importer fuzz, 3 test file(s): 174 passed in 151.01s (0:02:31)", 0 defects. No property or random step: neither item touches the sketch model, the solver, undo, transactions, the file format or a shared fixture.
- **E15b's hands-on step** (`python tools/handson_check.py --chunk p25c1 --steps 8`, 2026-12-15 04:50, by real input): "step 8: PASS"; its four views read PASS (three by the view-reader, the one it called UNSURE, `step_8_preview_2.png`, read by the session at full size), each within 16 levels of the 12-12 run's approved views at every pixel; finalized with `--finalize .gate\pp73-seen-step8.json`. The views took `_2` names (a `--steps` run keeps the earlier pictures), so none is promoted.
- **Item-check, E15b, run wf_995a1ee2-82a** (`python tools/item_check.py record E15b --run wf_995a1ee2-82a --session-effort xhigh`): "reviewer: returned, overall FLAG", "hamilton: returned, overall FAIL"; tokens in 17297750, out 161466. Mr. Hamilton's FAIL (row 1) and the reviewer's majors fixed in `98a8c60`; `python tools/item_check.py resolve E15b 1 --fixed 98a8c60`: "items.py pass: the record lets the item pass". His verdicts: 1 FAIL, 2 FLAGs, 8 PASS; his findings the reviewer did not raise: 1 FLAG (the layer name AutoCAD would not allow), decided in S347 (7).
- **Item-check, E16, run wf_718f5e59-5dd** (`python tools/item_check.py record E16 --run wf_718f5e59-5dd --session-effort xhigh`): "reviewer: returned, overall FAIL", "hamilton: returned, overall FAIL"; tokens in 12654299, out 121937. The reviewer's blocker and three majors and Mr. Hamilton's FAIL fixed in `279eec5`; `python tools/item_check.py resolve E16 1 --fixed 279eec5`: "items.py pass: the record lets the item pass". His verdicts: 1 FAIL, 6 FLAGs, 6 PASS; his findings the reviewer did not raise: 3 FLAGs (the list-not-pin call, to the planner chat; pip's output, now kept; the rows that disagree, marked), each answered in S348 (4).
- The verifiers stayed off (decisions 612 (d) and 613 (a)). No checker file changed (`python tools/base_judge.py status E15b`: "0 checker path(s) changed"; the same for E16).

## Settled entries and method changes

- S347 (E15b): E15's ledger, J3's records, J1, the Insert filters, J2, the search of the walk, item-check's round.
- S348 (E16): the 33 and the list-not-pin call, the licences' source, the test, item-check's round, the gate's `sitecustomize`, the two red runs and `6764f1f`, E16's commit after its pass.
- Method changes: none.

## Minors decided

- E15b's notes answered in S347 (7); E16's in S348 (4); none left for a later session.

## For the planner chat

- E16 lists without a pin the 10 installed distributions no pin requires (mutmut 3.x's leftovers, pyflakes, pip), where its SPEC's outcome line says pinned; a pin would add them to every install (S348 (1), (4); Mr. Hamilton's FLAG).
- For E28: a refusal quoting a count past any real figure whole; the ids `imported.Spellings` keeps if a drawing is pickled across a worker (S347 (7)).
- The hosted runner's Python holds pipx and what it brings, now set aside by name (`RUNNER_TOOLS`, run 1365), and a distribution only listed keeps whatever version its environment holds (run 1367).
- The made prompt (`python tools/make_prompt.py`: "21 claims checked, 0 FAIL", route B: M-R35, E28) carries the MERGE block: M-R35 and E28 are `docs/progress/items.json`'s last open items, while E8b, Mr. McKinley's K1 to K7 and the route F item for E14e's and E14c's returns are not in it yet.
- For Dwayne: mutmut 3.x's leftovers in the venv are his to remove or keep; PyMsgBox's, PyScreeze's and pytweening's licence files disagree with PyPI's field (`docs/kb/licences.md`, marked **Disagrees**); the worktree record at `b1910ec` (S204); the candidates pending (decision 536 (b)).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 27 (27, 0) | 3655539 | 122559 | 11880 | 17 % |
| E15b: build | 165 (165, 0) | 56469979 | 671071 | 143730 | 46 % |
| E15b: item-check round 1 (wf_995a1ee2-82a) | 110 (0, 110) | 16847918 | 449832 | 161466 | - |
| E15b: after round 1 (fixes) | 60 (58, 2) | 29813400 | 108340 | 53061 | 55 % |
| E16: build | 25 (25, 0) | 14766005 | 68987 | 46252 | 62 % |
| E16: item-check round 1 (wf_718f5e59-5dd) | 117 (2, 115) | 13563545 | 335259 | 122648 | 62 % |
| E16: after round 1 (fixes) | 56 (50, 6) | 33997864 | 119901 | 53664 | 71 % |
| the hand-off | 35 (35, 0) | 25672195 | 45273 | 31106 | 75 % |
| all stages | 595 (362, 233) | 194786445 | 1921222 | 623807 | |

Read up to the request of 2026-12-15 13:26Z; the stages add up to the session's usage line (python tools/usage_report.py --session 04e09030 --stages --name PP73). Weekly allowance by `get_usage`: 88 percent of all models and 82 of Fable at the start, 89 and 82 at E15b's pass; the windows were read anew during E16 (51 percent of all models, 0 of Fable at its pass).

## Hand-off

The closing commit carries STATUS.md's hand-off section, Runs list and Next step, `docs/progress/handoff.md`, S347 and S348, the items' passes in the progress files, the next prompt (`python tools/make_prompt.py` on the pushed, green HEAD `6764f1f`, run 1368 green: "21 claims checked, 0 FAIL", route B: M-R35, E28) and this report; its full gate ran on the tree it holds.
