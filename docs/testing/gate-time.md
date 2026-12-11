# Where the gate's time goes

Item M-R8 (decision 326), measured by session PP12 on 2026-11-16 on Dwayne's PC (NVIDIA RTX 3060 Ti) and on the hosted runner (Mesa llvmpipe). Every gate level now keeps each test's set-up, call and teardown seconds in `.gate/durations/<level>-<time>.json` and prints pytest's 20 slowest phases; the hosted jobs print the same 20 in their logs (`tools/gate_durations.py <file>` or `--log <log>` reads either). M12 in `docs/status/phase-2-5-decisions.md` is the gate's change, S67 the builder's calls.

## The minutes before

| Gate | Figure | Source |
|---|---|---|
| Full gate | 3146 passed in 1122.33 s (18.7 min); on 2026-11-16, the 16 full runs to this one took 315.2 minutes, median 18.7 | `.gate/durations/full-20261116-195458-688532.json` on `aca419a`'s tree; `.gate/runs.jsonl` |
| Small-screen gate | 768 passed in 747.2 s (12.5 min); the 8 screen runs to this one took 99.4 minutes, median 12.35 | `.gate/durations/screen-20261116-202823-030931.json` |
| A code change's quick gate | 934 passed in 793.8 s, 1154 in 851.8 s, 2483 in 936.4 s, 2582 in 934.9 s (13.5 to 15.9 min) | `.gate/runs.jsonl`, 2026-11-16 |
| Hosted run 897 (`0cdd50a`) | headless 2372 in 335.91 s; ui shards 249 in 658.33 s, 254 in 612.4 s, 247 in 624.67 s | `python tools/run_count.py 43987325079` |
| Hosted run 900 (`aca419a`, manual, durations recorded) | headless 2378 in 563.61 s; ui shards 249 in 445.43 s, 254 in 672.19 s, 247 in 547.4 s | `python tools/run_count.py 43995804328` |

The hosted headless job's time is the runner's more than the suite's: on the same suite it read 610.06 s (run 892), 563.31, 554.26, 553.53, 362.78 and 335.91 s (run 897), all before `--durations` was added, so run 900's 563.61 s is not the report's cost.

## Where it goes

The full gate's 1122 s, from its record (set-up, call and teardown summed; the rest is collection and the start):

| Tier | Tests | Set-up s | Call s | Teardown s | All s |
|---|---|---|---|---|---|
| `tests/ui/sketch` | 565 | 102.0 | 506.0 | 28.4 | 636.4 |
| `tests/ui` (the rest) | 203 | 25.0 | 91.4 | 7.3 | 123.8 |
| `tests/unit` | 1230 | 75.8 | 165.2 | 0.0 | 241.0 |
| `tests/unit/sketch` | 1122 | 1.4 | 103.7 | 0.0 | 105.1 |
| `tests/regen`, `tests/golden` | 26 | 0.1 | 1.5 | 0.0 | 1.7 |

The 768 UI tests hold 760 of the 1108 test-seconds. A UI test's median is 0.175 s of set-up (a new window, five plug-ins, the sample design), 0.665 s of body and 0.047 s of teardown; no test or fixture dominates. A scratch timing plugin over 131 UI tests in six files (100.9 s) found: `toolbar_run`'s menu path 14.8 s for 40 picks (0.37 s a pick: a fixed 150 ms before it looked for the drop-down, then 157 ms after it showed), the window's construction 4.1 s (31 ms a test), the replay-parity check 4.1 s (31 ms a test), the canvas's frames 2.9 s, other fixed waits 1.6 s. Ruled out, each measured on the same 131 tests: pytest-qt's 10 ms poll in `waitUntil` (a precise 2 ms poll: 101.3 s), the GL surface's wait for the screen's refresh (swap interval 0: 100.7 s), chunk 6b N30's status-bar refit on every layout request (switched off: 97.28 s against 96.93 s with it, 655 refits); `cProfile`'s 15 s in `kernel/topo.py` `canonical` was the profiler's error (13 calls, 0.0 ms, timed directly).

### The 20 slowest of each

#### The full gate (`aca419a`'s tree, 3146 passed in 1122.33 s)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 52.76 | 0.00 | 52.76 | 0.00 | `unit/sketch/test_modify_random_order.py` test_the_modify_tools_in_random_order_never_crash_dangle_or_degenerate_and_reload_the_same | solver work: twelve seeds of 45 random edits each |
| 11.06 | 0.00 | 11.05 | 0.00 | `ui/test_handson_caret.py` test_a_field_with_the_keyboard_blinks_only_without_the_probe | a timer under test: the caret's blink watched for seconds in a child app |
| 9.35 | 0.17 | 9.13 | 0.04 | `ui/sketch/test_sketch_chunk5_status.py` test_rotates_message_is_still_on_screen_8_s_after_ok_and_goes_when_l_starts_the_line_tool | a timer under test: the message still shown 8 s after OK |
| 9.18 | 0.18 | 8.95 | 0.05 | `ui/sketch/test_chunk6b_refusals.py` test_a_table_refusal_stays_past_the_old_timer_and_goes_with_the_next_edit_taken | a timer under test: the refusal kept past the old 5 s timer |
| 9.05 | 0.00 | 9.05 | 0.00 | `unit/sketch/test_dimensions.py` test_a_parameter_change_takes_the_value_only_path_within_the_spike_limits[400] | a timing test: each case timed twice (decision 168) |
| 8.84 | 0.19 | 8.61 | 0.04 | `ui/sketch/test_chunk6b_refusals.py` test_a_value_boxs_refusal_stays_past_the_old_timer_and_goes_once_the_box_holds_a_valid_val | a timer under test: the refusal kept past the old 5 s timer |
| 7.75 | 0.18 | 7.52 | 0.05 | `ui/sketch/test_phase2_acceptance.py` test_the_bracket_drawn_and_fully_dimensioned_in_the_window_reads_fully_constrained_with_th | a timing test: the bracket drawn and dimensioned by input, then the padlock timed |
| 6.85 | 0.00 | 6.85 | 0.00 | `unit/test_session_start.py` test_a_model_out_of_usage_passes_its_route_to_the_other_model_or_makes_it_wait | a temporary git repository per test (copied from one per module since M-R8) and git calls |
| 6.46 | 0.01 | 6.46 | 0.00 | `unit/sketch/test_sketch_properties.py` test_the_sketch_editor_keeps_its_invariants_through_random_edits | solver work: random edits with the invariants checked after each |
| 5.44 | 0.00 | 5.44 | 0.00 | `unit/test_ui_durations.py` test_the_committed_file_names_at_least_nine_tenths_of_the_collected_ui_tests | a child pytest collecting every UI test |
| 5.41 | 0.00 | 5.41 | 0.00 | `unit/test_kb_gen.py` test_rendering_twice_gives_the_same_text | the whole KB rendered twice |
| 5.02 | 0.00 | 5.02 | 0.00 | `unit/test_locks.py` test_a_pytest_run_that_collects_a_ui_test_waits_for_the_desktop_unless_its_parent_holds_it | a child pytest run that waits on the desktop lock |
| 4.96 | 0.00 | 4.96 | 0.00 | `ui/test_relaunch.py` test_layout_survives_a_real_quit_and_relaunch | a child process: the app quit and launched again |
| 4.93 | 0.14 | 4.77 | 0.03 | `ui/test_step_open.py` test_window_responds_while_the_worker_reads | a child process: the STEP worker read while the window answers |
| 4.74 | 0.00 | 4.74 | 0.00 | `unit/test_session_start.py` test_a_prompt_whose_header_names_no_route_or_two_stops_the_task | a temporary git repository per test (copied from one per module since M-R8) and git calls |
| 4.66 | 0.00 | 4.66 | 0.00 | `ui/test_relaunch.py` test_the_launchs_empty_design_starts_in_the_default_unit | a child process: the app quit and launched again |
| 4.62 | 0.13 | 4.45 | 0.05 | `ui/test_benchmark.py` test_benchmark_navigation_frame_rate | a timing test: frames timed twice, the better kept (B7) |
| 4.20 | 0.13 | 4.04 | 0.03 | `ui/test_save.py` test_save_shows_a_status_message_that_times_out | a timer under test: Save's message waited out |
| 4.07 | 0.00 | 4.07 | 0.00 | `ui/test_redraw_fault.py` test_the_scenarios_pass_in_their_own_process_and_leave_the_suites_temporary_folder_alone | a child process: the Redraw scenarios in their own process |
| 3.84 | 0.00 | 3.84 | 0.00 | `unit/test_nightly.py` test_mutmut_2_5_1_runs_here_on_the_throwaway_copy_and_leaves_the_checkout_untouched | a child process: mutmut on a throwaway copy |

#### The small-screen gate (1024 x 728, 768 passed in 747.2 s)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 11.05 | 0.00 | 11.05 | 0.00 | `ui/test_handson_caret.py` test_a_field_with_the_keyboard_blinks_only_without_the_probe | a timer under test: the caret's blink watched for seconds in a child app |
| 9.30 | 0.17 | 9.09 | 0.04 | `ui/sketch/test_sketch_chunk5_status.py` test_rotates_message_is_still_on_screen_8_s_after_ok_and_goes_when_l_starts_the_line_tool | a timer under test: the message still shown 8 s after OK |
| 9.13 | 0.18 | 8.91 | 0.05 | `ui/sketch/test_chunk6b_refusals.py` test_a_table_refusal_stays_past_the_old_timer_and_goes_with_the_next_edit_taken | a timer under test: the refusal kept past the old 5 s timer |
| 8.79 | 0.18 | 8.58 | 0.04 | `ui/sketch/test_chunk6b_refusals.py` test_a_value_boxs_refusal_stays_past_the_old_timer_and_goes_once_the_box_holds_a_valid_val | a timer under test: the refusal kept past the old 5 s timer |
| 7.70 | 0.17 | 7.48 | 0.05 | `ui/sketch/test_phase2_acceptance.py` test_the_bracket_drawn_and_fully_dimensioned_in_the_window_reads_fully_constrained_with_th | a timing test: the bracket drawn and dimensioned by input, then the padlock timed |
| 4.98 | 0.00 | 4.97 | 0.00 | `ui/test_relaunch.py` test_layout_survives_a_real_quit_and_relaunch | a child process: the app quit and launched again |
| 4.95 | 0.14 | 4.78 | 0.03 | `ui/test_step_open.py` test_window_responds_while_the_worker_reads | a child process: the STEP worker read while the window answers |
| 4.69 | 0.00 | 4.69 | 0.00 | `ui/test_relaunch.py` test_the_launchs_empty_design_starts_in_the_default_unit | a child process: the app quit and launched again |
| 4.63 | 0.12 | 4.46 | 0.05 | `ui/test_benchmark.py` test_benchmark_navigation_frame_rate | a timing test: frames timed twice, the better kept (B7) |
| 4.19 | 0.13 | 4.03 | 0.03 | `ui/test_save.py` test_save_shows_a_status_message_that_times_out | a timer under test: Save's message waited out |
| 4.09 | 0.00 | 4.09 | 0.00 | `ui/test_redraw_fault.py` test_the_scenarios_pass_in_their_own_process_and_leave_the_suites_temporary_folder_alone | a child process: the Redraw scenarios in their own process |
| 3.62 | 0.18 | 3.37 | 0.07 | `ui/sketch/test_sketch_chunk4_inference.py` test_a_line_tool_move_at_400_entities_stays_within_the_spike_limits | a timing test: each case timed twice (decision 168) |
| 3.47 | 0.17 | 3.25 | 0.05 | `ui/sketch/test_parameter_units.py` test_the_value_column_reads_in_the_designs_unit_whatever_the_rows_own_unit | the Parameters dialog's table edited cell by cell by real input |
| 3.35 | 0.17 | 3.13 | 0.04 | `ui/sketch/test_parameter_units.py` test_a_text_row_keeps_what_was_typed_as_quoted_text_and_a_number_cannot_take_it | the Parameters dialog's table edited cell by cell by real input |
| 3.35 | 0.17 | 3.13 | 0.04 | `ui/sketch/test_parameter_units.py` test_no_unit_fits_its_column_and_a_row_added_with_a_number_changes_kind_by_its_unit_list | the Parameters dialog's table edited cell by cell by real input |
| 3.18 | 0.00 | 3.17 | 0.00 | `ui/test_modal_watchdog.py` test_a_test_that_leaves_a_modal_box_open_fails_in_seconds_naming_it | a timer under test: the modal watchdog's wait |
| 2.96 | 0.18 | 2.72 | 0.05 | `ui/sketch/test_sketch_timing.py` test_painting_dimensions_per_frame_stays_within_the_spike_limits | a timing test: each case timed twice (decision 168) |
| 2.89 | 0.18 | 2.68 | 0.04 | `ui/sketch/test_sketch_chunk4_shapes.py` test_tangent_circles_shade_their_discs_and_the_regions_round_them | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.74 | 0.17 | 2.52 | 0.04 | `ui/sketch/test_parameter_units.py` test_a_bare_number_typed_in_a_rows_expression_takes_the_rows_own_unit | the Parameters dialog's table edited cell by cell by real input |
| 2.67 | 0.17 | 2.45 | 0.05 | `ui/sketch/test_chunk6b_point_marker.py` test_a_clicked_points_marker_is_drawn_whole_wherever_it_stands | the app's own work by real input (window, solve, paint): no fixed wait found |

#### Hosted run 900 (43995804328), headless, 2378 passed in 563.61 s (pytest's `--durations=20` lists the job's 20 slowest phases, so a phase not among them is `-` and a test's total is the sum of its listed phases)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 94.03 | - | 94.03 | - | `unit/sketch/test_modify_random_order.py` test_the_modify_tools_in_random_order_never_crash_dangle_or_degenerate_and_reload_the_same | solver work: twelve seeds of 45 random edits each |
| 22.48 | - | 22.48 | - | `unit/sketch/test_dimensions.py` test_a_parameter_change_takes_the_value_only_path_within_the_spike_limits[400] | a timing test: each case timed twice (decision 168) |
| 18.46 | - | 18.46 | - | `unit/sketch/test_pieces.py` test_an_imported_sketch_solves_and_diagnoses_within_the_spike_limits[8000-one_fixed_outlin | a timing test: each case timed twice (decision 168) |
| 13.68 | - | 13.68 | - | `unit/test_static_checks.py` test_pyright_finds_nothing_in_jjcad_core_beyond_the_baseline | a child process: pyright over `jjcad/core` |
| 11.34 | - | 11.34 | - | `unit/sketch/test_sketch_properties.py` test_the_sketch_editor_keeps_its_invariants_through_random_edits | solver work: random edits with the invariants checked after each |
| 10.69 | - | 10.69 | - | `unit/test_kb_gen.py` test_rendering_twice_gives_the_same_text | the whole KB rendered twice |
| 9.66 | - | 9.66 | - | `unit/test_session_start.py` test_a_model_out_of_usage_passes_its_route_to_the_other_model_or_makes_it_wait | a temporary git repository per test (copied from one per module since M-R8) and git calls |
| 9.32 | - | 9.32 | - | `unit/sketch/test_fixed_constants.py` test_holding_fixed_geometry_as_constants_changes_no_dof_redundancy_or_conflict[a free line | solver work: each case solved with its fixed geometry held and not held |
| 8.77 | - | 8.77 | - | `unit/test_meshes.py` test_benchmark_mesh_has_a_million_triangles | the million-triangle mesh built; nothing is timed |
| 8.32 | - | 8.32 | - | `unit/test_session_start.py` test_a_prompt_whose_header_names_no_route_or_two_stops_the_task | a temporary git repository per test (copied from one per module since M-R8) and git calls |
| 8.30 | - | 8.30 | - | `unit/test_session_start.py` test_the_task_starts_a_prompt_of_its_own_route_on_the_model_and_effort_its_header_names | a temporary git repository per test (copied from one per module since M-R8) and git calls |
| 8.00 | - | 8.00 | - | `unit/test_ui_durations.py` test_the_committed_file_names_at_least_nine_tenths_of_the_collected_ui_tests | a child pytest collecting every UI test |
| 6.29 | - | 6.29 | - | `unit/test_locks.py` test_a_pytest_run_that_collects_a_ui_test_waits_for_the_desktop_unless_its_parent_holds_it | a child pytest run that waits on the desktop lock |
| 5.95 | - | 5.95 | - | `unit/test_kb_gen.py` test_blocks_carry_nothing_machine_specific | the whole KB rendered twice |
| 5.46 | - | 5.46 | - | `unit/sketch/test_dxf_export.py` test_r12_keeps_lines_arcs_and_circles_within_a_millionth_and_its_polylines_within_a_tenth | DXF files written and read back |
| 5.22 | - | 5.22 | - | `unit/test_errors.py` test_the_catalogue_is_dotted_codes_each_with_one_line_and_none_is_unused | a scan of every source file's syntax tree |
| 5.12 | - | 5.12 | - | `unit/test_nightly.py` test_the_mutation_tests_are_the_headless_files_the_quick_gates_map_finds_reaching_the_modu | the quick gate's import map built over the source |
| 4.91 | - | 4.91 | - | `unit/test_nightly.py` test_mutmut_2_5_1_runs_here_on_the_throwaway_copy_and_leaves_the_checkout_untouched | a child process: mutmut on a throwaway copy |
| 4.88 | - | 4.88 | - | `unit/test_kb_gen.py` test_every_committed_block_is_fresh | the whole KB rendered twice |
| 4.27 | - | 4.27 | - | `unit/sketch/test_pieces.py` test_an_imported_sketch_solves_and_diagnoses_within_the_spike_limits[8000-free_slots] | a timing test: each case timed twice (decision 168) |

#### Hosted run 900 (43995804328), ui shard 1, 249 passed in 445.43 s (pytest's `--durations=20` lists the job's 20 slowest phases, so a phase not among them is `-` and a test's total is the sum of its listed phases)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 20.67 | - | 20.67 | - | `ui/test_benchmark.py` test_benchmark_navigation_frame_rate | a timing test: frames timed twice, the better kept (B7) |
| 5.02 | - | 5.02 | - | `ui/test_relaunch.py` test_layout_survives_a_real_quit_and_relaunch | a child process: the app quit and launched again |
| 4.90 | - | 4.90 | - | `ui/test_step_open.py` test_window_responds_while_the_worker_reads | a child process: the STEP worker read while the window answers |
| 3.76 | - | 3.76 | - | `ui/sketch/test_sketch_chunk4_inference.py` test_a_line_tool_move_at_400_entities_stays_within_the_spike_limits | a timing test: each case timed twice (decision 168) |
| 3.32 | - | 3.32 | - | `ui/sketch/test_parameter_units.py` test_the_value_column_reads_in_the_designs_unit_whatever_the_rows_own_unit | the Parameters dialog's table edited cell by cell by real input |
| 3.27 | - | 3.27 | - | `ui/sketch/test_sketch_chunk4_shapes.py` test_tangent_circles_shade_their_discs_and_the_regions_round_them | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.95 | - | 2.95 | - | `ui/sketch/test_sketch_chunk3_parameters.py` test_the_table_opens_from_the_sketch_tab_add_row_by_typing_expressions_rename_delete_and_a | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.78 | - | 2.78 | - | `ui/sketch/test_sketch_chunk4_text.py` test_the_height_is_a_model_parameter_and_the_frame_takes_a_dimension | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.65 | - | 2.65 | - | `ui/sketch/test_sketch_chunk2_palette.py` test_the_palette_minimizes_to_its_title_bar_and_comes_back_by_a_click_reset_layout_or_the_ | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.44 | - | 2.44 | - | `ui/sketch/test_chunk6b_comb_settings.py` test_a_second_spline_s_dialog_works_and_a_deleted_spline_takes_the_command_back | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.42 | - | 2.42 | - | `ui/test_status_bar.py` test_status_bar_labels_fit_without_overlap_at_1366_by_768 | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.41 | - | 2.41 | - | `ui/sketch/test_probe.py` test_the_probe_reading_the_origin_planes_lights_none_when_the_pointer_has_no_place_on_the_ | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.35 | - | 2.35 | - | `ui/sketch/test_insert_svg.py` test_the_manipulator_s_drags_write_the_fields_and_the_same_values_typed_give_the_same_geom | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.33 | - | 2.33 | - | `ui/sketch/test_sketch_chunk3_value_box.py` test_escape_keeps_the_measured_value_a_unit_a_name_an_expression_and_name_equals_value | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.11 | - | 2.11 | - | `ui/test_layout.py` test_layout_is_written_shortly_after_a_change_so_a_crash_loses_nothing | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.08 | - | 2.08 | - | `ui/sketch/test_parameter_units.py` test_a_number_waiting_for_apply_takes_the_unit_the_row_shows_whichever_cell_was_typed_firs | the Parameters dialog's table edited cell by cell by real input |
| 2.06 | - | 2.06 | - | `ui/sketch/test_sketch_chunk2.py` test_dragging_a_free_endpoint_stretches_the_line_live_and_is_one_undo_step | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.04 | - | 2.04 | - | `ui/sketch/test_sketch_chunk4_text.py` test_edit_text_and_explode_text_from_the_right_click_list | the app's own work by real input (window, solve, paint): no fixed wait found |
| 1.95 | - | 1.95 | - | `ui/test_e2e_window.py` test_window_survives_navigation_dock_and_resize_interactions | the app's own work by real input (window, solve, paint): no fixed wait found |
| 1.93 | - | 1.93 | - | `ui/sketch/test_chunk6b_comb_settings.py` test_cancel_and_esc_take_the_command_back_the_comb_off_and_its_settings_as_they_were | the app's own work by real input (window, solve, paint): no fixed wait found |

#### Hosted run 900 (43995804328), ui shard 2, 254 passed in 672.19 s (pytest's `--durations=20` lists the job's 20 slowest phases, so a phase not among them is `-` and a test's total is the sum of its listed phases)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 9.49 | - | 9.49 | - | `ui/sketch/test_chunk6b_refusals.py` test_a_table_refusal_stays_past_the_old_timer_and_goes_with_the_next_edit_taken | a timer under test: the refusal kept past the old 5 s timer |
| 9.40 | - | 9.40 | - | `ui/test_redraw_fault.py` test_the_scenarios_pass_in_their_own_process_and_leave_the_suites_temporary_folder_alone | a child process: the Redraw scenarios in their own process |
| 8.98 | - | 8.98 | - | `ui/sketch/test_chunk6b_refusals.py` test_a_value_boxs_refusal_stays_past_the_old_timer_and_goes_once_the_box_holds_a_valid_val | a timer under test: the refusal kept past the old 5 s timer |
| 7.23 | - | 7.23 | - | `ui/sketch/test_probe.py` test_the_probe_reading_the_origin_planes_leaves_no_origin_plane_lit | the app's own work by real input (window, solve, paint): no fixed wait found |
| 7.04 | - | 7.04 | - | `ui/sketch/test_sketch_timing.py` test_painting_dimensions_per_frame_stays_within_the_spike_limits | a timing test: each case timed twice (decision 168) |
| 5.69 | 2.64 | 3.05 | - | `ui/sketch/test_sketch_steps_taken_back.py` test_a_previewed_or_failed_sketch_step_leaves_the_windows_sketch_as_it_was | set-up 2.64 s on the runner, 0.18 s in the local record: the runner's own pause |
| 4.68 | - | 4.68 | - | `ui/sketch/test_parameter_units.py` test_a_bare_number_typed_in_a_rows_expression_takes_the_rows_own_unit | the Parameters dialog's table edited cell by cell by real input |
| 4.62 | - | 4.62 | - | `ui/sketch/test_chunk6b_point_marker.py` test_a_clicked_points_marker_is_drawn_whole_wherever_it_stands | the app's own work by real input (window, solve, paint): no fixed wait found |
| 4.32 | - | 4.32 | - | `ui/test_box_selection.py` test_full_window_box_over_the_benchmark_scene_does_not_stall | a stall check over the million-triangle scene |
| 4.17 | - | 4.17 | - | `ui/test_layout.py` test_layout_comes_back_after_close_and_relaunch_and_reset_returns_to_default | the app's own work by real input (window, solve, paint): no fixed wait found |
| 3.89 | - | 3.89 | - | `ui/test_layout.py` test_maximized_window_comes_back_maximized_with_its_normal_size | the app's own work by real input (window, solve, paint): no fixed wait found |
| 3.42 | - | 3.42 | - | `ui/test_picking_scale.py` test_picking_at_display_scale[150pct] | the window at a display scale, a child app |
| 3.06 | - | 3.06 | - | `ui/sketch/test_sketch_chunk2_palette.py` test_show_boxes_act_on_the_screen_and_are_saved_with_the_sketch | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.93 | - | 2.93 | - | `ui/sketch/test_sketch_chunk4_polygon_slot_ellipse.py` test_overall_and_center_point_slots_take_typed_values | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.87 | - | 2.87 | - | `ui/sketch/test_sketch_chunk3_dimension_tool.py` test_two_lines_angle_by_text_position_parallel_lines_and_point_to_line | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.76 | 2.76 | - | - | `ui/sketch/test_sketch_chunk1.py` test_tool_key_outside_a_sketch_starts_create_sketch_then_the_tool | set-up 2.76 s on the runner, 0.18 s in the local record: the runner's own pause |
| 2.75 | - | 2.75 | - | `ui/test_benchmark.py` test_benchmark_mesh_is_not_a_document_body_and_is_not_pickable | the million-triangle benchmark mesh built and shown; nothing is timed |
| 2.66 | - | 2.66 | - | `ui/sketch/test_sketch_chunk4_spline.py` test_curvature_tool_joins_the_spline_to_the_line_with_its_badge_departure_30 | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.63 | - | 2.63 | - | `ui/sketch/test_chunk6b_comb_settings.py` test_esc_from_the_canvas_another_dialog_and_finish_sketch_close_it_as_cancel | the app's own work by real input (window, solve, paint): no fixed wait found |

#### Hosted run 900 (43995804328), ui shard 3, 247 passed in 547.4 s (pytest's `--durations=20` lists the job's 20 slowest phases, so a phase not among them is `-` and a test's total is the sum of its listed phases)

| s | set-up | call | teardown | test | cause |
|---|---|---|---|---|---|
| 11.72 | - | 11.72 | - | `ui/test_handson_caret.py` test_a_field_with_the_keyboard_blinks_only_without_the_probe | a timer under test: the caret's blink watched for seconds in a child app |
| 11.08 | - | 11.08 | - | `ui/test_relaunch.py` test_the_launchs_empty_design_starts_in_the_default_unit | a child process: the app quit and launched again |
| 11.03 | - | 11.03 | - | `ui/sketch/test_phase2_acceptance.py` test_the_bracket_drawn_and_fully_dimensioned_in_the_window_reads_fully_constrained_with_th | a timing test: the bracket drawn and dimensioned by input, then the padlock timed |
| 9.24 | - | 9.24 | - | `ui/sketch/test_sketch_chunk5_status.py` test_rotates_message_is_still_on_screen_8_s_after_ok_and_goes_when_l_starts_the_line_tool | a timer under test: the message still shown 8 s after OK |
| 4.19 | - | 4.19 | - | `ui/test_save.py` test_save_shows_a_status_message_that_times_out | a timer under test: Save's message waited out |
| 3.28 | - | 3.28 | - | `ui/test_modal_watchdog.py` test_a_test_that_leaves_a_modal_box_open_fails_in_seconds_naming_it | a timer under test: the modal watchdog's wait |
| 2.93 | - | 2.93 | - | `ui/test_picking_scale.py` test_picking_at_display_scale[100pct] | the window at a display scale, a child app |
| 2.84 | - | 2.84 | - | `ui/sketch/test_parameter_units.py` test_no_unit_fits_its_column_and_a_row_added_with_a_number_changes_kind_by_its_unit_list | the Parameters dialog's table edited cell by cell by real input |
| 2.78 | - | 2.78 | - | `ui/test_picking_scale.py` test_picking_at_display_scale[125pct] | the window at a display scale, a child app |
| 2.74 | - | 2.74 | - | `ui/sketch/test_parameter_units.py` test_a_text_row_keeps_what_was_typed_as_quoted_text_and_a_number_cannot_take_it | the Parameters dialog's table edited cell by cell by real input |
| 2.68 | - | 2.68 | - | `ui/test_layout.py` test_layout_survives_a_plugin_loading | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.63 | - | 2.63 | - | `ui/sketch/test_sketch_chunk4_arcs.py` test_center_point_arc_preview_holds_its_sweep_through_a_pause_after_an_endpoint_snap | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.38 | - | 2.38 | - | `ui/sketch/test_sketch_chunk5_dialog_fit.py` test_a_palette_the_user_minimized_stays_minimized_and_a_panel_with_no_minimize_keeps_its_r | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.34 | - | 2.34 | - | `ui/sketch/test_chunk6b_dialog_column.py` test_after_insert_dxf_with_no_sketch_the_next_sketch_shows_the_column_as_it_would_with_no_ | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.30 | - | 2.30 | - | `ui/sketch/test_chunk6b_parameters_dialog.py` test_a_driven_row_reads_the_design_as_it_now_stands_after_each_automatic_update | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.27 | - | 2.27 | - | `ui/sketch/test_sketch_chunk4_shapes.py` test_two_tangent_circle_with_radius_8_touches_both_lines_and_refuses_an_arc | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.24 | - | 2.24 | - | `ui/sketch/test_sketch_chunk4_arcs.py` test_the_parameters_table_takes_a_sweep_as_an_angle | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.17 | - | 2.17 | - | `ui/sketch/test_sketch_chunk2_palette.py` test_a_minimized_palette_stays_minimized_after_a_restart_and_reset_layout_expands_it | the app's own work by real input (window, solve, paint): no fixed wait found |
| 2.14 | - | 2.14 | - | `ui/sketch/test_sketch_timing.py` test_redisplaying_the_active_sketch_per_frame_stays_within_the_spike_limits | a timing test: each case timed twice (decision 168) |
| 2.13 | - | 2.13 | - | `ui/sketch/test_sketch_chunk4_parameters.py` test_a_row_clicked_then_a_tool_letter_starts_nothing_and_f2_still_edits | the app's own work by real input (window, solve, paint): no fixed wait found |

## Why a code change's quick gate takes about 15 minutes

`gate.py quick` runs the test files the change reaches (`tools/gate_map.py`'s import map, cut to the files whose tests ran the changed functions at the last full run, `tools/gate_reach.py`), the smoke set, every changed test file and a changed UI test again at 1024 x 728, then `kb_gen --check` and the static checks (decision 261 added the idle-input wait for a run that reaches a UI test). Every UI test builds the whole window, so a change to almost any module under `jjcad` reaches almost every UI test, and the UI tests are 760 of the full gate's 1108 test-seconds: the four code-change quick gates of 2026-11-16 ran 934 to 2582 tests in 794 to 936 s, of a full gate's 1122. The quick gate is the UI tier with the reached headless files beside it; it gets faster as the UI tests do, and only a narrower reach (which gate runs when) would make it much shorter.

## CI3: 43 UI tests and 530 seconds between runs 764 and 775

The jump is between runs 764 (`b5c753e`, ui 660 passed in 1243.51 s) and 768 (`f7e20dd`, ui 679 in 1786.54 s); run 775 (`ea9895e`) read 703 in 1773.21 s. Timed from each test's `-v` line in the two logs: the 19 tests added in between (item N30's `test_insert_dxf_preview.py`) took 56.9 s; the 659 tests in both runs took 1230.5 s, then 1713.8 s, every file 35 to 45 per cent slower, on the same runner image (`windows-2025-vs2026` 20261103.298.1) and Mesa 26.2.4, while the headless job moved 7 per cent (439.74 s, then 471.33 s). The one change those 659 tests all meet, N30's status-bar refit, costs nothing measurable on this PC (above). The same 655 tests took 1222.3 s in run 764, 1702.9 s in 768 and 1411.3 s in 900 (three shards on three machines): the hosted machines' speed varies from run to run by hundreds of seconds, and no code cause was found. Gone in effect: since item M-Q the UI tests run in three shards side by side (run 897's run took 13 minutes), and the timings file is now re-recorded (below).

## The fixes

| Fix | Saving measured | What still checks the same |
|---|---|---|
| `toolbar_run` (`tests/ui/sketch/conftest.py`) looks for the drop-down every 10 ms from the click on, not after a fixed 150 ms and then every 50 ms; a submenu every 10 ms, not 50; a deleted drop-down counts as closed | the 131-test sample 100.9 s to 97.0 s (40 picks: 14.8 s to 10.6 s) | the 150 ms and 100 ms after a menu shows stay, so the pixels are read where they were before (the dark theme's fade-in runs about 0.4 s); with every entry's label stubbed blank the same tests fail before and after (2 failed, 20 passed) |
| `test_session_start.py`: the repository and its origin built once a module per route, each test given a copy | 73.7 s of test time to 45.6 s | the same commits, shas and files; with the check stubbed to GO, 32 of 38 fail |
| `test_planner_check.py`: the repository built once a module, each test given a copy | 20.6 s to 13.2 s | with no hand-off found (stubbed), 4 of 15 fail |
| `tests/ui/.test_durations` re-recorded from run 900 (`tools/ui_durations.py`) | at run 900's times, 438, 652 and 532 s of tests under the old file, 541 each under the new; run 902 on the new file still took 692.79, 644.64 and 529.49 s (each shard's machine its own speed): no hosted saving shown | the same tests in each run, dealt out by time |

Tried and dropped: a wait for two equal reads of the drop-down's pixels in place of the 150 ms (the dark theme's count kept changing for about 0.4 s: 17 reads a pick, 0.49 s against 0.37).

## Left as they are

Each would check less if it ran faster: the tests of a timer (the caret's blink, 11 s; a message 8 s after OK, 9 s; a refusal past the old timer, 9 s twice; Save's message, 4 s), the tests in a child process (the relaunch, the Redraw scenarios, the STEP worker), the timing tests (each case timed twice, decision 168), the random-order test's twelve seeds (52.8 s here, 94 s hosted), the hands-on guard's fresh import of every script for each of its 96 tests (21 s of set-up; it keeps each test's module state its own), the Move Type list's 250 ms (its opening animation, with no state to wait on).

## For Dwayne: savings that need a decision

| Proposal | Figure | Why it is not built |
|---|---|---|
| Run the headless tests in parallel (pytest-xdist, four workers) | the headless tiers are 348 of the full gate's 1108 test-seconds and 563.61 s of hosted run 900's headless job; about 4 minutes off each full gate, more on the runner | a new dependency (decision 326); KB B31 dropped xdist once for the solver figures' timing tests; not taken: decision 328 (a new dependency and a second way for a test to fail (order and shared files) for 4 of about 18 minutes); taken since by decision 549 (b) as item M-R25, once the headless tests were over half of a full gate: eight workers, the tests marked `timing` one at a time after them ("The headless tests across workers" below) |
| One window shared by the UI tests of a file | the UI tests' set-up and teardown are 163 s of a full gate (127 + 36) and of each code change's quick gate | it changes what the tests share (a test's window state would carry into the next); not taken: decision 328 (a test could pass or fail on what the test before it left in the window: isolation given up) |
| One full gate for a group of items | 18.7 minutes a gate; 16 full gates on 2026-11-16 | a change to which gate runs when (decision 326's options); not taken: decision 328 (a break is found later and no longer names its item (decision 186 stands)) |
| Gates only while Dwayne is away from the PC | the idle-input wait took 18.2 of 2026-11-16's full-gate minutes | a change to which gate runs when; not taken: decision 328 (no quality lost, but it ties the build to his absence for little gain; the idle-input check already keeps him safe) |
| A code change's quick gate reaching only the UI tests whose code the change touches | about 12.5 of a quick gate's 13.5 to 15.9 minutes are the UI tier | a change to which gate runs when; not taken: decision 328 (decision 261 put the UI tests there because faults escaped without them); taken since in part by decision 549 (a) as item M-R24's bounded tier, the reached UI tests in the item's full gate |

## The minutes after

| Gate | Before | After | Source |
|---|---|---|---|
| Full gate | 3146 passed in 1122.33 s; 1107.96 test-seconds | 3146 passed in 1056.51 s; 1045.17 test-seconds | `.gate/durations/full-20261116-210133-677796.json` on `b548864`'s tree |
| Small-screen gate | 768 passed in 747.2 s | 768 passed in 730.03 s | `.gate/durations/screen-20261116-211912-546973.json` |
| The UI tier, what a code change's quick gate mostly runs | 760.2 test-seconds | 738.3 test-seconds | the two full records |
| Hosted, the UI shards (run 900 on `aca419a`; run 902 on `b548864`, the timings re-recorded) | 445.43, 672.19 and 547.4 s; the run waits for the slowest | 692.79, 644.64 and 529.49 s (250, 248 and 252 tests; the run 13 min 38 s): the tests are now dealt out evenly by run 900's times, but the three machines' speeds differed by more than the old split's imbalance, so no hosted saving is shown | `python tools/run_count.py 43995804328` and `44003684894` |

No code change's quick gate ran in this item after the fixes; its figure is the UI tier's above and the next such run's line in `.gate/runs.jsonl`.

## The headless tests across workers

Item M-R25 (decision 549 (b), session PP66, 2026-12-11). At the base (`d0af5e2`'s full gate, `.gate/durations/full-20261210-163635-625306.json`) the headless tests took 1327.3 of the 2493.5 test-seconds, over half where 2026-11-16's record gave a third: the checkers' own tests had grown. The headless tests not marked `timing`, 4279 of them, by the number of workers on this PC (12 cores, 24 threads, 31.1 GB), each figure the largest commit of the whole run by its job object:

| Workers | Time | Memory of all the run's processes | Largest process |
|---|---|---|---|
| 8 | 314.11 s, then 256.68 s | 10,651 MB | 1,464 MB |
| 12 | 231.97 s | 15,416 MB, half the machine | 1,471 MB |

Eight are used: twelve save under a minute and a half and leave no room under the run's memory ceiling (half the machine, 15,946 MB). How a level runs: [09-testing-and-verification.md](../kb/09-testing-and-verification.md) section 3.1. The proof the item passed on, and its detector at the two build items after it:

1. `python tools/gate.py full --serial` (the same two runs with no worker) and `python tools/gate.py full` on one tree give one count. Copy the first one's recording before the second (`.gate/reach-pending/full-*.json`, or `.gate/reach.json` once a commit holds the tree); `python tools/gate_reach.py holds <serial> <across>` then names every function a test file ran in one process that no worker saw it run, and says "0 test file(s) short".
2. With three planted faults, one of them in a file whose tests several workers share, both name the same failed tests (`failed` in `.gate/runs.jsonl`).
3. `tools/spikes/timing_margins.py` reads each timing test's figure against its limit with the timing tests run one at a time, the faster of two runs.
