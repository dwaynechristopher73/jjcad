# Hand-off note: build session PP6 (Phase 2.5: item E3b, the record of commands), 2026-11-15

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 315 and S1 to S44 of `docs/status/phase-2-5-decisions.md` in force; M1 to M6. Decisions 316 to 318 are the planner's file's, for session PP7's first docs commit (S44).
- The session read Fable 5.2 (`claude-fable-5-2`) at effort xhigh at its start and high from about its 62nd request (S43). No summary of the context; the reading at the hand-off was 54 percent.
- Step 0: no decision above 315 in the planner's file; run 862's counts recorded.
- E3b passed (`d319a6d`, `026d862`): `jjcad/core/journal.py`, one JSON line for each committed step in `<data folder>/journal`; `history.list`, `history.diff`; `journal.replay`; API 1.23.0.
- Replay parity (the SPEC's guard 2): `tests/replay_parity.py`, a wrapper in `tests/ui/conftest.py`; 73 of 759 UI tests compared, the list `tests/ui/replay_parity.txt`, its floor in `tests/unit/test_replay_parity.py`.
- One reviewer round on E3b: 2 majors, each fixed test first; nine notes taken, five answered (S42). No red run (863 to 865 green).
- `p25c1` step 1 by real input PASS, two new views promoted; `handson_check.py --all` after the fixes: 706 views PASS, none moved.
- E4 is in progress in the item list with nothing of it written (S44); E1b was not started.

## Items left

- 24 items, in `docs/progress/items.json`'s order: E4 (in progress, from its beginning), E1b; E5a, E5b, M-R4, E5c to E5f, E6b, E8, E17, E9, E10, E11, E12, E13, E19, E14, E15; M-R1, M-R2, M-R6; E16 in the close-out.

## Open points for Dwayne

- For Dwayne: leave the mouse still during a full gate; `.gate/dwayne-here` holds a gate while you work.
- For PP7: record decisions 316 to 318 from the planner's file first; model and effort as decision 318 says.
- For E4's builder: a command not of class edit that pushes undo steps is recorded as changing nothing (S42).
- For E1b's builder: Box's and Fillet's Phase 0 callbacks push onto an `UndoStack` and write no journal line (S42).
- For the planner chat: whether a refused `/compact` puts the settings file's effort line back over a typed `/effort` (S43 (a)).
- For E5's builders: after tools move onto `execute`, run `tests/ui` with `JJCAD_REPLAY_PARITY=update` and raise `FLOOR` (KB 09, section 5).
- For E5a's builder: a command that opens or makes a design is the new design's first journal line; a save, a sketch entered or left, a withdrawn step and `mark_dirty` are untyped lines until typed (S41 (e), S42).
- For E5b's and E5c's builders: `p25c1` step 1 gains its replay with no window (S41 (o)).
- For E1b's and E5's builders: nothing guards `do_undo`, `withdraw`, `save` or a new document called inside an open transaction (S32).
- For E5f's builder: a `Group` is never provisional (S32). For E5's: Box and Fillet are refused in a sketch by their `execute`, their search rows not greyed.
- For the close-out: 72 KB `file:line` citations point into the files E3b changed (`python tools/kb_gen.py --refs d007070`).
- For the planner chat: M-R4 has its second usage line in this session's report.
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E3b's fourteen notes: nine taken in `026d862`, five answered (S42).

## Method changes

- None (no M-entry). Not committed: a scratch plant runner (a JSON list of one-text edits and the tests each must fail, the file put back in `finally`) served the fail-first runs.
