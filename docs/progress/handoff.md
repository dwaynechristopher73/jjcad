# Hand-off note: planning session PP1 (Phase 2.5's plan), 2026-11-14

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5` from `main` @ `b1910ec`; decisions 1 to 299 and S1 to S14 of `docs/status/phase-2-5-decisions.md` in force; no M-entry.
- The session ran on Fable 5.2 (`claude-fable-5-2`); its read-only subagents on Opus 5.5 (S2). No summary of the context; the reading at the hand-off was 63 percent.
- Planning only: nothing under `jjcad/`, `tests/` or `tools/` changed; no golden promoted.
- Step 0: decisions 294 to 299 recorded with their edits; STATUS.md trimmed to 24 KB (the chunk 6b build archive made); the upstream digest read (issue 3).
- Item PLAN passed: the audit (`docs/research/phase-2-5-audit.md`), the SPEC of 28 items (`docs/specs/phase-2-5.md`), Dwayne's plan (`docs/research/phase-2-5-plan.md`).
- `docs/progress/items.json`: PLAN passed, 28 items todo in build order, M-Q first.
- Confirm rows U116 to U126 and backlog rows P76 to P78 added.
- No red run (821 to 823 and the plan commit's run green before the closing commit).

## Items left

- All 28 build items, in the SPEC's order: M-Q, E18, E1a, E6a, E2; E7, E3a, E3b, E4, E1b; E5a to E5e; E5f, E6b, E8, E17, E9; E10, E11, E12, E13, E19; E14, E15; E16 in the close-out.
- None starts before Dwayne's go; the prompt made at this hand-off is not released until the planner chat says so.

## Open points for Dwayne

- The plan waits for Dwayne's go: `docs/research/phase-2-5-plan.md`, two open questions.
- Question 1: `mcp` 2.3.0 requires `jsonschema`, which decision 188 excludes; E8 waits for the answer.
- Question 2: PyAutoGUI's two GPL helpers in the hands-on tooling (E16).
- For the planner chat: S13 (decision 296's evidence), S9 (ROADMAP rows R1 to R16 not applied), S8 (P76 to P78 to place).
- Session marks in `.gate/sessions` are Dwayne's to delete; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- No reviewer round: a docs-only session (decision 138).
- The plan is 1,293 words; "two pages at most" was judged by the count, not by a printed page.
- A quote in the audit is a fetch tool's reading of its page, not a byte check, except SolidWorks' pages (a script compared them); CATIA's and NX Open's documentation were not read (behind a login) and are marked so.
- Carried from PL31's note, unchanged: the minors of chunk 6b's items listed there, and its KB notes (S188).

## Method changes

- None.
