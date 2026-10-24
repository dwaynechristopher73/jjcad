# Tricky code, proven solutions. Part A: the solver, the geometry and the core model

**Who this is for:** a Claude Code session about to change the solver, the sketch model, the geometry (regions, snaps, text) or the file format; Dwayne when a session's report mentions one of these problems.
**Read this when:** before writing code in `jjcad/solver`, `jjcad/core/sketch`, `jjcad/kernel/text.py` or `jjcad/core/fileformat.py`, and whenever a solve, a drag, a profile fill or a saved file misbehaves.

Back to [INDEX.md](INDEX.md). The index page of this library is [07-tricky-code-solutions.md](07-tricky-code-solutions.md); the UI, test and tooling problems are in [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md). Related: [01-architecture.md](01-architecture.md) section 7 (the solver as used) and section 9 (the file format), [09-testing-and-verification.md](09-testing-and-verification.md) section 7 (timing limits), [10-glossary.md](10-glossary.md).

How this page is made: hand-written from `git log --stat`, `STATUS.md` and its archives under `docs/status/` (the decisions, the known issues, every red or cancelled run), the spikes in `tools/spikes/`, the tests and the local hands-on reports, read at `main @ 55ad577` (2026-10-23). Every code line below is copied from the repository with its path and lines. Every entry is **BUILT** unless its heading says otherwise: the proof names the test (with its line) or the report that shows it. Where a figure is quoted it is the one the record gives, with the run or spike it came from.

**Words used on this page.** A *constraint* is a rule the sketch solver must keep (two lines parallel, a point on a curve). The *degrees of freedom* (DOF) of a sketch are the number of independent ways its geometry can still move; zero means fully constrained. A *dimension* is a constraint with a value (a length, an angle); a *driven dimension* only reads a measurement and holds nothing, shown in parentheses. A *redundant* constraint repeats what the others already hold; a *conflicting* one cannot be kept with them. A *badge* is the small pictogram drawn beside a curve for a constraint. A *hollow dot* marks a free end, a curve's end joined to nothing. PlaneGCS is FreeCAD's sketch solver, used through the `planegcs` wheel ([01-architecture.md](01-architecture.md) section 7).

## Entries

| # | Problem | Where it lives |
|---|---|---|
| A1 | Tangency at a shared point: the distance form is degenerate there | `jjcad/solver/planegcs_backend.py` |
| A2 | Computed angles and pairings, and the degeneracy check after a solve | `planegcs_backend.py`, `jjcad/core/sketch/editor.py` |
| A3 | Redundancy and the DOF: diagnose at the solution, judge by the DOF, not the ID | `planegcs_backend.py`, `editor.py` |
| A4 | Which curves are constrained: the set-splitting probe with a time budget | `planegcs_backend.py` |
| A5 | Fixed geometry held as solver constants (exploded text in 7 ms, not 351) | `planegcs_backend.py` |
| A6 | Direct drag: the pinned hybrid and the residual check | `jjcad/core/sketch/drag.py`, `planegcs_backend.py` |
| A7 | Driven dimensions stay out of the solver; the value-only solve path | `jjcad/core/sketch/solve.py` |
| A8 | Splines in PlaneGCS: the form, the periodic start, held fit points, the handle knot | `planegcs_backend.py`, `jjcad/core/sketch/splines.py` |
| A9 | Curved slots: the parametric composite and the seating before the first solve | `planegcs_backend.py` |
| A10 | The region split: tangent contacts, the hash grid and exact areas | `jjcad/core/sketch/regions.py` |
| A11 | Picking priority: badge, dimension text, point, curve, profile | `jjcad/plugins/sketch/controller.py`, `jjcad/core/sketch/hittest.py` |
| A12 | Text through OCCT: find the font first, refuse a missing letter by name | `jjcad/kernel/text.py` |
| A13 | The sketch origin as a snap and join target (departure 38) | `jjcad/core/sketch/snaps.py`, `jjcad/solver/backend.py` |
| A14 | Typed points join exact hits only (departure 33 as changed) | `jjcad/plugins/sketch/tools.py` |
| A15 | Schema migrations and the old-schema sample makers | `jjcad/core/fileformat.py`, `tests/data/make_*.py` |
| A16 | Replacing a built-in snap finder by its ID (API 1.9) | `jjcad/core/registry.py` |

---

## A1. Tangency at a shared point: the distance form is degenerate there

**Problem.** A Tangent constraint between two curves that meet at a point was reported redundant by PlaneGCS, and the DOF came out wrong.

**Why it is tricky.** The obvious tangent form (the perpendicular distance from a centre to a line equals the radius) has a gradient of zero exactly at the solution when the two curves already share the point: the equation touches zero rather than crossing it. PlaneGCS reads that as a dependent equation and names the constraint redundant. FreeCAD avoids it with `angle_via_point`, an angle between the two curves measured at the shared point, with the angle read from the geometry as drawn and snapped to 0 or pi.

**What was tried.** The planning spike (`docs/PHASE2-PLAN.md` section 2.2) found the mechanism; chunk 1 built the rule (`ede7ad5`); chunk 2's case 57 showed that a line whose end is held *on* a circle by a point-on-curve coincident needs the same form, because the distance form is degenerate there too (`d4c91cf`; `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Solver forms").

**Proven solution.** Tangent constraints are realised at the first solve, not when they are added, so every coincident they depend on is known. `jjcad/solver/planegcs_backend.py:780-792`:

```python
    def _realise_tangents(self) -> None:
        pending, self._pending_tangents = self._pending_tangents, []
        for cid, refs, driving in pending:
            a, b = refs
            (ka, sa), (kb, sb) = self._curve(a), self._curve(b)
            shared = self._shared_point(a, b)
            if shared is not None:
                angle = self._sketch.calculate_angle_via_point(sa, sb, self._point_id(shared))
                snapped = 0.0 if abs(angle) < math.pi / 2 else math.pi
                tags = [self._sketch.set_angle_via_point(sa, sb, self._point_id(shared), snapped, driving=driving)]
            else:
                tags = [self._distance_tangent(cid, ka, sa, kb, sb, driving)]
            self._record(cid, tags)
```

`_shared_point` (`planegcs_backend.py`, the position fallback at lines 747-757) finds the point through the coincidence groups first, then by position: two endpoints within `SHARED_POINT_TOLERANCE` (1e-6 mm, line 68) count as one point; centres never do. The module docstring states the rule (`planegcs_backend.py:1-14`).

**Proof.** `tests/unit/sketch/test_solver_cases.py:439` (`test_tangent_formulation_follows_the_shared_point`) and `:427` (`test_tangent_to_a_curve_the_line_ends_on_uses_the_angle_form`); solver case 57 in `tests/unit/sketch/cases/`. The hands-on steps: `p2c1` step 4 (the press-drag tangent arc) and `p2c4` step 2 (a line started on an arc's end), `handson_out/p2c4/REPORT.md`, 2026-10-22 (local, not in git).

**Pitfalls.** Realising a Tangent before its coincident is added puts it on the distance form and the redundancy comes back. The angle must be snapped to 0 or pi: an angle read as 0.3 rad and used as is would hold the curves at 0.3 rad apart. Curvature (G2) is realised the same lazy way and starts from the same angle (`_realise_curvatures`, called beside `_realise_tangents` in `solve` and `diagnose`). A Tangent without a shared point accepts a line and an ellipse; any other pair of general curves is refused with "join them at a point first" (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 1)").

---

## A2. Computed angles and pairings, and the degeneracy check after a solve

**Problem.** Two cases looked solved and were not: Parallel plus Perpendicular on the same two lines (or Horizontal plus Vertical on one line) "converged" by shrinking a line to zero length with no conflict reported; and a Symmetry between two lines could converge with the second line turned end for end.

**Why it is tricky.** PlaneGCS judges a solve by its equations, not by whether the geometry still exists: a zero-length line satisfies both Parallel and Perpendicular. And an equation such as symmetry or tangency has more than one solution; which one the solver lands on depends on how the equation was written, so a value or a pairing that is assumed instead of read from the drawing picks the wrong one.

**What was tried.** The chunk 2 spike `tools/spikes/sketch_symmetry.py` tried three pairings for two arcs and both candidates for Collinear before any expectation was written (`docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes"). The chunk 3 spike `tools/spikes/sketch_dimensions.py` measured what a negative or zero value does to each dimension form (a negative distance fails or collapses; 40 to -40 fails rather than flipping).

**Proven solution.** Rule 2 of the backend: values derived from the geometry are computed, never assumed, and the solved result is checked for degeneracy before anything is written back (`planegcs_backend.py:15-17`). The check, `planegcs_backend.py:1099-1122`:

```python
    def _degenerate(self) -> list[str]:
        out: list[str] = []
        for entity_id in self._order:
            kind = self._curves[entity_id][0]
            if kind == "line":
                (x0, y0), (x1, y1) = self.point(f"{entity_id}.start"), self.point(f"{entity_id}.end")
                if math.hypot(x1 - x0, y1 - y0) < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "circle":
                if self.circle(entity_id)[2] < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "arc":
                _cx, _cy, r, a0, a1 = self.arc(entity_id)
                if r < DEGENERATE_LENGTH or abs(a1 - a0) < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "ellipse":
                if self.ellipse(entity_id)[3] < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "spline":
                fit = [self.point(ref) for ref in self._splines[entity_id]["fit"]]
                if any(math.dist(a, b) < DEGENERATE_LENGTH for a, b in zip(fit, fit[1:])):
                    out.append(entity_id)  # two fit points on top of each other
        return out
```

A solve that passes PlaneGCS but lists a degenerate entity gets the status `"degenerate"` (`planegcs_backend.py:1065-1068`), and the constraint tools treat a failed **or degenerate** solve as a conflict and refuse it (`jjcad/core/sketch/editor.py`, `add_constraint`, line 404 onwards; `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Collapse instead of conflict"). Symmetry picks the pairing (start with start, or start with end) that the current geometry is nearest to (`_c_symmetric`, `planegcs_backend.py:617-639`; the docstring at lines 40-45). The model refuses a negative or zero distance, radius or angle before the solver sees it (`jjcad/core/sketch/dimensions.py`, `check_value`; a labelled departure, Confirm row).

**Proof.** `tests/unit/sketch/test_solver_cases.py:459` (`test_degenerate_results_are_reported_not_committed`); the symmetry cases among 33 to 70 (`docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Solver cases 33 to 70"); `tests/unit/sketch/test_dimensions.py` for the refused values.

**Pitfalls.** A zero value on a distance dimension collapses the line instead of failing, so the model's refusal is the only thing that stops it. Two arcs mirrored by centres plus radius plus one endpoint pair carry a redundant equation (a point on a known circle has one degree of freedom): the two endpoint pairs plus equal radius is the clean form (five equations). Chunk 5 replaced that form too (decision 1, spike J): the two end pairs plus equal radius are named redundant at exactly a half-turn (a slot's caps, a double root as in A9), so two arcs are mirrored by their centres, one end pair and a shared sweep parameter, clean at every sweep (`_symmetric_arcs` in `planegcs_backend.py`; `tests/unit/sketch/test_constraints.py`, `test_symmetric_on_two_half_turn_arcs_is_accepted_and_mirrors_them`). A spline's degeneracy is two fit points on top of each other, not a zero length.

---

## A3. Redundancy and the DOF: diagnose at the solution, judge by the DOF, not the ID

**Problem.** Three things went wrong together: PlaneGCS counted "Collinear twice", "Parallel on two Horizontal lines" and "Equal plus two equal dimensions" as independent equations; it named only *one* member of a dependent group redundant, and not always the new one (a second Horizontal on a fully fixed line was named K1, the old one); and its own `equal_length` on two lines hid the redundancy of a second equal dimension (DOF 5 where the geometry has 6).

**Why it is tricky.** Those equations are only dependent *at the solution*: away from it they point in different directions, so a diagnosis before the solve sees independent equations. And a dependent group has no "new" member from the solver's point of view; any one of them can be dropped.

**What was tried.** Chunk 1 judged redundancy by the ID PlaneGCS named (`ede7ad5`). The chunk 2 spike (`b635975`, `tools/spikes/sketch_symmetry.py`) showed the ID was unreliable and the pre-solve count wrong; `d4c91cf` built the rules below. The chunk 3 spike (`f996a9e`, `tools/spikes/sketch_dimensions.py`) measured that a driving dimension added at the measured value to an already determined measure is named redundant before the solve with the DOF unchanged, so the same rule tells an over-constraining dimension from a conflicting constraint (`docs/status/phase-2-chunk-3.md`, "Chunk 3 spikes", "The downgrade rule").

**Proven solution.** Four pieces.

1. `solve()` diagnoses before the solve (for conflicts) and again after it, and takes the DOF and the redundant list from the solved geometry (`planegcs_backend.py:1048-1059`):

```python
        if diagnose:
            # Redundancy (and the dof it hides) often shows only at the solution: before the
            # solve, "collinear twice" or "parallel on two horizontal lines" count as independent
            # equations (chunk 2 spike). A failed solve is re-diagnosed where it stopped, which
            # can name the conflicting set the first pass could not.
            after = self._sketch.diagnose()
            if result.status == "ok":
                self._last_dof = int(after.dof)
                result.dof = self._last_dof
                for cid in self._ids(after.redundant):
                    if cid not in result.redundant:
                        result.redundant.append(cid)
```

2. A constraint tool compares the DOF before and after adding: unchanged means redundant, refused with `REDUNDANT_MESSAGE` ("Already satisfied by the existing constraints, so nothing was added", `jjcad/core/sketch/editor.py:402`, used by `add_constraint` from line 404). Fix is exempt (the end of a horizontal line with a fixed start has a determined y and a free x; Fusion adds the Fix).

3. Equal on two lines is two point-to-point distances sharing one free length parameter, FreeCAD's form (`planegcs_backend.py:555-565`, inside `_c_equal`):

```python
        if k1 == "line" and k2 == "line":
            # FreeCAD's form: two point-to-point distances sharing one free length parameter.
            # PlaneGCS's own equal_length hides the redundancy of a second equal dimension
            # (dof 5 where the geometry has 6, chunk 2 measurement); this form reports it.
            (x0, y0), (x1, y1) = self.point(f"{refs[0]}.start"), self.point(f"{refs[0]}.end")
            length = self._sketch.add_param(math.hypot(x1 - x0, y1 - y0))
            self._internal_params.append(length)
            return [
                self._sketch.p2p_distance(self._point_id(f"{refs[0]}.start"), self._point_id(f"{refs[0]}.end"), length, driving=driving),
                self._sketch.p2p_distance(self._point_id(f"{refs[1]}.start"), self._point_id(f"{refs[1]}.end"), length, driving=driving),
            ]
```

   Fix on an arc pins the centre, the start point and the sweep angle, five equations for five degrees of freedom (`_c_fix`, `planegcs_backend.py:398` onwards); chunk 1's form fixed all three points plus the radius, seven equations, and PlaneGCS named the Fix itself redundant (cases 45, 52, 59, 61, 62).

4. A new dimension is created driving at the measured value; if it is named redundant **or the DOF does not drop**, it over-constrains and is created driven after the warning (`editor.py:548-585`, `add_dimension`; the test at line 585 reads `dimension.id in report.redundant or report.dof >= before.dof`).

**Proof.** `tests/unit/sketch/test_solver_cases.py:383` (`test_redundancy_that_only_shows_at_the_solution_is_reported`), `:399` (`test_equal_lines_report_a_second_equal_dimension_redundant`), `:418` (`test_fix_on_an_arc_writes_five_equations`); solver cases 28 (redundant) and 29 (conflicting) and 87 to 89 and 100 for the downgrade; `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:288` (the dialog and Toggle Driving on screen). Hands-on: `p2c2` step 5, `handson_out/p2c2/REPORT.md`, 2026-10-18 (local).

**Pitfalls.** Comparing the redundant *IDs* before and after adding breaks as soon as PlaneGCS names an old member; compare the count or the DOF. A driven dimension is never named and leaves the DOF alone (A7). After a failed solve the second diagnosis is what names the conflicting set, so do not skip it on failure. A collapse is not a conflict in PlaneGCS's eyes (A2).

---

## A4. Which curves are constrained: the set-splitting probe with a time budget

**Problem.** The sketch colours each curve by whether it is fully determined (white) or still free (blue), and the Browser shows a padlock when the whole sketch is. PlaneGCS gives no list of dependent parameters; its `Diagnosis` has `dof`, `conflicting`, `redundant`, `partially_redundant` and nothing else (checked twice).

**Why it is tricky.** The only probe available is "fix a free parameter and see whether the DOF drops". Chunk 1 did that once per parameter: 0.01 to 0.53 ms on the 32 small cases, **110 ms at 50 free lines and 31 s at 400** (the chunk 2 spike, `tools/spikes/sketch_drag.py` and `docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes", "Constrained-flag probe is too slow").

**What was tried.** Chunk 1's per-parameter probe (`ede7ad5`); chunk 2 replaced it with the set-splitting probe (`d4c91cf`); run 140 (`a571bf2`) went red when the 20-point spline's probe stopped at the app's 50 ms budget on the runner (50.39 ms against 11.24 ms here), fixed in `d5e1c7f` by giving the probe its tier's limit as its budget; run 183 (`700f924`) went red when the fixed-constants test's *reference* path ran out of a fixed 10 s budget on the runner (10.69 s against 1.89 s here), fixed in `e19603a` with an unlimited budget for that reference path only.

**Proven solution.** Fix every parameter of a *set of entities* at once and re-diagnose: an unchanged DOF proves the whole set determined (fixing a free parameter always lowers the DOF), a lower DOF splits the set in two and recurses. The probe stops at its budget and says so. `planegcs_backend.py:1123-1168`:

```python
    def _probe_constrained(self, dof: int, budget_s: float = DEFAULT_PROBE_BUDGET_S) -> tuple[dict[str, bool], bool]:
        """Which entities and points are fully determined (see the module note).
        Returns the flags and whether the probe finished inside its budget."""
        solver = self._sketch.solver
        all_params = [p for params in self._params.values() for p in params]
        out: dict[str, bool] = {}
        complete = True
        if dof <= 0:
            for ref in list(self._params) + list(self._point_params):
                out[ref] = True
            return out, True
        if dof >= len(all_params) and not self._internal_params:
            for ref in list(self._params) + list(self._point_params):
                out[ref] = False
            return out, True
        deadline = time.perf_counter() + budget_s

        def lowers_dof(refs: list[str]) -> bool:
            params = [p for ref in refs for p in self._params.get(ref, self._point_params.get(ref, ())) if not solver.is_param_fixed(p)]
            if not params:
                return False
            for p in params:
                solver.set_param_fixed(p, True)
            try:
                return self._sketch.diagnose().dof < dof
            finally:
                for p in params:
                    solver.set_param_fixed(p, False)

        def probe(refs: list[str]) -> None:
            nonlocal complete
            if time.perf_counter() > deadline:
                complete = False
                for ref in refs:
                    out[ref] = False
                return
            if not lowers_dof(refs):
                for ref in refs:
                    out[ref] = True
                return
            if len(refs) == 1:
                out[refs[0]] = False
                return
            half = len(refs) // 2
            probe(refs[:half])
            probe(refs[half:])
```

A fully constrained sketch costs one diagnosis, a mostly free one about two per entity; `SolveResult.probe_complete` and `SolveReport.probe_complete` say when the colouring is partial. The default budget is `DEFAULT_PROBE_BUDGET_S` in `jjcad/solver/backend.py` (50 ms).

**Proof.** `tests/unit/sketch/test_solver_cases.py:283` (`test_set_splitting_probe_matches_the_per_parameter_probe`, the new probe against the old on every case), `:318` (`test_probe_stops_at_its_budget_and_says_so`), `:331` (`test_fully_constrained_sketch_probe_costs_one_diagnosis`); the tiers at `test_solver_cases.py:38-40` (`RUNNER`, `MAX_PROBE_S`).

**Pitfalls.** A B-spline's start and end points are tied to its poles and must count among its parameters: the old probe never fixed them and read them as determined (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 1)", "Solver cases 101 to 140"). An arc's start and end follow the arc rules; the old probe read them as determined on a free arc too. A fixed budget in a *test's* reference path is a red run waiting for a slow runner (run 183): give a reference computation all the time it needs and time only the app's own path, in two tiers ([07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md), B7).

---

## A5. Fixed geometry held as solver constants (exploded text in 7 ms, not 351)

**Problem.** A sketch holding "JJ CAD 42" exploded into 121 fixed pieces took 351 ms to solve and diagnose (chunk 4 item 12's known issue).

**Why it is tricky.** Every fixed piece went to PlaneGCS as free parameters plus the equations of its Fix (two per point, poles included), so both diagnoses factorised a large system that could only ever come out as "everything fixed". FreeCAD holds blocked geometry as constants instead. But holding **every** fixed entity that way is wrong: PlaneGCS skips a constraint whose parameters are all constants when the system has no other unknowns, so a violated Horizontal on a fixed tilted line reported "ok" with nothing named, and where a conflict was named the Fix dropped out of the list.

**What was tried.** The session 3d spike `tools/spikes/sketch_fixed_constants.py` (its docstring, lines 1-25, has the figures): `--dump` of all 142 solver cases and ten fixed-geometry sketches before and after, `--diff` between them; FreeCAD's literal approach changed 8 of 152 outcomes for the worse (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3d)", step 0(b)). Built in `2131264`; session 4d's Fix C (`fc81766`) added the joints by construction so exploded letters joined end to end still stay constants.

**Proven solution.** A fixed entity is held as constants only when a driving Fix on the entity itself is the only constraint or dimension naming it or any of its points, and no point of it is pinned by a drag. `planegcs_backend.py:919-932`:

```python
    def _constant_entities(self) -> list[str]:
        """The fixed entities nothing else refers to: a driving Fix on the
        entity itself is the only constraint or dimension naming it or one of
        its points (a joint by construction does not count), and no point of
        it is pinned by a drag."""
        skip = set(self._joints_by_construction())
        uses: dict[str, list[tuple[str, list[str], bool]]] = {}
        for cid, type_, refs, _value, driving in self._constraints:
            if cid in skip:
                continue
            for entity_id in {ref.split(".", 1)[0] for ref in refs}:
                uses.setdefault(entity_id, []).append((type_, refs, driving))
        pinned = {ref.split(".", 1)[0] for ref in self._pinned}
        return [e for e in self._order if uses.get(e) == [("fix", [e], True)] and e not in pinned]
```

`_hold_fixed_as_constants` (`planegcs_backend.py:934-975`) runs once before the first solve, diagnosis, pin or point move: it fixes the entity's parameters with `set_param_fixed`, clears its Fix equations and its own internal ones (a B-spline's ends on its poles, a spline's fit points on the curve) by tag, and records the entity in `constant_entities`. A joint between two fixed pieces whose points already meet (within `SHARED_POINT_TOLERANCE`) is satisfied by construction: its equations are cleared with the Fix equations and it is not a use of either entity (`_joints_by_construction`, `planegcs_backend.py:902-917`); a joint whose points do not meet is solved as usual, so its conflict is still named.

**Proof.** `tests/unit/sketch/test_fixed_constants.py:107` (the same report with and without the constants for seven sketches), `:112` (121 pieces held, DOF 0 unchanged), `:135` (a conflicting Horizontal on a piece is refused and names the Fix), `:147` (a joint that does not meet is solved and named), `:159` (the timed solve, two tiers: 50 ms here, 250 ms on the runner). Measured after: the solve with both diagnoses 0.23 ms, `solve_sketch` 6.68 ms.

**Pitfalls.** Hold nothing that anything refers to: a constraint on constants only is skipped silently. `set_point` and `set_radius` leave a constant where it is (before, the Fix equations pulled such a move back). The test's reference path (every Fix as equations) needs an unlimited probe budget (run 183, A4). A released pin leaves a constant fixed.

---

## A6. Direct drag: the pinned hybrid and the residual check

**Problem.** Dragging a point had to keep it under the cursor where the constraints allow and let it slide where they do not, at one solve per mouse move. Plain set-and-solve left a rectangle's corner 8 mm off the cursor (the horizontal side held y); marking the point's parameters fixed failed every step on a horizontal line with a fixed start; FreeCAD's temporary move constraints are out of reach because the binding exposes no constraint tag argument.

**Why it is tricky.** Two different failures look alike: "the constraints forbid this move" (fall back and slide) and "the move is fine" (keep it). And without a diagnosis PlaneGCS reports **Success for a constraint whose parameters are all pinned**: it has no unknowns, so it is skipped rather than violated. A fully fixed line therefore "moved" with the cursor in the first build.

**What was tried.** The chunk 2 spike `tools/spikes/sketch_drag.py` measured three strategies on six sketches (`docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes", the drag table); the hybrid won. The per-move cost at size (solve 1.0 ms at 400 lines, diagnose 19 to 26 ms) decided that a drag keeps one backend and solves without diagnosing.

**Proven solution.** `jjcad/core/sketch/drag.py:89-120`:

```python
    def move_to(self, cursor: tuple[float, float]) -> bool:
        """Drag to ``cursor`` (sketch coordinates). Returns True when the
        geometry changed on this move."""
        self.moves += 1
        before = {ref: self.backend.point(ref) for ref in self.points}
        if self.radius_entity is not None:
            return self._move_radius(cursor)
        dx, dy = cursor[0] - self.start[0], cursor[1] - self.start[1]
        targets = {ref: (x + dx, y + dy) for ref, (x, y) in self.points.items()}
        for ref in self.held:
            self.backend.pin(ref)
        for ref, (x, y) in targets.items():
            self.backend.pin(ref)
            self.backend.set_point(ref, x, y)
        result = self.backend.solve(probe=False, diagnose=False)
        for ref in targets:
            self.backend.pin(ref, False)
        if result.status != "ok":
            self.fallbacks += 1
            for ref, (x, y) in targets.items():
                self.backend.set_point(ref, x, y)
            result = self.backend.solve(probe=False, diagnose=False)
        for ref in self.held:
            self.backend.pin(ref, False)
        self.last_status = result.status
        if result.status != "ok":
            # the constraints could not be met from here: put the dragged points back and resolve
            for ref, (x, y) in before.items():
                self.backend.set_point(ref, x, y)
            self.backend.solve(probe=False, diagnose=False)
            return False
```

The residual check that makes a fully fixed line stay put, `planegcs_backend.py:1033-1040`:

```python
        status = self._sketch.solve()
        met = status in _OK and not conflicting
        if met and not diagnose:
            # Without a diagnosis a constraint whose parameters are all pinned has no unknowns
            # and is skipped rather than violated (the solve still says Success), so the
            # residuals decide: every constraint must be met (a drag's pinned point that the
            # constraints forbid shows up here).
            met = self.worst_residual() <= RESIDUAL_TOLERANCE
```

`RESIDUAL_TOLERANCE` is 1e-6 (`planegcs_backend.py:69`). The diagnosis and the constrained probe run once, on the release; the release commits one undo step ("Drag"); an unmoved drag commits nothing.

**Proof.** `tests/unit/sketch/test_solver_cases.py:342` (`test_pinned_point_follows_the_cursor_and_the_rest_stretches`) and `:365` (`test_pinned_solve_fails_where_the_constraints_forbid_and_plain_slides`); `tests/unit/sketch/test_drag.py:36`, `:50`, `:62` (`test_fully_constrained_geometry_does_not_move`), `:148` (the move cost at size, two tiers); on screen `tests/ui/sketch/test_sketch_chunk2.py:261` (a free end stretches live and is one undo step). Hands-on: `p2c2` step 3 and the `diag_c2` run of 2026-10-18 (`handson_out/diag_c2/after_drag.png`, `after_undo.png`, local).

**Pitfalls.** The second failure path must put the points back and re-solve, or the display shows a half-moved sketch. A spline's other fit points must be held during a drag of one, or they move too (A8; `DragSession.held`). Never recompute profiles per drag frame: the region split runs once per commit and the fill is hidden during a drag (Dwayne's design note, `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Profiles are the regions"). A drag that moved nothing commits nothing, so the next Ctrl+Z undoes the step before it (chunk 2 finding 2).

---

## A7. Driven dimensions stay out of the solver; the value-only solve path

**Problem.** Two related ones. A driven dimension whose stored value was stale pulled the geometry: a free line's end moved to (60, 0) with a driven length still reading 50 landed at (55, 0). And a parameter change on a chain of 400 dimensioned segments cost 2.1 s, of which the diagnosis was 0.86 s and the solve 1.0 s.

**Why it is tricky.** A driven dimension changes nothing, as the DOF shows, but loaded into the solver as an equation it is one more thing the solver tries to satisfy. And a value change leaves the structure of the sketch alone, so its diagnosis and constrained probe only repeat what the last structural solve found, at a cost that grows much faster than the constraint count (42 ms at 400 coincidents, 1.9 s with 400 length dimensions on top).

**What was tried.** The chunk 3 spikes `tools/spikes/sketch_dimensions.py` and `sketch_parameters.py` measured both before any limit was written (`docs/status/phase-2-chunk-3.md`, "Chunk 3 spikes": "Driven dimensions stay out of the solver" and "The 50 ms criterion").

**Proven solution.** Driven dimensions add no equation to the backend and are measured in core from the geometry after every solve (`jjcad/core/sketch/dimensions.py`, `measure` and `measure_driven`); `Dimension.value` of a driven one is that measurement. A value-only change solves with the previous report's structure carried over, `jjcad/core/sketch/solve.py:112-140`:

```python
def solve_sketch(sketch: Sketch, write: bool = True, probe: bool = True, previous: SolveReport | None = None) -> SolveReport:
    ...
    backend = build_backend(sketch)
    if previous is not None and previous.status == "ok":
        quick = backend.solve(probe=False, diagnose=False)
        if quick.status == "ok":
            report = SolveReport(
                "ok", previous.dof, [], list(previous.redundant), list(previous.partially_redundant), [],
                dict(previous.constrained), previous.probe_complete, quick.seconds, 0.0, previous.message, previous.conflict_words,
            )
            if write:
                write_back(sketch, backend)
            return report
        backend = build_backend(sketch)
    result = backend.solve(probe=probe)
```

`SketchEditor.commit(structural=False)` uses it for a dimension's value or text offset, and `SketchFeature.execute` uses it on regeneration whenever the sketch's structure key (entities, constraints, dimension types, references, driven flags and quadrants) matches the last good solve's (`jjcad/plugins/sketch/feature.py`). That path costs 5.4 ms at 50 segments and 1.15 s at 400, against 58 ms and 2.1 s.

**Proof.** `tests/unit/sketch/test_solver_cases.py:483` (`test_driven_dimension_reads_back_the_measured_value`); `tests/unit/sketch/test_dimensions.py:426` (`test_a_parameter_change_takes_the_value_only_path_within_the_spike_limits`, two tiers: 50 ms here and 200 ms on the runner for 50 segments, a loose 10 s and 30 s for 400, the figures appended to `test-output/sketch_solve.txt`).

**Pitfalls.** A failed quick solve must fall back to the full solve, or the conflict is never named. The structure key must include the driven flags and the quadrant codes: toggling Driven or moving an angle's text to another quadrant is a structural change. The residual check of A6 is what judges the quick solve, so it needs `diagnose=False`, not a skipped check.

---

## A8. Splines in PlaneGCS: the form, the periodic start, held fit points, the handle knot

**Problem.** Four problems in one entity. Fit points held as free solver points with the curve interpolated in core (form 1) cannot take a point-on-curve coincident, because the solver never sees the curve. A free closed spline moved 2.56 mm on a solve with nothing holding it. Dragging one fit point moved the others by up to 1.80 mm. And a fit point between a spline's ends had no tangent of its own to drag.

**Why it is tricky.** The interpolating spline has two more poles than fit points, and a periodic one does not pass through its first pole, so a curve whose start point was put on that pole was pulled onto the curve by its own coincident. The solver shares a fit point's move between poles and fit points unless the others are held. Between its ends the interpolated cubic has simple knots, so the curve at a fit point depends on three poles.

**What was tried.** Spike B (`tools/spikes/sketch_spline.py`, `70ad420`) measured both forms: form 2 (a PlaneGCS cubic B-spline whose poles and knots are the ones `Geom2dAPI_Interpolate` produces, each fit point held on it by `point_on_bspline` at a fixed chord-length parameter) takes everything the tools need, 0.86 ms at 20 points. `bab4e86` fixed the moving closed spline (an item 3 defect found by item 4's face-area test). The session 3c spike raised a knot to multiplicity two for the fit-point handle (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3c)", step 0(b)).

**Proven solution.** The curve's own start and end points begin on fit point 0 (and the last fit point when open), never on the first pole, `planegcs_backend.py:186-196`:

```python
        fit_refs = [f"{entity_id}.p{i}" for i in range(len(fit))]
        fit_ids = [self._new_point(ref, x, y) for ref, (x, y) in zip(fit_refs, fit)]
        # the curve's own start and end start where the curve does: on the first (and, open, the last) fit point;
        # a closed spline's first pole is not on the curve, and starting there made a free closed spline move on a solve
        start = s.add_point(*map(float, fit[0]))
        end = s.add_point(*map(float, fit[0] if closed else fit[-1]))
        bs, pole_ids = self._bspline(poles, knots, mults, degree, closed, start=start, end=end)
        tags = [s.point_on_bspline(pid, bs["id"], s.add_param(float(u), fixed=True)) for pid, u in zip(fit_ids, params)]
        tags.append(s.coincident(bs["start"], fit_ids[0]))
        tags.append(s.coincident(bs["end"], fit_ids[0] if closed else fit_ids[-1]))
```

`DragSession` pins a dragged spline's other fit points (`drag.py`, `held`). Fix on a spline fixes the poles, not the fit points, which follow from them (`_c_fix`, `planegcs_backend.py:407-410`). A clicked fit point's handle raises the knot at its parameter to multiplicity two (`jjcad/core/sketch/splines.py`, `tangent_knot`): the shape is kept to 1.4e-14 mm, one pole is added, and the point then depends on exactly two poles, so a handle can turn the tangent there.

**Proof.** Solver case 109 (the 20-point spline) in `tests/unit/sketch/test_solver_cases.py:242`; `tests/unit/sketch/test_spline_editing.py:204` (`test_a_fit_points_handle_raises_its_knot_without_moving_the_curve_and_a_drag_turns_it_there`); on screen `tests/ui/sketch/test_sketch_chunk4_spline.py:198` (Esc, Enter and Cancel) and the handle tests in the same module. Hands-on: `p2c4` step 10 (`handson_out/p2c4/REPORT.md`, 2026-10-22, local).

**Pitfalls.** OCCT's `InsertKnot(u, 2)` *sets* the multiplicity to 2; `InsertKnot(u, 1)` changes nothing and `Add` is False, so the multiplicity is not raised by the argument. An open spline has 2N + 4 degrees of freedom and a closed one 2N + 2 (the end tangents are the extra four), and the DOF label counts them. Insert Fit Point, Close/Open Spline and Deactivate Curvature Handle interpolate again and drop a turned handle (a known issue). A spline that crosses itself is not cut at its own crossing (backlog P16).

---

## A9. Curved slots: the parametric composite and the seating before the first solve

**Problem.** Every form of a curved slot built from joint coincidents failed the diagnosis (Equal, or the inner arc's concentric, named redundant), and once built as a composite, a sweep change from 45 to 300 degrees held the sweep but moved the whole slot about 50 mm.

**Why it is tricky.** At a tangent joint the shared point lies on two circles that touch: a double root, so the Jacobian loses rank and PlaneGCS names one member of the dependent group (A3's mechanism). And a `sweep` dimension's move before the solve set only the path arc, so the outer, inner and cap arcs started at the old sweep and the solver spread that residual over the free centre.

**What was tried.** Spike C (`tools/spikes/sketch_shapes.py`, `d8e2658`) built and diagnosed every set (`docs/status/phase-2-chunk-4.md`, "Chunk 4 spikes", C: the curved-slot paragraph); item 10 (`e76eb21`) fixed the large-sweep move at its root instead of recording it as a limit (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3)").

**Proven solution.** One free half-width parameter and linear `difference` relations tie the five arcs (outer and inner concentric with the construction path, radius plus and minus the half-width, the same angles; the caps centred on the path's ends) with **no joint coincident**: the joints coincide by construction (at most 7e-15 mm apart), DOF 6, nothing redundant. Before the first solve every curved slot's members are put exactly where its path and half-width say, `planegcs_backend.py:993-1019`:

```python
    def _seat_slots(self) -> None:
        """Before the first solve, put each curved slot's outer, inner and cap
        arcs exactly where its path arc and half-width say. A ``sweep``
        dimension moves only the path before the solve; left at the old
        sweep, the members' large residual was spread over the free centre
        and a 45 to 300 degree change moved the whole slot about 50 mm. A slot
        with a point pinned by a drag is left as it is."""
        if self._slots_seated:
            return
        self._slots_seated = True
        for refs, w_param in self._slots:
            if any(self._is_point(p) and p in self._pinned for r in refs for p in (f"{r}.center", f"{r}.start", f"{r}.end")):
                continue
            cx, cy, radius, a0, a1 = self.arc(refs[0])
            w = float(self._sketch.get_param(w_param))
            if not 0.0 < w < radius:
                continue
            p0 = (cx + radius * math.cos(a0), cy + radius * math.sin(a0))
            p1 = (cx + radius * math.cos(a1), cy + radius * math.sin(a1))
            seats = ((refs[1], (cx, cy), radius + w, a0, a1), (refs[2], (cx, cy), radius - w, a0, a1),
                     (refs[3], p0, w, a0 + math.pi, a0 + 2 * math.pi), (refs[4], p1, w, a1, a1 + math.pi))
            for entity_id, (x, y), r, b0, b1 in seats:
                params = self._params[entity_id]
                for param, value in zip(params, (x, y, r, b0, b1)):
                    self._sketch.set_param(param, float(value))
                self.set_point(f"{entity_id}.start", x + r * math.cos(b0), y + r * math.sin(b0))
                self.set_point(f"{entity_id}.end", x + r * math.cos(b1), y + r * math.sin(b1))
```

A `sweep` value is applied by setting the arc's end angle to start plus the value before the solve (the move made before the solve, as Equal does), so a change never converges to the complement (spike C saw 45 to 300 land on -60 without it).

**Proof.** `tests/unit/sketch/test_curve_types.py:203` (`test_a_free_curved_slot_keeps_its_place_and_side_when_its_sweep_goes_from_45_to_300`; the centre moved 50.1 mm with the seating stubbed) and the Slot tests in `tests/ui/sketch/test_sketch_chunk4_shapes.py` (typed 45, edited to 300 by double-click, the arcs checked on screen). Hands-on: `p2c4` step 7 (local report, 2026-10-22).

**Pitfalls.** A slot with a point pinned by a drag must be left alone, or the drag fights the seating. The same double-root mechanism bites any shape built from tangent joints: use a composite with shared parameters (the polygon is one too: equal centre distances plus equal sides, two shared parameters, DOF 4). Center Point Arc's `sweep` is measured on the arc as stored (counter-clockwise; a clockwise arc is stored with its ends swapped).

---

## A10. The region split: tangent contacts, the hash grid and exact areas

**Problem.** Three problems in the planar split that gives a sketch its shaded profiles. A 3-Tangent Circle inside a triangle gave one region whose face OCCT rejected, so nothing was shaded (`p2c4` step 6 review, session 4e, fix 2). A linear node lookup took 11 s on a 400-entity split. Twenty-four samples per curve piece read half a 20 x 10 ellipse as 313.26 instead of 314.16, enough to misjudge holes.

**Why it is tricky.** At a tangent contact the line and the arc leave the node in the *same direction*, and the walk round a region ordered the half-edges leaving a node by direction alone, so their order was whatever rounding gave. Worse, `_line_circle` decided a contact by the sign of a discriminant against -1e-9, a threshold in millimetres to the fourth power: the solver left the hypotenuse 7.1e-15 mm outside the incircle (read as no contact) and the vertical side 8.9e-15 mm inside (read as two cuts 7e-7 mm apart, a loop shorter than a node).

**What was tried.** Session 4f measured the two root causes with a throwaway headless spike of step 6's own geometry (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4f)", fix 2); a merge of a circle's close cuts, tried first, changed no outcome and was taken out. The hash grid came in `bfb9fef` (chunk 2); the Gauss areas with item 4 (`b6e60fd`).

**Proven solution.** A touching line is one cut, decided in millimetres, `jjcad/core/sketch/regions.py:402-420`:

```python
def _line_circle(line, curve) -> list[tuple[float, float]]:
    """Where a line meets a circle or an arc. A line whose distance from the centre is the radius within
    ``NODE_TOLERANCE`` touches it at one point, the foot of the centre on the line: a Tangent leaves the
    line 1e-14 mm in or out, which read as two points a hair apart (a loop shorter than a node) or as none
    (session 4f fix 2)."""
    (cx, cy), r, a0, a1 = _circle_params(curve)
    (x1, y1), (x2, y2) = line.start, line.end
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    if qa < 1e-18:
        return []
    foot = ((cx - x1) * dx + (cy - y1) * dy) / qa
    d = math.hypot(x1 + foot * dx - cx, y1 + foot * dy - cy)
    if d > r + NODE_TOLERANCE:
        return []
    if d >= r - NODE_TOLERANCE:
        params = [foot]  # touching
    else:
        half = math.sqrt(r * r - d * d) / math.sqrt(qa)
        params = [foot - half, foot + half]
```

Half-edges leaving a node in the same direction (within `ANGLE_TIE`, 1e-6 rad, line 50) are ordered by their curvature leaving it, the one bending right first, `regions.py:682-700` (`_leaving_order`; `SubEdge.curvature_at_start` at lines 110-120 gives a line 0, an arc plus or minus one over its radius, a general curve OCCT's `D2`). Nodes are found through a hash grid of cells `NODE_TOLERANCE` wide (`_Nodes`, `regions.py:534-552`): 11 s became 118 ms at 400 entities. A piece's area against its chord is the Green integral by 4-point Gauss per polynomial span (`_spans`, `regions.py:197-206`; 16 fixed spans for a conic), so every face's OCCT area equals its region's net area to 1e-6.

**Proof.** `tests/unit/sketch/test_regions.py:131` (`test_a_closed_curve_touching_the_sides_of_a_rectangle_bounds_its_inside_and_the_four_corners`: exactly tangent, 1e-13 mm short, 1e-14 mm past, and an ellipse; five regions each) and the timing test in the same module (limits 25 ms at 50 entities, 1.2 s at 400); on screen `tests/ui/sketch/test_sketch_chunk4_shapes.py:376` (`test_tangent_circles_shade_their_discs_and_the_regions_round_them`). Hands-on: `p2c4` step 6 after fix 2 (`handson_out/p2c4/REPORT.md`, 2026-10-22, local) and Dwayne's check of 2026-10-23 (`docs/status/phase-2-chunk-4.md`, "Dwayne's hands-on check of chunk 4").

**Pitfalls.** The UI path's clicks land exactly tangent and cannot make the solver's 1e-14 mm residuals on demand, so the headless test is what covers them. Two circles held tangent come out right without any change to `_circle_circle` (its two cuts a hair apart give a sliver below the area floor); do not "fix" it. A face OCCT rejects is logged and left out rather than refusing the sketch (chunk 2's rule). The split runs once per commit, never per drag frame (A6). The hole rule compares areas with a 1e-9 relative margin.

---

## A11. Picking priority: badge, dimension text, point, curve, profile

**Problem.** Several things can lie under one click: a constraint badge, a dimension's text, a curve's end, the curve itself and the shaded region it bounds. Fusion picks a point before its curve (reference U23), and a badge's generous hit box must win over the geometry it sits beside.

**Why it is tricky.** A badge is drawn 14 px beside the curve's midpoint on a 16 px hit box; a dimension text covers geometry; a double-click on a label that sits on a badge or a line end must select *that*, which the `p2c3` reruns saw (the script now tries the next plain label). The order has to be the same one the painter draws in, or a click lands on something that is not where it looks.

**Proven solution.** `jjcad/plugins/sketch/controller.py:186-207`:

```python
    def _pick(self, event, regions: bool = True) -> str | None:
        """A badge first (drawn on top, generous hit box, 6.8), then a point,
        then a curve, then (``regions``) the smallest shaded profile under the
        cursor as ``profile:<index>`` (section 8), unless Show Profile is off."""
        sketch = self.editor.sketch
        handle = self._handle_at(event.xy)  # a selected spline's handle ends lie on top of everything
        if handle is not None:
            return handle
        if sketch.options.get("show_constraints", True):
            badge = pick_badge(sketch, event.xy, self._project)
            if badge is not None:
                return badge
        dimension = self._dimension_at(event.xy)  # dimension text next: drawn over the geometry
        if dimension is not None:
            return dimension
        hit = self._visible(pick(sketch, event.xy, self._project, PICK_PIXELS))
        if hit is None and regions and event.plane_point is not None and self.editor.regions:
            index = pick_region(self.editor.regions, event.plane_point)
            if index is not None:
                return f"profile:{index}"
        return hit
```

Inside the geometry, a point reference comes before any curve, `jjcad/core/sketch/hittest.py:80-92` (`pick`: the nearest point reference within `PICK_PIXELS`, 6 px, else the nearest curve). The badge rectangles are the same for the painter and the picker (`jjcad/core/sketch/badges.py:258`, `badge_rects`, and `:274`, `pick_badge`), so a click lands where the badge is drawn. Hidden construction geometry (Show Construction Geometries off) is excluded by `_visible`.

**Proof.** `tests/ui/sketch/test_sketch_chunk2.py:162` (`test_a_point_is_picked_before_its_curve_and_shows_as_a_marked_dot`); the badge tests in `tests/ui/sketch/test_sketch_chunk2_constraints.py`; the profile pick in the chunk 2 linetype tests. Hands-on: `p2c2` steps 1, 4 and 7 (`handson_out/p2c2/REPORT.md`, 2026-10-18, local); the `p2c3` step 10 note on badges picked before text (`handson_out/p2c3/REPORT.md`, 2026-10-18, local).

**Pitfalls.** Tolerances are screen pixels, so the caller projects with one callable and everything shares one code path. A text entity's pick polyline is its frame, and a letter is picked through the profile it alone bounds (a counter such as A's is too). Hovering inside a shaded region highlights nothing; only a click picks a profile (a known issue). The 400-entity cost is 2.2 ms a pick in plain Python (chunk 2 spike `tools/spikes/sketch_hittest.py`), so no vectorisation is needed.

---

## A12. Text through OCCT: find the font first, refuse a missing letter by name

**Problem.** On the first run of spike A, building text with a font that is not installed, at `Font_StrictLevel_Strict`, printed "unable to find any font!" and **killed the Python process with an access violation (0xC0000005) inside `Perform`**. At `Font_StrictLevel_Any` OCCT silently falls back to Arial and prints a line per build. A character the font lacks (a snowman in Arial) renders as the font's empty-box glyph.

**Why it is tricky.** A missing font is not an exception in OCCT's text builder; it is a crash that no `try` catches, and the fallback hides the problem instead. `FTFont().HasSymbol` is the only honest answer for a missing glyph, since `RenderGlyph` returns a box for it and a CJK character renders from OCCT's fallback font.

**What was tried.** Spike A (`tools/spikes/sketch_text.py`, `d81912c`; `docs/status/phase-2-chunk-4.md`, "Chunk 4 spikes", A) measured the crash, the fallback, the outlines (lines and degree-2 Bezier curves only) and 108 of 108 valid builds; item 4 (`b6e60fd`) built `kernel/text.py` on it.

**Proven solution.** Look the font up first and build only a found one, `jjcad/kernel/text.py:89-98`:

```python
@functools.lru_cache(maxsize=32)
def _font(name: str, bold: bool, italic: bool, height: float):
    from OCP.Font import Font_FontMgr, Font_StrictLevel
    from OCP.StdPrs import StdPrs_BRepFont
    from OCP.TCollection import TCollection_AsciiString

    level = Font_StrictLevel.Font_StrictLevel_Aliases
    found = Font_FontMgr.GetInstance_s().FindFont(TCollection_AsciiString(name), level, _aspect(bold, italic), False)
    if found is None:
        raise TextError(f"The font {name!r} is not installed on this PC; choose another font")
```

Refuse a missing letter by name and check every glyph, `text.py:143-158`:

```python
    ft = face.FTFont()
    missing = sorted({ch for ch in string if not ch.isspace() and not ft.HasSymbol(ch)})
    if missing:
        listed = ", ".join(repr(ch) for ch in missing)
        raise TextError(f"The font {font!r} has no letter for {listed}; choose another font or remove {'it' if len(missing) == 1 else 'them'}")
    lines = []
    for number, line in enumerate(string.split("\n")):
        baseline = -face.LineSpacing() * number
        pen = 0.0
        pieces: list[tuple[Any, float, float]] = []
        for i, ch in enumerate(line):
            if not ch.isspace():
                glyph = face.RenderGlyph(ch)
                if not glyph.IsNull():
                    if not BRepCheck_Analyzer(glyph).IsValid():
                        raise TextError(f"The letter {ch!r} in {font!r} gives an invalid outline; choose another font")
```

The module docstring (`text.py:1-27`) records the measurements. `letters` is cached on its arguments, so a redisplay reuses the outlines; the letters are built once, on the Text dialog's OK, never per keystroke. A text whose font is missing on this PC still regenerates: its frame is drawn, it bounds nothing, a log line names the font (`jjcad/core/sketch/curve_types.py`, `text_problem` gives the dialog its message).

**Proof.** `tests/unit/test_kernel_text.py:46` (valid outlines of lines and Beziers), `:101` (the plain-English refusals), `:117` (the build limits, two tiers: "JJ CAD 42" 20 ms here and 80 ms on the runner). Hands-on: `p2c4` step 12 (`handson_out/p2c4/REPORT.md`, 2026-10-22, local).

**Pitfalls.** Never call `Perform` on a font that failed to initialise. The builder's size is the em height in millimetres, not the cap height ("H" at size 10 is 7.158 mm tall in Arial), so the dialog's Height is that size and the frame takes ascender plus descender. A machine without Arial or Times New Roman (session 3b's cloud container) fails the text tests and builds the fallback font slower. TrueType outlines are quadratic Beziers, so Explode Text needs the internal `bspline` entity (degree 2, one span), not a cubic.

---

## A13. The sketch origin as a snap and join target (departure 38)

**Problem.** A line clicked or typed to start at the sketch origin showed no snap marker, wrote no constraint and left its start a free end with its hollow dot (`p2c4` step 14, session 4e review (b)). JJ CAD had no sketch origin point at all: the snap tables held the entities' points only, `AXES` held two directions and no point, and the solver had no origin.

**Why it is tricky.** Fusion's origin is a point of every sketch that cannot be deleted, drawn only when selected, and a line started there is a separate end joined to it by a coincident (an Autodesk engineering director's forum answer; `docs/research/fusion-sketcher-reference.md` section 2.3). Adding a point that is never drawn, never listed, never picked and never dragged, but is snapped to and solved against, touches the model, the solver, the snaps and the file format at once. And its precedence matters: with the origin winning the tie, Tangent Arc refused a line's end that lay on the origin (found while building).

**What was tried.** Session 4g fix 6 (`5f6af97`) measured first with a throwaway probe that a click joined nothing either, researched Fusion's behaviour, and built it on Dwayne's decision (the alternative was a backlog row). Schema 5, backlog P20 for the rest (drawn when selected, dimensionable).

**Proven solution.** The reference `ORIGIN` (`jjcad/solver/backend.py:92-95`):

```python
# The sketch origin as a point reference (session 4g fix 6; reference 2.3, 6.9): every sketch
# has it at (0, 0), and a point snapped or typed onto it is joined to it by a coincident. A
# backend makes a fixed point for it on first use, so it adds no degrees of freedom.
ORIGIN = "origin"
```

The PlaneGCS backend makes a fixed point for it on first use (`planegcs_backend.py:254-256`, `_point_id` calls `_origin_point`), as it does for the axes. The snap context adds it to the point table (`jjcad/core/sketch/snaps.py:165-167`) and the point finder reads its distance 1e-9 mm longer so that a point of the geometry on it wins the tie, `snaps.py:53` and `:279-285`:

```python
ORIGIN_YIELD_MM = 1e-9  # the origin's distance is read this much longer: a point of the geometry on it wins the tie
```

```python
    tol = POINT_PIXELS * query.mm_per_px
    best = None
    for index in context.point_grid.near(query.point, tol):
        ref, kind, xy = context.points[index]
        d = math.dist(xy, query.point) + (ORIGIN_YIELD_MM if ref == ORIGIN else 0.0)
        if d <= tol and not _excluded(query, ref) and (best is None or d < best[2]):
            best = (ref, kind, d, xy)
```

The model reads it as a point at (0, 0), validates it in constraints and dimensions, refuses to move it and never lists it among the entities' points (`Sketch.point`, `is_point_ref`, `is_origin`, `point_refs` in `jjcad/core/sketch/model.py`), so it is never drawn, picked, dragged or ringed; messages call it "the sketch origin".

**Proof.** `tests/unit/sketch/test_origin.py:31` (held there, not a free end), `:47` (a drag cannot pull a point off it), `:58` (the snap yields to a point of the geometry on it, also 7e-15 mm off), `:76` (the plain-English conflict); on screen `tests/ui/sketch/test_sketch_chunk4_command_line.py:235` (a click 3 px off the origin and a typed `0,0`, each one badge-less coincident, 2 degrees of freedom, no hollow dot at the origin on the grab); `tests/unit/test_migrations.py:212` and `:243` (schema 5). Hands-on: `p2c4` step 14 after fix 6 (local report, 2026-10-22) and Dwayne's check of 2026-10-23, step 6.

**Pitfalls.** If the origin wins the tie, a curve's end lying on it loses its tangent inference and a typed chain cannot close on its own start there. The origin must stay out of `point_refs`, or it would be drawn and ringed. An older reader refuses the new reference, hence the schema bump (A15). Delete Coincident on the joined point frees it (`coincident_at` takes any point reference).

---

## A14. Typed points join exact hits only (departure 33 as changed)

**Problem.** A point typed into the command line onto an existing point placed a free point there, and a Line chain typed back to its start went on past it (departure 33 as first built: a typed point is a click with Ctrl held, and Ctrl gives no snap).

**Why it is tricky.** Fusion's command line (AutoCAD's, which it copies) makes a typed point exact: no snap may move it, no inference may add a Horizontal, yet a point that lands *exactly* on another should join it as a click would. The pick is synthetic, so the dwell timer must not re-run it either (B18 in part B).

**Proven solution.** While a typed point is placed, `find_snap` asks only the point finder with a tolerance of `EXACT_MM` = 1e-6 mm (`SketchTool.exact_hit`, `jjcad/plugins/sketch/tools.py:208` onwards), and the tool then does what a click on that snap does. The synthetic events still carry Ctrl, so nothing else snaps. `tools.py:179-206` (`typed_point`): a move, press and release at the point's projection with Ctrl held and the exact point as the plane point; `last_event` is put back afterwards so the dwell never re-runs the typed point.

**Proof.** `tests/unit/sketch/test_typed_points.py:42` (the tolerance), `:46` (a chain closes), `:63` (0.01 mm off joins nothing), `:87` (nothing but an exact hit is snapped to), `:101` (Concentric for a centre on a centre); `tests/ui/sketch/test_sketch_chunk4_command_line.py:284` (a rectangle typed back to its start closes without a badge). Hands-on: `p2c4` step 14 (local report, 2026-10-22).

**Pitfalls.** Converting a polar angle with 0.01745 instead of `math.radians` missed the start by 0.045 mm, outside the exact tolerance (seen in the stub runs). A typed point writes no dimension and no Fix (departures 2 and 33). `r<angle` without `@` is absolute polar from the origin (departure 34 as changed, AutoCAD's rule).

---

## A15. Schema migrations and the old-schema sample makers

**Problem.** Two problems. Chunk 3 finding 5: user parameters came back in alphabetical order after save and reopen, because `history.json` is written with sorted keys. And a sample file for a migration test must be written by the *old* code: the first `sketch_v3.jjcad` was silently written by the working tree, because the editable install's import hook maps `jjcad` to the main repository whatever `PYTHONPATH` says.

**Why it is tricky.** A JSON object's order is not part of the data; anything that depends on order must be stored on purpose. And `pip install -e` puts a finder (`.venv/Lib/site-packages/__editable___jjcad_0_0_1_finder.py`) on the path that resolves `jjcad` to the repository it was installed from, so a worktree or a clean checkout on `PYTHONPATH` still imports the main tree.

**What was tried.** `545d083` (schema 3, `parameter_order`); `030d140` (schema 4, the sample written in a clean checkout of `70ad420` with the hook removed, the first attempt discarded); `5f6af97` (schema 5, `sketch_v4.jjcad` written by `make_sketch_v4.py` at `b5776d3` with `jjcad.__file__` printed from the repository).

**Proven solution.** The chain, `jjcad/core/fileformat.py:43-53` and `:149-165`:

```python
SCHEMA_VERSION = 5
...
# version -> function(manifest, history) -> (manifest, history) for version+1
MIGRATIONS: dict[int, Callable[[dict[str, Any], dict[str, Any]], tuple[dict[str, Any], dict[str, Any]]]] = {}
```

```python
def migrate(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    version = int(manifest.get("schema_version", 0))
    if version > SCHEMA_VERSION:
        raise FileFormatError(
            f"File schema version {version} is newer than this build supports ({SCHEMA_VERSION})"
        )
    while version < SCHEMA_VERSION:
        try:
            step = MIGRATIONS[version]
        except KeyError:
            raise FileFormatError(f"No migration from schema version {version}") from None
        log.info("Migrating file from schema %d to %d", version, version + 1)
        manifest, history = step(manifest, history)
        version += 1
        manifest["schema_version"] = version
    return manifest, history
```

The order fix, `fileformat.py:107-119` (`migrate_v2_to_v3`): the reader follows `parameter_order`, the names in creation order; a version 2 file holds only the sorted order, so that is what the migration records. A sample maker refuses to run at the wrong schema, `tests/data/make_sketch_v4.py:41-43`:

```python
def main() -> None:
    if fileformat.SCHEMA_VERSION != 4:
        raise SystemExit(f"This script writes a schema 4 file; the code is at schema {fileformat.SCHEMA_VERSION}")
```

The routine for a new sample: check out the last commit at the old schema into a clean folder, remove (or do not install) the editable finder there, print `jjcad.__file__` to prove which tree is imported, run the maker, then commit the file with the bump ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 5 lists the makers).

**Proof.** `tests/unit/test_migrations.py:35` (the chain opens an older sample), `:111` (the v2 sample keeps the order it has), `:118` (creation order through a round trip), `:140` (the v3 sample), `:212` (the v4 sample, nothing joined to the origin).

**Pitfalls.** `_dump_json` writes with `sort_keys=True` (`fileformat.py:179-180`): never rely on the order of a saved object. A field saved only when set (`Dimension.diametral`, `show_dimensions_outside`) needs no bump because an old reader ignores it and an old file reads it as unset; a new *reference* (`origin`) does, because an old reader refuses it. A migration that changes nothing still needs its function and its sample (`migrate_v3_to_v4`, `migrate_v4_to_v5`). The memory note "old-schema samples need the editable hook removed" is this entry.

---

## A16. Replacing a built-in snap finder by its ID (API 1.9)

**Problem.** API 1.9's `register_snap` promised that a finder registered under a built-in's ID replaces it, and `SketchTool.typed_point` asks "the registered `endpoint` finder, so a plugin's replacement counts". In the app an add-on's `endpoint` finder was refused ("Snap 'endpoint' already registered by 'sketch'"), and an add-on loaded *first* made the sketch plugin fail to activate.

**Why it is tricky.** Rule 2 makes the sketch plugin register its own built-ins through the same API, so from the registry's point of view the built-in and the add-on are two owners asking for one ID. The unit test of `snaps.finders()` passed because it ran with no sketch plugin loaded.

**What was tried.** Found while writing item 15's API tests; fixed first on Dwayne's decision (`db23ada`), test seen failing on the code before the fix, with the restore stubbed and with the registration path reverted.

**Proven solution.** `jjcad/core/registry.py:601-612`:

```python
    def register_snap(self, spec: SnapSpec) -> None:
        """One finder per ID, except that an add-on's finder under a built-in's
        ID replaces the built-in (registered by the sketch plugin, rule 2)
        whichever loads first; the built-in is kept beneath it until the
        add-on leaves. Two add-ons under one ID are refused."""
        existing = self._snaps.get(spec.id)
        if existing is not None and existing.owner != spec.owner and _is_builtin_snap(existing) != _is_builtin_snap(spec):
            builtin, addon = (existing, spec) if _is_builtin_snap(existing) else (spec, existing)
            self._snaps_beneath[spec.id] = builtin
            self._snaps[spec.id] = addon
            self._notify()
            return
```

`unregister_owner` puts the built-in back when the add-on leaves (`registry.py:697-701`).

**Proof.** `tests/unit/sketch/test_snaps.py:231` (`test_an_add_on_finder_replaces_a_built_in_with_the_sketch_plugin_loaded_whichever_loads_first`); `tests/unit/test_api_1_9.py` (the typed-point case with an add-on finder that finds nothing).

**Pitfalls.** A registry test for a plugin-facing promise must run with the built-in plugin loaded, as the app has it. Two add-ons under one ID are still refused. The commit message of `db23ada` reads "the full suite FULL_COUNT", a placeholder left by an edit that failed while the commit ran beside it; the figure is 1180 passed (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4b)"), and the pushed message was not rewritten.
