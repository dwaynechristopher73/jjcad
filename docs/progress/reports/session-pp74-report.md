# Build session PP74 report (Phase 2.5: M-R35, E16b and E8c passed, decision 629), 2026-12-15

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the session's start, route B, as the prompt's header names.

Usage: session claude-opus-5-5 at xhigh: 311 requests, peak context 642223 tokens, cached re-reads 126324029 tokens, new input 596993 tokens, output 225086 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 207 requests, peak context 162034 tokens, cached re-reads 18410119 tokens, new input 542714 tokens, output 155796 tokens (python tools/usage_report.py --session e7c957ec; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\e7c957ec-89fc-41a7-b6b2-95bb0599fe19.jsonl)

**M-R35 is passed.** `python tools/base_judge.py run M-R35 items pass M-R35 ...` printed "M-R35 passed: 048f252, d74404e; full 5724 passed in 1618.82 s". **E16b is passed.** `python tools/items.py pass E16b ...` printed "E16b passed: 6e8bc05, 8769ebd; full 5725 passed in 1628.61 s". **E8c is passed.** `python tools/items.py pass E8c ...` printed "E8c passed: b87e51f, 24ac7d4; full 5728 passed in 1623.92 s". The session was held for Dwayne's remote session and driven by its pasted prompt.

## What was built

- **Setup** (`9fbb4b1`, `b650234`): decisions 618 to 629 recorded verbatim with the planner file's Edits A (the items E16b and E8c, their SPEC sections, M-R35's and E28's SPEC lines, SolidCraft's MIT text, STATUS.md's Next step) and run 1369's counts in PP73's closing row; then Edits B in a commit of their own, the charter's AI-parity bullets and invariant 1 in the charter and `CLAUDE.md` ("Invariants: decisions 619 and 620", the decisions recorded by its parent).
- **M-R35, the checker files E15 left** (S349): check S1 at every gate level (full, screen and a docs-only quick, before their tests, a passed level logging `check_s1`; the search made by `tools/gate.py` itself, its marker, folders and flags held to `tools/static_checks.py`'s); the design file and STEP readers' fuzz tests in `tests/unit/test_jjcad_fuzz.py` and `tests/unit/test_step_fuzz.py`, each on `tools/gate_tree_readers.txt`; `tools/verify_report.py` reading every run on a report line; `tools/mutate_lines.py` scoring a mutant that does not compile as not run, counted apart; `tools/item_check.py` refusing a pass while the newest round holds a reviewer blocker (decision 629 (a)), on the sequential path too, `--fixed` refused on one, a verifier's drop no way past. M61: `CLAUDE.md`'s reviewer line.
- **E16b, the licensing test on any machine** (S350): on a hosted runner the pinned-or-listed test reads only JJ CAD's own requirements with its `dev` and `mcp` extras, followed through; on the PC the whole environment, a listed-only row's version checked there alone; `RUNNER_TOOLS` gone; the licences page and E16's SPEC sentence say so.
- **E8c, the AI-parity list** (S351): `docs/kb/04-plugin-api.md` section 7, the 53 of 151 registered commands the MCP add-on does not offer, each with the add-on's reason and its way in now or later; `tests/unit/test_ai_parity.py` holds it to the registry and, through the SDK's client, to `list_commands`; `CLAUDE.md`'s AI-parity rule names it.

## Commits and gates

| Commit | Local gate |
|---|---|
| `9fbb4b1` setup: decisions 618 to 629, Edits A | quick (docs): 13 passed in 14.78 s |
| `b650234` setup: Edits B, invariant 1 | quick (docs): 13 passed in 14.92 s |
| `048f252` M-R35 | quick: 1788 passed in 283.7 s; full at the base `b650234` on its tree (`1ac8cb9`): 5719 passed in 1647.58 s |
| `d74404e` M-R35's round | quick: 2110 passed in 287.1 s; full at the base on its tree (`9f1a07d`): 5724 passed in 1618.82 s |
| `6e8bc05` E16b (item pass M-R35) | quick: 1072 passed in 94.42 s; full on its tree (`70c3c3b`): 5725 passed in 1613.51 s |
| `8769ebd` E16b's round | quick: 1018 passed in 90.31 s; full on its tree (`a474b02`): 5725 passed in 1628.61 s |
| `b87e51f` E8c (item pass E16b) | quick: 1069 passed in 98.09 s; full on its tree (`8a14869`): 5728 passed in 1630.91 s |
| `24ac7d4` E8c's round | quick: 1015 passed in 94.37 s; full on its tree (`e15f513`): 5728 passed in 1623.92 s |

Gates that stopped: M-R35's first quick gate failed (`.gate/pp74/quick-mr35.log`: "quick: FAILED (5 failed, 1383 passed in 168.51s (0:02:48)): no record written."): five tests of `tests/unit/test_gate_judged.py`, whose made base copy holds a `static_checks.py` with no `stubs_left`; a gate run from a base copy loads that judged module only in the processes it starts, so the first version's in-process import was the fault; fixed before the commit (the gate makes the search itself, S349 (1)).

## Actions runs

Read with `gh run list --workflow tests.yml --limit 9 --json number,databaseId,headSha,status,conclusion,attempt` and `python tools/run_count.py <id>` for each:

| Run | Commit | Result |
|---|---|---|
| 1370 (49605975944) | `9fbb4b1` | attempt 1, green, 4828 passed in 2181.76 s |
| 1371 (49606321142) | `b650234` | attempt 1, green, 4828 passed in 1416.99 s |
| 1372 (49611849837) | `048f252` | attempt 1, green, 4836 passed in 2014.51 s |
| 1373 (49622466176) | `d74404e` | attempt 1, green, 4841 passed in 1972.54 s |
| 1374 (49629059920) | `6e8bc05` | attempt 1, green, 5707 passed (headless 4842 in 1612.84 s, ui 865: shard 1 287 in 1087.19 s, shard 2 288 in 875.92 s, shard 3 290 in 595.62 s) |
| 1375 (49636598075) | `8769ebd` | attempt 1, green, 4842 passed in 1296.96 s |
| 1376 (49643048690) | `b87e51f` | attempt 1, green, 5710 passed (headless 4845 in 1655.35 s, ui 865: shard 1 287 in 539.82 s, shard 2 288 in 677.52 s, shard 3 290 in 856.92 s) |
| 1377 (49650579324) | `24ac7d4` | attempt 1, green, 4845 passed in 1605.28 s |

No red, cancelled or startup-failed run. Run 1374's headless log reads all six tests of `tests/unit/test_licensing.py` PASSED, E16b's hosted path among them (`gh run view 49629059920 --log`).

## The items' checks

- **Fail first.** Each new test was seen failing on the code before it (E8c's three with no list, `stubs/e8c-no-list.log`) or by a `STUB` on its line with the file restored from a copy kept first (the session's scratch folder `stubs/`: `gate-stub.log`, `verify_report-stub.log`, `mutate_lines-stub.log`, `item_check-stub.log`, `nightly-stub.log`, `gate-s1b-stub.log`, `gate-s1-paths-stub.log`, `r1-*.log`, `e16b-*.log`, `e8c-*.log`); `git grep -n --untracked STUB -- jjcad tests tools` printed nothing after each set; each commit's message quotes what each test failed on.
- **M-R35's mutation step** (`python tools/base_judge.py run M-R35 nightly --only mutation --lines-since b650234 --item M-R35`, its one `jjcad/core` line a docstring): "1 changed line(s) ... 0 mutant(s) ... 3.3 s". No property, random or fuzz step: no model, fixture or importer changed. E16b and E8c change no code under `jjcad`.
- **Item-check, M-R35, run wf_76d70eb5-38d** (`python tools/base_judge.py run M-R35 item_check record M-R35 --run wf_76d70eb5-38d --session-effort xhigh`, then `python tools/base_judge.py record-check M-R35 ...`: "the run read no held file at the base b650234"): "reviewer: returned, overall PASS", "hamilton: returned, overall FLAG"; tokens in 12089726, out 83326. No blocker or major; Mr. Hamilton's four FLAGs, all real, fixed in `d74404e` test first; his findings the reviewer did not raise: 4 FLAGs, each confirmed. The hold was not needed (`base_judge.py hold M-R35`: "changes none of the files item-check reads from the working tree").
- **E16b and E8c, Mr. Hamilton's sequential checks** (decision 471; test and docs only, no reviewer round, decision 138): E16b FLAG (two FLAGs: the hosted path unproven, met by run 1374; the hands-on extra's exclusion untested, fixed in `8769ebd`), E8c FLAG (two FLAGs: the Grid Settings row's way in, the recovery rows' why and owner, fixed in `24ac7d4`). No FAIL anywhere.
- The verifiers stayed off (decisions 612 (d) and 613 (a)). `python tools/base_judge.py status M-R35`: 4 checker paths and `tools/gate_tree_readers.txt`'s ordinary additions; E16b and E8c: "0 checker path(s) changed".

## Settled entries and method changes

- S349 (M-R35): what was built, item-check's round, the calls (the eval set not run, step 2c: the change bears on no case), the deep steps, the planner chat's points.
- S350 (E16b): the calls, the closure's 77, Mr. Hamilton's check.
- S351 (E8c): the calls, Mr. Hamilton's check, Recover Documents for the planner chat.
- Method changes: M61 (M-R35, Mr. Hamilton's FLAG 3): `CLAUDE.md`'s reviewer line says a reviewer blocker in an item-check round ends only by a further round on its fix or the planner chat's numbered decision (`item_check.py resolve --decided`), as `tools/item_check.py` now holds (decision 629 (a)); evidence: E16 passed with its blocker's fix never reviewed; risk: a session stopped at a blocker until the planner chat decides; the guard: `resolve --decided` with the decision on record.

## Minors decided

- M-R35's notes in S349 (3); E16b's in S350 (3); E8c's in S351 (3); none left for a later session.

## For the planner chat

- The item routine's step 3 and step 2b's sequential fallback still say a reviewer blocker may be answered in writing; under item-check that no longer passes (decision 629 (a)); the routine is a judged file, so its wording is a later item's (S349 (5)).
- `items.py pass` refused M-R35 for want of a stamped item-check record and named `base_judge.py hold`, which refuses an item that changes no file item-check reads; `record-check` stamps there with no hold (S349 (6)).
- The deep fuzz step's time with the design and STEP readers is not measured (Mr. Hamilton: about 29 minutes for STEP at the deep profile, under the step's 2 h limit), for the close-out's plan (S349 (5)).
- Recover Documents' two commands declare a window need their headless `execute` does not have, so the MCP path leaves them out (S351 (4)).
- The PC-only version check ties the full gate to every listed row, and a removed package's row is never flagged stale, for the close-out's KB pass (S350 (3)).
- The made prompt carries the MERGE block, E28 being `docs/progress/items.json`'s last open item, where decision 629 (g) says none; E8b, Mr. McKinley's K1 to K7 and the route F item for E14e's and E14c's returns are not in it yet (as PP73's prompt).
- For Dwayne: mutmut 3.x's leftovers in the venv are his to remove or keep; PyMsgBox's, PyScreeze's and pytweening's licence files disagree with PyPI's field; the worktree record at `b1910ec` (S204); the candidates pending (decision 536 (b)).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 47 (47, 0) | 7591879 | 165038 | 25389 | 21 % |
| M-R35: build | 119 (119, 0) | 40239506 | 221905 | 79860 | 43 % |
| M-R35: item-check round 1 (wf_76d70eb5-38d) | 122 (4, 118) | 13529488 | 328472 | 92717 | 45 % |
| M-R35: after round 1 (fixes) | 34 (34, 0) | 16132299 | 48781 | 30335 | 50 % |
| E16b: build | 86 (55, 31) | 31290752 | 181665 | 72296 | 57 % |
| E8c: build | 100 (42, 58) | 29600593 | 181722 | 71837 | 63 % |
| the hand-off | 10 (10, 0) | 6349631 | 12124 | 8448 | 64 % |
| all stages | 518 (311, 207) | 144734148 | 1139707 | 380882 | |
Read up to the request of 2026-12-15 21:51Z; the stages add up to the session's usage line (python tools/usage_report.py --session e7c957ec --stages --name PP74).

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, S351, E8c's pass in the progress files, the next prompt (`python tools/make_prompt.py` on the pushed, green HEAD `24ac7d4`, run 1377 green: "21 claims checked, 0 FAIL", route B: E28) and this report; its full gate ran on the tree it holds.
