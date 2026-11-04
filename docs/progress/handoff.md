# Hand-off note: close-out session AP1 (the Phase 2 close-out's apply session: items C1 and A1, decisions 187 to 198, the merge), 2026-11-04

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-closeout` from `main` at `1cbc166`, fast-forwarded into `main` at this session's closing commit (decision 182; the merge's run in `.gate\session-ap1-report.md`); decisions 1 to 198 and S1 to S27 (`docs/status/phase-2-closeout-decisions.md`) in force.
- Step 0 `8410012`: decisions 187 to 198 recorded verbatim from `ap1-inputs.md` (the plan's Q1, Q3 to Q8 and changes R1, R2, R3, R5, C2, H2, H3a, all as recommended); "Decisions 1 to 198 stand."; item A1 added. Run 545 green.
- C1 passed: `python tools/gate.py full` 2127 passed in 592.69 s on a quiet PC (LoadPercentage 14, 5, 10; BC1's idle sessions gone); the plan `docs/research/phase-2-closeout/ARCHITECTURE-UPDATE-PLAN.md` is final.
- A1 passed: the plan's 33 changes in five commits, one file each (`d4f42c4` ROADMAP.md, `37a8b86` CLAUDE.md, `9a3726d` the charter with `Invariants: decision 196`, `13538d6` the backlog, `0c6ae0c` build-method.md), runs 546 to 550 green; `ap1-inputs.md` section 4's check every line PASS; the full gate 2127 passed in 582.53 s.
- ROADMAP.md now holds the Build order (decision 194), Phase 2.5 Engine foundations (E1 to E16, from the plan's section 3), Phase 5.5, Phase 9 part 1 and part 2, the Packs table and the Not Fusion list; the backlog P39 to P44 (P44 the sketch chamfer: Fusion documents it) and the 22 re-placed cells; CLAUDE.md rules 11 and 12 and the licensing firewall (decision 196); the charter's section 3 item 5, section 4 rows and section 2 ranking.
- Nothing deleted: every superseded line or cell kept and marked "Superseded 2026-11-04"; no code, no dependency change.

## Items left

- None in the Phase 2 close-out: C1 and A1 passed. Next: the planner chat puts chunk 6b's build order (the plan's section 4, N1 to N30 in 6b-1 and 6b-2) to Dwayne and writes chunk 6b-1's SPEC and prompt; `tools/make_prompt.py` has no item to take until then.

## Open points for Dwayne

- PySide6 is still `>=6.7` in `pyproject.toml`; decision 188 pins it exactly at the installed version and `ap1-inputs.md` section 5 puts the pin in chunk 6b-1's method items (no `pyproject.toml` change in AP1).
- `docs/research/fusion-vs-solidcraft-gaps.md` line 46 ("Sketch chamfers | not in Fusion") is stale: Autodesk documents the tool (S20; backlog row P44, placed by the planner chat); for the research assistant with the three stale cells BC1 listed.
- The plan's H3b (the solver row's OndselSolver text) and R9's solver decision wait for Phase 6's planning; R17's update policy and raw-scripting defaults for Phase 14's.
- The account's weekly Fable usage read 91 percent at this session's A1 gate (resets 2026-11-06 06:00 UTC): a Fable session before then may be cut short.

## Minors decided

- None: no reviewer round (decision 138, docs only). The research subagent's one note taken: Match exists only in Fusion's Form environment, said so on the Not Fusion list (S20).

## Method changes

- None this session.
