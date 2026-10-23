# JJ CAD knowledge base

**Who this is for:** Dwayne, future Claude Code sessions and the Project review chat.
**Read this when:** you start any work on JJ CAD, before opening the file for your task.

Last verified: `main @ 55ad577` (2026-10-23). Pass 1 wrote this index, [08-fusion-parity.md](08-fusion-parity.md), the generator `tools/kb_gen.py` and its test; pass 2 wrote [02-ui-map.md](02-ui-map.md) and the command reference in two parts; pass 3 wrote the architecture, plugin API, scripts, testing and glossary files; pass 4 wrote the two user-manual parts and `UPDATE.md`; the file still listed as planned below is not written yet.

## How to use this KB

> Read this file first, then only the file for the task at hand. Before writing code, always read `07-tricky-code-solutions.md` (not written yet; pass 5). A file named without a link below is planned and not written yet; it gets its link when it lands.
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
| [03-command-reference-b.md](03-command-reference-b.md) | the sketch commands: what each tool draws, snaps to and writes, with its evidence, then one generated entry per command | pass 2 |
| [04-plugin-api.md](04-plugin-api.md) | the plugin API 1.0 to 1.9, how to write, load and test a plugin | pass 3 |
| [05-scripts-and-tools.md](05-scripts-and-tools.md) | every script: the hands-on check, the spikes, the sample-file makers, the generator, the CI workflow | pass 3 |
| [06-user-manual-a.md](06-user-manual-a.md) | Beginner: starting the app, finding your way round the window, navigating, selecting, a first sketch, save and open, getting unstuck | pass 4 |
| [06-user-manual-b.md](06-user-manual-b.md) | Intermediate: reading the sketch screen, constraints, dimensions, typed values, expressions and parameters, every sketch tool, construction geometry, the palette, the command line, the keys | pass 4 |
| `07-tricky-code-solutions.md` | the proven-solutions library: one entry per problem that took more than one commit or a red run | planned, pass 5 (may split into -a and -b) |
| [08-fusion-parity.md](08-fusion-parity.md) | every built command against its Fusion equivalent, with the label; links to the reference, the departures and the backlog | pass 1 |
| [09-testing-and-verification.md](09-testing-and-verification.md) | the test suite, the Windows Actions run, the 1024x728 rule, fail-first stubs, the hands-on scripts, reading a REPORT.md | pass 3 |
| [10-glossary.md](10-glossary.md) | plain-words definitions of every CAD and JJ CAD term used in the KB | pass 3 |
| [UPDATE.md](UPDATE.md) | the routine at every chunk close-out that keeps the KB accurate: regenerate, update the hand-written sections, re-check the `file:line` citations with `kb_gen --refs`, bump "Last verified", run the checks | pass 4 |
| [HANDOFF.md](HANDOFF.md) | the state between passes: what is done, the next file and its sources, open questions; deleted when the KB is complete | pass 1 |

## Where the sources are

The KB is written from these files and nothing else: `CLAUDE.md`, `STATUS.md`, `ROADMAP.md`, `docs/PHASE2-PLAN.md`, `docs/HANDOFF.md` (the 2026-10-11 move to local sessions, historical), `docs/research/fusion-sketcher-reference.md`, `docs/research/fusion-parity-backlog.md`, the `jjcad` package, `tests/`, `tools/`, the hands-on reports in `handson_out/*/REPORT.md` (on Dwayne's PC only, not in git: the KB cites them by path and date), `.github/workflows/tests.yml`, `pyproject.toml` and `git log --stat`.
