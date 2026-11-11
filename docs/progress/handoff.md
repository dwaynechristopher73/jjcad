# Hand-off note: build session PL21 (chunk 6b's twenty-first session: M-L, N23, N25, N26 in part), 2026-11-11

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b`; decisions 1 to 269, S1 to S135 and M1 to M3 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- The session ran on Opus 5.5 (`claude-opus-5-5`), Dwayne's paste; the session tool read its effort `high`, not `.claude/settings.json`'s `xhigh` (S125 (7)).
- M-L passed (decision 269; S128 to S130): each session in the folder leaves `.gate/sessions/<id>.json` by the SessionStart hook; `tools/session_start.py --task` stops on another session's mark and takes its own away on a STOP.
- N23 passed (P27, U73; S131, S132; p2c6b step 27). N25 passed (P29, decisions 73 and 127, U103; S133, S134; p2c6b step 28; 56 hands-on views and `pattern_rectangular` promoted on purpose).
- N26 built in part (`b285054`, S135): Centimeter, Meter, Foot, Set as Default, new designs in the default unit; blocked on Q16, where Preferences goes (Fusion's profile menu, which JJ CAD lacks).
- Whole p2c5 (20 steps) and p2c6b (28 steps) by real input after N25's promote: every step PASS. No red run. Hand-off gate: `python tools/gate.py full`, in the report.

## Items left

- N27, N28, N29, N30 in `docs/progress/items.json`'s order; N26 once Q16 is answered.

## Open points for Dwayne

- Q16 (N26): where Preferences goes; recommended: a profile button at the app bar's right end with Preferences, Fusion's place (it moves every hands-on view once).
- For the planner chat: this session's effort read `high` under `modelSettings`' `xhigh` for `claude-opus-5-5` (the desktop app's own effort setting may come first); `CLAUDE_CODE_SESSION_ID` is still to be seen in a scheduled run (S130 (3), build-task.md's set-up step 3).
- For the planner chat: 57 goldens changed on purpose (S133): `tests/golden/screen/pattern_rectangular` and 56 hands-on views, the replaced ones kept in `handson_golden/.replaced/`.
- N26's finishing work when Q16 is answered: the Change Active Units views of p2c6 and p2c6b gain the Set as Default row (to re-read and promote), the API's minor version 1.15.0 for `Unit`'s three members, a p2c6b step for the five units and Set as Default.
- After the merge into `main`: `gh workflow run upstream-digest.yml` once; the tag `pin/pillow-12.3.0` is on this PC only (S103).
- Open by timing: S66 (p2c5's framing), S68 (`p2c3.step_00_sketch`), S116 (p2c6b step 19's lit origin squares).

## Minors decided

- M-L: a mark stops counting once a hand-off made after it is HEAD or after 12 hours; the nightly releases its own; a resume renews a mark; an `unknown-<time>` mark is nobody's own and fails closed (S128 to S130).
- N23: two arcs joined on the axis reach the same branch, outside the SPEC's lines and untested; a joint not yet met when built keeps PlaneGCS's pair form, older than N23 (S132).
- N25: the copy box draws no hover look; out-of-range suppressed indices after a lowered Quantity are older than N25; in a dense pattern the dark edge covers a little more of a copy (S133, S134).
- N26: shown decimals mm 3, cm 4, m 6, in 4, ft 5; a foot design's pattern default is the inch one; Set as Default starts unticked; no file-format bump (S135).
- Carried from PL20's note, unchanged: S49, S50, S51, S40, S46, S35, S36, the later script pass, the later method items, the next Pillow move, S115, S117, S120, S124's two promoted views.

## Method changes

- None this session.
