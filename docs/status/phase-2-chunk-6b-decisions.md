# Phase 2 chunk 6b: the session-settled entries

What this is: the decisions file of chunk 6b, the Phase 2 close (the close-out plan `docs/research/phase-2-closeout/ARCHITECTURE-UPDATE-PLAN.md` section 4; its SPEC is `docs/specs/phase-2-chunk-6b.md`). Dwayne's numbered decisions up to 186 are in [phase-2-chunk-6-decisions.md](phase-2-chunk-6-decisions.md), 187 to 198 in [phase-2-closeout-decisions.md](phase-2-closeout-decisions.md); those from 199 on are recorded here, verbatim and numbered, by the session that receives them (`tools/make_prompt.py` reads a chunk's numbered decisions from its own decisions file). The session-settled entries (decision 101) of chunk 6b's sessions are below, S1 onward, each with its reason and source; the planner chat audits every one.

Decisions 1 to 200 stand.

#### Decisions 199 and 200 (Dwayne, 2026-11-04): chunk 6b's build order and the sketch chamfer's place

Decided by Dwayne through the planner chat on 2026-11-04 (about 06:50 ET), both as recommended; each text below is copied verbatim from session PL1's prompt.

199. (Chunk 6b's build order, the close-out plan's section 4) Approved: items N1 to N30 of the plan's sections 4.1 and 4.2, one branch `phase-2-chunk-6b`, sessions of five and a close-out session; session 1 takes N1, N2, N3, N7 and N8 (no research needed), session 2 N4, N5, N6, N9 and N10 once the research assistant's notes on P37, P38 and P35 exist (else each is built to its Confirm row, decision 191); sessions 3 to 6 as the plan has them (N11 to N15, N16 to N20, N21 to N25, N26 to N30).
200. (P44, Sketch Chamfer: Fusion documents it, SKT-ADD-CHAMFERS) Placed in Phase 3 chunk 1 with the other sketch rows of decision 193 (P2, P7, P8, P13, P31, P32, P40, P41).

#### Session-settled entries of build session PL1 (decision 101)

Build session PL1 (Opus 5.5 at xhigh, 2026-11-04), the first of chunk 6b. Each entry names what was settled and its source; decision 101 (b) unless it says otherwise.

- **S1 (step 0): the Not Fusion paragraph gets back the plan's R19 clause.** Session AP1 applied R19 with its own check against Autodesk's help and dropped the plan's clause that the research assistant confirms each row before the list is final. The planner chat's audit of AP1 restores it: the paragraph now says so, and a row that turns out to be a Fusion behaviour becomes a backlog row, beside AP1's account of its own check. Source: the plan's change R19, decision 192, session PL1's prompt.
- **S2 (step 0): ROADMAP.md's E1 names the AutoConstrain seam.** Backlog row P39 places the seam in item E1 (a registered command that takes a proposed constraint set and applies it as one E3 transaction, one undo step, which the add-on calls), but E1's own text did not name it, so a builder reading the ROADMAP alone would miss it. E1 now names it with P39's words. Source: the backlog's row P39, session PL1's prompt.
- **S3 (step 0): P24's backlog cell drops "research, then".** The cell read "research, then placed: chunk 6b-2 (N28)" while the plan's section 4.2 says no research: the Fusion API's words (`SketchCurve.extend`) settle it. Source: the plan's row N28, session PL1's prompt.
