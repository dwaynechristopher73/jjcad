# Hand-off note: build session PP20 (Phase 2.5: E20 passed), 2026-11-19

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-5`; decisions 1 to 352 and S1 to S133 of `docs/status/phase-2-5-decisions.md` in force; M1 to M18. Decisions 350 to 352 recorded at step 0 (`ddee900`), item E22 added.
- The session read Fable 5.2 (`claude-fable-5-2`) at effort medium at its start, route F under decision 318. No summary of the context.
- E20 passed: importer fuzz with 20 kept files and the importers' faults it found fixed (S123); the save's safe replace under injected failure (S124); a property over the create operations (S125); the core's assertions counted (S127). Three review rounds (S130, S131, S133).
- The review's blocker: the build wrote into Dwayne's own JJ CAD data folder (a test of this item, and build scripts before it); closed in three layers (S129). The random-order deep step's Fillet fault fixed (S132). M18: the deep property step runs both property files.

## Items left

- 14 items, in `docs/progress/items.json`'s order: E6b, E21, E8, E17, E9, E10 (B); E11 (F); E12 (B); E13, E19, E22 (F); E14 (B); E15 (F); E16 (B) in the close-out.

## Open points for Dwayne

- For Dwayne: S129, all 200 records in `%LOCALAPPDATA%\JJCAD\journal` are the build's; delete or leave them.
- For Dwayne: S129, should a build session's own `python -m jjcad` have a data folder of its own.
- For the planner chat: S127, three options for the core's own checks (`docs/research/core-assertions.md`).
- For the planner chat: S133 (6), whether Fusion makes a fillet that wraps a small arc; JJ CAD refuses it.
- For Dwayne: the scheduled task jjcad-nightly is switched on (ran 2026-11-17 02:32) though decision 333 retired it.
- For the planner chat: decision 352's figures: the first request 99,045 tokens (9.9 percent); `get_usage` after setup and the Read first list 128,127 (12.8 percent), 29,082 between them; setup's end was not read apart (one reading, decision 340).
- For E13's builder: add the recovery copy's writer to `WRITERS` in `tests/unit/test_save_failures.py` (S122).
- For E15's builder: `imported.LARGEST` as the bound for a re-read centre (S123); S110 note 4, Insert SVG's second OK asking for a plane after a refused file (S126).
- For E6b's builder: "could not be read: math domain error." for an SVG root turned by 1e999 (S130 (4)); decision 342 (a Line under `JOIN_TOLERANCE`, test first); S88 notes 2 and 4; S76 (2), S77 (1), S75 (2), S65, S58 note 8; E5d's notes; E5e's S98 note 2.
- For E21's builder: six tests compared and not on `tests/ui/replay_parity.txt` (S113); a run with `JJCAD_REPLAY_PARITY=update` adds them, FLOOR with them.
- For E8's builder: S110 note 2, S111 notes 4 and 5, and PP17's: Undo's `Result.changed` is empty, a typed STEP open waits on the caller's thread (S58), `permission.py` trusts `_asked_for` alone (S60), `CommandSpec.example` is not in the registry's export (S102).
- For E12's builder: `p25c1` step 3's other half (S53 (i)).
- For the close-out: the KB's hand-written pages for E20 (a damaged entity's skip in the import sections, the safe save, `tools/assert_count.py`, the fuzz in 09); the KB's bare `nightly.py` lines (S80 (3)); the `file:line` citations into the files E3b to E20 changed; the deep steps by event before the merge; a hands-on `--all` run reviewed first, since `tools/handson/__init__.py` now sets the script's data folder (S129) and no real-input run has used it.
- For Dwayne: session marks in `.gate/sessions` and the tag `pin/pillow-12.3.0` (this PC only, S103 of chunk 6b) are yours. Open by timing, unchanged: S66, S68, S153 of chunk 6b.

## Minors decided

- E20's round 1 (S130): notes 1, 3, 5, 7, 8 taken; 2, 4, 6, 9 answered. Round 2 (S131): notes 1, 2 taken; 3, 4 answered. Round 3 (S133): notes 2, 4, 7 taken; 1 put to Dwayne; 3, 5, 6, 8 answered.

## Method changes

- M18 (`2128603`): the deep property step runs the editor's property file and the create operations' in one call.
