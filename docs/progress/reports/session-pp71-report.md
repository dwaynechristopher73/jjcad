# Build session PP71 report (Phase 2.5: E15 rebuilt to decision 615, stuck under decision 540 again, in progress, not passed), 2026-12-13

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `high` at the session's start; route F, as the prompt named (decisions 318 and 615 (d)).

Usage: session claude-fable-5-2 at high: 237 requests, peak context 700753 tokens, cached re-reads 112305875 tokens, new input 655626 tokens, output 342349 tokens; subagents claude-opus-5-5 at xhigh (2 agents): 95 requests, peak context 298785 tokens, cached re-reads 13223054 tokens, new input 505289 tokens, output 157586 tokens (python tools/usage_report.py --session 6cd1981f; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\6cd1981f-be3d-499d-807d-5eee38ef6b94.jsonl; `--session PP71` finds no transcript of that name)

**E15 is not passed: it is stuck under decision 540 again** (a blocker whose fix fails its further round). The session rebuilt both readers to decision 615 (c) and (e), and that closed what round 2 found: Mr. Hamilton passes the fixes of his three FAILs (S343's rows 3, 4 and 5) and clears his FLAG (row 11), and the reviewer finds its rows 6 to 10 closed. The round on the rebuild then found new faults: Mr. Hamilton three new FAILs and three FLAGs, the reviewer three blockers and one major. None is fixed here; the session stops at the item's last commit, `a8a2523` (decision 540). Mr. Hamilton's FAILs stand and are not planned past (invariant 11).

**One question is Dwayne's and the planner chat's before any pass** (S344 (7), S345 (4); decision 331, a test and the SPEC apart). The SPEC's test says a 10,000-character text drawn glyph by glyph "inserts whole". The reader now reads it whole in 2.1 s. The Insert SVG command then spends its time in the sketch's region split, not in the reader. `sketch.insert_svg`, headless, on Dwayne's PC:

| Text drawn glyph by glyph | Pieces | The command's time |
|---|---|---|
| 100 characters | about 2,900 | 1.29 s |
| 300 characters | about 8,700 | 4.96 s |
| 700 characters (the cap before this item) | about 20,000 | 18.91 s |
| 10,000 characters | 279,649 | not run to its end; about 20 minutes by that curve |

So a text the reader now lets through stalls the window, where the cap before refused it in a sentence. The reviewer adds that a file's size can be padded at no cost, which raises its most. The test is written at the reader; no test inserts the text.

## What was built

- **The DXF reader** (`jjcad/core/sketch/dxf.py`) explodes a block reference by its own walk. It copies an entity only when it is of a kind it draws, bare of all but its geometry; dimensions, proxies, meshes, hatches, references and attributes are counted where they stand and never copied. The count before the read sums the walk's own costs, and the walk refuses by itself should it spend more.
- **The SVG reader** (`svg.py`) marks every element it reaches, once, at any depth. A path's data, a polyline's points and a transform are parsed once for an element; a `switch` counts each child it tests; whether a `use` refers to what holds it is two comparisons at any depth; elements reached again have their own most (100,000).
- **The most** (`imported.py`) is judged against the file's size: 20,000 pieces again, or a piece for each byte where that is more, never past 500,000.
- **Found in the session's own reading and fixed, each with a test:** a block summed once for each spelling of its name (ezdxf finds a block whatever the case); two patterns that cost the square of an attribute's length with no `use` at all ("_LENGTH on 20000 digits and a bang: 7.498 s", "parse_transform of 'matrix(' x 20000: 5.336 s" before; under 10 ms for 100,000 of either after); the walk's own depth refusal naming "The file" instead of the file.
- **A labelled change of behaviour** (S344 (2)): an entity of a type ezdxf does not know, inside a block, is no longer drawn from its proxy graphic; it is skipped and counted, as it always was in model space.

Each new test of `tests/unit/sketch/test_import_work_counted.py` was run alone against `c6ab3b7`'s three reader files under a 25 s limit and failed there (`.gate/pp71-failfirst-new.log`, `-new2.log`, `-new3.log`): twelve ran "past the limit: stopped after 25 s, neither read nor refused", the rest failed on their own assertions (`9f12e15`'s message lists each).

## Commits and gates

| Commit | What | Local gate |
|---|---|---|
| `f282e86` | setup: decision 615 and its edits, run 1340's counts | quick (docs): 13 passed in 14.42 s |
| `9f12e15` | E15: the work counted as it is done; S344 | quick: 2869 passed in 314.35 s |
| `b547668` | E15: fix run 1342 | quick: 2830 passed in 305.19 s |
| `a8a2523` | E15: the mutation step on the rebuild | quick: 2862 passed in 306.21 s |
| `a8a2523` | its tree's full gate (`5683709`) | full: 5663 passed in 1607.24 s |

The setup gate chose the quick level ("setup: the quick gate is enough (item M-R24)": 13 passed in 14.84 s) and the renderer check printed "benchmark: 1,002,528 triangles on NVIDIA GeForce RTX 3060 Ti/PCIe/SSE2". Each record is in `.gate/records`. The full gate left the real pointer where it was ("the real pointer at (-748, 720) before and (-748, 720) after").

A first full gate stopped in phase one: 4 failed, 38 passed, the four UI tests of S333 (`test_sketch_chunk3_parameters.py`'s two, `test_sketch_chunk3_value_box.py`'s keyboard test, `test_sketch_chunk4_text.py`'s height test), each with the trace line "Windows' foreground window 'Claude' of another process" (`.gate/trace/20261213-170503.log`); the front holder had started after phase one's UI tests. The gate printed four FOUND LATE lines for them and `python tools/gate_tier.py E15` lists them ("item-end failures in a reached UI test the tier left: 4 traced"). They are not E15's: the rerun, its one holder started as the first UI run began, passed all four.

## Actions runs

- Run 1341 (49145487961) on `f282e86`: attempt 1, green, 4746 passed in 1592.98 s.
- Run 1342 (49154809007) on `9f12e15`: attempt 1, red, 1 failed, 4773 passed in 1992.04 s (`test_a_dxf_built_on_what_the_read_never_copies_is_read_within_a_second[row 1: a hatch edged by a spline of 5,000 points in a block doubled fourteen times]`, "AssertionError: the read took 1.21 s"). Cause and fix in STATUS.md's Runs list: the walk worked out each reference's block and transform again at every visit.
- Run 1343 (49166095024) on `b547668`: attempt 1, green, 5640 passed (headless 4775 in 1291.62 s, ui 865: shard 1 287 in 575.92 s, shard 2 288 in 784.82 s, shard 3 290 in 854.18 s).
- Run 1344 (49166903221) on `a8a2523`: attempt 1, green, 4780 passed in 2026.93 s.

Each count is `python tools/run_count.py <id>`'s. Setup read run 1340 (49126649767) on `0c15d93`: attempt 1, green, 5611 passed (headless 4746 in 1828.98 s, ui 865: shard 1 287 in 742.25 s, shard 2 288 in 832.62 s, shard 3 290 in 686.57 s).

## E15's checks this session

- **Deep steps.** Mutation, in parts inside the 40-minute limit (one run of the whole passed it: "time_limit: past the limit: stopped after 2400.1 s", no report): `python tools/mutate_lines.py --base c6ab3b7 --item E15-f --budget 1900 --files jjcad/core/sketch/imported.py jjcad/core/sketch/svg.py`: 81 mutants, 69 killed, 12 survived, 0 not run, 1181.3 s; `--item E15-g --files jjcad/core/sketch/dxf.py`: 137 mutants, 107 killed, 30 survived, 0 not run, 1249.4 s; `--base 9f12e15 --item E15-h` (the two later commits' lines): 21 mutants, 21 killed, 1456.2 s. The 42 survivors: 26 ended by a test, 10 by the line going, 6 by a reason; each was rebuilt on the fix and run against the import tests (`.gate/pp71-survivors.log`), and its end is at the foot of `.gate/review/E15-f-mutants.md` and `E15-g-mutants.md`. `python tools/nightly.py --only fuzz,property`: "property, the deep profile: 6 passed in 170.99s", "importer fuzz, 3 test file(s): 174 passed in 141.46s", "0 defect(s)" (`.gate/pp71-deep.log`). The random step did not run: no shared test fixture changed.
- **The checks ran as the sequential trial** (the session ran at high; `item_check.py record` takes a round only at xhigh, decisions 601 and 615 (d)): the reviewer on the rebuild (`c6ab3b7..a8a2523`, `.gate/review/E15-fix4.diff`), then Mr. Hamilton on the item with the reviewer's findings before him; both Opus 5.5 at xhigh. Each report is kept word for word: `.gate/review/E15-round3-reviewer.md`, `.gate/review/E15-round3-hamilton.md`. The commit guard's range report: "no commit since c6ab3b7 changes an existing test's assertions with product code unsaid".
- **The reviewer: FINDINGS, 3 blockers, 1 major** ("VERDICT: FINDINGS (3 blocker, 1 major)"). (1) The SPEC's "inserts whole" and the item's "cannot stall" are not met past the reader, and padding a file's size raises its most; hold the pass for the planner chat's answer. (2) A rational spline is approximated again at every copy, work the count does not see. (3) Only the pieces have a ceiling. (4, major) The timing tests take the faster of a read at pytest's depth and a read on a fresh thread, a condition the product never runs in.
- **Mr. Hamilton: FAIL** ("Overall: FAIL"). PASS on the fixes of S343's rows 3, 4 and 5; row 11's FLAG cleared. Three new FAILs: a closed fit-point spline's dense n by n system (`splines.py:51, 58`; no reference needed; found by reading and arithmetic, not run); the rational spline, with its root cause (a tolerance below what a double holds for a large curve); the skipped counter copied for every model-space entity, with its unbounded sentence and an unclipped root-size error. Three FLAGs: the hold on S344 (7); the fresh-thread timing; the missing ceilings.
- **Counts for decision 613 (a):** no lens finding is answered as not a defect (0).
- **Measured after the round** (the session's scratch script, its output): "glyph text: bytes 716002 pieces again 278866 elements again 19944 characters again 277791"; "rational quarter circle radius 1e+09 x 20: 0.089 s", "radius 10 x 200: 0.037 s".
- **The script steps:** `p25c1` step 8 was not run again: a small file's refusal sentence is unchanged ("would draw more than 20,000 pieces"), and the item does not pass.

## A read's time and the depth of its caller's stack

One timing test read 1.27 s in pytest and 0.2 s in a script with no change in the work. A depth sweep showed the cause: "depth 50: on the caller's stack 1.033 s; on a thread of its own 0.196 s", "depth 74: on the caller's stack 0.209 s; on a thread of its own 0.193 s" (CPython 3.12 keeps frames in 16 KB chunks, and a hot call that crosses a chunk's end pays for a new chunk each time). The timing tests of the two import files take one of their two reads on a thread of its own; both lenses say that is a condition the product never runs in (S345 (6)), and the fix is the next session's.

## Settled entries and method changes

- S344: what was built and why, the figures chosen, the labelled change, the open point (7), the stack depth (8). S345: the round on the rebuild, each row with its fix text, the notes, and the session's view for the next.
- No method change.

## Minors decided

- The reviewer's notes of this round are the next session's with its rows (S345); none taken here.

## For the planner chat

- Decision 540 (b): E15's route and level for the next session (decision 615 (d) left xhigh open "if a third round fails"; this was the third round).
- S344 (7), S345 (4): the answer on "inserts whole" against the Insert's own time, before any pass. Mr. Hamilton's alternatives: the large read and insert in a worker (rule 12), or the ceiling set from the insert's own time.
- S345 (1) to (3) are costs with no reference at all, in code older than E15 (N12's closed splines, chunk 6's rational approximation, E20's rollback); the item line takes them in.
- S344 (8): whether a reader runs on a thread or worker of its own; an entry for the KB at the close-out.
- The mutation step on a large change passes 40 minutes in one run and writes no report when it is stopped; in parts by `--files` it ran whole (decisions 363 and 385: the figures above).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 19 (19, 0) | 2308847 | 115302 | 6901 | 16 % |
| E15: build | 310 (215, 95) | 121129440 | 1037006 | 491852 | 69 % |
| the hand-off | 3 (3, 0) | 2090642 | 8607 | 1182 | 70 % |
| all stages | 332 (237, 95) | 125528929 | 1160915 | 499935 | |

Read up to the request of 2026-12-13 23:09Z (python tools/usage_report.py --session 6cd1981f --stages --name PP71). Weekly allowance by `get_usage`: 70 percent of all models and 63 of Fable at the start, 78 and 70 at the last reading before the checks.

## Hand-off

The closing commit carries STATUS.md's hand-off section and Next step, `docs/progress/handoff.md`, S345, the next prompt (`python tools/make_prompt.py` on the pushed, green HEAD `a8a2523`; `lint_prompt.py`: "21 claims checked, 0 FAIL") and this report; its full gate ran on that tree before the commit. E15 is in progress: no `items.py pass` was run.
