# Hand-off note: build session PL22 (chunk 6b's twenty-second session: N26 finished, N27, N28), 2026-11-11

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 270, S1 to S144 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Fable 5.2 (`claude-fable-5-2`, decision 264), Dwayne's paste; the session tool read its effort `medium`.
- N26 passed (decision 270; S136 to S138): the profile button and Preferences (Default Units: Design, Apply, OK, Cancel), API 1.15.0, file schema 10 for a design in cm, m or ft, Set as Default greyed while the unit is the default (U104), p2c6b step 29.
- N27 passed (P34, decision 177, U105; S139, S140): an origin plane's Browser row answers a command that waits for a plane; API 1.16.0; p2c6b step 30.
- N28 passed (P24, U106; S141 to S144): Extend joins a collinear line or same-circle arc into one curve; an arc that closes becomes a circle; API 1.17.0; p2c6b step 31.
- Hands-on: a whole `--all` run after N26's promote, 114 steps PASS, 674 views PASS; the whole p2c6b script after N28, 31 steps PASS. No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N29, then N30, in `docs/progress/items.json`'s order; then the chunk's close-out.

## Open points for Dwayne

- A look finding (S137), recommended as an item of its own: every check box of the app is unthemed, a near-black outline on the dark panel when unticked and a bare tick with no box when ticked; a themed box like the radio button's would move every hands-on view that shows a check box.
- For the planner chat: 60 hands-on goldens changed on purpose: 53 for N26 (45 of them the app bar's right end in all seven chunks, S138), 2 for N27 (S140), 5 for N28 (S144); the replaced ones kept in `handson_golden/.replaced/`.
- For the planner chat: Confirm rows U104 to U106 and backlog rows P63 (the unit of a design made by opening a DXF, SVG or STEP file) and P64 (a right-click on a plane > Create Sketch; a sketch node clicked while Create Sketch waits) are new.
- For the planner chat: a constraint, not a dimension, on the end an Extend moves (a Vertical to a point, a Midpoint) is kept and can hold the end, in a merge as in a plain Extend (S143, note 3).
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S116 (p2c6b step 19's lit origin squares).

## Minors decided

- N26: Preferences in the Command panel on one page, no page list until a second page; no status bar message on Apply; the dialog's own Esc handler unreachable behind the window's (S136); the reviewer's 8 notes and round 2's 4 (S137, S138).
- N27: the hand-over's zero timer is a precaution no test fails without; the canvas-changed check stays a secondary line; `_give_plane`'s error path untested as the Browser's others (S140).
- N28: of two curves beginning at one place the first in the sketch's order is joined; overlapping curves are skipped as before; a redundant Parallel after a merge is said by the editor; `join_ahead` runs per hover outside the cache (S142, S143).
- Carried from PL21's note, unchanged: S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views, N23's and N25's minors.

## Method changes

- None this session.
