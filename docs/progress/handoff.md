# Hand-off note: build session PP19 (Phase 2.5: E5f and M-R4 passed), 2026-11-19

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 349 and S1 to S121 of `docs/status/phase-2-5-decisions.md` in force; M1 to M17. Decisions 347 to 349 recorded at step 0 (`41829e9`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context.
- E5f passed: decision 347's groups (S113); its deep steps' three sketcher faults, older than Phase 2.5, fixed test first (S115 to S117); p25c1 step 1 reads the typed record (S120); hands-on clean (709 views).
- M-R4 passed: the Read first list through `session_brief.py --read-first` and `get_usage` before the planner file (M17); its share projected near 3.5 percent (S121). M16: `items.py start` records a continuing session.

## Items left

- 14 items, in `docs/progress/items.json`'s order: E20 (F); E6b, E21, E8, E17, E9, E10 (B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For the planner chat: S117, the value-only path now diagnoses (400 segments 1.39 s to 2.59 s): keep, or a cheaper check in E14.
- For the planner chat: S118, two tangent limits open (a radial pull at touching ends; a spline's touching end): E14 or a backlog row.
- For the planner chat: S121, M-R4's projected share near 3.5 percent; the next two sessions' readings settle it (decision 325).
- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For E20's builder: S110 note 4 (a file changed or moved between its choice and OK, the preview gone) and note 7 (two journal lines with no no-window test: an outer diversion put back, the provisional flag cleared when kept).
- For E21's builder: six tests compared and not on `tests/ui/replay_parity.txt` (S113); a run with `JJCAD_REPLAY_PARITY=update` adds them, FLOOR with them.
- For E8's builder: S110 note 2, S111 notes 4 and 5, and PP17's: Undo's `Result.changed` is empty, a typed STEP open waits on the caller's thread (S58), `permission.py` trusts `_asked_for` alone (S60), `CommandSpec.example` is not in the registry's export (S102).
- For E6b's builder: decision 342 (a Line under `JOIN_TOLERANCE`, test first); S88 notes 2 and 4; S76 (2), S77 (1), S75 (2), S65, S58 note 8; E5d's notes; E5e's S98 note 2.
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's bare `nightly.py` lines (S80 (3)); the KB's `file:line` citations into the files E3b to E5f, M-R4 and M-R9 changed; the deep steps by event before the merge (the MERGE block).
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103 of chunk 6b) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5f's review of `beacb84` (S116): notes 3 to 7 taken, 1 and 2 answered (S118). M-R4's round 1: 5 notes taken, 6 answered; round 2: 3 notes taken.

## Method changes

- M16 (`0b049dd`): `items.py start` on an item in progress records the continuing session.
- M17 (`46e9cc3`): the Read first list through `session_brief.py --read-first`, the two KB files read beside it; `get_usage` before the planner chat's file.
