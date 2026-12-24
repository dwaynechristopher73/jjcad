# Build session PP80 report (Phase 2.5: E29 passed), 2026-12-24

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-opus-5-6` at effort `xhigh` at the session's start. The prompt's header names route B's `claude-opus-5-5`; decision 642 settles the difference.

Usage: session claude-opus-5-6 at xhigh: 187 requests, peak context 878939 tokens, cached re-reads 115131945 tokens, new input 835033 tokens, output 271890 tokens; subagents claude-opus-5-6 at xhigh (4 agents): 83 requests, peak context 442160 tokens, cached re-reads 17526744 tokens, new input 1461226 tokens, output 205141 tokens (python tools/usage_report.py --session e9d7710c; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\e9d7710c-a315-4560-a1dc-832b95c2fdd0.jsonl)

**E29, damaged design files and three older faults, is passed at `6bb26d3`.** Opening a design whose spline or arc is damaged is refused in words, the open design and its unsaved work kept; the Scale (Q30), the wound arc and the endless STEP read are done with. E8d is next: the context line left no room for it (86 percent at E29's last gate).

## What was done

- **Setup** (`e791e8b`): decisions 643 and 644 recorded with their edits; Q30 and Q31 answered; run 1409's counts.
- **The five parts** (`49e31f3`, S359): one rule for a spline's knots, multiplicities, control points and fit points, asked before anything is built and before PlaneGCS is handed a curve; an arc of more than 1,000 turns refused and one JJ CAD wound itself opened as the arc its ends leave; a Scale or a Rotate that drops an offset link puts back what the link had taken along; the STEP read's cause shown to be OCCT's, the worker's limit its end.
- **The check's first round** (`2a29a8d`, S360): a sound curve of JJ CAD's own was still refused (a drawing's spline on even knots with repeated end points); it is clamped by its knots now. A point held on a closed spline is given that curve run through twice, so it crosses the seam inside PlaneGCS's arrays.
- **The second round, the deep steps and the mutation step** (`6bb26d3`, S361): the seam's last guard; a control point of `nan` no longer reaches OCCT, where it ended the process.

Found on the way and cured, older than the item: a point dragged over a closed spline's seam left the curve in 2,753 of 5,760 moves, by up to 2.26 mm, the solve calling itself ok (`.gate/pp80/out-seam-before.txt`); the snap tables of one slanted line of 30 m took 4.3 s at every commit.

## Hands-on

`p25c1` step 20 by real input on the code of `49e31f3`: a Box unsaved, File > Open of the damaged design: the box "Cannot open file" names Sketch1 and S1; the Box, its star and its undo step are kept. Five checks ok; both views read at full size, PASS, and promoted (`p25c1.step_20_refused`, `p25c1.step_20_kept`, new). The commits after it change nothing the step shows; it was not run again on them.

## The deep steps

| Step | Result | On |
|---|---|---|
| property | 6 passed in 163.47 s | `2a29a8d` (night 20261224-093357) |
| random order, seeds 194813 to 195012 | 7 passed in 405.88 s | the same |
| fuzz | 1 failed, 203 passed in 1893.14 s: a drawing with `nan` ended the reader (this item's own `clamp`); fixed, the DXF part again on its seed 783310293: 12 passed, 9,232 files, none a fault | the same; the fix in `6bb26d3` |
| mutation | 158 mutants, 145 killed, 12 that change nothing (a line each in `.gate/review/E29-mutants.md`), 1 gone with its line | the code of `6bb26d3` |

The property and random steps were not run again on `6bb26d3`, whose changes since are the seam's last guard, the `nan` guard, the names of points and the tests.

## The item check

| Round | Run | Reviewer | Mr. Hamilton | Tokens in, out |
|---|---|---|---|---|
| 1 on `49e31f3` | wf_4f474e1f-649 | 1 blocker, 2 majors, 1 minor, 5 notes | 1 FAIL (the same fault as the blocker), 3 FLAGs, 2 notes | 12,199,462, 108,043 |
| 2 on `2a29a8d` | wf_29868394-678 | no blocker, 1 major, 3 minors, notes | no FAIL, 6 FLAGs; round 1's rows closed | 6,788,508, 97,098 |

`tools/base_judge.py status E29`: "tools/gate_tree_readers.txt: ordinary additions, run in the item's own version". Round 1's major on a slot's caps is answered by measurement, no defect (S360 (2), S361 (5)); every other row is fixed, or named below. Tests changed with product code, named in the commits: `test_save_holds_everything.py` (a spline's numbers changed together), the seam's start test, the spline tools' test.

## Commits and gates

| Commit | Local gate |
|---|---|
| `e791e8b` setup | quick (docs): 13 passed in 15.19 s |
| `49e31f3` E29 | full: 6054 passed in 2141.07 s; a first full gate, stopped after 3 headless failures the item had caused (a list, the registry's golden, one test's changes), all fixed in the commit |
| `2a29a8d` E29, round 1's fixes | quick: 4598 passed in 1970.68 s; a first quick gate, stopped at a failure (two asks the deep fuzz had kept), fixed in the commit |
| `6bb26d3` E29, round 2's fixes | full: 6086 passed in 2123.52 s |
| the closing commit | full: its record is `.gate/records`' for its tree; a first run of it was cut off by a power outage on the PC, its headless part green, and run again whole |

## Actions runs

| Run | On | Result |
|---|---|---|
| 1409 (51421579780) | `592d67c` | attempt 1, green, 5923 passed |
| 1410 (51578478139) | `e791e8b` | attempt 1, green, 5025 passed in 1936.98 s, ui skipped |
| 1411 (51591713083) | `49e31f3` | attempt 1, green, 5138 passed in 1475.28 s, ui skipped |
| 1412 (51605703328) | `2a29a8d` | attempt 1, green, 5149 passed in 1313.24 s, ui skipped |
| 1413 (51622216741) | `6bb26d3` | attempt 1, green, 5170 passed in 1795.31 s, ui skipped |

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 14 (14, 0) | 2267485 | 212364 | 12880 | 26 % |
| E29: build | 108 (108, 0) | 60142750 | 469780 | 169378 | 73 % |
| E29: item-check round 1 (wf_4f474e1f-649) | 49 (0, 49) | 11376070 | 823392 | 108043 | - |
| E29: after round 1 (fixes) | 28 (28, 0) | 21560402 | 68689 | 39574 | 79 % |
| E29: item-check round 2 (wf_29868394-678) | 34 (0, 34) | 6150674 | 637834 | 97098 | - |
| E29: after round 2 (fixes) | 27 (27, 0) | 22456196 | 68428 | 39136 | 86 % |
| the hand-off | 8 (8, 0) | 6950543 | 13510 | 9115 | 88 % |
| all stages | 268 (185, 83) | 130904120 | 2293997 | 475224 | |

## Settled entries and method changes

S359, S360 and S361. No method change logged. The mutation step ran by the session's own wrapper round the tool, as PP78's and PP79's (`.gate/pp80_mutate_go.py`).

## Minors decided

Round 1: the seam test's second case, the unseated middle and the solver kept for a Midpoint taken; the code on a number that is not whole stays (the raise sites' count asks for it). Round 2: the three minors and the notes taken.

## For the planner chat

- The Break tool counts no crossing that falls on a closed spline's seam itself (`geometry2d.py`, older; S361 (3)).
- A slot with no width dimension changes its width as it is dragged past its other end, by up to 2.121 mm of 5 in one long move (older; S361 (5)).
- A point held on a curve lags the cursor, 12.5 mm at most on an 80 mm spline (older; S360 (5)); one held on an open spline can run on past its end, along the last span carried on (S360 (7)).
- The snap tables' crossing search takes 2.1 s at 3,000 long parallel lines (older; S361 (7)).
- The prompt made for PP81 holds no MERGE block, as decision 643 (f) asks.
- The power outage of 2026-12-24 came after E29's last push and before the closing commit. Checked after it: the hand-off's files whole, every object of the repository read (`git fsck --full`), the packages and the renderer. Git's speed-up cache of the history (`.git/objects/info/commit-graphs`, its files of 2026-12-05 and 2026-12-13) names three old objects no branch holds: older than the outage, harmless, left as they are.
- For Dwayne, standing: mutmut 3.x's leftovers in the venv; PyMsgBox's, PyScreeze's and pytweening's licence files; the worktree record at `b1910ec`; the hands-on candidates pending.
