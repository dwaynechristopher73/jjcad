# Build session PP33 report (Phase 2.5: E19 passed), 2026-11-25

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `medium` at the start: route F, as the prompt's header named it. The subagents ran as their agent files set them (the reviewer on Opus 5.5 at xhigh, the view-reader on Opus 5.5 at medium).

Usage: session claude-fable-5-2 at medium: 211 requests, peak context 596052 tokens, cached re-reads 85926192 tokens, output 189080 tokens; subagents claude-opus-5-5 at medium (2 agents): 4 requests, peak context 22160 tokens, cached re-reads 11309 tokens, output 6904 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 117 requests, peak context 257333 tokens, cached re-reads 16378582 tokens, output 90172 tokens (python tools/usage_report.py --session cec7b35a; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\cec7b35a-58b3-41ad-aca8-64c7596359a5.jsonl)

The usage line was printed before the closing gate; what follows it is not in it.

Context: 13 percent after setup and the Read first list, 40 percent before E19's hands-on step, 47 percent at its first push, 57 percent at its last gate. No summary of the context. E22 was not started: E19 had taken 45 points with its review, and an engine item begun at 57 percent would have passed the 90 percent line before its end (decisions 317 and 324).

## Setup

- WHERE YOU RUN: `C:\Users\dwayn\Documents\jjcad`, `Windows-11-10.0.26300-SP0`, origin `dwaynechristopher73/jjcad`; `tools/stream.py where`: "main checkout C:\Users\dwayn\Documents\jjcad on phase-2-5"; `git status -sb` clean, no stash. `git worktree list` also lists a detached worktree at `b1910ec` in another session's scratchpad (left as it is). The Agent tool offered `reviewer`.
- HEAD `4134989`, level with origin, `HEAD^` = `9bb1fe1`; its run 1069 (45526015738), attempt 1, green: 4234 passed (headless 3435 in 706.69 s, ui 799: shard 1 268 in 864.94 s, shard 2 268 in 650.23 s, shard 3 263 in 838.57 s).
- Install; renderer check "1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2 (hardware, win32)", 3 passed in 15.51s; quick gate (docs only): 13 passed in 13.27 s. No full gate at setup: HEAD's tree had its record (4252 tests in 1677.43 s) and its green run.

## Items

| Item | Commits | Local gates | Runs | Verdict |
|---|---|---|---|---|
| Setup: decisions 386 to 397; item E26; run 1069's counts | `6618279` | quick (docs): 13 passed in 13.02 s | 1070 (45603354357) green, 3435 passed in 729.83 s | recorded |
| E19 | `5c44707`, `7aa7855`, `130ba4c` | full: 4268 passed in 1686.69 s; full: 4274 passed in 1702.98 s; full: 4274 passed in 1704.85 s; screen: 819 passed in 1083.65 s | 1071 (45616448578) green, 3449 passed in 530.29 s; 1072 (45628268990) RED, cut at the step's limit, 3324 passed in 893.93 s; 1074 (45653489546) green, 3455 passed in 600.63 s | passed |
| Fix of run 1072 (M28) | `c436736` | quick, the whole suite: 4274 passed in 1701.96 s | 1073 (45649656898) green, 4256 passed (headless 3455 in 746.2 s, ui 801: shard 1 267 in 853.53 s, shard 2 265 in 884.47 s, shard 3 269 in 671.96 s) | fixed |
| E22 | none | none | none | not started |
| Hand-off, closing commit | the closing commit | full on its tree before the commit | read after the push, in the session's reply | the hand-off |

Gates that failed: the quick gate on the workflow fix, which runs the whole suite, 1 failed, 4273 passed in 1703.97 s (`test_every_committed_block_is_fresh`: the KB's scripts table, stale by the workflow's two new lines; regenerated and run again whole). One more full gate passed on E19's last tree before the red run was seen (4274 passed in 1702.56 s, tree `071676b`); that tree's commit was set aside unpushed so the red run's fix went out first, and the gate was run again on the tree after it.

- **E19.** An opened STEP model is a design with no file yet: its title is the STEP file's name, Save asks for a name (the dialog offers the file's own with `.jjcad` beside it) and writes a design. Its bodies are the design's base bodies, one group for the file (Confirm row U123), saved as `base/<id>.brep` with their record in the history (id, label, healed; the file's name) and read at every open, a recovery copy included; a face's and an edge's name are on the same place after a reload. File schema 13, `migrate_v12_to_v13`, the sample `tests/data/design_v12.jjcad` written by the schema 12 code before the bump. A design made by opening a STEP, DXF or SVG file takes the file's own unit when it states one JJ CAD offers, else the default unit for new designs (decision 298, Confirm row U124). Decision 394, placed here by the planner chat: a design changed while a STEP file is read is asked about again before the model replaces it. API 1.39.0. Backlog rows P61 and P63 built.
- **Measured before it was written:** OCCT's `STEPControl_Reader.FileUnits` gives the file's own length unit: `INCH` for the hand-written inch file, `millimetre`, `centimetre`, `metre`, `FOOT`, `MILE` for OCCT's own.
- **Each new test seen failing first.** On the code before the change, 11 failed, 1 passed in 10.07s (the millimetre STEP case passes as it must): the title 'bracket.step (view only)', Save's "is open for viewing only and cannot be saved", `assert 12 == 13`, the reader's unit 'MM' == 'inch', `Unit.MM is Unit.INCH`. The two window tests with `jjcad/` as it was: 2 failed in 62.66s (the title; the wait for decision 394's question timed out, the edit replaced unasked). Against a STUB: the members handed to the bodies in another order, 1 failed in 1.75s. Blanked proofs (decision 330): a saved design's bodies not drawn, `0.0 > 0.9`; its sketch not drawn, `0.0 > 0.7`; every body not drawn, `0.0 > 0.9`; the status bar's sentence drawn transparent, `0 > 300`. One pixel check passed blank as first written (a count of the grab's colours) and was replaced by a reading of the box's own face.
- **Mutation, every mutant of E19's changed core lines.** On `6618279..5c44707`: "49 mutant(s), one a line (103 line(s) give none): 37 killed, 12 survived, 0 timed out, 0 error(s), 0 not run", 8 workers, the longest run alone 103.2 s of its 600 s, 1023.5 s (17.1 min). On the review's fixes, `5c44707..7aa7855`: "33 mutant(s), one a line (25 line(s) give none): 31 killed, 2 survived, 0 timed out, 0 error(s), 0 not run", the longest run alone 4.3 s, 716.6 s (11.9 min). 82 mutants in 29.0 min, no verdict judged differently alone. Of the 14 survivors, 12 were each killed by a test (each mutant built again and the test file run against it) and 2 are annotation mutants that change nothing (S187, S188).
- **Review.** Round 1 on 6618279..5c44707: FINDINGS, 1 blocker (`Session.can_save`, `Document.view_only` and the code `file.view_only` removed in a minor version, against architecture rule 7: my S186 (4) was wrong there, and the three are back, deprecated until API 2) and 3 majors (the base bodies' BREP went through OCCT on the window's thread at every save and recovery copy; no test read the size of a DXF with no unit under another default; decision 394's sentence judged on widget text), each fixed test first in `7aa7855` (S187). Round 2 on the blocker's fix alone: PASS, no finding. Item's rounds: two.
- **What the major on the window's thread measured.** 200 base bodies, the faster of two: a recovery copy 295 ms before and 11 ms after, a save 589 ms before and 10 ms after (the bodies' bytes are kept as read and written again). The open of that design takes 1.68 s on the window's thread and is not judged: for the planner chat.
- **Deep steps.** Mutation as above (the item changes `jjcad/core`). The importer fuzz, because two importers changed: 173 passed in 120.91s. Property, because the file format changed: 1 failed, 3 passed in 9.82s; the failure is queue row Q22's own 16 steps, replayed from the example database (the sketch's Offset, item E26's by decision 393), so that test explored nothing new; queue row Q23, which the step wrote, is answered by the same decision. The random-order step did not run: no shared fixture changed.
- **Hands-on.** `p25c1` step 12 by real input: PASS, 12 checks ok, five new views (`step_12_opened`, `step_12_sketched`, `step_12_saved`, `step_12_new`, `step_12_reopened`), each read at full size by the view-reader against its words and promoted. Its first two runs were stopped by the input guard, which refused a click at the screen's bottom edge: the script's own fault (the line's ends given in the sketch's millimetres round the wrong origin); nothing was clicked outside JJ CAD (S186 (8)). A third run's views were read and three lacked panels their words did not name (a region view holds the widgets its words name): the words were completed and the step run a fourth time, the run the goldens are from.
- **Run 1072, red.** The hosted headless step was cut at its 15-minute limit with no test failed: "The action 'Run the headless tests' has timed out after 15 minutes", pytest interrupted at 3324 passed of 3455 collected in 893.93 s. The green runs before it took 706.69 s, 883.41 s and 862.27 s of the 900 s: the step had outgrown its limit, as the ui step did in run 774. Fix `c436736`: 30 minutes (M28), its own commit naming the run, pushed before the unpushed E19 commit; its run 1073 green with the ui job.

## Decisions recorded

- Decisions 386 to 397 verbatim (`6618279`): the conversion to a Linux build at Phase 2.5's merge (386 to 392, 396, 397; 395 withdrawn), nothing of it built and no word of CLAUDE.md, the charter or the invariants changed; decision 393's item E26 added to `docs/progress/items.json` and the SPEC, queue row Q22 answered; decision 394 built in E19.

## Session-settled entries

- S186 (E19 as built), S187 (the deep steps and the review's round 1), S188 (round 2 and the mutation step on the fix).

## Minors decided

- Round 1's 12 notes: ten taken, two answered (S187). Round 2's five: two taken, three answered (S188).

## Method changes

- M28 (`c436736`): the hosted headless step's limit is 30 minutes, where 15 cut run 1072 off at 96 per cent with no test failed; the risk and its guard are in the entry.

## Goldens

- `tests/golden/registry.json` remade twice with an empty data folder, on purpose: the API version 1.39.0 and three descriptions (`5c44707`); the code `file.view_only` back, deprecated (`7aa7855`).
- Five new hands-on goldens, `p25c1.step_12_*`, each a new view of item E19's step, nothing replaced. `p2c6b` step 18's four views and step 29's two are moved and not promoted (a whole run of p2c6b, at the next `--all`).

## Open points

- For Dwayne: the canvas-grab stop rule's hover fault has its cause and fix (S182, `c266189`): yours to close.
- For the planner chat: opening a saved design with a large base model reads and names its bodies on the window's thread (1.68 s for 200 bodies; File > Open of a `.jjcad` is not a job).
- For the planner chat: a `.jjcad`'s base members are parsed by OCCT in the app's process with no check of the geometry (with E15's import hardening).
- For the planner chat: the hosted headless job takes 12 to 15 minutes against a limit now 30 (M28); E19 took 45 points of context, one item passed this session, its mutants 29.0 min.
- For the planner chat: the deep property step stops at Q22's example until E26 is built.
- For Dwayne: the scheduled task `jjcad-nightly` is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.

## Hand-off

- STATUS.md's PP33 section, its runs line and Next step, `docs/progress/handoff.md`, the next prompt by `tools/make_prompt.py` (session PP34, route F: E22, E26; 1155 words, 20 claims, 0 FAIL), the full gate on the closing tree, this report also at `docs/progress/reports/session-pp33-report.md`; the closing commit's run is read after the push, in the session's reply.
