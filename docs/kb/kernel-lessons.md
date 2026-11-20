# Kernel lessons from the reference projects

**Who this is for:** the Phase 4 kernel builders, the planner chat and Dwayne.
**Read this when:** a kernel feature is planned or built (fillet, chamfer, shell, draft, thread, STEP), or a ladder part is proposed.

Back to [INDEX.md](INDEX.md). Created by chunk 6b item M-I (decision 245) with no rows. The weekly `upstream-digest` workflow (`tools/upstream_digest.py`, [the note](../testing/upstream-digest.md)) lists each week's kernel items from SolidCraft, solidcore, usd-brep and smlibpy in its GitHub issue, each with the challenge-ladder parts that cover its failure class (decision 244; `tools/upstream_watch.toml`, `[lessons.ladder]`). The monthly reference read (decision 236's cadence) copies the rows worth keeping here in a build session's docs commit; a failure class no ladder part covers goes to the planner chat as a proposed new part and is never added on its own.

| Date read | Problem | Link | Ladder part (or "none") | JJ CAD's status |
|---|---|---|---|---|
| 2026-11-20 | A face asked of an ellipse whose half-axes differ by more than a double holds can hang `BRepBuilderAPI_MakeFace` (session PP22's walk: an Ellipse with a needle's half-axes hung at 1e40 mm and not at 1e50; the planner chat's note to session PP23) | `docs/status/phase-2-5-decisions.md`, S142 and decision 365 | none | Today refused before the kernel by E23's needle rule (S142); decision 365's limit (1e8 mm, item E25) refuses both sizes before the kernel is asked |
