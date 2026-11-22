# Hand-off note: build session PP27 (Phase 2.5: E11 passed), 2026-11-22
The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.
## State
- Branch `phase-2-5`; decisions 1 to 368 and S1 to S165 of `docs/status/phase-2-5-decisions.md` in force; M1 to M24. Decision 368 recorded (E10's two readings stand).
- The session ran on Fable 5.2 (`claude-fable-5-2`) at effort medium, route F under decision 318, as `get_session` read it. No summary of the context.
- E11 passed (`d716c8f` last; S163 to S165): heavy work as a job in a worker process (`jjcad/core/jobs.py`, contract `jjcad.job/1`), the STEP import on it with a readout and Cancel; `jobs.list`, `jobs.cancel`; API 1.35.0; one review round (6 majors fixed); every mutant run; `p25c1` step 5 run.
- No red run. E12 not started: another route's, and context past 60 percent.
## Items left
- 9 items, in `docs/progress/items.json`'s order: E12, E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.
## Open points for Dwayne
- For the planner chat: OCCT's own transfer progress cannot be read through OCP, so two STEP stages show no figure (S163 (1)).
- For the planner chat: E11's mutation step took 48.1 and 44.5 min (227 and 107 mutants; decision 341's 40 minutes).
- For the planner chat: a ViewCube click fits the model under the navigation bar; its face stays lit (S163 (9)).
- For Dwayne: the scheduled task jjcad-nightly is still switched on; `.gate/sessions` and `pin/pillow-12.3.0` are yours.
- Carried: `show_imported` of thousands of bodies runs on the window's thread and a cut-off read leaves its temp folder (S164); E17's Learn-more page (Phase 14); E6b's notes S130 (4), S88 note 4, S75 (2), S76 (2), S77 (1).
## Minors decided
- E11: round 1's six notes, four taken and two answered (S164); the mutation survivors killed or answered (S164, S165).
## Method changes
- M24: the mutation step's `--unreached-tests` (test files that judge a mutant on a line run only in a worker process).
