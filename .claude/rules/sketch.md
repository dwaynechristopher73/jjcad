---
paths:
  - "jjcad/core/sketch/**"
  - "jjcad/plugins/sketch/**"
  - "tests/ui/sketch/**"
---

# Sketch rules

The sketcher's rules in force (decision 151; origins in `docs/status/phase-2-chunk-6.md`, "Rules in force as STATUS.md held them until 2026-10-31"). Stable ids and schema bumps: CLAUDE.md's architecture rules 4 and 6.

- **The target is Fusion 360's sketcher** as `docs/research/fusion-sketcher-reference.md` records it: cite its section for every sketch behaviour; a difference is a labelled departure or a Confirm row in `docs/PHASE2-PLAN.md`, never a guess; a behaviour the reference marks UNCONFIRMED (its section 15) becomes a hands-on confirm step; a Fusion feature not built goes on `docs/research/fusion-parity-backlog.md` by name.
- **Never recompute profiles per drag frame** (Dwayne's design note, chunk 2): the region split runs inside `build_result`, once per commit (a drag's release, a tool's entity, undo, redo).
- **The over-constraint dialog** is never reached by a test without `controller.DIALOG_ANSWER` set (the sketch UI fixture sets it; the run that hung on `48f8920`); `@pytest.mark.real_dialog` gets a test the real box.
- **Solver timing** appends every figure to `test-output/sketch_solve.txt`; its tier is the headless one (`GITHUB_ACTIONS` or `CI`), never a renderer's.
- **Hands-on scripts** (`tools/handson/p2c*.py`) find controls by name through UI Automation and judge from pixels.
