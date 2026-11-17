# Hand-off note: build session PP13 (Phase 2.5: decisions 328 to 339, M-R4 blocked again, E5b's decision 338 fix, M-R9, M-R10), 2026-11-17

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 339 and S1 to S81 of `docs/status/phase-2-5-decisions.md` in force; M1 to M14. Decisions 328 to 339 recorded with their edits (`345348d`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. First request 97,523 tokens (9.75 percent); about 85 percent at the hand-off; no summary of the context.
- Decision 329's seven drop-down label checks read the label's own columns (`06aa352`); E5b passed again for decision 338 (three rounds, S73 to S77); M-R9 passed (three rounds, M13, S78 to S80); M-R10 passed (two rounds, M14, S81, S82).
- M-R4 blocked again on queue row Q18 (S72). No red run (907 to 917 green).

## Items left

- E5c to E5f, E20, E6b, E8, E17, E9, E10 (route B, E20 route F); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out; M-R4 blocked (Q18).

## Open points for Dwayne

- For Dwayne: queue row Q18 (M-R4: the start is 9.75 percent before anything is read).
- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For the planner chat: M-R9's step took 9.2 minutes on E5b's lines, over decision 330's 5 (M13).
- For the planner chat: a line from 1e-7 to 1e-6 mm is refused as unsolved (JOIN_TOLERANCE, S73).
- For E5c's builder: copy E5b's shape (`create_ops`, `operate`, `build_given`); the Dimension half of E5b's first test is E5c's (S62).
- For E5e's builder: decision 337 (a typed size never refused by the 2-pixel rule; S70's Circle); the 3-Tangent nearest circle under the limit (S76 (4)).
- For E6b's builder: wrong-cause words of the tangent circles under the limit (S76 (2), S77 (1)); a 3-point circle's "in a line" under 2.4e-5 mm (S75 (2)); Text's refused solve (S65); a fix offered with no values (S58, note 8).
- For E8's builder: Undo's `Result.changed` is empty; a typed STEP open waits on the caller's thread (S58); `permission.py` trusts `_asked_for` alone (S60).
- For E5d's builder: a d-number a window tool takes outside a transaction for an edit it refuses stays held (S66).
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's bare `nightly.py` lines (S80 (3)); the KB's `file:line` citations into the files E3b to E5b and M-R9 changed; the deep steps by event before the merge (the MERGE block).
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5b's three rounds: 5, 5 and 3 notes (S75 to S77); M-R9's three rounds: 12, 5 and 7 notes (S78 to S80); M-R10's round 1: 11 notes (S81), round 2: 6 notes (S82); decision 329's round: 4 notes, 3 taken (the report).

## Method changes

- M13: the item routine's step 2a runs mutation on an item's changed core lines (`tools/mutate_lines.py`, `tools/line_hits.py`); nightly.py's steps by event keep the session's mark (`1754584`, `332b55b`, `eaab5e2`).
- M14: the commit guard reports an existing test's assertions changed with product code and no "Test changed:" line; the reviewer reads the reports first (`aac762b`, `23793d3`).
