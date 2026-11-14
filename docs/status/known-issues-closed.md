# Known issues closed across chunks (archive)

What this is: the entries of `STATUS.md`'s "Open known issues" that are closed, fixed or decided and built and that span more than one chunk, moved here verbatim on 2026-10-28 by chunk 5's merge session (decision 76: `STATUS.md` trimmed under 40 KB at the merge), each title kept. Where an entry still holds open items, its title stays in `STATUS.md` with them and only its closed items are here, under a copy of the title. The entry found and closed within chunk 5 went to [phase-2-chunk-5.md](phase-2-chunk-5.md) ("Moved at the merge (2026-10-28): the known issue closed in chunk 5").
Where it came from: `STATUS.md` at `phase-2-chunk-5 @ 2dae282`, "Open known issues", lines 314, 315, 316, 317, 327, 331, 336, 337, 339, 340, 341 (the titles of lines 326 and 335 copied, the entries staying open there). The live list is in [STATUS.md](../../STATUS.md). Nothing below is edited.

## Moved at the merge (2026-10-28)

- **Model parameters cannot be renamed** (chunk 3, 2026-10-18, deferred; the archive decision of 2026-10-23 lists it as open). The chunk 3 bullet, verbatim:
- Model parameters (`d1`, `d2`...) cannot be renamed in chunk 3 (reference 10.5 allows it); deferred to chunk 4 or later. User parameters can be renamed.
- The chunk 4 record says item 14 built it (session 4, 2026-10-21, "Chunk 4 decisions (session 4)": "Model parameters renamed: `RenameParameter` takes a user parameter or a sketch dimension; for a dimension it sets the name"). Both records stand as written; reported to Dwayne by the archive session.
- **Closed** (chunk 5 item 0, 2026-10-24, on the code at `4502e2d`): `RenameParameter` (`jjcad/core/commands.py:302`) renames a sketch dimension, its docstring says so, and `tests/unit/sketch/test_parameter_rename.py` holds four tests of it (lines 56, 76, 97, 103: the ID kept and every expression following, a name in use refused, the counter kept ahead, an open sketch reading the new name). Chunk 4 item 14 built it; the chunk 3 bullet above is history.
- **Review findings with no check, undecided** (chunk 4 session 4g, 2026-10-22, "Chunk 4 decisions (session 4g)"; the close-out of 2026-10-23 left them for chunk 5's planning):
  - (a) after Change Parameters is hidden the status bar reads "Change Parameters hidden. Show it again from the View menu." but the View menu has no Change Parameters entry (it comes back from its toolbar button): a wrong message, the one new defect found. **Fixed** (chunk 5 item 0, 2026-10-24, question 3): it reads "Change Parameters hidden. Its toolbar button shows it again." (`tests/ui/sketch/test_sketch_chunk5_wording.py`).
  - The Command panel's "No active command" header while a sketch tool runs (session 4g fix 7, research only): the wording is Dwayne's call (naming the running tool would be a departure, or "No command dialog"). **Fixed** (chunk 5 item 0, 2026-10-24, question 3): it reads "No command dialog" while a sketch tool runs and "No active command" otherwise (`tests/ui/sketch/test_sketch_chunk5_wording.py`).
- **From the knowledge-base build (2026-10-23), with Dwayne's decisions of the same day:**
  - The Show Dimensions palette option carries a stale tooltip (found in the KB's on-screen spot checks): fix in chunk 5. **Done** (chunk 5 item 0, 2026-10-24): it reads "Show sketch dimensions", `tests/unit/test_api_1_7.py` checks it and that no palette tooltip mentions a chunk.
  - The `handson` extra lacks numpy and Pillow, which the hands-on scripts import: added in chunk 5's first commit, with matplotlib if a spike needs it. **Done** (chunk 5 item 0, 2026-10-24): numpy and Pillow joined the extra; matplotlib did not (nothing imports it).
  - Built-in plugins import `core` and `ui` directly in 88 places across 24 files, while `CLAUDE.md` rule 2 says modules use the public API: rule 2 is reworded in chunk 5.
  - The rewording: built-ins register through the API and may use `core` and `ui` directly; third-party plugins use the API only; the refactor is revisited in Phase 2.5 with the command registry. **Done** (chunk 5 item 0, 2026-10-24): `CLAUDE.md` rule 2 reads so.
  - Rule 3's signature text is to read `execute(ctx)` as the code has it, and the stale "schema version 1" docstring in `fileformat.py` is fixed, both in chunk 5. **Done** (chunk 5 item 0, 2026-10-24), with `CLAUDE.md`'s NVIDIA line pointing at `docs/status/phase-1.md`.

## Moved at Phase 2.5's planning (2026-11-14, session PP1, decision 297's step 0)

From `STATUS.md` at `main @ b1910ec`, "Open known issues", line 75, under a copy of its entry's title (line 74; the entry's two cosmetic sub-bullets (d) stay open there). Nothing below is edited.

- **Review findings with no check, undecided** (chunk 4 session 4g, 2026-10-22, "Chunk 4 decisions (session 4g)"; the close-out of 2026-10-23 left them for chunk 5's planning):
  - **Fixed by chunk 6b item N12** (`4d41b25`, `839df25`; `tests/unit/sketch/test_closed_spline.py`; marked 2026-11-13, session PL29's step 0): (b) the right column widens about 60 px when Change Parameters opens and keeps that width, the canvas narrower (N12's commit: "the right column given back when Change Parameters closes"); (c) a closed spline through four points turns sharply at its last fit point and crosses itself (N12's commit: "a closed spline smooth all the way round").
