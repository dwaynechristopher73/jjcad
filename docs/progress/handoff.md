# Hand-off note: build session PP16 (Phase 2.5: E5e), 2026-11-17

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 343 and S1 to S98 of `docs/status/phase-2-5-decisions.md` in force; M1 to M15. No decision above 343; `make_prompt`'s next session name fixed (M15, `7dc42ac`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. First request 96,767 tokens (9.68 percent); 16 percent after setup; about 55 percent at the hand-off; no summary of the context.
- E5e passed (`04ac712`, `eeb4df2`, `6bdefb3`): `sketch.drag`, `sketch.linetype`, `sketch.option`, `app.preferences.set` (API 1.30.0); decision 337 built (Confirm row U130); one round, 2 majors fixed test first (S93 to S98).
- The counted list: 8 push, 2 commit, 0 mark-changed in 3 files; the replay-parity list 352. Hands-on p2c2 and p2c6b whole PASS. No red run (927 to 930 green).

## Items left

- 15 items, in `docs/progress/items.json`'s order: E5f (route B); E20 (F); M-R4, E6b, E8, E17, E9, E10 (B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For Dwayne: deleting the three kept hands-on goldens the planner chat checked (`handson_golden/.replaced`) needs your yes.
- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For E5f's builder: Insert DXF/SVG and the solid plugin are the counted list's last; 422 UI tests not compared (301 untyped).
- For the planner chat: S98, an edit made while a drag is held drops the drag's motion (it was carried into the edit's step).
- For E5f's builder: 8 UI tests not compared by an editor-built setup (S89); `tests/ui/sketch/conftest.py`'s `typed` helpers.
- For E6b's builder: decision 342 (a Line under `JOIN_TOLERANCE`, test first); S88 notes 2 and 4; S76 (2), S77 (1), S75 (2), S65, S58 note 8; E5d's notes: a Close/Open to the state the spline has is ok with no step, Offset's negative-valued expression refused as zero; E5e's S98 note 2 (a degenerate typed length at an earlier stage repeats its words until Esc).
- For E8's builder: Undo's `Result.changed` is empty; a typed STEP open waits on the caller's thread (S58); `permission.py` trusts `_asked_for` alone (S60).
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's bare `nightly.py` lines (S80 (3)); the KB's `file:line` citations into the files E3b to E5e and M-R9 changed; the deep steps by event before the merge (the MERGE block).
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5e's round 1: 8 notes, 4 taken (the solve count of a drag in progress, the palette keys held equal, a refused join's code, a dimension's "cannot be dragged here"), 4 answered (in S98 and the report).

## Method changes

- M15: `tools/make_prompt.py` names the next session after the last family's highest number, not the list's last item (`7dc42ac`).
