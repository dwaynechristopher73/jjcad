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

## The run of every mutant on the final code `31079a8` (decision 467 (a); session PP43)

Session PP43, 2026-11-29. Session PP42's run of all 517 mutants of E14's 1,209 changed core and solver lines since `59f5056`, on `31079a8` (`.gate/review/E14-mutants-31079a8.md`, kept on this PC; jjcad unchanged since, `git diff --stat 31079a8 HEAD -- jjcad` empty): 416 killed, 92 survived, 2 timed out, 7 errors. One row for each of the 101 not killed. Each kill was seen by running the mutant itself, rebuilt with `tools/mutate_lines.one_mutant_a_line` over the checkout's file, against the named test, the file put back after (`.gate/pp43_killcheck.py`; its tables `.gate/pp43-kc1.md` to `-kc5.md`, PK1 to PK5 below, each with the failing line; jjcad clean after each). Lines are `31079a8`'s. `TJ` is `tests/unit/sketch/test_judged_past_the_bound.py`, `TK` `tests/unit/sketch/test_count_kept.py`, `TS` `tests/unit/sketch/test_sketch_costs.py`, `TPF` as above. "Row N" is the 56-row table's: an equivalent carried from it is the same mutant of the same text, moved, whose argument the `hamilton` subagent held under 469 (c) (S213 (6)). **The mapping gap:** the mutation step maps each line to the tests that run it, and Python's line events never name the last line of a statement written over several lines (a closing `)` or `}`), so such a line's mutant ran only against the two files named for unreached lines and "survived"; PK1 ran each against the tests that reach its statement and every one was killed (rows 3, 11, 28, 42, 43, 68 here; and 101, the timed-out row).

| # | place | mutant (short) | status | the test or the one-line reason | source |
|---|---|---|---|---|---|
| 1 | editor.py:73 | `AT_ONCE_IN_THE_WINDOW`'s first line "XX…XX" | killed | `TJ::test_an_add_judged_at_once_with_a_window_open_is_said_and_fails_its_ui_test[True]` (the whole sentence) | PK2 |
| 2 | editor.py:74 | its second line "XX…XX" | killed | as row 1 | PK2 |
| 3 | editor.py:75 | `AT_ONCE_IN_THE_WINDOW = None` | killed | as row 1 (the warning's `None % args` raises in the watcher); the gap | PK1 |
| 4 | editor.py:161 | `Trial \| None` to `Trial & None` (an annotation) | equivalent | an annotation on an attribute set inside a method is never evaluated (PEP 526), so the `&` is never computed | PP43; 469 (c) holds |
| 5 | editor.py:164 | `… \| None` to `& None` (an annotation) | equivalent | as row 4 | PP43; 469 (c) holds |
| 6 | editor.py:172 | `dict \| None` to `dict & None` (an annotation) | equivalent | as row 4 | PP43; 469 (c) holds |
| 7 | editor.py:292 | commit's "failed" while looking to "XXfailedXX" | equivalent | reached only inside the window's look (`probe`), which drops its run's answer and refusal and puts back the working copy, report, words, tool words and d-number counter (editor.py:413-422), and nothing is told while it looks (238); no caller does more than set those after a commit's answer | PP43; 469 (c) holds |
| 8 | editor.py:319 | `_pushing = None` to `""` | equivalent | `_pushing` is read only at line 253, compared with the feature's params, a dict, which never equals `""`, and set back to None there | PP43; 469 (c) holds |
| 9 | editor.py:449 | the other trial's log line "XX…XX" | killed | `TJ::test_an_answer_given_for_another_trial_is_refused_and_never_judged_here` (the log's words) | PK3 |
| 10 | editor.py:450 | the other trial's refusal "XX…XX" | killed | as row 9 (the whole sentence) | PK2, PK3 |
| 11 | editor.py:454 | `report = None` over the judged `SolveReport(…)` | killed | `TJ::test_horizontal_on_a_line_of_a_free_outline_past_the_bound_is_added`; the gap | PK1 |
| 12 | editor.py:456 | `report.message = report.reach` to `None` | equivalent | a judged answer carries reach words only when its solve failed, and every refusal words them from `report.reach` itself (editor.py:1319, 1635) or in its own sentence (1462, 1522, 1794), the report replaced by the put-back copy's solve (1357, 1460, 1520, 1634, 1793) before it is shown | PP43; 469 (c) holds |
| 13 | editor.py:474 | the count's solve `write=True` | equivalent | carried: row 1 (the count solves a throwaway copy; `take_count` writes the marks) | row 1 |
| 14 | editor.py:486 | `take_count`'s `self.message = None` | killed | `TK::test_count_freedoms_at_once_says_its_count_and_tells_the_window` | PK2 |
| 15 | editor.py:487 | `notify("XXsketchXX")` | killed | as row 14 | PK2 |
| 16 | editor.py:1302 | a constraint's look ends `return True` | equivalent | inside the window's look only, which drops its run's answer and refusal alike (editor.py:416-419) and puts back what the run changed; after a True the command's execute only reads the copy (constraint_ops.py:200-208, 362-365) | PP43; 469 (c) holds |
| 17 | editor.py:1443 | UnFix's look ends `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 18 | editor.py:1453 | Fix's look ends `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 19 | editor.py:1506 | UnFix on several items' look `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 20 | editor.py:1516 | Fix on several items' look `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 21 | editor.py:1657 | `elif judged is None:` (the solve before a dimension's commit) | killed | `TJ::test_a_new_dimension_or_toggle_driving_solves_the_working_copy_once_before_its_commit[…-dimension]` (two solves below the bound, none past it) | PK5 |
| 22 | editor.py:1787 | Toggle Driving's look ends `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 23 | editor.py:1798 | `if judged is None:` (Toggle Driving's) | killed | as row 21, `[…-driving]` | PK5 |
| 24 | editor.py:1799 | `report = None` (Toggle Driving's solve past the bound) | killed | as row 21, `[10000-driving]` (no solve before the commit) | PK5 |
| 25 | editor.py:1805 | driving-to-driven's look ends `return True` | equivalent | as row 16 | PP43; 469 (c) holds |
| 26 | judgement.py:32 | `NAMING_BUDGET_S = 1.3` | equivalent | the module's default is never read: the editor passes its own `NAMING_BUDGET_S` to `trial` (editor.py:432) and `already_setting` (1417), and every job carries its `budget` (judgement.py:65), which `judge` passes on (109) | PP43; 469 (c) holds |
| 27 | judgement.py:35 | `@dataclass(frozen=False)` | killed | `TJ::test_the_trial_the_look_found_cannot_be_changed` | PK4 |
| 28 | judgement.py:66 | `params = None` over the job's dict | killed | `TJ::test_horizontal_on_a_line_of_a_free_outline_past_the_bound_is_added`; the gap | PK1 |
| 29 | judgement.py:77 | the cut's key "XXconstraintsXX" | killed | `TJ::test_a_trials_job_holds_its_own_piece_alone` | PK2 |
| 30 | judgement.py:78 | the cut's key "XXdimensionsXX" | killed | as row 29 | PK2 |
| 31 | judgement.py:98 | `params.get("XXbudgetXX", …)` | killed | `TJ::test_the_judge_names_what_sets_the_item_only_within_its_jobs_own_budget` | PK2 |
| 32 | judgement.py:100 | `tell(1.0, …)` | killed | `TJ::test_the_judge_tells_its_job_each_step_as_it_starts_it[True]` | PK2 |
| 33 | judgement.py:102 | the judge's solve `probe=True` | killed | `TJ::test_the_judge_and_its_names_search_colour_nothing` | PK2 |
| 34 | judgement.py:105 | `tell(1.5, …)` | killed | as row 32 | PK2 |
| 35 | judgement.py:140 | `touched` split on "XX.XX" | killed | `TJ::test_the_names_search_tries_the_new_items_neighbours_first_and_stops_at_the_set_it_finds[the base fixed whole-3]` (5 checks) | PK2, PK3 |
| 36 | judgement.py:156 | `index - 1 != len(near)` | killed | as row 35, `[held two ways-12]` (13 checks; the same names in all of session PP43's 394 random cases, one check more in 45) | PK3 |
| 37 | judgement.py:166 | `if kept: continue` | killed | as row 35 (7 checks) | PK2, PK3 |
| 38 | judgement.py:167 | `continue` to `break` | equivalent | reached only when nothing is kept once the last neighbour is dropped: then no constraint touching the new item's entities is needed, so none farther, which touches none of its unknowns, can be kept, and the answer is `[]` either way (the mutant only skips the checks that drop them one by one) | PP43; 469 (c) holds |
| 39 | judgement.py:168 | `if c in kept` | killed | as row 35 (7 checks) | PK2, PK3 |
| 40 | judgement.py:169 | `if others & set(kept)` | killed | as row 35 (7 checks) | PK2, PK3 |
| 41 | judgement.py:187 | `piece_params`'s key "XXentitiesXX" | killed | `TJ::test_the_names_search_reads_the_new_items_piece_alone` | PK2 |
| 42 | judgement.py:212 | `without = None` | killed | `TJ::test_a_truly_redundant_constraint_is_still_refused_after_a_count_too`; the gap | PK1 |
| 43 | judgement.py:217 | `alone = None` | killed | as row 42; the gap | PK1 |
| 44 | judgement.py:218 | `redundant_without`'s solve `write=True` | killed | `TJ::test_the_judge_and_its_names_search_colour_nothing` (only the judge's first solve writes: `[True, False, True, …]`); argued first, the `hamilton` subagent's reading held it on outcome and noted the write's cost out of the names' 0.3 s budget | PK6 |
| 45 | relocate.py:232 | `diagnosis_work() >= COUNT_LIMIT` | boundary | differs only at a piece's diagnosis work of exactly 3,000,000,000 (an integer product) | PP43; 469 (c) holds |
| 46 | relocate.py:233 | `if mine and backend.settled()` | killed | `TK::test_a_move_beside_a_settled_piece_past_the_bound_leaves_that_piece_unsolved` (the outline solved: `[40, 4]`) | PK2 |
| 47 | relocate.py:235 | the quick solve `probe=True` | killed | `TK::test_a_held_solve_colours_nothing_on_any_path[a segment of the outline-10000]` (a probe of the 40-curve backend); argued first, held by the `hamilton` subagent | PK6 |
| 48 | relocate.py:238 | the diagnosed solve `probe=True` | equivalent | the probe only colours, which `settle` never reads, within its 50 ms budget, starting no diagnosis the last one's time says would pass it (planegcs_backend.py:2134-2166; KB A24, decision 444) | PP43; 469 (c) holds (its path, a failed quick solve past the bound, is not in PK6's test; the mutant survived it) |
| 49 | relocate.py:240 | the solve under the bound `probe=True` | killed | `TK::test_a_held_solve_colours_nothing_on_any_path[a line of the chain-10000]` (a probe of the 4-curve backend); argued first, the `hamilton` subagent's reading did not hold it (a probe of up to 50 ms a piece and a round, on the window's thread) | PK6 |
| 50 | relocate.py:243 | `unmet = […]` for `+=` | killed | `TK::test_a_rotate_past_the_bound_drops_the_level_constraint_it_breaks_though_a_piece_after_it_is_met` (SketchError: the rotation cannot be made) | PK2 |
| 51 | relocate.py:245 | `status = "XXfailedXX"` | killed | `TK::test_a_held_solve_past_the_bound_that_fails_says_failed_as_below_it` | PK2 |
| 52 | relocate.py:263 | `diagnosis_work() >= COUNT_LIMIT` | boundary | as row 45, for the whole copy | PP43; 469 (c) holds |
| 53 | relocate.py:267 | the whole copy's solve `probe=True` | killed | `TK::test_a_held_solve_colours_nothing_on_any_path[a line of the chain-1000000000000000]` (a probe of the 44-curve backend); argued first, held by the `hamilton` subagent with a cost note | PK6 |
| 54 | relocate.py:269 | `error >= RESIDUAL` | boundary | differs only at a residual of exactly 1e-6 | PP43; 469 (c) holds |
| 55 | solve.py:64 | `piece_dof` default None | equivalent | carried: row 4 | row 4 |
| 56 | solve.py:65 | `piece_marks` default None | equivalent | carried: row 5 | row 5 |
| 57 | solve.py:98 | `COUNT_LIMIT = 3000000001` | boundary | carried: row 6 | row 6 |
| 58 | solve.py:116 | `PARTIAL_WORDS` "XX…XX" | killed | `TK::test_the_status_bars_sentence_offers_the_count_until_the_persons_own_count_has_run` (word for word) | PK2 |
| 59 | solve.py:117 | `COUNT_PROBE_BUDGET_S = 601.0` | boundary | carried: row 8 | row 8 |
| 60 | solve.py:120 | `COUNT_PARTIAL_WORDS` "XX…XX" | killed | as row 58 | PK2 |
| 61 | solve.py:141 | `joined`'s `if other == sentence` | killed | `TK::test_the_bars_sentence_comes_once_after_a_tools_words_and_takes_the_place_of_another` | PK2 |
| 62 | solve.py:142 | `replace(other, "XXXX")` | killed | as row 61 | PK2 |
| 63 | solve.py:143 | the uncounted sentence's pattern "XX…XX" | killed | as row 61 | PK2 |
| 64 | solve.py:144 | `words = None` | killed | as row 61 | PK2 |
| 65 | solve.py:145 | `if words or sentence in words` | killed | as row 61 | PK2 |
| 66 | solve.py:146 | `return words and sentence` | killed | as row 61 | PK2 |
| 67 | solve.py:147 | `'XXXX' if words.endswith(…)` | killed | as row 61 | PK2 |
| 68 | solve.py:381 | `_GEOMETRY = None` | killed | `TPF[167 …]`; the gap | PK1 |
| 69 | solve.py:399 | Arc check `and` to `or` | equivalent | carried: row 16 | row 16 |
| 70 | solve.py:421 | `flags.get(line, True)` | equivalent | carried: row 17 | row 17 |
| 71 | solve.py:433 | `flags.get(centre, True)` | equivalent | carried: row 20 | row 20 |
| 72 | solve.py:461 | `PLAN_CONSTANTS or callable(expect)` | killed | `TS::test_a_fixed_curves_own_equations_are_not_made_either` (the full form makes the curves' own equations) | PK2 |
| 73 | solve.py:708 | the quick solve past the bound `probe=True` | killed | `TK::test_a_moved_piece_past_the_bound_is_solved_with_no_probe` (probe time 1.33e-05 s in the report); argued first, the `hamilton` subagent's reading did not hold it (`quick.probe_seconds` reaches the report, which `SketchFeature.execute` reads, `jjcad/plugins/sketch/feature.py:67`) | PK6 |
| 74 | solve.py:720 | the standing collapse's `continue` to `break` | killed | `TK::test_a_settled_collapsed_piece_past_the_bound_leaves_the_pieces_after_it_judged` (`('degenerate', [])`) | PK2 |
| 75 | solve.py:816 | `diagnosis_work() >= COUNT_LIMIT` (`pieces_past_bound`) | boundary | as row 45 | PP43; 469 (c) holds |
| 76 | solve.py:847 | the value-only path's `turns = None` | killed | `TS::test_a_value_edit_of_a_circular_patterns_arc_places_its_copies_as_a_fresh_solve` (the copies' arcs not turned); closes the 56's open row 34 | PK2 |
| 77 | solve.py:854 | `seconds = 1.0` | equivalent | carried: row 35 | row 35 |
| 78 | solve.py:862 | `diagnosis_work() >= COUNT_LIMIT` (the value-only path) | boundary | as row 45 | PP43; 469 (c) holds |
| 79 | solve.py:871 | the value-only quick solve `probe=True` | equivalent | carried: row 36 | row 36 |
| 80 | solve.py:878 | `seconds = at.seconds` | equivalent | carried: row 37 | row 37 |
| 81 | solve.py:883 | `seconds = quick.seconds` | equivalent | carried: row 39 | row 39 |
| 82 | solve.py:893 | `elif solved:` | equivalent | carried: row 42 | row 42 |
| 83 | backend.py:149 | `_diagnosis_s = 1.0` | equivalent | carried: row 43 | row 43 |
| 84 | backend.py:1360 | `_moved_at_load = False` | equivalent | carried: row 46 | row 46 |
| 85 | backend.py:1719 | `expect_constants`' owners split on "XX.XX" | equivalent | it puts a fixed curve named only by point references into `_expected`, so its own equations are made at the hold, after its Fix and joints, not at the load (`.gate/pp43_order_check.py`: B1 expected, no internal tags at load); the equations and the dof are the same, and in 30 runs (`.gate/pp43_order1719.py`: a fixed B-spline, fit-point spline and elliptical arc in five ways each, solved and pinned) the status, dof, redundant, partially redundant and conflicting lists and the worst residual are the same both ways, as in `TS::test_planned_equations_whose_geometry_is_not_held_are_made_at_the_hold`, which now compares the named lists and the mutant passes (PK6); the argument stands on those runs, not on a proof (PlaneGCS's C++ not read) | PP43; 469 (c) holds (on a second reading, after the runs; the first, inferred, did not) |
| 86 | backend.py:1751 | `plan_constants`' joint loop `break` | killed | `TS::test_the_joints_of_fixed_geometry_make_no_equation_whatever_their_place_in_the_list`; closes the 56's open row 47 | PK2 |
| 87 | backend.py:1817 | `_entity_tags[entity_id] = None` (a deferred curve's tags) | equivalent | `_entity_tags` is read only by `_hold_entity` (planegcs_backend.py:1846), which after the hold runs only for an offset link's copies (1827), each named by its link so never expected (1724) nor in this branch | PP43; 469 (c) holds |
| 88 | backend.py:1818 | `_deferred_own = None` | equivalent | the hold runs once (`_constants_held`, 1792), after every entity is loaded, and nothing reads or adds to `_deferred_own` after it (1730, 1813) | PP43; 469 (c) holds |
| 89 | backend.py:1822 | `remove((refs[1], refs[1]))` | equivalent | carried: row 49 | row 49 |
| 90 | backend.py:1896 | `worst_residual() < RESIDUAL_TOLERANCE` | boundary | carried: row 51 | row 51 |
| 91 | backend.py:1905 | `atan2(y1 + y0, …)` | equivalent | carried: row 52 | row 52 |
| 92 | backend.py:1912 | the helper left free in `finally` | equivalent | its equation is cleared in the same `finally` (1913), so the helper is an unknown with no equation: `direction_fixed`'s two diagnoses compare with each other, a later call's too, and the backend is read after `_copy_flags` only for its values (`write_back`), never diagnosed again; closes the 56's open row 53 | PP43; 469 (c) holds |
| 93 | judgement.py:58, error | `(item, /also)` | cannot compile | SyntaxError at line 58 (pytest exit 4; `compile()` of the mutant, `.gate/pp43_compile.py`) | PP43 |
| 94 | judgement.py:141, error | `reversed([/rows, …` | cannot compile | SyntaxError at line 141 | PP43 |
| 95 | judgement.py:186, error | `{*params, "entities": …}` | cannot compile | SyntaxError at line 187 | PP43 |
| 96 | judgement.py:209, error | `{*params, "constraints": …}` | cannot compile | SyntaxError at line 210 | PP43 |
| 97 | judgement.py:214, error | `{*without, …}` | cannot compile | SyntaxError at line 215 | PP43 |
| 98 | solve.py:350, error | `refs=[/seeds, …` | cannot compile | SyntaxError at line 350 (row 54's) | PP43 |
| 99 | solve.py:351, error | `params={*pattern.params, …}` | cannot compile | SyntaxError at line 351 (row 55's) | PP43 |
| 100 | judgement.py:199, timed out | `grown = named <= found` | killed by its timeout | the loop cannot end: whenever a pass names nothing new (an item nothing names, every check's case), `grown` stays True and `found` stays the same (decision 467 (b)) | PP43 |
| 101 | solve.py:304, timed out | `x = None` (`find`) | killed | run alone with no limit: `TPF[169 a joined rectangle 2 x 2]` in 2.1 s (row 56's); the 600 s went on another of its 18 tests | PK1 |

**The 56's five open rows** close in this run: :672 (now solve.py:721, `backend = None`) and :783 (now :889, `report = None`) were killed in it; :748 (row 76), backend :1717 (row 86) and :1871 (row 92) above.

**The `hamilton` subagent's reading (469 (c), session PP43).** Of the 30 rows argued here (25 equivalent, 5 boundary), 27 held and 3 did not at the first reading: row 49 (a probe a piece and a round), row 73 (the probe's time reaches the report) and row 85 (the equations' order, inferred, not seen). Rows 49 and 73 got their tests, as did rows 44, 47 and 53, which held but each changed a cost a test can see (PK6). Row 85's case was put in its test and run 30 ways with no difference, and at the second reading it held, its argument reworded to stand on those runs: 28 hold, 2 do not, both killed. The 18 carried rows are the same mutants as the rows they name.

**Counts (the 101).** The 92 survivors (rows 1 to 92): killed 49, each by a test seen failing on the mutant itself (43 by session PP43's new tests or new checks, 6 by tests already there through the mapping gap: rows 3, 11, 28, 42, 43, 68); equivalent 35 (15 carried from the 56's table: rows 13, 55, 56, 69 to 71, 77, 79 to 84, 89, 91; 20 argued here); boundary 8 (3 carried: rows 57, 59, 90; 5 here: rows 45, 52, 54, 75, 78); 49 + 35 + 8 = 92. The 7 errors cannot compile (rows 93 to 99). The 2 timed out are killed (row 100 by its timeout, row 101 alone by a test). The whole run: 416 + 49 + 2 = 467 killed, 35 equivalent, 8 boundary, 7 cannot compile; 467 + 35 + 8 + 7 = 517, none open and none not run.
