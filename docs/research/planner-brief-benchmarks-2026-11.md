# Brief for the JJ CAD planner chat: benchmark and shop reference files (23 Nov 2026)

Written by an outside Claude chat (the Project "SJ Cad read only check and research") at Dwayne's request of 23 Nov 2026. He asked for the JJ CAD build to receive the same benchmark reference his SJ Cad build received that day, corrected for this build. It is research for you to check and use, in the research assistant's lane: it changes no code, rule, roadmap row or decision, and it was written by a chat that has never run JJ CAD.

## Where the files are

On the side branch `docs/benchmark-reference-2026-11`, cut from `main` at `b1910ec`, in `docs/research/`. `main` and `phase-2-5` are untouched. The branch was pushed from outside JJ CAD's gate at Dwayne's word; it is not a registered side stream and nothing should be built on it.

| File | Holds |
|---|---|
| `benchmark-parity-targets-2026-11.md` | What "as good as or better than Fusion" means in numbers: eight findings, the state of the code, Fusion's kernel on paper, the public corpora the repo does not use, 97 metrics (`BM-K1` to `BM-E5`) each with a class, a home and a state (`has`, `planned`, `new`), and eight points for Dwayne (D1 to D8) |
| `shop-inputs-2026-11.md` | Dwayne's shop answers to the SJ Cad build, set beside JJ CAD's own record; machines, materials, proving projects, eight needs checked against `ROADMAP.md`, nine open blanks |
| `shop-reference-specs-2026-11.md` | Published maker figures to design against until his own are known: belts in every size, stitch and thread, machine envelopes, kerf, casting shrink, watch envelopes |

## What Dwayne has already said (23 Nov 2026)

1. Fusion-first stays the bar. SolidWorks and others appear only where Fusion has no tool.
2. The files are for you. He first asked for files only, then for them to be placed in the repo folder; hence the side branch.
3. His SJ Cad shop answers carry over, each marked `SJ-23NOV`, for you to confirm with him before any becomes a decision.

## What the outside chat read, and did not

Read on `main` at `b1910ec`: `CLAUDE.md`, the charter, `ROADMAP.md`, `STATUS.md`'s Next step, the decision queue, `capability-blueprint.md`, the kernel challenge suite, the parity backlog's head, `docs/kb/08-fusion-parity.md`, `pyproject.toml`, `jjcad/kernel/`, `jjcad/plugins/solid/features.py`, and the tests named in the benchmark file's section 1.

Read on `phase-2-5` at `f15deb5` (23 Nov 2026), after the first draft wrongly took `main` for the build's state: the hand-off note, `items.json`, the SPEC sections of the items still to do, `validate.py`, the feature list, the pins and the numbering. Nothing else of that branch's 480 changed files.

Not read: `fusion-sketcher-reference.md`, `test-harness-plan.md`, `phase-2-5-plan.md`, `phase-2-5-audit.md`, `core-assertions.md`, the chunk archives, your `REVIEW-HANDOFF.md`, and anything decided after decision 373.

## What Dwayne needs from you

**1. Check the files before you rely on them.** The same exercise on the SJ Cad build was wrong in eleven places once its planner read the code, and this one's first draft missed a whole branch, so expect errors. Confirm or correct against today's `phase-2-5` and your own notes:
- the benchmark file's section 1 (every row), and bottom-line findings 3, 4, 6, 7 and 8;
- finding 4 first, because it is a claim about shipped code: `jjcad/kernel/validate.py` heals at 1e-6, 1e-5 and 1e-4 mm with a maximum tolerance of 100 times each, and returns the healed body without recording the rung;
- every State cell that says `has` or `planned`, above all the ones marked "by the item's pass";
- the shop file's section 5, each "In `ROADMAP.md`?" answer.

Report it as one table: claim, verdict (confirmed, wrong, stale), the file and line that settles it.

**2. Settle what is yours.** The benchmark file's section 7 ends with the engineering calls that need no decision. Take them, and any other row you judge to be an engineering call.

**3. Put the rest to Dwayne in the decision queue's form:** one row per question, options with the recommended one first. D1 to D8 and the `SJ-23NOV` rows of the shop file's section 1 are the candidates. Where your recommendation differs from the file's, say why in one line. D5 to D8 are scope questions under decision 101; D2 is a product promise.

**4. After his answers, fold the accepted parts into your normal work, without disturbing Phase 2.5's approved order:**
- number the decisions, backlog rows and Confirm rows from your next free numbers (`phase-2-5` at `f15deb5` shows decision 373, P84 and U133);
- Phase 2.5 has eight items left (E25, M-R12, E13, E19, E22, E14, E15, E16). The registry asks nothing new of them. Four rows touch them and only need a number noted: `BM-S3` (E14), `BM-S5` (E22), `BM-E1` and `BM-P14` (E13). Take them at the phase's close-out audit, or leave them, with a reason;
- at Phase 3's planning and each later phase's, copy that phase's accepted `new` metrics into its Tests and pass criteria, fixing each provisional `[J]` number after its first recorded run. `BM-S7` (the Fusion sketch replay) can run as soon as its licence is read, since the headless operations have passed;
- give each accepted scope item a backlog row, labelled non-Fusion where Fusion has no such tool;
- before any corpus is downloaded, have its licence read and recorded in `docs/kb/licences.md` (the Fusion 360 Gallery's and ABC's were not read).

**5. Decide whether the files reach `main`.** Through a build session's docs commit under the gate, by a merge of the side branch, or not at all (Project copies only). That is your call and Dwayne's under invariant 6; then the side branch can be deleted.

## Rules that bind this work

- Every cell tagged `[U]` about Fusion is unverified. Check it against Autodesk's own words before it shapes a SPEC, or make it a Confirm row (charter section 2).
- Every target tagged `[J]` is provisional: no public figure exists. Treat it as a starting point to record and then tighten, never as a measured Fusion value.
- The registry adds to decision 229's benchmark set and the challenge ladder; it replaces nothing in them. Expected values still never come from an engine (decision 244), and timed metrics follow decision 168.
- You do not decide for Dwayne, and no invariant moves.
- If something cannot be checked, say so and leave it open. A blank is better than a guess.

## Done means

- The corrections table exists and every `wrong` or `stale` row names its evidence.
- Each of D1 to D8 and each `SJ-23NOV` row is on the queue for Dwayne, settled by you with a reason, or parked with what it waits on.
- Your notes name which `BM-` rows Phase 2.5's close-out and Phase 3's planning take, and which they leave, with a reason for each one left.
- Nothing on `main` or `phase-2-5` has changed as a result of this brief alone.

## Your reply

About one page for Dwayne, in plain English, in this order: (1) the corrections table; (2) the questions for him, recommended option first; (3) what Phase 2.5's close-out and Phase 3's planning will take from the registry; (4) anything you could not check.
