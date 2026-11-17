# Hand-off note: build session PP12 (Phase 2.5: M-R8, E5b's decision 327 fix), 2026-11-16

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 327 and S1 to S70 of `docs/status/phase-2-5-decisions.md` in force; M1 to M12. Decisions 326 and 327 recorded with their edits (`f663ce8`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. 12 percent after setup; no summary of the context; about 60 percent at the hand-off.
- M-R8 passed (`aca419a`, `b548864`, `e4eedb6`): every gate keeps each test's durations in `.gate/durations/` (M12); `docs/testing/gate-time.md` holds the lists, CI3, the fixes and the proposals; full gate 1122.33 s to 1056.51 s.
- M-R4 blocked on queue row Q17: 7.0 percent is read before anything, so its 8 percent target is out of the repository's reach (S68).
- E5b passed again for decision 327 (`a2ccc86`, `f32bc22`): an operation given no `scale` refuses only places under 1e-9 mm; the window passes its zoom (tested). No red run (898 to 905 green).

## Items left

- 16 items, in `docs/progress/items.json`'s order: M-R4 (blocked, Q17), E5c to E5f, E6b, E8, E17, E9, E10 (route B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For Dwayne: queue row Q17, M-R4's 8 percent target (plug-ins or 10 percent).
- For Dwayne: the proposals in `docs/testing/gate-time.md` (xdist, a shared window, gate grouping).
- For E5c's builder: copy E5b's shape (`create_ops`, `operate`, `build_given`); the Dimension half of E5b's first test is E5c's (S62).
- For the planner chat: a Length typed under 2 px at the window's zoom makes nothing (S69 (d)).
- For the planner chat: `DEGENERATE_MM` 1e-9 mm against the solver's 1e-7 (S70); seven label checks with no teeth (S67 (b)).
- For E5d's builder: a d-number a window tool takes outside a transaction for an edit it refuses (Offset's two sides) stays held until the tool is typed (S66).
- For E5e's builder: a typed Diameter of 20 with a click 2 px from the centre made no circle at 5.1 mm a pixel (S70).
- For E8's builder: Undo's `Result.changed` is empty (its line holds it); a typed STEP open waits on the caller's thread (S58, notes 3 and 10); `permission.py` trusts `_asked_for` alone and a risk with no `.param` passes its question on (S60, notes 1 and 2).
- For E6b's builder: a fix offered with no values (`file.save_as`) should start the command's collector (S58, note 8); Text's refused solve is `sketch.text.invalid` until each refusal is coded (S65).
- For E5's builders: a non-edit command with a dialog is asked at `invoke`; its collector passes `asked` (S57 (b)); Repeat Last keeps no values and a run on values is never remembered (S58, major 3); nothing guards `do_undo`, `withdraw`, `save` or a new document inside an open transaction (S32).
- For E12's builder: `p25c1` step 3's other half, a machine-class command of a test add-on typed by its alias (S53 (i)).
- For the close-out: the KB's `file:line` citations into the files E3b, E4, E1b, E5a and E5b changed (`python tools/kb_gen.py --refs d007070`).
- For Dwayne: no scheduled task is on; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- M-R8's round, 9 notes: 4 taken, 5 answered (the report). Decision 327's round, 6 notes: 2 taken, 4 answered (S70).

## Method changes

- M12: every gate level keeps each test's durations (`tools/gate_durations.py`) and prints pytest's 20 slowest; the hosted jobs print theirs (`aca419a`).
