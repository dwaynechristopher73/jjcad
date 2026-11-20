# Hand-off note: build session PP23 (Phase 2.5: M-R11 passed, E8 in progress), 2026-11-20

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 366 and S1 to S147 of `docs/status/phase-2-5-decisions.md` in force; M1 to M22. Decisions 365 and 366 recorded at step 0 (`f95adc5`).
- The session's requests ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh, route B under decision 318 (`get_session` read the stored `claude-fable-5-2` at xhigh). No summary of the context.
- M-R11 passed (`759d143`, `3b360f2`, `52f2c57`, M22, S144, S145): `tests/rising_counts.txt` and `tools/gate_counts.py`; every gate level but a docs-only quick stops before its tests on a fallen count; FLOOR 752.
- E8 in progress (`c1d0ba7`, `912eca0`, S146, S147): `jjcad/plugins/mcp`, fifteen tools over stdio, the `mcp` install group; round 1 (1 blocker, 5 majors) fixed test first in `912eca0`.
- Run 992 red (the replay check compared `sketch/solve/probe_complete`, the probe's time budget); its fix `5f93ca2` leaves it out.

## Items left

- 14 items, in `docs/progress/items.json`'s order: E8 in progress (B); E17, E9, E10 (B); E11 (F); E12, E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For E8's next session: the review round on `912eca0` alone (decision 323), then `p25c1` step 6 by real input (`--steps 6`), then the pass; S147's notes.
- For the planner chat: the audit's b.7 (3), the protocol's own question to the user, in neither E8's SPEC nor the backlog.
- For the next session: `test_mcp_screenshot.py`'s test compared and not on `tests/ui/replay_parity.txt`; FLOOR 752 to 753.
- For E6b's carried notes, not built: S130 (4), S88 note 4, S75 (2), S76 (2), S77 (1).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are yours.

## Minors decided

- M-R11 round 1 (S144): notes 3 to 7 and 9 taken; 1, 2, 8, 10 answered. Round 2 (S145): notes 1, 2, 5, 6 taken; 3, 4 answered. E8 round 1 (S147): the refusal's `default=str` taken; the rest answered or carried to E8's next session.

## Method changes

- M22 (`759d143`): the counts that only rise, measured by every gate level but a docs-only quick (item M-R11, decision 355).
