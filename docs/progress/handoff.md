# Hand-off note: build session PP21 (Phase 2.5: E6b passed), 2026-11-19

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 361 and S1 to S140 of `docs/status/phase-2-5-decisions.md` in force; M1 to M19. Decisions 353 to 361 recorded at step 0 (`6a83834`), items E23, M-R11, E24, E25 added.
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context.
- Decision 361 built (`eac8a2d`, M19): every process a build session starts has `JJCAD_DATA_DIR` = the build's `.gate/appdata` (`.claude/settings.json`'s env); the brief says so at each start.
- S134: the `--all` run died at p25c1 step 1 (winrt's MSVCP140 and the core in one process; the replay with no window now runs in a child, `d8061c5`); `--all` then 709 views PASS. E6b passed: every refusal function coded, three fixes, the status bar's framed offer, decision 342 for every create operation (three review rounds, S135 to S140).

## Items left

- 17 items, in `docs/progress/items.json`'s order: E21, E23, M-R11, E8, E17, E9, E10 (B); E11 (F); E12, E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For the planner chat: S136, whether a command's version is raised when it gains an optional value (sketch.extend's `to` kept version 1).
- For the planner chat: decision 341, E6b's mutation step ran 1225.7 s with 22 mutants not run.
- For the planner chat: decision 352's figures: the first request and the reading after the Read first list are in the report's first lines.
- For E23's builder: a script's typed length under `LINE_LIMIT` (a Line's Length, an Ellipse's Major) still reaches the rebuild (S139 (1), S140 (2)); the refusal functions' sentences, each held by no test (S138, major 7).
- For E6b's carried notes, not built: "could not be read: math domain error." for an SVG root turned by 1e999 (S130 (4)); S88 note 4 (`add_constraint` answers True when the safety net refuses); S75 (2), S76 (2), S77 (1): the wrong cause named in three refusals.
- For E21's builder: six tests compared and not on `tests/ui/replay_parity.txt` (S113).
- For E8's builder: S110 note 2, S111 notes 4 and 5, Undo's `Result.changed` empty, a typed STEP open on the caller's thread (S58), `permission.py` trusts `_asked_for` alone (S60), `CommandSpec.example` not in the registry's export (S102).
- For the planner chat: S134, a hands-on script that dies leaves its app open (the driver does not tie the app's life to its own; a start-and-close change, reviewed first).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are yours.

## Minors decided

- E6b round 1 (S138): notes 2, 3, 4, 13 taken; 1, 5 to 12 answered. Round 2 (S139): 3 notes answered. Round 3 (S140): note 3 taken; 1, 2 answered. The view reading's note (the offer read as plain text): taken, framed.

## Method changes

- M19 (`eac8a2d`): a build session's processes keep JJ CAD's data in `.gate/appdata` (`.claude/settings.json`'s env), the brief's line showing it.
