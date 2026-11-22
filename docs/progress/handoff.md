# Hand-off note: build session PP28 (Phase 2.5: E12 passed), 2026-11-22
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 369 and S1 to S169 of `docs/status/phase-2-5-decisions.md` in force; M1 to M24. Decision 369 recorded (E11 stands; backlog rows P81, P82).
- The session ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh, route B under decision 318, as `get_session` read it. No summary of the context.
- E12 passed (`0764053` last; S166 to S169): the add-on manifest (`jjcad/core/addons.py`) checked before import, imports only `jjcad.api`, each saved feature's owner (schema 12), a placeholder for a missing add-on's feature; API 1.36.0; two review rounds (1 blocker, 7 majors fixed); every mutant run; `p25c1` step 3's E12 half run.
- One red run, 1035 on the closing commit (a UI test read the status bar's shortened words on the runner), fixed in `0d88757`. E24 not started: context stood at 64 percent after E12 (about 50 points), too little for E24 before 90 percent.
## Items left
- 8 items, in `docs/progress/items.json`'s order: E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For the planner chat: an add-on with no addon.json still loads until API 2 (rule 7, decision 322); did the SPEC mean a refusal now (S167 (6))?
- For the planner chat: E12's mutation step took 126.5 min for 390 mutants (decision 341's 40 minutes).
- For the planner chat: backlog rows P83 (Fusion's Scripts and Add-Ins dialog) and P84 (an external add-on's process) need placing.
- For Dwayne: the scheduled task jjcad-nightly is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.
- Carried: E11's points (S163 (1), (9); S164) are answered by decision 369 and the planner's notes; E17's Learn-more page (Phase 14); E6b's notes S130 (4), S88 note 4, S75 (2), S76 (2), S77 (1).
## Minors decided
- E12: round 1's ten notes and round 2's nine, each taken or answered (S167 (7), (8); S168 (3), (4)); the mutation survivors killed or answered (S169).
## Method changes
- None.
