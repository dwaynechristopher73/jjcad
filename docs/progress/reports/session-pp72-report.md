# Build session PP72 report (Phase 2.5: E15 passed on route F at xhigh, decision 616), 2026-12-14

Model and effort as read: `mcp__ccd_session_mgmt__get_session` on `self` read `claude-fable-5-2` at effort `high` at the session's start, where the prompt's header and decision 616 name xhigh; Dwayne was told before the first item, the app raised the session on the prompt's word, and `get_session` read `xhigh` before any work on the item (route F).

Usage: session claude-fable-5-2 at high: 53 requests, peak context 397265 tokens, cached re-reads 12242433 tokens, new input 353879 tokens, output 101523 tokens; session claude-fable-5-2 at xhigh: 223 requests, peak context 835725 tokens, cached re-reads 139857969 tokens, new input 438906 tokens, output 306838 tokens; subagents claude-opus-5-5 at xhigh (4 agents): 167 requests, peak context 270232 tokens, cached re-reads 24248086 tokens, new input 867102 tokens, output 240934 tokens (python tools/usage_report.py --session 5c016b11; transcript C:\Users\dwayn\.claude\projects\C--Users-dwayn-Documents-jjcad\5c016b11-c239-46a9-b7d0-255d20c3c35c.jsonl)

**E15 is passed.** `python tools/items.py pass E15` printed "E15 passed: 5e0bc18, aea5629, 3bb68bc, 80030b2, 0740b76, 4fb7b65, ae6e00d, 571249e, e8b8759, 61bf30a; full 5691 passed in 1627.44 s". Decision 616 (a) asked for a round in which Mr. Hamilton finds no FAIL: item-check's last round (run wf_0ed051cc-923) is the reviewer PASS and Mr. Hamilton "overall FLAG", no FAIL.

**What the session found that nobody had asked for**, each measured before it was fixed:

| Found | Before | After |
|---|---|---|
| A read's time turned on the file's own nesting, not only on its caller's depth (spike6.py) | 16,384 lines of an SVG: 115 ms, or 392 ms inside six more groups | the same from every depth and nesting, within 1.07 times |
| In model space an entity of a type ezdxf does not know was counted as damaged, with a traceback each (spike3.py) | 50,000 of them: the walk 8.8 s, 49 MB written | counted by name; the walk 48 ms |
| OCCT's approximation of a rational curve with extreme weights is not the curve (spike7.out) | weight 1e12: a curve 2.37e+07 off; 1e30: a straight line, error 0 | refused for its spline alone |
| The walk's handler took the whole file's refusal for a degenerate entity | 2,910 of 3,000 splines skipped one by one in 2.4 s | the file refused in one sentence |

## What was built

- **The three mosts fixed (decision 616 (b)), `5e0bc18`.** 20,000 pieces, 100,000 elements, 500,000 characters, whatever the file's size; a padded file gains nothing.
- **S345 (1), `aea5629`.** `splines.periodic_tangent` in a time that grows with the points: a closed fit spline of 20,000 points read in 181.1 ms (7.14 s before).
- **S345 (2), `3bb68bc`.** A tolerance the curve's size can reach (`REACH_ULPS` 16) and one approximation for a block's rational spline, each place costing the curve it copies: 400 quarter circles of radius 1e9 in 153.3 ms (1663.7 ms and 67 mm off before).
- **S345 (3), `80030b2`.** An entity's skips its own; unknown kinds by name; the sentence names eight of a file's own kinds and tells the rest together; a read writes twenty lines to the log.
- **S345 (6), `0740b76`.** Each reader on a thread of its own and both walks following nesting from a list; each reader timed at its most.
- **Round 1's FAIL, `ae6e00d`.** Insert DXF's layers counted once and looked up in a set: 20,000 layers 1.33 s and 9.48 s before, 1.1 to 22.6 ms after.
- **Round 1's FLAG, `571249e`, and round 2's FLAGs, `61bf30a`.** Weights more than a million times apart, or no number, refused; what an approximation makes past eight points for each of its curve's own counted against the most.

Labelled consequences, each in S346: a block's rational spline costs each place the points of the curve it copies (about 480 places of one read where about 1,400 were); the note's error at a scaled place grows with the place's stretch; a model-space entity of an unknown type reads "N NAME entities" where it read "N damaged entities"; a model-space drawing whose rational splines add 20,000 points past eight times their own is refused.

## Commits and gates

| Commit | Local gate |
|---|---|
| `2802240` setup: decision 616 | quick (docs): 13 passed in 14.76 s |
| `5e0bc18` | quick: 2898 passed in 343.94 s |
| `aea5629` | quick: 3366 passed in 374.65 s |
| `3bb68bc` | quick: 2880 passed in 344.55 s |
| `80030b2` | quick: 2912 passed in 347.04 s |
| `0740b76` | quick: 1739 passed in 213.22 s |
| `4fb7b65` | quick: 2898 passed in 358.22 s; full: 5684 passed in 1626.57 s |
| `ae6e00d` | quick: 2921 passed in 361.44 s |
| `571249e` | quick: 2911 passed in 364.19 s; full: FAILED, 1 failed, 4310 passed in 281.77 s |
| `e8b8759` | quick: 721 passed in 148.86 s; full: 5689 passed in 1633.85 s |
| `61bf30a` | quick: 2926 passed in 365.7 s; full: 5691 passed in 1627.44 s |

The final tree's record: `.gate/pp72-full4.log`, "full: 5691 passed in 1627.44 s; record written: .gate\records\7efc1e7011597dd1e6b965bc81fe021c39bc0d32.json"; `git rev-parse 61bf30a^{tree}` prints 7efc1e7011597dd1e6b965bc81fe021c39bc0d32. Two quick gates stopped in phase one and were fixed before their commit: the timing table's row for a renamed test (`5e0bc18`) and the catalogue's scan reading a call named said as a code (`80030b2`). A FOUND LATE fault, the session's own: `571249e`'s new raise site with no code, found by the full gate and by run 1354, recorded with `python tools/gate_tier.py failed`.

## Actions runs

Read with `gh run list --workflow tests.yml --limit 11 --json number,databaseId,conclusion,headSha,attempt` and `python tools/run_count.py 49311641298` and so for each id:

| Run | Commit | Result |
|---|---|---|
| 1346 (49249711100) | `2802240` | attempt 1, green, 4780 passed in 1897.86 s |
| 1347 (49253687985) | `5e0bc18` | attempt 1, green, 4780 passed in 1983.82 s |
| 1348 (49255608956) | `aea5629` | attempt 1, green, 4783 passed in 1964.72 s |
| 1349 (49257877191) | `3bb68bc` | attempt 1, green, 4789 passed in 1940.61 s |
| 1350 (49262223773) | `80030b2` | attempt 1, green, 4794 passed in 1972.21 s |
| 1351 (49265139894) | `0740b76` | attempt 1, green, 4798 passed in 2005.4 s |
| 1352 (49276042800) | `4fb7b65` | attempt 1, green, 4801 passed in 2036.78 s |
| 1353 (49290325702) | `ae6e00d` | attempt 1, green, 4803 passed in 1904.49 s |
| 1354 (49292197432) | `571249e` | attempt 1, red: 4805 passed in 2077.55 s; 1 failed |
| 1355 (49300990382) | `e8b8759` | attempt 1, green, 5671 passed (headless 4806 in 1355.45 s, ui 865: shard 1 287 in 810.53 s, shard 2 288 in 680.36 s, shard 3 290 in 645.12 s) |
| 1356 (49311641298) | `61bf30a` | attempt 1, green, 4808 passed in 1353.78 s |

Run 1354's cause, from `gh run view 49292197432 --log-failed`: "FAILED tests/unit/test_errors.py::test_the_raise_sites_with_only_a_general_code_or_none_are_counted_and_may_only_fall - AssertionError: 97 raise sites raise a built-in exception with no code and 96 are recorded". Its fix is `e8b8759`, its own commit, subject "fix run 1354". No rerun.

## E15's checks this session

- **Fail first.** Each new test was seen failing on the code before its commit (`.gate/pp72-failfirst-1.log` to `-8.log`; each commit's message quotes what it failed on); four tests that guard a rewrite were seen failing with a `STUB` line and the file restored (`git grep -n --untracked STUB -- jjcad tests tools` prints nothing).
- **Mutation**, in parts under the 40-minute limit (`python tools/mutate_lines.py --base 2802240 --budget 1000000 --files jjcad/core/sketch/svg.py`, and so for each part and its base): E15-h 60 mutants, 56 killed, 3 survived, 1 error; E15-i 35 mutants, 27 killed, 8 survived; E15-j 69 mutants, 61 killed, 8 survived; E15-k 5 mutants, 4 killed, 1 survived; E15-l 24 mutants, 23 killed, 1 survived; E15-m 1 mutant, 1 killed. Together 194 mutants, 172 killed, 21 survived, 1 that does not compile, 0 not run. The survivors' ends are in `.gate/review/E15-mutants.md`: 13 a test, 3 the line going, 5 a reason.
- **Fuzz and property** (`python tools/nightly.py --only fuzz,property`, `.gate/pp72-deep.log`): "property, the deep profile: 6 passed in 229.17s", "importer fuzz, 3 test file(s): 174 passed in 144.52s", 0 defects; the fuzz again on the final readers (`.gate/pp72-deep2.log`): "174 passed in 154.56s", 0 defects.
- **Item-check, run wf_77b21ab3-c44** (`python tools/item_check.py record E15 --run wf_77b21ab3-c44 --session-effort xhigh`): "reviewer: returned, overall PASS", "hamilton: returned, overall FAIL"; tokens in 13436032, out 142761. Mr. Hamilton: PASS on his three FAILs of S345, his FLAGs cleared, one new FAIL (Insert DXF's layers) and one FLAG (the weights). Both fixed, test first.
- **Item-check, run wf_0ed051cc-923**, on the fix: "reviewer: returned, overall PASS", "hamilton: returned, overall FLAG"; tokens in 11679156, out 98173. Mr. Hamilton: PASS on both fixes, three FLAGs, each confirmed real and fixed in `61bf30a`. Both lenses ran at xhigh, the level their agent files set. Findings of his the reviewer did not raise: 1 FAIL and 4 FLAGs across the two rounds, all five confirmed real and fixed.
- **The record's carried FAILs** resolved with `python tools/item_check.py resolve E15 1 --fixed 9f12e15`, and so for each row: rows 1 to 5 by `9f12e15` (passed by him in S345's round), row 6 by `ae6e00d` (passed by him in run wf_0ed051cc-923); the tool then printed "items.py pass: the record lets the item pass".
- **The reviewer's notes**, decided in S346 (9): the at-the-most test's slowest kind, the SVG skip line's length, `Told.close` on a refused read, the model-space approximations and the slowest sample's print were taken as changes; the refusal's wording where two causes share the most, the weights' bound at a million times, the two allowances' own counts and the mutation tool's reach are answered there.
- **The script steps:** `p25c1` step 8 was not run again by real input. The refusal's sentence for a small file is unchanged and the Insert dialogs' own UI tests ran in each full gate; the close-out runs the whole script (decision 181). This is the one step of the item routine left to another session, and both lenses name it.
- **Deep steps not run:** random (no shared test fixture changed).

## Settled entries and method changes

- S346: what was built and why, row by row, the measured figures, the labelled consequences, the two rounds, the notes decided and the points for the planner chat.
- No method change.

## Minors decided

- The two rounds' notes are each taken or answered in S346 (9); none is left for a later session.

## For the planner chat

- The quick gate's tier did not reach `tests/unit/test_errors.py`'s count of raise sites for a change under `jjcad/kernel`, so run 1354 went red on a fault a full gate found (decision 549's guard).
- Until E28 raises the ceiling, a drawing with more than about 480 places of a block that holds a rational arc, or whose model-space rational splines add 20,000 points past eight times their own, is refused in one sentence.
- `kernel/bspline2d.bezier_spans` (Export SVG) asks the same approximation without the reach floor; the KB's A26 quotes the closed spline's old solve; the mutation tool covers `jjcad/core` and `jjcad/solver` only.
- The upstream digest's local run (decision 573 (b)): `python tools/upstream_digest.py` wrote 165 lines to `.gate/pp72-digest.md`, without a token (the push gate refuses `gh auth token` to a build session, decision 576 (c)), so its lessons section may be cut short by GitHub's limit. Pins with a newer release: cadquery-ocp 7.8.1.1.post1 to 8.0.1.1.0; PySide6 6.12.0 to 6.12.1; numpy 2.5.4 to 2.5.5; fonttools 4.67.0 to 4.69.1; pytest-xdist 3.8.0 to 3.9.0; ruff 0.17.3 to 0.17.7; import-linter 2.15 to 2.17; grimp 3.18 to 3.21; click 8.5.0 to 8.5.1; markdown-it-py 4.2.0 to 4.3.0; nodeenv 1.11.0 to 1.12.0; hypothesis 6.170.14 to 6.173.3; mutmut 2.5.1 to 3.10.0; parso 0.8.7 to 0.8.8; winrt-runtime 3.2.1 to 4.2.1; winrt-Windows.Media.Ocr 3.2.1 to 4!10.0.28000.3231; winrt-Windows.Graphics.Imaging 3.2.1 to 4!10.0.28000.3231; winrt-Windows.Storage.Streams 3.2.1 to 4!10.0.28000.3231; winrt-Windows.Foundation 3.2.1 to 4!10.0.28000.3231; winrt-Windows.Foundation.Collections 3.2.1 to 4!10.0.28000.3231; winrt-Windows.Globalization 3.2.1 to 4!10.0.28000.3231; comtypes 1.4.17 to 1.5.0; cryptography 50.0.2 to 51.0.1; httpcore2 2.16.2 to 2.18.1; httpx2 2.16.2 to 2.18.1; idna 3.20 to 3.22; opentelemetry-api 1.45.2 to 1.46.1; sse-starlette 3.7.0 to 3.8.0; uvicorn 0.54.0 to 0.56.0; kernel OCCT to GitHub `V8_0_2`** (recorded: V8.0.1) [link](https://redirect.github.com/Open-Cascade-SAS/OCCT/releases/tag/V8_0_2) 2026-11-22; kernel usd-brep to PyPI 1.0.2** (recorded: 1.0.1) (Windows 3.12 wheel: yes); licence Apache-2.0 AND LicenseRef-TOST-1.0 AND BSD-2-Clause AND BSD-3-Clause AND MIT AND BSL-1.0; requires-python <3.13,>=3.12; **GitHub v1.0.2** (recorded: v1.0.1) [link](https://redirect.github.com/NVIDIA-Omniverse/usd-brep/releases/tag/v1.0.2) 2026-11-19; UI PySide6 to PyPI 6.12.1** (recorded: 6.12.0) (Windows 3.12 wheel: yes (abi3)); licence LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only; requires-python <3.16,>=3.10; nesting spyrrow to PyPI 0.10.0** (recorded: 0.9.0) (Windows 3.12 wheel: yes); licence not stated; requires-python >=3.10; GitHub v0.9.0 [link](https://redirect.github.com/PaulDL-RS/spyrrow/releases/tag/v0.9.0) 2026-03-16; CAM and mesh manifold3d to PyPI 4.0.0** (recorded: 3.5.4) (Windows 3.12 wheel: yes); licence Apache Software License; requires-python >=3.9; **GitHub v4.0.0** (recorded: v3.5.4) [link](https://redirect.github.com/elalish/manifold/releases/tag/v4.0.0) 2026-12-09; references SolidCraft to GitHub v0.64.0** (recorded: v0.30.1) [link](https://redirect.github.com/tangency-labs/solidcraft/releases/tag/v0.64.0) 2026-12-14; references FreeCAD to GitHub 26.3** (recorded: 1.1.4) [link](https://redirect.github.com/FreeCAD/FreeCAD/releases/tag/26.3) 2026-12-03; references build123d to PyPI 0.14.0** (recorded: 0.13.0) (Windows 3.12 wheel: yes (pure Python)); licence Apache-2.0; requires-python <3.15,>=3.11; **GitHub v0.14.0** (recorded: v0.13.0) [link](https://redirect.github.com/build123d/build123d/releases/tag/v0.14.0) 2026-12-04; references PrusaSlicer to GitHub `version_2.9.8`** (recorded: version_2.9.7) [link](https://redirect.github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8) 2026-12-10; references OrcaSlicer to GitHub v2.5.3** (recorded: v2.5.0) [link](https://redirect.github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.5.3) 2026-11-28; references Blender to GitHub v5.3.1** (recorded: v5.2.3) [link](https://redirect.github.com/blender/blender/tags). No pin moves outside a build item (decision 236).

## Usage by stage

| Stage | Requests (the session's, its agents') | Cached re-reads | New input | Output | Context at its end |
|---|---|---|---|---|---|
| setup | 19 (19, 0) | 2629897 | 137923 | 12691 | 18 % |
| E15: build | 159 (159, 0) | 75682389 | 473066 | 279451 | 65 % |
| E15: item-check round 1 of this session (wf_77b21ab3-c44) | 89 (4, 85) | 15587436 | 490932 | 143098 | 66 % |
| E15: after round 1 of this session (fixes) | 58 (58, 0) | 42302800 | 100291 | 71257 | 76 % |
| E15: item-check round 2 of this session (wf_0ed051cc-923) | 84 (2, 82) | 12823581 | 390676 | 100270 | 77 % |
| E15: after round 2 of this session (fixes) | 24 (24, 0) | 19108721 | 44786 | 24285 | 81 % |
| the hand-off | 10 (10, 0) | 8213664 | 22213 | 18243 | 84 % |
| all stages | 443 (276, 167) | 176348488 | 1659887 | 649295 | |

Read up to the request of 2026-12-14 15:19Z; the stages add up to the session's usage line (python tools/usage_report.py --session 5c016b11 --stages --name PP72). Weekly allowance by `get_usage`: 81 percent of all models and 72 of Fable at the start, 86 and 80 at the last reading before the pass.

## Hand-off

The closing commit carries STATUS.md's hand-off section, Runs list and Next step, `docs/progress/handoff.md`, S346, the item's pass in the progress files, the next prompt (`python tools/make_prompt.py` on the pushed, green HEAD `61bf30a`: "21 claims checked, 0 FAIL", route B: E16, M-R35, E28) and this report; its full gate ran on its tree before the commit (`.gate/records`) and its run is read at the next session's setup.
