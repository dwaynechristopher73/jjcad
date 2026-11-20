# Hand-off note: build session PP22 (Phase 2.5: E21 and E23 passed), 2026-11-20

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 364 and S1 to S143 of `docs/status/phase-2-5-decisions.md` in force; M1 to M21. Decisions 362 to 364 recorded at step 0 (`ab1ea52`).
- The session read Opus 5.5 (`claude-opus-5-5`) at effort xhigh at its start, route B under decision 318. No summary of the context.
- Decision 364 built (`7f52c88`, `fc5351b`, M21): the hands-on driver starts the app in a Windows job object, so a script that dies takes its app with it; reviewed before any real-input run (0 blockers, 2 majors fixed). Decision 363's mutation rule in the item routine (M20).
- E21 passed (`f840071`, S141): the replay check passes over saves and exports and sets up a design as it began (opened, imported or handed in); 72 more UI tests compared (FLOOR 745), groups file 1, start 1, save gone.
- E23 passed (`69737f6`, `24e5ef0`, S142, S143): `tests/hostile.py` walks every command with hostile values (16680 asks deep, 145 tests short); nine faults it found fixed, a Box past OCCT's infinite and a hang in OCCT's face maker among them.

## Items left

- 15 items, in `docs/progress/items.json`'s order: M-R11, E8, E17, E9, E10 (B); E11 (F); E12, E24, E25 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For the planner chat: S142's reach class: create operations 1e9 mm out pass every check and fail in the rebuild (coded); a reach for sketch geometry is a product limit.
- For the planner chat: S143's notes on the needle rule (its root cause not shown; a needle as a hole) and the window's snap grid far out.
- For the next session: seven UI tests compared and not on `tests/ui/replay_parity.txt` (S113's six and the refusal offer's); FLOOR 745 to 752.
- For E8's builder: S110 note 2, S111 notes 4 and 5, Undo's `Result.changed` empty, S58, S60, S102; decision 362's reading of E5b to E5f's commands.
- For E6b's carried notes, not built: S130 (4), S88 note 4, S75 (2), S76 (2), S77 (1).
- For Dwayne: the scheduled task jjcad-nightly is switched on though decision 333 retired it; session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` are yours.

## Minors decided

- Decision 364's round (M21): notes 1, 3, 4 taken; 2, 5, 6 answered; 7 shown by run 979. E23 round 1 (S143): notes on S142's code, Insert DXF's sentence and `path` taken; the rest answered. Round 2 (the Box bound alone): PASS, its note (no box made just under 1e100) answered.

## Method changes

- M20 (`ab1ea52`): the item routine's mutation step runs every mutant (decision 363). M21 (`7f52c88`): the hands-on app's life tied to its script's (decision 364).
