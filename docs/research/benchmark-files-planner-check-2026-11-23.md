# The planner chat's check of the benchmark and shop reference files (2026-11-23)

The four files beside this one were written on 2026-11-23 by an outside Claude chat at Dwayne's request and checked by the planner chat against `phase-2-5` @ `f15deb5`. Decisions 374 to 379 say what is taken from them. Where a file and this check differ, this check stands.

| Claim | Verdict | Evidence |
|---|---|---|
| Finding 4: the heal ladder is 1e-6, 1e-5, 1e-4 mm with a maximum tolerance of 100 times each, and `validate()` returns the healed body with no record of the rung | confirmed | `jjcad/kernel/validate.py` |
| Finding 4: "Only Box and Fillet use it today"; it matters from Phase 4 | wrong | `jjcad/kernel/step.py`: every solid of a STEP import goes through `validate()`, and `jjcad/api/__init__.py` exports it; the import keeps a `healed` flag for each body, not the tolerance |
| Section 1 and the brief: Confirm rows to U133 | wrong | U134 exists (`docs/specs/phase-2-5.md`, decision 365) |
| Finding 6: seven corpora absent from the repository | confirmed for the repository; stale for the Project | the research assistant's `geometry-engine-survey-d.md` (a Project doc of 2026-11-12) lists the Fusion 360 Gallery, ABC, NIST and the CAx-IF rounds, the two licences open as GE15 |
| Finding 3: no written 3D precision promise | confirmed in part | no promise to the user; decisions 242 and 244 hold accuracy criteria for the kernel tests |
| Section 1's other rows, findings 7 and 8, the State cells read "by the item's pass", the shop file's section 5 | confirmed | `items.json`, `pyproject.toml`, `jjcad/kernel/`, `jjcad/core/fileformat.py`, the three timing test files, `ROADMAP.md` |

Not checked: the files' web sources, every cell about Fusion marked unverified, the shop reference figures, the datasets' licences.

What the phases take: Phase 2.5's close-out audit maps the rows that exist to their tests (`BM-S1`, `S2`, `S4`, `S5`'s no-flip half, `S8`, `X6`, `X7`'s DXF half, `P7`, `P11`'s one second, `E2`, `E3`, `E4`, `K11` for Box and Fillet) and records four figures with no gate (`BM-S3`, `P12`, `P14`'s autosave half, `F6`'s count). It leaves `BM-E1`'s fifty forced closes and `BM-S5`'s convergence rate to Phase 3's planning, and `BM-S7` to its licence. Phase 3's planning takes `BM-L1` to `L7`, `X11`, `S3`'s drag gate, `S5`'s rate, `S6`, `S7`, `P1`, `E1`'s count and `E5`. Every other row waits for its own phase's planning.
