# Hand-off note: build session PP17 (Phase 2.5: E5f, in progress), 2026-11-18

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 345 and S1 to S105 of `docs/status/phase-2-5-decisions.md` in force; M1 to M15. Decisions 344 (U131) and 345 (M-R4 right after E5f) recorded at step 0 (`04f0d4f`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context.
- E5f in progress (`32f29e6`, `2277d9c`, `c50b6de`): Insert and Export DXF and SVG typed (`file_ops`; the preview held, `Session.hold`, S99), the view commands, Look At, the comb (read, S101) typed; every command's example and the every-command test (144); API 1.31.0; the counted list empty.
- An edit outside `execute` fails a UI test not on `tests/ui/untyped_steps.txt` (S104: 186 at its start, 85 now); a new design replayed from its start (S105); 589 UI tests compared (from 352). No red run (932 to 934 green).

## Items left

- 15 items, in `docs/progress/items.json`'s order: E5f (B, in progress); M-R4 (B, decision 345); E20 (F); E6b, E8, E17, E9, E10 (B); E11 (F); E12 (B); E13, E19 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For E5f's builder: 85 UI tests on `tests/ui/untyped_steps.txt` still build setups on the editor; type them, run with the lists' update.
- For E5f's builder: then the review's round, step 2a on `32f29e6` and `2277d9c`, the hands-on p2c6 whole then `--all`.
- For the planner chat: S99 (the held preview's rules), S101 (the comb's class read), S104 (the guard covers the UI tests only).
- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For E5f's builder: three one-shape conversions changed their tests (`test_chunk6b_extend_merge`, `test_overlay_on_geometry`, `test_probe`): put back, still listed.
- For E6b's builder: decision 342 (a Line under `JOIN_TOLERANCE`, test first); S88 notes 2 and 4; S76 (2), S77 (1), S75 (2), S65, S58 note 8; E5d's notes: a Close/Open to the state the spline has is ok with no step, Offset's negative-valued expression refused as zero; E5e's S98 note 2 (a degenerate typed length at an earlier stage repeats its words until Esc).
- For E8's builder: Undo's `Result.changed` is empty; a typed STEP open waits on the caller's thread (S58); `permission.py` trusts `_asked_for` alone (S60); `CommandSpec.example` is not in the registry's export (S102), a tool host may want it.
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's bare `nightly.py` lines (S80 (3)); the KB's `file:line` citations into the files E3b to E5f and M-R9 changed; the deep steps by event before the merge (the MERGE block).
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103 of chunk 6b) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- None: E5f's review round comes at its end.

## Method changes

- None this session.
