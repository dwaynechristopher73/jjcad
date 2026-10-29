# Between chunks 4 and 5: the records and the runs (archive)

What this is: the records and the runs `STATUS.md` kept from the chunk 4 close-out (2026-10-23) to the chunk 5 proposal (2026-10-24), moved here verbatim on 2026-10-29 by Phase 2 chunk 6 session 0 (decision 96, Dwayne, 2026-10-28: `STATUS.md` under 40 KB); the survival check is in that commit's message. The live state is in [STATUS.md](../../STATUS.md). Nothing here is edited.

## Moved at chunk 6 session 0 (2026-10-29): the records since the chunk 4 close-out

From `STATUS.md`'s "Records since the chunk 4 close-out" at `e18e190`, lines 159 to 167. Nothing below is edited.

- **Run 211 after the chunk 4 fast-forward** (2026-10-23): run 211 (39936128006) on `main` at `55ad577`, attempt 1, green, 1217 passed in 886.62 s, read from its log in the Project review chat.
- **The knowledge base** (branch `kb-build` from `55ad577`, 2026-10-23, six passes; its prompt from the Project review chat): `docs/kb/*` (INDEX, UPDATE and files 01 to 10, the long ones in two parts), `tools/kb_gen.py` with `tests/unit/test_kb_gen.py`, the `CLAUDE.md` Knowledge base block, backlog row P23.
- Its runs, all green on attempt 1: 212 `9431b9a` 1224 passed; 213 `07482a0` 1225; 214 `c2bdcf6` 1225; 215 `b45f793` 1225; 216 `dbafa88` 1225; 217 `cd47c78` 1225; 218 `398d1e3` 1227; 219 `ec814c3` 1227; 220 `9f10bc0` 1227; 221 `5b7e93d` 1227; 222 `68d0eba` 1227.
- Fast-forwarded into `main` on 2026-10-24 at `68d0eba`; run 223 (40040177963) on `main`, attempt 1, green, 1227 passed in 897.35 s. The KB's ten on-screen spot checks passed with one KB correction; nothing new was found in the app.
- **KB findings on the records** (2026-10-23): the local `handson_out/p2c3/REPORT.md` totals (7 PASS, 14 NEEDS-HUMAN) differ from this file's record (8 and 13), probably a later partial rerun; this file is canonical, no rerun.
- The commit message of `db23ada` (chunk 4 session 4b) carries the placeholder "FULL_COUNT" where the figure was 1180 passed; recorded here, the history is not rewritten.
- **This archive** (branch `status-archive` from `main` at `68d0eba`, 2026-10-24; Dwayne's decision of 2026-10-23): STATUS.md went from 421,386 bytes and 952 lines (124 over 1,000 characters) to 24,512 bytes and 143 lines, with 422,722 bytes moved into six files under `docs/status/`.
- The survival check (a scratch script outside the repo, its output in the message of commit `c55eefb`): every one of the 759 non-blank lines of STATUS.md at `68d0eba` appears verbatim in the new STATUS.md or an archive; 71 headings against 55, 137 table rows against 126, 0 missing lines.
- Dwayne's decision of 2026-10-24: the archive session merges `status-archive` into `main` itself (fast-forward only) once the survival check has passed and the final run is green.

## Moved at chunk 6 session 0 (2026-10-29): the runs from run 209 to run 228 (as they stood in the runs list)

From `STATUS.md`'s "Runs" at `e18e190`, lines 173 to 180; the runs after run 228 are in `STATUS.md` and the chunk 5 build archive. Nothing below is edited.

- Run 209 (39881566420, `f49613b`): the last run recorded before this archive.
- Run 211 (39936128006, `main` at `55ad577`, the chunk 4 close-out fast-forwarded), attempt 1, green, 1217 passed in 886.62 s.
- Runs 212 to 222 on `kb-build` (`9431b9a` to `68d0eba`), each attempt 1, green, 1224 to 1227 passed (the list under Records); run 223 (40040177963, `main` at `68d0eba`), attempt 1, green, 1227 passed in 897.35 s.
- Run 224 (40072260257, `status-archive` at `c55eefb`, the archive move, docs only), attempt 1, green, 1227 passed in 852.59 s.
- Run 225 (40073336391, `status-archive` at `7661c76`, the records, docs only), attempt 1, green, 1227 passed in 913.09 s. The runs on the pointers commit and on `main` after the merge are in the archive session's report; the next session records them here.
- Run 226 (40074479547, `status-archive` at `8dbc62a`, the pointers commit, docs only), attempt 1, green, 1227 passed in 709.14 s.
- Run 227 (40075390041, `main` at `8dbc62a`, the archive fast-forwarded), attempt 1, green, 1227 passed in 889.97 s.
- Run 228 (40078844738, `phase-2-chunk-5` at `91f8e5c`, the chunk 5 proposal, docs only), attempt 1, green, 1227 passed in 870.41 s. The traced local run at `91f8e5c` (session 1's setup, 2026-10-24): 1227 passed in 287.12 s, no skip, no trace written.
