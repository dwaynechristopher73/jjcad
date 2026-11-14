# Hand-off note: build session PP2 (Phase 2.5, group 1), 2026-11-14

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 305 and S1 to S21 of `docs/status/phase-2-5-decisions.md` in force; M1 (the ui job's three shards).
- The session ran on Fable 5.2 (`claude-fable-5-2`). No summary of the context; the reading at the hand-off was 61 percent.
- Step 0: decisions 300 to 305 recorded with their edits (305 is Dwayne's go); ROADMAP's rows R1 to R16 applied.
- M-Q passed: the hosted ui job is three shards and a gate job; `run_count.py` and `verify_report.py` read the shards.
- E18 passed: OCP only under `jjcad/kernel`, by a contract and a counted list (18 files, 135 statements).
- E1a passed: the typed command record on all 126 commands, `jjcad/core/schema.py`, the registry's export and golden, API 1.18.0.
- Each item: its full gate and one reviewer round, no blocker; every major fixed test first.
- `handson_check.py --all` before the hand-off: steps 124 PASS, 0 FAIL; views 700 PASS, 0 FAIL, 0 NEW-VIEW.
- No red run (826 to 837 green; 829 and 830 the manual sharded runs).
- A hand-off's hosted run now has three ui shards: its count goes in the report in the sharded form.

## Items left

- 25 build items, in the SPEC's order: E6a, E2; E7, E3a, E3b, E4, E1b; E5a to E5e; E5f, E6b, E8, E17, E9; E10, E11, E12, E13, E19; E14, E15; E16 in the close-out.

## Open points for Dwayne

- Nothing waits on Dwayne: decisions 303 and 304 answered the plan's two questions.
- For the planner chat: S17 (`least_duration` built as the SPEC says; decision 289 named `duration_based_chunks`).
- For E4's builder: S21 (Repeat Last and the search start any command; Save As and exports can overwrite).
- E1a's two full gates' pointer lines: moved while the PC was in use, then by one pixel.
- A bare `pip install` of pytest-split was refused by the session's permission check; it went in by the documented install.
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- M-Q's reviewer notes: four taken (no short sum on a cut shard, `--clean-durations`, three shard files required, a duplicate test dropped), one answered (S17).
- E18's: three taken (an import made by a call counted, the ceilings equal the list, a `#n` name suffix is no kernel number), four answered (S19).
- E1a's: eleven taken, three answered, two carried to E4 (S21).
- The planner chat's note on E1a's flags: Fusion's `Command` and `CommandDefinition` member lists were not read; the flags stay a candidate (S20).
- The planner chat's note on errors' severity is E6a's to weigh.

## Method changes

- M1: the hosted ui job runs as three shards with a gate job; `run_count.py` and `verify_report.py` want each shard's line.
