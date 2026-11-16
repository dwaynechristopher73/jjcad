# Hand-off note: build session PP7 (Phase 2.5: the method items M-R1, M-R2 and M-R6), 2026-11-15

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 318 and S1 to S52 of `docs/status/phase-2-5-decisions.md` in force; M1 to M10. Decisions 316 to 318 recorded with their edits (S45); Fable 5.2's settings line at medium (`7e21753`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context; the reading at the hand-off was 61 percent.
- M-R1 passed (`57414fc`, `46eae3b`): each open item's route in `items.json` and its SPEC heading; a prompt holds one route at one level and names `/model` and `/effort` in its header (`tools/routes.py`).
- M-R2 passed (`5157b83`, `67a00e3`): the start check's twelfth stop reads the route, the session's model and effort and the out marks (`tools/model_out.py`); a task for each route.
- M-R6 passed (`5b9d7d6`, `3af6581`, `bcbddff`): `tools/planner_check.py`, the task `jjcad-planner-check`; the start check's thirteenth stop on unread answers. No task is switched on.
- Reviewer rounds: M-R1 PASS; M-R2 3 majors; M-R6 two rounds (1 blocker and 6 majors, then 2 blockers and 3 majors), each finding fixed test first. No red run (867 to 875 green).

## Items left

- 21 items, in `docs/progress/items.json`'s order: E4 and E1b (route F); E5a, E5b, M-R4, E5c to E5f, E6b, E8, E17, E9, E10 (route B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For Dwayne: this prompt is route F: type `/model claude-fable-5-2` and `/effort medium` before the paste.
- For Dwayne: no scheduled task is on; `docs/testing/build-task.md` and `planner-task.md` have the set-up steps.
- For E4's builder: a command not of class edit that pushes undo steps is recorded as changing nothing (S42).
- For E1b's builder: Box's and Fillet's Phase 0 callbacks push onto an `UndoStack` and write no journal line (S42).
- For the planner chat: carry `planner_check.py answer`'s decisions into a new planner's file (S50 (c)); the planner task's level reads xhigh by the settings (S50 (f)).
- For Dwayne: leave the mouse still during a full gate; `.gate/dwayne-here` holds a gate while you work.
- For E5's builders: after tools move onto `execute`, run `tests/ui` with `JJCAD_REPLAY_PARITY=update` and raise `FLOOR` (KB 09, section 5).
- For E5a's builder: a command that opens or makes a design is the new design's first journal line; a save, a sketch entered or left, a withdrawn step and `mark_dirty` are untyped lines until typed (S41 (e), S42).
- For E5b's and E5c's builders: `p25c1` step 1 gains its replay with no window (S41 (o)).
- For E1b's and E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32).
- For E5f's builder: a `Group` is never provisional (S32). For E5's: Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed.
- For the close-out: 72 KB `file:line` citations point into the files E3b changed (`python tools/kb_gen.py --refs d007070`).
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- M-R1's eight notes: six taken in `46eae3b`, two answered (S47). M-R2's ten: eight taken in `67a00e3`, two answered (S49). M-R6's first round's nine: seven taken in `3af6581`, two answered (S51); its second round's six: four taken in `bcbddff`, two answered (S52).

## Method changes

- M7: the prompt template's context lines at 70 and 85 (decision 317). M8: the route in the records (M-R1). M9: the start check knows the route (M-R2). M10: the planner's check on a schedule (M-R6).
