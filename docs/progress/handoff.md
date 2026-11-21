# Hand-off note: build session PP24 (Phase 2.5: E8 passed, E17 in progress), 2026-11-20
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 367 and S1 to S150 of `docs/status/phase-2-5-decisions.md` in force; M1 to M23. Decision 367 recorded at step 0 (`46cb67d`).
- The session ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh, route B under decision 318, as `get_session` read it. No summary of the context.
- E8 passed (`35f86cc` last; S146 to S148): round 2 PASS, its notes taken; `p25c1` step 6 by real input, its two views promoted.
- E17 in progress (`61d0efa` to `feb1bc7`; S149, S150): help records, the card, Preferences' General section, step 10 PASS; round 1 FINDINGS (1 blocker, 5 majors) not yet fixed.
- Run 1001 red (the card tests' `QTest.mouseMove` moved the real pointer); its fix `09d3f51` sends the moves as events.
## Items left
- 13 items, in `docs/progress/items.json`'s order: E17 in progress (B); E9, E10 (B); E11 (F); E12, E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For E17's next session: S150's findings test first (the blocker first, its own round), the mutants not run, the screen gate, `--all` with every card view read, the pass.
- For the planner chat: E17's Learn-more page opens from the source tree; a frozen build needs its place (Phase 14).
- For E6b's carried notes, not built: S130 (4), S88 note 4, S75 (2), S76 (2), S77 (1).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are yours.
## Minors decided
- E8 round 2 (S148): notes 2, 4, 5, 6, 7 taken; 1 and 3 answered. E17 round 1's twelve notes are listed in S150 for its next session.
## Method changes
- M23 (`1b932c7`): the prompt template's and a side stream's install groups held to CLAUDE.md's Install row.
