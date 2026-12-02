# Build session PP49 report (Phase 2.5: decision 542 (a) built; E14c passed), 2026-12-02

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5` at effort `xhigh` at the start (the session was opened parked, "hold spot for remote work"); the harness's model line named Fable 5.2 (`claude-fable-5-2`) once Dwayne's prompt arrived. Told to Dwayne before the first item, with route F's medium named. Read again at the hand-off: `claude-fable-5-2` at effort `medium`; the usage line shows every request of the work on Fable 5.2 at medium.

Usage: session claude-opus-5 at xhigh: 1 request, peak context 98030 tokens, cached re-reads 48925 tokens, output 434 tokens; session claude-fable-5-2 at medium: 302 requests, peak context 695887 tokens, cached re-reads 129252588 tokens, output 307097 tokens; no subagent (python tools/usage_report.py --session cffd95fd; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\cffd95fd-7201-4a6b-ab81-ec7cf8f727b2.jsonl)

The usage line was printed before the closing gate; `item-check`'s agents are counted in its run records (below). Context: 13 percent after setup, 29 percent at E14c's first commit, 35 percent at its second, 54 percent when every mutant had run, 56 percent after item-check's round 1, 68 percent at the hand-off. No summary of the context. The weekly Fable allowance read 55 percent at setup and 86 percent at the hand-off.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `https://github.com/dwaynechristopher73/jjcad.git`; `git worktree list`: the main folder at `c5eaaf3` and Dwayne's record at `b1910ec` (detached, in another session's scratchpad, S204); `tools/stream.py where`: main checkout on `phase-2-5`, exit 0; the tree clean, no stash. The Agent tool offers `reviewer`; the prompt's last line arrived.
- HEAD `c5eaaf3` level with origin, its subject PP48's hand-off, HEAD^ `85af0fc`; run 1187 (46711773050), attempt 1, green, 4765 passed (headless 3917 in 747.5 s, ui 848: shard 1 281 in 827.09 s, shard 2 284 in 709.77 s, shard 3 283 in 860.87 s), read with `python tools/run_count.py 46711773050` into PP48's row.
- Install clean; renderer check: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti, orbit 59.8 fps, 3 passed in 13.88s; quick gate: 13 passed in 13.93 s (docs only). No full gate at setup: `c5eaaf3`'s tree had its full record (4783 passed in 1742.34 s) and its green run.
- The planner chat's file numbers nothing above 541. Decision 542 (a) is Dwayne's own words typed after the prompt, recorded verbatim (`90658ad`): "Decisions 1 to 542 stand."

## A fault of mine

Building decision 542 (a), a patch script of mine went through a shell that halved its backslashes and wrote a pattern that does not compile into `tools/hooks/checker_guard.py`, then stopped part-way. That hook runs before every tool call and blocks when it cannot start, so every tool call of mine was refused, the repair among them. I did not go round it (invariant 10): I stopped and asked Dwayne, who restored the file with `git checkout -- tools/hooks/checker_guard.py`. Nothing was committed in that state. Since then every patch is a script file written whole and compiled before it is written to the target, and the guard was patched through a copy imported first.

## Items

| Item | Result | Commits | Evidence |
|---|---|---|---|
| Decision 542 (a) (method fix, M38) | **built** | `4507256` | quick gate 246 passed in 69.58 s; the tests failed first (`.gate/pp49-d542-failfirst.txt`, 3 failed) and on three stubs (`.gate/pp49-d542-stubs.txt`) |
| E14c | **passed** | `7b7296c`, `19c2861`, `56b09bc`, `f35588b`, `c00e030`, `fbc1204`, `ea7974f`, `8dfef2b`, `3392870`, `b532b54` | full gate on `b532b54`'s tree: 4862 passed in 1907.16 s, the pointer unmoved, no trace; `items.py pass E14c`: "E14c passed: 7b7296c, 19c2861, 56b09bc, f35588b, c00e030, fbc1204, ea7974f, 8dfef2b, 3392870, b532b54; full 4862 passed in 1907.16 s" |

## Commits and runs

| Commit | What | Local gate | Actions run |
|---|---|---|---|
| `90658ad` | run 1187's counts; decision 542 recorded; E14c started | quick (docs): 13 passed in 13.68 s | 1188 (46718242680), attempt 1, green, 3917 passed in 910.87 s, ui skipped |
| `4507256` | decision 542 (a) (M38) | quick: 246 passed in 69.58 s | 1189 (46771993775), attempt 1, green, 3934 passed in 643.73 s, ui skipped |
| `7b7296c` | E14c: the drag's piece; the change record's members; the counted passes | quick: 3975 passed in 1649.76 s | 1190 (46843784998), attempt 1, green, 3966 passed in 1292.61 s, ui skipped |
| `19c2861` | E14c: a build kept whole; the content key under marshal | quick: 3976 passed in 1635.77 s | 1191 (46850716769), attempt 1, green, 3967 passed in 1144.28 s, ui skipped |
| `56b09bc` | E14c: the split, the edges and the chains for the touched curves | quick: 3983 passed in 1627.31 s | 1192 (46856976056), attempt 1, green, 3974 passed in 1254.95 s, ui skipped |
| `f35588b` | E14c: the offset copy's re-seat; `entity_ids` in one pass; the timing test | quick: 3986 passed in 1618.36 s, after two quick gates that failed on the timing test (S254) | 1193 (46873579147), attempt 1, green, 3977 passed in 1017.32 s, ui skipped |
| `c00e030` | E14c: the first survivors; S252 to S254 | quick: 3993 passed in 1618.57 s | 1194 (46884929938), attempt 1, green, 3984 passed in 1191.19 s, ui skipped |
| `26bbebe` | M39: the mutation step in parts | quick: 4022 passed in 1717.76 s | 1195 (46896878787), attempt 1, green, 3985 passed in 1187.2 s, ui skipped |
| `fbc1204` | E14c: the box check in the sketch's order | quick: 4023 passed in 1719.95 s | 1196 (46902495216), attempt 1, green, 3986 passed in 1224.27 s, ui skipped |
| `ea7974f` | E14c: the last survivors (S255) | full: 4854 passed in 1892.71 s | 1197 (46918269889), attempt 1, green, 3988 passed in 1137.72 s, ui skipped |
| `8dfef2b` | E14c: item-check round 1's fixes (S256) | quick: 3799 passed in 1580.87 s | 1198 (46928119203), attempt 1, green, 3992 passed in 830.01 s, ui skipped |
| `3392870` | E14c: item-check round 2's fixes (S257, S258) | quick: 3803 passed in 1583.51 s | 1199 (46934542281), attempt 1, green, 3996 passed in 1195.73 s, ui skipped |
| `b532b54` | E14c: the mutation step on round 2 (S259) | full: 4862 passed in 1907.16 s | 1200 (46942403174), attempt 1, green, 3996 passed in 1226.44 s, ui skipped |

Each commit was gated before it in a command of its own and pushed alone by its full sha. One commit's message was amended before its push to add its "Test changed:" line (the commit guard's report; the tree and its gate record unchanged). The push of `b532b54` showed no run for about an hour; I pushed the same commit to a temporary branch `ci-b532b54` to give it one, and run 1200 then appeared on `phase-2-5` itself. The push gate refuses a branch deletion to a session, so `ci-b532b54` is still on the remote: for Dwayne to delete.

Red local gates: two quick gates on `f35588b`'s tree failed on one timing test (`.gate/pp49-e14c-quick-4.log`, `-5.log`: +513 ms and +508 ms against +500); root cause in S254 (a collection of the suite's heap inside one timed section), fixed in the test, the regression it guards still caught (+122,282 ms on its stub). No red Actions run.

## E14c: what changed

- `drag.DragSession` loads and solves the pieces of what is dragged (`build_backend(only=)`, `drag.DRAG_PIECE`); `write_back` reads, re-fits and measures those alone.
- `state.entity_keys` keeps a member's text while its saved form is the same bytes under `marshal` version 2 (`state.MEMBER_KEYS`); the feature's key is its saved form without the tables plus a digest of the members' texts.
- `profiles.build_result`: a sketch none of whose curves changed keeps the last build whole (`KEEP_BUILD`); after a curve moved, came or went, an unchanged curve's edge, the region split's cycles and the open chains of unchanged curves are kept (`KEEP_SPLIT`, `regions.cycles_keeping`, `profiles._chains_stand`), where no changed curve comes within 0.001 mm of an unchanged one's box and at most 64 boxes changed.
- `solve._seat_again` loads the pieces that hold an offset link (`SEAT_PIECES`); `solve._proof_key` under `marshal` version 2; `Region.entity_ids` in one pass.
- `jjcad/core/sketch/passes.py` counts each named pass by the members it walks; the tests hold the cured ones to the touched pieces and print the rest.
- Each cure's whole form is kept under its switch and proved equal to it: `tests/unit/sketch/test_edits_beside_an_import.py` (every edit, fixed and free: the change record, the design, what the build names and each named vertex's place), `tests/unit/sketch/test_regions_kept.py` (400 seeded random edits against the whole split, 200 against a build from nothing), `tests/unit/test_state_member_keys.py`.

## Figures

Beside the 8,000-segment import, each the faster of two; on the small sketch alone every figure is 0.8 to 1.8 ms before and after.

| Figure | Before | After | Evidence |
|---|---|---|---|
| a drag's first move, as the typed command moves it | 7,153.1 ms (S230 (2)) | 0.1 ms | `.gate/pp49-e14c-drag-moves.txt` |
| a drag's moves as the window moves it (the look for a point to join) | not taken apart from the above | the first 39.0 ms fixed and 40.5 ms free; a later move 35.1 and 37.1 ms | `.gate/pp49-e14c-drag-moves.txt` |
| a drag with its end | 9404.7 ms | 978.5 ms | `.gate/pp49-e14c-before-structural.log`, `.gate/pp49-e14c-after-structural.log` |
| the add (Horizontal) with the window's look | 2327.1 ms | 1435.7 ms (look 385.9, edit 1049.8) | the same before file; `.gate/pp49-e14c-look-figures.txt` |
| a delete | 1778.2 ms | 968.0 ms | the two structural files |
| Toggle Driving with the look | 2270.1 ms | 1293.4 ms (313.1, 980.3) | `.gate/pp49-e14c-look-figures.txt` |
| a Fix with the look | 2562.0 ms | 1452.0 ms (443.7, 1008.3) | `.gate/pp49-e14c-look-figures.txt` |
| a dimension's value set inside the sketch, with the look | 2,447.6 ms (decision 541 (c)) | 1718.3 ms (426.2, 1286.6) | `.gate/pp49-e14c-look-figures.txt` |
| a dimension's value set outside the sketch, the set alone | 2,209.4 ms (2,613.4 less its look's 404.0) | 1320.0 ms | `.gate/pp49-e14c-look-figures.txt` |
| the edit alone after an earlier edit, fixed and free | the add 1722.1 ms fixed | the add 1017.7 and 877.8 ms; a delete 859.1 and 742.7; Toggle Driving 829.3 and 709.8; a Fix 856.2 and 718.4; a value set 1136.3 and 1040.7; a drag with its end 888.7 and 760.4 | `.gate/pp49-e14c-stages-add-fixed.txt`, `.gate/pp49-e14c-stages-final.txt` |
| the build after one line moved | 371.6 ms | 147.0 ms (57.4 ms of it naming every curve again) | `.gate/pp49-e14c-build-profile-before.txt`, `.gate/pp49-e14c-r2-figures.txt` |
| the kept split with 8,000 curves changed inside 8,000 unchanged (Mr. Hamilton's FAIL) | 3,292.9 ms against the whole split's 247.2 ms | 8.3 ms, then the whole split's 235.9 ms | `.gate/pp49-e14c-box-cost-before.txt`, `-after.txt` |
| the box check at its bound (64 boxes over all 8,000 curves) | none | 23.9 ms, 512,000 comparisons; the whole split 117.9 ms | `.gate/pp49-e14c-r2-figures.txt` |

Counted passes for the add beside the fixed import, before and after (the test prints every edit's, `test-output/sketch_solve.txt`): the change record 48,015 members written in two readings, now 2 texts (every member still read, 24,008 a reading); the split 8,004 curves, now 1; edges made 8,004, now 1; `find_loops` 8,004, now 1. Still whole: `past_reach` 9 calls, `from_params` 3, `solve._split` 6, the content key 25 calls, the names 8,004.

For the planner chat (decision 533's return lines): every edit with the window's look is still past 1 s beside the import, each with its profile (`.gate/pp49-e14c-profile-add.txt`, `-profile-toggle.txt`, `-profile-fix.txt`, `-profile-value-set.txt`, and the look's in `.gate/pp49-e14c-look-figures.txt`); the passes left whole and why are S253 (2), S256 rows 6 and 7 and S258 row 8.

## Deep steps

- Mutation on the item's changed core lines, every mutant run: 149 since `4507256` (124 killed as the runs found them, 24 survived, 1 that does not compile), 16 on round 1's fix, 15 on round 2's; none not run. Survivors: 20 killed by tests seen failing on their own mutants across the three, 14 and 1 and 1 that change nothing, one line each (S255 as S256 row 4 and S258 correct it, S257, S259). 103 minutes for the first 149, past the routine's 40: for the planner chat. No verdict changed when judged again alone; the longest run alone 18.4 s of its 600 s.
- Property: 6 passed in 144.37s, 0 defects (`.gate/pp49-e14c-property.log`). Random-order and fuzz: not run (no shared fixture added, no importer changed).

## item-check

| Round | Run | Reviewer | Mr. Hamilton | Verifiers | Ends |
|---|---|---|---|---|---|
| 1, on `4507256..ea7974f` | `wf_cdbc939f-d81` | FLAG: 3 majors, 7 notes | FAIL: 1 FAIL, 6 FLAGs, 3 notes, 2 not checked, 7 PASS | 3, each finding stands | S256: the FAIL fixed root cause first, measured before and after; a wrong chain fixed; the majors and FLAGs fixed test first or answered (`8dfef2b`) |
| 2, on the fix `ea7974f..8dfef2b` | `wf_5db42c48-7cb` | FLAG: 3 majors, 7 notes | FLAG: 4 FLAGs, 5 notes, 2 not checked, 3 PASS, no FAIL | 3, each finding stands | S258: no FAIL and no blocker, so the rounds end (decision 323); the majors and FLAGs fixed test first or answered (`3392870`); round 1's FAIL recorded fixed (`item_check.py resolve E14c 1 --fixed 8dfef2b`) |

Tokens (the run records): round 1, 5 agents, in 56406993, out 443527; round 2, 5 agents, in 22263713, out 313895. Mr. Hamilton's verdict on E14c: FAIL in round 1, fixed; FLAG in round 2, no FAIL. His FLAGs the reviewer did not raise as findings: 6 in round 1 and 4 in round 2, each confirmed and fixed or answered in S256 and S258. `record` was given the session's effort as `get_session` read it at the start, xhigh; read again at the hand-off the session's effort is medium, so the two rounds may have run in a session below xhigh, where S237 (2) keeps the sequential trial while a run record shows no agent's own effort. The workflow asked each agent for xhigh by name. For the planner chat.

## Hands-on

None: E14c is a cost item with no hands-on step (its SPEC), and no real-input run was made.

## S-entries and method changes

- S252 (root cause, cures, figures), S253 (what goes back), S254 (the timing test), S255 (the mutation step), S256 (item-check round 1), S257 (the mutation step on its fix), S258 (round 2), S259 (the mutation step on its fix).
- Method changes: M38 (decision 542 (a): a verifier's own temp folder; `4507256`); M39 (`tools/mutate_lines.py --files`: the mutation step in parts; `26bbebe`). M39's risk line names a guard that does not exist (`items.py pass` checks no mutant): corrected in S256 notes 15 and 19.

## Minors decided

Every note of the two rounds is answered in S256 and S258; none is left open. Not taken as changes: the dropped-chain rule kept though the other three rules imply it (S258 rows 6 and 10); `orientation._turns` keeps its counted name (S258 note 14).

## Goldens

None promoted, none changed.

## Open points

- For the planner chat: E14c's returns (S253, S256, S258): the edits still past 1 s with the look; the passes left whole; the collector (`gc.freeze()` a candidate); the kept split's limits; shapes shared between builds (S236 (6)); a drag's move as the window makes it; the mutation step's 103 minutes; item-check's effort line above; timing tests that subtract one minimum from another.
- For the planner chat, carried: U132's question (S249 row 1); a failed held solve past the bound (S247 (10)); the sampler's crash, once more this session (S245 (7)); Create Copy's commit path (S247 (12)); ordinals past ten (S247 (23)).
- For Dwayne: delete the remote branch `ci-b532b54`; the record at `b1910ec` (S204); candidates pending (decision 536 (b)).
