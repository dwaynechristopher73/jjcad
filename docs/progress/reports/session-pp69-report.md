# Build session PP69 report (Phase 2.5: E15 built, in progress, not passed), 2026-12-12

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `medium` at the start; route F, as the prompt named (decision 318).

Usage: session claude-fable-5-2 at medium: 379 requests, peak context 830728 tokens, cached re-reads 202132783 tokens, new input 780284 tokens, output 362457 tokens; subagents claude-opus-5-5 at medium (2 agents): 4 requests, peak context 16962 tokens, cached re-reads 9322 tokens, new input 33878 tokens, output 5271 tokens; subagents claude-opus-5-5 at xhigh (3 agents): 161 requests, peak context 238155 tokens, cached re-reads 20638652 tokens, new input 667320 tokens, output 175717 tokens (python tools/usage_report.py --session 570b955a-ffcc; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\570b955a-ffcc-44bb-9442-e674a3fd0287.jsonl)

**E15 is built and is not passed.** A crafted SVG or DXF is refused in one sentence within a second; Insert SVG's preview follows a drag at 20.9 frames a second on 2,000 Beziers (2.1 before); a short arc's centre reads back within 0.00001 mm; a STEP file past 512 MB is refused whole and every worker runs under a memory cap; the file-bytes kit reads designs and STEP with three more mutations; a damaged design is refused in words. The item stays in progress because its checks are not finished: the reviewer's round on two blockers' fix, Mr. Hamilton's round and the pass are the next session's (this session reached 81 percent of its context).

**The checks found real faults twice, and each was fixed test first.** `item-check` (run `wf_769ae1c1-30d`): the reviewer FLAG (three majors), Mr. Hamilton FAIL (one FAIL, six FLAGs); `item_check.py record` refused the run at effort medium, so the pass is by the sequential trial (decisions 535 and 601). Mr. Hamilton's FAIL: the DXF count took a spline as one piece; with the fix stubbed out, the test's file ran the reader into the test run's memory ceiling (exit 86). Fixed in `1e812fc` (S340). The sequential trial's reviewer round on the fixed item: 2 blockers (references to an empty block counted nothing; path segments too small to draw were not counted under a repeated `use`) and 3 majors, fixed in `b664954` (S341). No finding of either round was answered as not a defect (decision 613's verifier rule: nothing for a verifier; the FAIL, the blockers, the majors and the FLAGs were all real).

**One hosted run was red.** Run 1325, on the kit's commit: the kit's own new test asserted its table of file kinds equals four, and another test file adds a fifth in the hosted job's one process; no local gate, on eight workers, saw it. Fixed in `6ebca2b`, seen failing first in the runner's order; the unpushed commit behind it was taken back and made again after the fix (decision 100).

## Usage by stage (decision 579 (a))

`python tools/usage_report.py --session 570b955a-ffcc --stages --name PP69`:

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 20 (20, 0) | 2320423 | 101060 | 8313 | 14 % |
| E15: build | 282 (278, 4) | 137558020 | 569236 | 265858 | 69 % |
| E15: item-check round 1 (wf_769ae1c1-30d) | 112 (1, 111) | 15116157 | 459677 | 121558 | 69 % |
| E15: after round 1 (fixes) | 128 (78, 50) | 66126794 | 350268 | 146613 | 83 % |
| the hand-off | 2 (2, 0) | 1659363 | 1241 | 1103 | 83 % |
| all stages | 544 (379, 165) | 222780757 | 1481482 | 543445 | |

`python tools/usage_report.py --session 570b955a-ffcc --waits` was not run (decision 612 (c)'s measurement was M-R26's).

## Setup

`pwd`, the platform (`Windows-11-10.0.26300-SP0`), `git remote -v`, `git worktree list` and `tools/stream.py where` ("main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5", exit 0) printed; `git status -sb` clean, no stash; `python tools/public_guard.py hooks check`: "git's own hooks are set"; HEAD `fc8090b` level with origin, its subject a hand-off, `HEAD^` `c154315`; run 1320 (49012482647) green, 5501 passed (headless 4638 in 1154.43 s, ui 863: shard 1 286 in 757.62 s, shard 2 289 in 796.47 s, shard 3 288 in 580.36 s).

Then the install; the renderer check ("1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2", 3 passed in 7.63s); `python tools/gate.py setup`: "setup: the quick gate is enough", 13 passed in 14.5 s. The Read first list, the KB index and the tricky-code index read whole; `get_usage` read. The planner chat's file numbered decision 613: recorded verbatim with its edits in `6e3ed98`.

## Items

| Item | Commits | Local gate | Actions run | Check |
|---|---|---|---|---|
| E15 (in progress, not passed) | `256717b`, `d4407c7`, `25d1a29`, `99c7f9d`, `6ebca2b`, `4ebc877`, `574af1a`, `1e812fc`, `f06c4fa`, `b664954` | quick: 3464 passed in 308.45 s; 2685 passed in 313.63 s; 3469 passed in 330.51 s; 3543 passed in 371.32 s; 985 passed in 126.01 s; 337 passed in 126.32 s; 1031 passed in 128.2 s; 1040 passed in 127.38 s. full: 5563 passed in 1590.72 s (tree `d15dc50`, `99c7f9d` with the hands-on files); 5603 passed in 1603.83 s (`1e812fc`); 5610 passed in 1615.25 s (`b664954`) | the runs below, one a line | item-check run `wf_769ae1c1-30d`: the reviewer FLAG, Mr. Hamilton FAIL, `record` refused at medium; all rows fixed in `1e812fc` (S340). The sequential trial's reviewer round: 2 blockers, 3 majors, fixed in `b664954` (S341). Open: the reviewer on the blockers' fix, Mr. Hamilton's round, the pass |

The item's runs, one a line:

- 1322 (49019440365) on `256717b`: green, 4662 passed in 1846.81 s
- 1323 (49020171546) on `d4407c7`: green, 4662 passed in 1491.05 s
- 1324 (49021600921) on `25d1a29`: green, 4667 passed in 1823.49 s
- 1325 (49023695094) on `99c7f9d`: red, 1 failed, 4680 passed in 2042.22 s
- 1326 (49031256766) on `6ebca2b`: green, 5545 passed (headless 4681 in 1339.74 s, ui 864: shard 1 286 in 764.07 s, shard 2 288 in 860.27 s, shard 3 290 in 685.64 s)
- 1327 (49031597409) on `4ebc877`: green, 4681 passed in 1843.38 s
- 1328 (49039610209) on `574af1a`: green, 4698 passed in 1802.04 s
- 1329 (49047303905) on `1e812fc`: green, 4720 passed in 1516.64 s
- 1330 (49049276931) on `f06c4fa`: green, 4723 passed in 1684.86 s
- 1331 (49053269919) on `b664954`: green, 4727 passed in 1615.57 s

`python tools/base_judge.py status E15`: "E15: base 6e3ed98; 0 checker path(s) changed". Decision 560 (a): the diff touches none of its files. `python tools/gate_tier.py E15`: "item-end failures in a reached UI test the tier left: 0 traced"; no FOUND LATE and no NOT TRACED line in any gate.

The deep steps (decision 333): the mutation step in parts, `tools/mutate_lines.py --base 6e3ed98 --budget 1000000`: 2078.8 s and 1263.6 s, 79 survivors, 47 ended by a test and 32 by a reason (`.gate/review/E15-mutants.md`); on the first fix, `--base 574af1a`: "61 mutant(s) ...: 48 killed, 12 survived", 909.1 s, 8 ended by a test and 4 by a reason; not run on `b664954`'s lines (the next session's). `python tools/nightly.py --only property,fuzz`: "property, the deep profile: 6 passed in 219.49s", "importer fuzz, 3 test file(s): 174 passed in 142.67s", 0 defects. The two new readers' deep profile, by hand: "step fuzz (deep): 2462 files", no fault; "jjcad fuzz (deep): 20417 files", 17 crashes in 14 kinds before their fix, none after.

Hands-on: `python tools/handson_check.py --chunk p25c1`, twice whole: step 8 PASS, every check ok; its four views read (the view-reader, and the session for the two it called UNSURE) and promoted (`python tools/golden.py promote --handson`: 4). Goldens changed on purpose: `p25c1.step_8_refused`, `p25c1.step_8_preview`, `p25c1.step_8_dragged`, `p25c1.step_8_cancelled` (new views; cause: the item's new step); `tests/golden/registry.json` (cause: the codes `import.file.too_much`, `job.memory`, `file.damaged`). Step 17 (E14d's) failed one check on its first pass in both whole runs and passed alone twice (S339 (12)).

## Tests seen failing first

Each commit's message names its stubs and what each test failed on: `256717b` 13 stubs; `d4407c7` the drag test on the code before (481 ms a move) and two blank proofs; `25d1a29` 5; `99c7f9d` 7; `6ebca2b` the run's own line in the runner's order; `574af1a`, `f06c4fa` the survivors' tests, each survivor rebuilt on its line; `1e812fc` 12; `b664954` 4. `git grep -n --untracked STUB -- jjcad tests tools` printed nothing after each.

## Settled entries and method changes

- S339: E15's calls. S340: item-check's rows and their fixes. S341: the sequential trial's reviewer round and what is left for the pass.
- No method change.

## Minors decided

One line each in S340 and S341: taken, the wording and edge notes (a time limit never told as memory; a worker with no cap; the size sentence's figures; attribute names in the growth count; the cap's test; the damage kinds only where bytes are read; the catalogue line; the cap's note; the followed elements' sentence); answered, the nightly fuzz step's reach (a route B item), `6ebca2b`'s assertion, the count's `inside` tuple.

## For the planner chat

- E15 is not passed: the next session's order is in STATUS.md's Next step.
- A route B item for `tests/unit/test_jjcad_fuzz.py` and `tests/unit/test_step_fuzz.py` and their lines on `tools/gate_tree_readers.txt` (decision 613 (e)).
- Mr. Hamilton's fix text for shape checks in every migration was not taken (S340 (7)): a history that does not read gets one sentence that blames neither side alone.
- `p25c1` step 17 in whole runs; the sketch overlay over the ViewCube; `StepImport` and a relative path (S339 (10) to (12)).
- `tools/verify_report.py` crashes (`TypeError: expected string or bytes-like object, got 'tuple'`, line 589) on a report line that holds another run after a run with shard counts: a loop inside its pair loop rebinds `line`. Not changed (a checker's file, decision 613 (e)); this report has one run a line.
- `item_check.py record` refuses a run at medium, so a route F item at medium pays for item-check and then the sequential trial; this session ran both.

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, the progress files, the next prompt (`python tools/make_prompt.py` on the pushed HEAD) and this report. E15 is in progress: no `items.py pass` was run.
