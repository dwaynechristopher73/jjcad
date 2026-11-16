# Hand-off note: build session PP8 (Phase 2.5: E4 and E1b), 2026-11-16

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 319 and S1 to S56 of `docs/status/phase-2-5-decisions.md` in force; M1 to M10. Decision 319 recorded with its edits (`938c4e2`).
- The session read Fable 5.2 (`claude-fable-5-2`) at effort medium at its start, route F; at high from E4's review on (three majors, decision 318). No summary of the context.
- E4 passed (`5cd36b7`, `74f1241`, `4173066`): `jjcad/core/permission.py` judges a command's class on `execute`, `invoke` and `run`; API 1.24.0; `p25c1` step 3.
- E1b passed (`51e4574`, `0f01129`): `Session.invoke(command_id, params)`, `Session.run` deprecated and checked, `needs.view` for a canvas tool, the counted list; API 1.25.0.
- Reviewer rounds: E4 one round, 3 majors (two fixed test first, one settled in S54), 13 notes; E1b one round, PASS, 14 notes. No red run (877 to 882 green).
- `handson_check.py --all` after E1b: steps 127 PASS, 0 FAIL, 50 NEEDS-HUMAN by design; views 709 PASS, 0 FAIL, 0 NEW-VIEW.

## Items left

- 19 items, in `docs/progress/items.json`'s order: E5a, E5b, M-R4, E5c to E5f, E6b, E8, E17, E9, E10 (route B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For the planner chat: S54 keeps an add-on with an unclassed command refused at load (API 1.24) as an exception to rule 7; confirm or change.
- For the first docs commit: record decisions 320 and 321 from the planner's file (321 confirms S53 (b)).
- For E5a's builder: Save As and exports take `at_risk=overwrites(...)`, judged after `.jjcad` is added; never ask twice (S54).
- For E5's builders: lower `COUNTS` in `tests/unit/test_one_way_through.py` as edits move onto `execute` (S55 (h)).
- For Dwayne: no scheduled task is on; `docs/testing/build-task.md` and `planner-task.md` have the set-up steps.
- For Dwayne: leave the mouse still during a full gate; `.gate/dwayne-here` holds a gate while you work.
- For E12's builder: `p25c1` step 3's other half, a machine-class command of a test add-on typed by its alias (S53 (i)).
- For E8's builder: `Session(allow_destructive=True)` is the start option; the server calls `execute` on the window's thread, with its own source (S54).
- For E5's builders: a non-edit command with an `execute` and a dialog would be asked at `invoke` and again at its collector (S54); `invoke` with values checks in `execute`'s order, and Repeat Last keeps no values (S56).
- For E5d's builder: a pattern tool refused at its dialog would stay connected to the canvas's frame signal (S56 (11)).
- For E5's builders: after tools move onto `execute`, run `tests/ui` with `JJCAD_REPLAY_PARITY=update` and raise `FLOOR` (KB 09, section 5).
- For E5a's builder: a command that opens or makes a design is the new design's first journal line; a save, a sketch entered or left, a withdrawn step and `mark_dirty` are untyped lines until typed (S41 (e), S42); a command not of class edit that pushes undo steps is recorded as changing nothing, and Box's and Fillet's Phase 0 callbacks push onto an `UndoStack` and write no journal line (S42).
- For E5b's and E5c's builders: `p25c1` step 1 gains its replay with no window (S41 (o)).
- For E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32); a `Group` is never provisional (S32); Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed.
- For the planner chat: carry `planner_check.py answer`'s decisions into a new planner's file (S50 (c)).
- For the close-out: the KB's `file:line` citations into the files E3b, E4 and E1b changed (`python tools/kb_gen.py --refs d007070`).
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E4's thirteen notes: seven taken in `4173066`, six answered (S54). E1b's fourteen: nine taken in `0f01129`, five answered (S56).

## Method changes

- None this session.
