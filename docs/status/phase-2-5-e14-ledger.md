# Item E14: the mutant ledger (decision 469 (b))

Session PP40, 2026-11-28. One row for each of the 56 mutants session PP38 left (53 survived, 2 errors, 1 timed out; `.gate/review/E14-mutants-all.md`, mutated on `3ea28f0`'s tree), with its status at `467abd0` plus the fourth E14 commit of PP40, then the 4 rows PP39's count of 60 added. Drafted read-only by a general-purpose subagent from the kill checks (`K1`, `K2`, `K3`: `.gate/pp39-e14-killcheck.md`, `-killcheck2.md`, `-killcheck3.md`), S211 (8), S212 (3) and PP40's logs; the equivalence verdicts are the `hamilton` subagent's check under decision 469 (c) (S213 (6)). PP38 places are `9c5d975`'s lines (the same jjcad as `3ea28f0`); "(:N)" is the line on PP39's kill-check tree. `editor.py` and `solve.py` are under `jjcad/core/sketch/`, `backend.py` is `jjcad/solver/planegcs_backend.py`. `TPF` is `tests/unit/sketch/test_pattern_placed.py::test_a_placed_pattern_reads_and_solves_as_its_full_form`, `EDIT` is `tests/unit/sketch/test_count_kept.py::test_an_edit_beside_a_counted_piece_keeps_the_count_and_diagnoses_only_its_own_piece`, `PROBE` is `tests/ui/sketch/test_count_freedoms.py::test_a_probe_cut_short_shows_nothing_fixed_says_so_and_a_click_on_the_offer_finishes_it`.

"Open" here means the mutant was never run on its own line (PP39's kill check took the line with the same text nearest the old number, `min(found, key=lambda n: abs(n - int(old)))`, and so ran a twin elsewhere): decision 467 (a)'s run of every mutant on the final code runs each on its own line, and its verdict is the one that counts.

| # | PP38 place | mutant (short) | status now | the test or the one-line reason | source |
|---|---|---|---|---|---|
| 1 | editor.py:366 (:375) | count's solve `write=True` | equivalent | the count solves a throwaway copy; `take_count` writes the marks | S211 (8); 469 (c) holds |
| 2 | editor.py:371 (:387) | `self.message = None` | killed | PROBE | K1 |
| 3 | editor.py:372 (:388) | `notify("XXsketchXX")` | killed | PROBE | K1 |
| 4 | solve.py:63 (:64) | `piece_dof` default None | equivalent | `previous.piece_dof` falsy either way guards the value-only path | S211 (8); 469 (c) holds |
| 5 | solve.py:64 (:65) | `piece_marks` default None | equivalent | every ok report a solve writes sets the marks, and `take_count` does | S211 (8); 469 (c) holds |
| 6 | solve.py:94 (:96) | `COUNT_LIMIT = 3000000001` | boundary | differs only at a diagnosis work of exactly 3,000,000,001 (an integer product) | S211 (8); 469 (c) |
| 7 | solve.py:112 (:114) | `PARTIAL_WORDS` "XX…XX" | killed | PROBE | K1 |
| 8 | solve.py:113 (:115) | `COUNT_PROBE_BUDGET_S = 601.0` | boundary | differs only for a count's probe ending between 600 and 601 s | S211 (8); 469 (c) |
| 9 | solve.py:283 (:317) | `ia == ib` always true | killed | `TPF[a joint across two instances that the pattern parts]`; `test_a_joint_across_two_instances_that_cannot_hold_is_named_in_either_form[placed]` | PP40, round 1's major 6, `.gate/pp40-m6-m321_instance.log` |
| 10 | solve.py:288 (:322) | `hold(owner(joint.refs[1]))` twice | gone | the else branch cut in PP40 (the loop after it holds both copies of every joint not implied; 469 (c) row 15) | S212 (3); PP40 |
| 11 | solve.py:289 (:323) | `hold(owner(joint.refs[2]))` | gone | as row 10 (its IndexError was raised inside `TPF`'s assert at `test_pattern_placed.py:303`, so it counted as killed until the branch went) | K1:13; PP40 |
| 12 | solve.py:342 (:379) | key `"XXpointXX"` | killed | `TPF[175 an ellipse, a B-spline and a point 2 x 2]` | K1 |
| 13 | solve.py:343 (:380) | key `"XXellipseXX"` | killed | `TPF[175 an ellipse, a B-spline and a point 2 x 2]` | K1 |
| 14 | solve.py:344 (:381) | key `"XXsplineXX"` | killed | `TPF[177 a spline, three about the origin]` | K1 |
| 15 | solve.py:345 (:382) | `_GEOMETRY = None` | killed | `TPF[167 a free circle 3 x 2]` | K1 |
| 16 | solve.py:363 (:400) | Arc check `and` to `or` | equivalent | fields read on the seed's image by `_GEOMETRY[old.type]`; mismatched kinds fail there in both forms | S211 (8); 469 (c) holds |
| 17 | solve.py:385 (:422) | `flags.get(line, True)` | equivalent | the direction line is a pattern ref, in the seed's piece, so it has a flag whenever the seed has (a hand-made file could part them: S213 (6)) | S211 (8); 469 (c) holds |
| 18 | solve.py:386 (:423) | `held_dir[line] = False` | killed | `TPF[a fixed circle along a fixed line]` | K1 |
| 19 | solve.py:394 (:431) | `flags.get(seed, True)` | killed | `test_pattern_placed.py::test_an_uncounted_patterns_copies_are_never_coloured_fixed` | K1 |
| 20 | solve.py:397 (:434) | `flags.get(centre, True)` | equivalent | as row 17, for the centre | S211 (8); 469 (c) holds |
| 21 | solve.py:435 (:478) | `PLAN_CONSTANTS or callable(plan)` | killed | `test_sketch_costs.py::test_fixed_geometry_nothing_else_names_makes_no_equations` | K1 |
| 22 | solve.py:671 (:714) | `continue` to `break` | killed | `EDIT[at once]` | K1 |
| 23 | solve.py:672 (:715) | `backend = None` (the reload after a failed quick solve past the bound) | open | K1 ran its twin at :702; for the final run | ledger |
| 24 | solve.py:680 (:723) | `spent = …` | killed | `test_sketch_costs.py::test_the_probes_share_one_budget_spent_by_their_own_time` | K1 |
| 25 | solve.py:690 (:733) | `gone` `\|` to `&` | killed | `TPF[a line whose two ends are joined (it collapses)]` | K2:4 |
| 26 | solve.py:691 (:734) | `shut` `\|` to `&` | killed | `TPF[an arc whose two ends are joined (it closes)]` | K3:3 |
| 27 | solve.py:715 (:769) | "XXCounting…XX" | killed | `test_count_kept.py::test_the_windows_job_count_is_every_field_of_a_count_made_at_once` | K1 |
| 28 | solve.py:716 (:770) | `params["XXsketchXX"]` | killed | `EDIT[a job]` | K1 |
| 29 | solve.py:717 (:771) | key `"XXstatusXX"` | killed | `EDIT[a job]` | K1 |
| 30 | solve.py:718 (:772) | key `"XXpartially_redundantXX"` | killed | `EDIT[a job]` | K1 |
| 31 | solve.py:719 | key `"XXprobe_completeXX"` | gone | rewritten by PP39's fix | K1; S211 (8) |
| 32 | solve.py:724 | `names` `"XXstatusXX"` | gone | rewritten by PP39's fix | K1; S211 (8) |
| 33 | solve.py:725 | `if name not in fields` | gone | rewritten by PP39's fix | K1; S211 (8) |
| 34 | solve.py:748 (:813) | `turns = None` (the value-only path's) | open | K1 ran its twin at :694; for the final run | ledger |
| 35 | solve.py:755 (:820) | `seconds = 1.0` | equivalent | `SolveReport.seconds` is read nowhere in jjcad but where printed | S211 (8); 469 (c) holds |
| 36 | solve.py:765 (:837) | `probe=True` | equivalent | with no diagnosis the dof is 0 and the probe returns at once; only status, holding and seconds are read | S211 (8); 469 (c) holds |
| 37 | solve.py:772 (:844) | `seconds = at.seconds` | equivalent | as row 35 | S211 (8); 469 (c) holds |
| 38 | solve.py:774 (:846) | `c not in ids` | killed | `test_count_kept.py::test_an_edit_keeps_the_holding_of_the_pieces_it_leaves_alone` | K2:6 |
| 39 | solve.py:777 (:849) | `seconds = quick.seconds` | equivalent | as row 35 | S211 (8); 469 (c) holds |
| 40 | solve.py:783 (:851-855) | `report = None` over the value-only `SolveReport(…)` | open | it compiles (mutmut's real source; the "elif not solved:" was the display of line 787 shifted up), so it is no error; K1 ran `_solve`'s `report = None` at :745; for the final run | `hamilton` PP39 row 4; ledger; S213 (6) |
| 41 | solve.py:786 (:858) | `_seat_again(None)` | killed | `test_sketch_costs.py::test_a_value_only_edit_that_moves_an_offset_source_refits_and_seats_its_copy_as_the_full_path` (AttributeError at :174; the seating skipped fails at :175) | PP40, round 1's major 12, `.gate/pp40-m12-*.log` |
| 42 | solve.py:787 (:859) | `elif solved:` | equivalent | `_write_pieces` measures when it writes; with nothing solved each writer measured at its own write | S211 (8); 469 (c) holds |
| 43 | backend.py:146 (:148) | `_diagnosis_s = 1.0` | equivalent | read only by the probe inside `solve()`, after the solve's own diagnosis set it | S211 (8); 469 (c) holds |
| 44 | backend.py:406 (:406) | `append((refs[1], refs[1]))` | killed | `test_sketch_costs.py::test_a_planned_joint_still_joins_its_points_for_a_tangent_as_the_full_form` (:449) | PP40, `.gate/pp40-s406.log` |
| 45 | backend.py:1044 (:1044) | `a0 - float(value)` | killed | `test_count_kept.py::test_a_counted_piece_past_the_bound_holding_a_met_sweep_keeps_its_count_at_an_edit_beside_it` (:406: uncounted 40 again); the argument did not hold (469 (c) row 1) | PP40, `.gate/pp40-m1050.log` |
| 46 | backend.py:1354 (:1354) | `_moved_at_load = False` | equivalent | a standing piece is written from its backend, which holds the turned angle; `test_a_piece_past_the_bound_that_a_loader_turned_is_solved_and_written_as_its_full_form` holds the save | PP40; 469 (c) holds |
| 47 | backend.py:1717 (:1745) | `continue` to `break` in `plan_constants`'s joint loop | open | K1 ran its twin at :1698; for the final run | ledger |
| 48 | backend.py:1729 (:1757) | `self._planned_fixes = None` | killed | `EDIT[at once]` | K1 |
| 49 | backend.py:1781 (:1816) | `remove((refs[1], refs[1]))` | equivalent | unreached: a planned joint's points meet at the plan and every write before the hold holds first | S211 (8); 469 (c) holds |
| 50 | backend.py:1840 (:1875) | `- len(self._internal_tags)` | killed | `test_count_kept.py::test_a_pieces_diagnosis_work_counts_its_curves_own_equations` | K2:9 |
| 51 | backend.py:1855 (:1890) | `<` for `<=` | boundary | differs only at a residual exactly at the tolerance | S211 (8); 469 (c) |
| 52 | backend.py:1864 (:1899) | `atan2(y1 + y0, …)` | equivalent | only the dof is read, and P2PAngle's rank does not read the helper's start value (FreeCAD GCS's published form; the C++ is not installed) | PP40; 469 (c) holds |
| 53 | backend.py:1871 (:1906) | `finally`'s `set_param_fixed(phi, False)` | open | K1 ran its twin at :1903; for the final run | ledger |
| 54 | solve.py:314 (:351), error | `refs=[/seeds, …` | cannot compile | SyntaxError, pytest exit 4 | PP38; K1 |
| 55 | solve.py:315 (:352), error | `{*pattern.params, …}` | cannot compile | SyntaxError, pytest exit 4 | PP38; K1 |
| 56 | solve.py:268 (:302), timed out | `x = None` | killed | `TPF[169 a joined rectangle 2 x 2]` | K1 |

**The 4 rows past 56 in PP39's 60.** PP39's count (27 killed, 3 gone, 3 cannot compile, 22 equivalent, 5 open) took its 22 from K1's 27 SURVIVED rows less the 5 open, so it counted again four that K2 and K3 later killed: solve.py:690 (K1:27, killed at K2:4), :691 (K1:28, K3:3), :774 (K1:40, K2:6) and backend.py:1840 (K1:52, K2:9). S211 (8) argues 18 equivalents in all.

**Counts (the 56).** Killed 26 (PP39's 27 less :783, which was never a kill, the four run as twins elsewhere and :289, gone with its branch: 22; with PP40's :283, :786, :406 and :1044: 26). Gone 5 (:719, :724, :725; :288 and :289 with the cut branch). Cannot compile 2 (:314, :315). Equivalent 15. Boundary 3 (:94, :113, backend :1855). Open 5 (:672, :748, :783, backend :1717, :1871), for decision 467 (a)'s run on the final code. 26 + 5 + 2 + 15 + 3 + 5 = 56.
