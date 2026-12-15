# JJ CAD knowledge base

**Who this is for:** Dwayne, future Claude Code sessions and the Project review chat.
**Read this when:** you start any work on JJ CAD, before opening the file for your task.

Last verified: `phase-2-chunk-6b @ a6bc382`, 2026-11-14 (chunk 6b's close-out, session PL31, by [UPDATE.md](UPDATE.md)); the history of every verification since the KB was written is [UPDATE.md](UPDATE.md) section 5 (moved there by the method v2 session M1 on 2026-10-31, decision 151).

## How to use this KB

> Read this file first, then only the file for the task at hand. Before writing code, always read [07-tricky-code-solutions.md](07-tricky-code-solutions.md), the index of the proven-solutions library, and then the part that covers your area (A for the solver, the geometry and the core model; B and its continuation C for the UI, the tests and the tooling). Every file in the reading order is written.
>
> Every statement about a behaviour carries one label: **BUILT** (works in JJ CAD, with the test or hands-on step that shows it), **FUSION-REFERENCE** (what Fusion does, from `docs/research/fusion-sketcher-reference.md`), **UNCONFIRMED** (not checked against Fusion: the reference's section 15 register, or anything the reference does not cover), **PLANNED: Phase N** (from `ROADMAP.md` or the parity backlog) or **NOT PLANNED**. Where a fact cannot be established the KB says `Unknown: check <path>`.
>
> The tables between `<!-- kb:generated start:NAME -->` and `<!-- kb:generated end:NAME -->` markers are written by `python tools/kb_gen.py` from the app itself; do not edit them by hand. `tests/unit/test_kb_gen.py` fails when a committed table is stale: run the script and commit. Everything outside the markers is hand-written.
>
> The KB links to the canonical records and does not copy their lists: `STATUS.md` (state, decisions, known issues, runs), `docs/PHASE2-PLAN.md` (departures from Fusion, Confirm rows), `docs/research/fusion-sketcher-reference.md` (Fusion's behaviour, the UNCONFIRMED register in section 15) and `docs/research/fusion-parity-backlog.md` (Fusion features not built yet).

## Reading order

| File | Read it for | State |
|---|---|---|
| [INDEX.md](INDEX.md) | this page: how the KB works and what is where | pass 1 |
| [01-architecture.md](01-architecture.md) | how the code is built: layers, startup, the document and its history, the OCCT kernel and the PlaneGCS solver, undo, the file format, the Qt UI, threads, how to set up, run and test, the ten architecture rules and where each lives | pass 3 |
| [02-ui-map.md](02-ui-map.md) | every menu, toolbar tab, panel, dock, dialog, context menu, marking-menu wedge, shortcut, status-bar item and command-line alias, in screen order | pass 2 |
| [03-command-reference-a.md](03-command-reference-a.md) | the file, edit, view and solid commands, and the sketch reference tables (tools and value boxes, snaps, constraints, dimension and entity types, expression functions) | pass 2 |
| [03-command-reference-b.md](03-command-reference-b.md) | the sketch commands: what each tool draws, snaps to and writes, with its evidence; the modify tools of chunk 5 (Trim, Extend, Break, Fillet, Offset, Mirror, the patterns, Scale, Move/Copy) in section 13; Insert and Export DXF and SVG and File > Open of a .dxf or .svg (chunk 6) in section 14; then one generated entry per command in section 15 | pass 2 |
| [04-plugin-api.md](04-plugin-api.md) | the plugin API 1.0 to 1.10, how to write, load and test a plugin; the AI-parity list, each command the MCP add-on does not offer and why (section 7, item E8c) | pass 3 |
| [05-scripts-and-tools.md](05-scripts-and-tools.md) | every script: the hands-on check, the spikes, the sample-file makers, the generator, the CI workflow | pass 3 |
| [06-user-manual-a.md](06-user-manual-a.md) | Beginner: starting the app, finding your way round the window, navigating, selecting, a first sketch, save and open (a DXF or SVG opened as a sketch, 8.5), getting unstuck | pass 4 |
| [06-user-manual-b.md](06-user-manual-b.md) | Intermediate: reading the sketch screen, constraints, dimensions, typed values, expressions and parameters, every sketch tool, the modify tools (sections 7.11 to 7.18), construction geometry, the palette, the command line, the keys; the document's units, Insert and Export DXF and SVG (section 12, chunk 6) | pass 4 |
| [07-tricky-code-solutions.md](07-tricky-code-solutions.md) | the proven-solutions library's index page: what the library is, how an entry is laid out, one line per entry with its link | pass 5 |
| [07-tricky-code-solutions-a.md](07-tricky-code-solutions-a.md) | Part A, the solver, the geometry and the core model: tangency, redundancy and the DOF, the constrained probe, solver constants, drag, driven dimensions, splines, slots, the region split, picking, text, the origin, typed points, schema migrations, snap finders; from chunk 5 the half-turn Symmetric, the composites' implied joints, offset copies as constants, the fillet's cuts, the held solve's residuals, the large-pattern cost | pass 5 |
| [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md) | Part B, the UI, the tests and the tooling: the GL canvas, the overlay, the text-entry guard, value boxes, modal dialogs, the 1024 x 728 screen, two-tier timing, screen grabs and the open canvas-grab fault, the real pointer, pyautogui and OCR, stubs, PowerShell, the generator's two faults, the status bar, dock sizing, Qt test input, the dwell, viewer quirks; from chunk 5 the grips' click and the click slop, the manipulator's pixel size, the Scale grip, the open Redraw fault and the crash capture, the navigation test and P20, the generator's stale blocks, a small curve's mesh beside large geometry (run 346), an unpinned pytest (run 329) | pass 5 |
| [07-tricky-code-solutions-c.md](07-tricky-code-solutions-c.md) | Part B continued from chunk 6b (B35 onward): a sketch point's marker and the GLSL version line, canvas places as pixel corners, an empty design's Home and the launch camera, the probe's own pick, hands-on views failing on what is not the app, a hidden dock's stale height, widget kinds not themed, the overlay's rounding of preview curves, the hosted ui step's limit | chunk 6b close-out |
| [08-fusion-parity.md](08-fusion-parity.md) | every built command against its Fusion equivalent, with the label; links to the reference, the departures and the backlog | pass 1 |
| [09-testing-and-verification.md](09-testing-and-verification.md) | the test suite, the Windows Actions run, the 1024x728 rule, fail-first stubs, the hands-on scripts, reading a REPORT.md | pass 3 |
| [10-glossary.md](10-glossary.md) | plain-words definitions of every CAD and JJ CAD term used in the KB | pass 3 |
| [11-command-help.md](11-command-help.md) | the Learn-more page: one entry per command, written by the generator from its help record (one-liner, key, when to use it, Fusion's command, other names); a tooltip's Learn more link opens it (Phase 2.5 item E17) | generated, E17 |
| [licences.md](licences.md) | every pinned library's licence at its exact version, PyPI's field beside the project's own LICENSE file (decision 236, chunk 6b item M-I) | pass 1 |
| [kernel-lessons.md](kernel-lessons.md) | the kernel lessons kept from the weekly upstream digest's reference projects (decision 245; no rows yet) | pass 1 |
| [UPDATE.md](UPDATE.md) | the routine at every chunk close-out that keeps the KB accurate: regenerate, update the hand-written sections, re-check the `file:line` citations with `kb_gen --refs`, bump "Last verified", run the checks | pass 4 |

## Where the sources are

The KB is written from these files and nothing else: `CLAUDE.md`, `STATUS.md`, `ROADMAP.md`, `docs/PHASE2-PLAN.md`, `docs/HANDOFF.md` (the 2026-10-11 move to local sessions, historical), `docs/research/fusion-sketcher-reference.md`, `docs/research/fusion-parity-backlog.md`, the `jjcad` package, `tests/`, `tools/`, the hands-on reports in `handson_out/*/REPORT.md` (on Dwayne's PC only, not in git: the KB cites them by path and date), `.github/workflows/tests.yml`, `pyproject.toml` and `git log --stat`.
