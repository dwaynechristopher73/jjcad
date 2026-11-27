# Build session PP37 report (Phase 2.5: E14 in progress), 2026-11-26

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-5` at effort `xhigh` at the start: route B, as the prompt's header named it. The subagents ran as their agent files set them (the reader on Haiku 5.5 at low, three times; the researcher on Opus 5.5 at high, once; no reviewer round: E14 is not finished).

Usage: session claude-opus-5-5 at xhigh: 318 requests, peak context 726075 tokens, cached re-reads 148821957 tokens, output 334304 tokens; subagents claude-haiku-5-5 at low (3 agents): 17 requests, peak context 38647 tokens, cached re-reads 314300 tokens, output 11526 tokens; subagents claude-opus-5-5 at high (1 agent): 8 requests, peak context 37296 tokens, cached re-reads 217878 tokens, output 4288 tokens (python tools/usage_report.py --session PP37; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\d2f500ff-1b95-46ff-88c8-71c851ab13e9.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 31 percent after the spike's first figures, 44 percent at E14's first commit's tests, 59 percent at its fourth commit, 70 percent at its fifth. No summary of the context. E14 is not finished: what is left (the hands-on step, decision 349's window figure, S172, the item routine with its review and mutation step) would not fit before the 90 percent line.

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is). The Agent tool offered `reviewer`.
- HEAD `99278fd`, level with origin, `HEAD^` = `1f726ee`; its run 1097 (45888193614), attempt 1, green: 4337 passed (headless 3533 in 676.09 s, ui 804: shard 1 268 in 848.59 s, shard 2 266 in 875.59 s, shard 3 270 in 850.25 s).
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 13.14s; quick gate (docs only): 13 passed in 13.18 s. No full gate at setup: HEAD's tree had its record (4355 tests in 1722.82 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decisions 406 to 416; Confirm rows U136 to U141; backlog rows P94, P95, P97, P98; run 1097's counts | `59f5056` | quick (docs): 13 passed in 13.11 s | 1098 (45895771474) green, 4337 passed | recorded |
| E14 | `a4cb82e`, `2c8492c`, `d1732db`, `fab11ee`, `69aba2a` | quick: 3563 passed in 1426.17 s; quick: 3563 passed in 1429.73 s; quick: 3564 passed in 1434.64 s; quick: 3565 passed in 1425.42 s; quick: 3583 passed in 1442.01 s | 1099 (45906643627) red, 1 failed, 3566 passed; 1100 (45912001569) green, 4371 passed; 1101 (45914356127) green, 3568 passed; 1102 (45917076371) green, 3569 passed; 1103 (45926248254) green, 3574 passed | in progress |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: quick on the first change's first tree (2 failed, 3560 passed in 1435.89 s: a sweep edit not written by the per-piece value-only path, fixed before the commit, S203 (4)); quick on the cap change (stopped: the test process at 22 GB, the change reverted, S203 (9)); quick on the deferral's first tree (1 failed, 3581 passed in 1437.58 s: the E10 guard test's stand-in for `_solve` takes four arguments, fixed before the commit). One red run: 1099, its fix `2c8492c`, run 1100 green.

- **E14, measured first** (`tools/spikes/sketch_costs.py`, committed). A 10 x 10 pattern of a four-line rectangle: `solve_sketch` 2297.7 ms, one diagnosis of its 2,891 equations 1481.3 ms; 15 x 15 28246.3 ms; 20 x 20 172645.0 ms; the seed alone 0.4 ms. A dimension edit beside an 8,000-segment import: 15350.6 ms on the value-only path against 1661.5 ms for the full solve (a 6.9 s solve and a 6.9 s diagnosis of the whole sketch on one backend). A parameter change on the n-segment chain: 13.1, 57.8, 353.3 and 2563.0 ms at 50, 100, 200 and 400. A typed step with no window: 10.5, 20.9, 42.2 and 91.4 ms at 50, 100, 200 and 400 lines. A free outline's one diagnosis: 315.5 ms at 400 segments to 7051.6 ms at 1,200. Decision 400's drag at 400 lines whose moves fail: a frame 14.8 ms with the second tries, 14.7 ms without (a drag's moves never call them): nothing changes. `Document.check` on 8,000 segments 111.7 ms.
- **The copies placed** (S203 (1), (2), (8)): a pattern's copies nothing else names are placed from the solved seed, a named copy's instance keeps its ties; held to the full form on 24 cases. The 10 x 10 pattern beside a free line 4.50 ms with 0 of 396 copies free; a drag frame on its seed 0.7 ms (149 ms tied); a 10 x 10 pattern with one copy fixed 11.09 ms.
- **The probe's budget** (S203 (3)): it starts no diagnosis that the last one's time says would end past its budget (0.38 ms against a 5 ms budget where it ran 84.2 ms).
- **The value-only path by piece** (S203 (4), (7)): the 8,000-segment edit 1.50 s; the deep property run found its first form wrong after a Scale (34 carried, 33 fresh), each piece's geometry now marked, `FOUND_E14` kept.
- **A large piece's count deferred** (S203 (10)): past `COUNT_LIMIT` (3e9 by `diagnosis_work`) a piece is solved without a diagnosis or left standing; the 2,000-segment free outline 57 ms where its count took 47026 ms; the status bar's sentence and its "Count them" offer; `sketch.count_freedoms` counts in a worker (`sketch.count`) in the window, at once typed or replayed.
- **Departure 43** (S203 (9)): the cap stands with its figure. Replaced by a 40,000-curve guard, the quick gate's UI test typing a Quantity of 50000 made a 15,000-copy live preview and its process reached 22 GB with ten minutes of CPU before it was stopped; Dwayne saw the window frozen. The change was never committed. No Autodesk page states a limit on a sketch pattern's Quantity (the researcher's read).
- **Each new test seen failing first.** On stubs, one at a time, each file restored by bytes from its kept copy and `git grep -n --untracked STUB -- jjcad tests tools` empty after each: A (the placing off), B (the probe checked between diagnoses only), C (the value-only path as before E14), D (a moved piece's freedoms not compared), E (every piece read as standing), F (a loader's writing not read), G (a standing piece's mark not read), H (a pattern with a named copy tied whole), I (the old cap's figure, for the reverted cap change), J (every piece diagnosed), K (the offer drawn blank, its state kept: the pixel check failing on its own line, "0 light pixels where the button stands"). Logs: `.gate/pp37-stub-*.log`.
- **Deep steps.** Property and random order after the first commit (night 20261126-174413): property 1 failed, 4 passed in 574.91s (the Scale finding above), random order seeds 189213 to 189412, 6 passed in 631.02s; property again on the fix (night 20261126-180710): 6 passed in 280.15s. The mutation step has not run: it runs once E14's lines are final, in the next session.
- **Review.** None yet: the item is not finished.
- **Hands-on.** `p25c1` step 7 is not written yet.

## Decisions recorded

- Decisions 406 to 416 verbatim (`59f5056`), with their edits: Confirm rows U136 to U141; backlog rows P94 and P95 reworded; P97 and P98 placed at Phase 3 chunk 1.

## Session-settled entries

- S203 (E14: (1) the copies placed, (2) held to the full form, (3) the probe's budget, (4) the value-only path by piece, (5) decision 400's drag, (6) `Document.check`, (7) the property run's finding, (8) a named copy ties its instance alone, (9) departure 43's cap stands, (10) the count deferred and Count Freedoms).

## Minors decided

- None: no review round yet.

## Method changes

- None.

## Goldens

- No screen or hands-on golden made, changed or promoted. `tests/golden/registry.json` remade with an empty data folder for the one new command (`69aba2a`).

## Open points

- For the planner chat: departure 43's cap and the dialog's live preview, with options (S203 (9)); the solver's own shares of decisions 349, 350 and 372 with options (S203 (4), (10)); `Document.check` at 8,000 segments 111.7 ms for decision 372 (c).
- For E14's next builder: the hands-on `p25c1` step 7; decision 349's typed step with the window; S172's stepped edit in the full gate alone (not looked at this session); the item routine.
- For Dwayne: the canvas-grab stop rule closes at the close-out's whole run (decision 415); the scheduled task jjcad-nightly, .gate/sessions and pin/pillow-12.3.0 are yours; p2c6b's six moved views wait for a whole run.
