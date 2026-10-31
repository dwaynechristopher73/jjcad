---
paths:
  - "jjcad/core/sketch/**"
  - "jjcad/plugins/sketch/**"
  - "tests/ui/sketch/**"
---

# Sketch rules

The sketcher's rules still in force (moved from STATUS.md's "Rules in force" by the method v2 session M1, 2026-10-31, decision 151; origins and full text in `docs/status/phase-2-chunk-6.md`, "Rules in force as STATUS.md held them until 2026-10-31").

- **The target is Fusion 360's sketcher** as `docs/research/fusion-sketcher-reference.md` records it: cite its section for every sketch behaviour; a difference is a labelled departure or a Confirm row in `docs/PHASE2-PLAN.md`, never a guess; a behaviour the reference marks UNCONFIRMED (its section 15) becomes a hands-on confirm step; a Fusion feature not built goes on `docs/research/fusion-parity-backlog.md` by name.
- **Never recompute profiles per drag frame** (Dwayne's design note, chunk 2): the region split runs inside `build_result`, once per commit (a drag's release, a tool's entity, undo, redo).
- **The over-constraint dialog** is never reached by a test without `controller.DIALOG_ANSWER` set (the sketch UI fixture sets it; the run that hung on `48f8920`); `@pytest.mark.real_dialog` gets a test the real box.
- **Solver timing** keys its tier on `GITHUB_ACTIONS` or `CI`, never a renderer, and appends every figure to `test-output/sketch_solve.txt`.
- **Stable names and schemas.** Entities, constraints and dimensions are referenced by id, never by index; a change to the sketch's saved form bumps `schema_version` with a migration and a test that opens an older sample (`tests/data`).
- **Hands-on scripts** (`tools/handson/p2c*.py`) find controls by name through UI Automation and judge from pixels; a verdict that depends on the toolbar's scrolled Sketch row uses `show_button`; the 15 flagged hands-on views (two families: a tool's prompt outliving its tool in the status bar, and a selection label surviving a new or reopened document) are open known issues for chunk 6b (decision 150), their goldens the app's state.
