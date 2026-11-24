# Hand-off note: build session PP31 (Phase 2.5: M-R12 passed), 2026-11-24
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 380 and S1 to S180 of `docs/status/phase-2-5-decisions.md` in force; M1 to M26. Decisions 374 to 379 (the benchmark registry, the research files, P85 to P89) and 380 recorded.
- The session ran on Opus 5.5 (`claude-opus-5-5`) at effort xhigh, route B under decision 318, as `get_session` read it. No summary of the context.
- M-R12 passed (S179, S180, M26): the mutation step on 8 workers, every verdict but a survivor's judged again alone; E12's 390 mutants 119.6 min one at a time, 55.0 min on the workers, 0 differences; E25's 229, 159.3 and 44.5 min, 0 differences; full gate 4152 passed.
- The step runs beside no gate and no real-input run; its report lists any verdict judged differently alone and decision 380's figure.
## Items left
- 6 items, in `docs/progress/items.json`'s order: E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For the planner chat: E12's mutants took 55.0 min on 8 workers (decision 341's 40), 430 of 779 runs judging again alone.
- For the planner chat: the mutation step's longest runs (239.6 s alone, 297.0 s beside others) near its 300 s; 600 recommended.
- For the planner chat: the canvas-grab stop rule stays open (decision 373); S172's timing test fails under load (a lead for E14).
- For Dwayne: the scheduled task jjcad-nightly is still switched on; .gate/sessions and pin/pillow-12.3.0 are yours; the side branch docs/benchmark-reference-2026-11 can go at your yes (decision 379).
## Minors decided
- M-R12: the review's nine notes, each taken or answered (S180).
## Method changes
- M26: the item routine's mutation step runs on several workers (item M-R12, decisions 371 and 380).
