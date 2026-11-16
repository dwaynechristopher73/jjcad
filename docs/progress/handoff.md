# Hand-off note: build session PP9 (Phase 2.5: E5a), 2026-11-16

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 322 and S1 to S59 of `docs/status/phase-2-5-decisions.md` in force; M1 to M10. Decisions 320 to 322 recorded with their edits (`b376950`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context; the reading at the hand-off was 66 percent.
- E5a passed (`6632fef`, `568b28b`, `25db9c6`): New, Open, Save, Save As, the units, the parameters, a feature's removal and suppression, Undo, Redo and a sketch's create, edit and finish run the typed way with no window; API 1.26.0; S57 to S59.
- The counted list (`tests/unit/test_one_way_through.py`): 9 push, 48 commit, 1 mark-changed in 22 files (21, 48, 3 in 24 before). The replay-parity list: 164 compared UI tests (73 before).
- Reviewer rounds: E5a two rounds (2 blockers and 2 majors, then 2 blockers and 1 major on the fix), each fixed test first. No red run (884 to 887 green).
- Hands-on after E5a, whole by real input: p2c1, p2c3, p2c6b: steps 56 PASS, 0 FAIL, 18 NEEDS-HUMAN by design; views 217 PASS, 0 FAIL, 0 NEW-VIEW.

## Items left

- 18 items, in `docs/progress/items.json`'s order: E5b, M-R4, E5c to E5f, E6b, E8, E17, E9, E10 (route B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out. E5b was not started: E5a cost about 51 points of the context, and E5b is of its size.

## Open points for Dwayne

- For E5b's builder: a canvas tool is the collector, ending in `invoke(id, values)`; S57 (a) and (b) give the pattern (`collects`, `asked`).
- For E5b's and E5c's builders: `test_parameter_units.py`'s d1 test and `line_sketch` become comparable once Line and Dimension are typed; raise `FLOOR`.
- For E8's builder: Undo's `Result.changed` is empty (its line holds it); a typed STEP open waits on the caller's thread (S58, notes 3 and 10).
- For E6b's builder: a fix offered with no values (`file.save_as`) should start the command's collector (S58, note 8).
- For Dwayne: no scheduled task is on; `docs/testing/build-task.md` and `planner-task.md` have the set-up steps.
- For Dwayne: leave the mouse still during a full gate; `.gate/dwayne-here` holds a gate while you work.
- For E12's builder: `p25c1` step 3's other half, a machine-class command of a test add-on typed by its alias (S53 (i)).
- For E8's builder: `Session(allow_destructive=True)` is the start option; the server calls `execute` on the window's thread, with its own source (S54).
- For E5's builders: a non-edit command with a dialog is asked at `invoke`; its collector passes `asked` (S57 (b)); Repeat Last keeps no values and a run on values is never remembered (S58, major 3).
- For E5d's builder: a pattern tool refused at its dialog would stay connected to the canvas's frame signal (S56 (11)).
- For E5's builders: after tools move onto `execute`, run `tests/ui` with `JJCAD_REPLAY_PARITY=update` and raise `FLOOR` (KB 09, section 5).
- For E5b's builder: a step withdrawn and `mark_dirty` are still untyped lines (S41 (e), S42); a command not of class edit that pushes undo steps is recorded as changing nothing; Box's and Fillet's Phase 0 callbacks push onto an `UndoStack` and write no journal line (S42).
- For E5b's and E5c's builders: `p25c1` step 1 gains its replay with no window (S41 (o)).
- For E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32); a `Group` is never provisional (S32); `edit.undo` and `edit.redo` through `execute` are refused inside one (S57 (d)).
- For the planner chat: carry `planner_check.py answer`'s decisions into a new planner's file (S50 (c)).
- For the close-out: the KB's `file:line` citations into the files E3b, E4, E1b and E5a changed (`python tools/kb_gen.py --refs d007070`).
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5a's round 1, 13 notes: nine taken in `568b28b`, four answered (S58). Round 2, four notes answered (S59).

## Method changes

- None this session.
