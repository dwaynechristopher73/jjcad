# Hand-off note: build session PP14 (Phase 2.5: decisions 340 to 342, E5c), 2026-11-17

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 342 and S1 to S88 of `docs/status/phase-2-5-decisions.md` in force; M1 to M14. Decisions 340 to 342 recorded with their edits (`9784e3b`); Q18 answered; M-R4 open again after E20 (S83).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. First request 93,880 tokens (9.39 percent); about 60 percent at the hand-off; no summary of the context.
- E5c passed (`74c7381`, `7e1ee7f`): the twelve constraints, `sketch.dimension`, `.set`, `.move`, `sketch.toggle_driven` and `sketch.constraints.apply` are typed (API 1.28.0); one review round, 2 majors fixed test first (S84 to S88).
- The counted list: 8 push, 27 commit, 1 mark-changed in 16 files; the replay-parity list 290. Two p2c3 hands-on goldens promoted (state-only, S85). No red run (919 to 921 green).

## Items left

- 17 items, in `docs/progress/items.json`'s order: E5d, E5e, E5f (route B); E20 (F); M-R4, E6b, E8, E17, E9, E10 (B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For the planner chat: two p2c3 dialog goldens promoted, state only (S85); kept in handson_golden/.replaced.
- For the planner chat: E5c's step 2a took 9.7 minutes on 4 lines (decision 341: under 20).
- For E5d's builder: copy E5c's shape (`constraint_ops`); commits stay in registered executes (S87); Offset's held d-number (S66).
- For E5e's builder: decision 337 (a typed size never refused by the 2-pixel rule; S70's Circle); the 3-Tangent nearest circle under the limit (S76 (4)); the controller's two `end_drag` sites and the palette's options.
- For E6b's builder: decision 342 (a Line under `JOIN_TOLERANCE`, test first); S88 notes 2 and 4 (a pattern copy refused with the over-constraint words; `add_constraint` True on a refused commit); S76 (2), S77 (1), S75 (2), S65, S58 note 8.
- For E8's builder: Undo's `Result.changed` is empty; a typed STEP open waits on the caller's thread (S58); `permission.py` trusts `_asked_for` alone (S60).
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's bare `nightly.py` lines (S80 (3)); the KB's `file:line` citations into the files E3b to E5c and M-R9 changed; the deep steps by event before the merge (the MERGE block).
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E5c's round 1: 10 notes, 3 taken (a value with a driven dimension refused, references that do not fit the type, the all-or-nothing words), 7 answered (S88).

## Method changes

- None this session.
