# Tricky code, proven solutions. Part A: the solver, the geometry and the core model

**Who this is for:** a Claude Code session about to change the solver, the sketch model, the geometry (regions, snaps, text) or the file format; Dwayne when a session's report mentions one of these problems.
**Read this when:** before writing code in `jjcad/solver`, `jjcad/core/sketch`, `jjcad/kernel/text.py` or `jjcad/core/fileformat.py`, and whenever a solve, a drag, a profile fill or a saved file misbehaves.

Back to [INDEX.md](INDEX.md). The index page of this library is [07-tricky-code-solutions.md](07-tricky-code-solutions.md); the UI, test and tooling problems are in [07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md). Related: [01-architecture.md](01-architecture.md) section 7 (the solver as used) and section 9 (the file format), [09-testing-and-verification.md](09-testing-and-verification.md) section 7 (timing limits), [10-glossary.md](10-glossary.md).

How this page is made: hand-written from `git log --stat`, `STATUS.md` and its archives under `docs/status/` (the decisions, the known issues, every red or cancelled run), the spikes in `tools/spikes/`, the tests and the local hands-on reports, read at `phase-2-chunk-6b @ a6bc382` (2026-11-14). Every code line below is copied from the repository with its path and lines. Every entry is **BUILT** unless its heading says otherwise: the proof names the test (with its line) or the report that shows it. Where a figure is quoted it is the one the record gives, with the run or spike it came from.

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
| A17 | Symmetric between two arcs: the half-turn double root and the shared-sweep form | `planegcs_backend.py` |
| A18 | A composite that implies a joint: the copies' joints are cleared while it exists | `planegcs_backend.py` |
| A19 | An ellipse's or a spline's offset copy is held as constants and re-fitted after the solve | `planegcs_backend.py`, `jjcad/core/sketch/offset.py` |
| A20 | Fillet: the cut-back curves keep their IDs, the far-side radius, the fixed curve | `jjcad/core/sketch/modify.py` |
| A21 | `relocate.settle`: the held solve, the boundary rule and the residuals as the second judge | `jjcad/core/sketch/relocate.py`, `planegcs_backend.py` |
| A22 | The large-pattern cost (**OPEN**: Phase 2.5) | `jjcad/core/sketch/pattern.py` |
| A23 | An arc of negative sweep bounds the profile it draws: `Arc.span`, the one reading of an arc as drawn | `jjcad/core/sketch/model.py`, `regions.py`, `snaps.py` |
| A24 | Each connected piece solved and diagnosed on its own: the split, the probes' own budget, the unanchored piece (decision 104) | `jjcad/core/sketch/solve.py`, `planegcs_backend.py` |
| A25 | A spline whose two ends are joined: OCCT gives the closed edge one vertex, named once with a second name, and its loop piece needs its two parameters (F17) | `jjcad/core/sketch/offset.py`, `jjcad/core/sketch/profiles.py`, `jjcad/core/naming.py` |
| A26 | A closed spline turned sharply at its seam: OCCT's periodic interpolation estimates one tangent, so the seam's tangent is solved and given to it (N12) | `jjcad/core/sketch/splines.py`, `tests/unit/sketch/test_closed_spline.py` |
| A27 | A saved field that gains allowed values needs a schema bump, even with nothing to migrate (N26, schema 10) | `tests/data/make_units_v9.py`, `jjcad/core/fileformat.py`, `tests/unit/test_migrations.py` |

---

## A1. Tangency at a shared point: the distance form is degenerate there

**Problem.** A Tangent constraint between two curves that meet at a point was reported redundant by PlaneGCS, and the DOF came out wrong.

**Why it is tricky.** The obvious tangent form (the perpendicular distance from a centre to a line equals the radius) has a gradient of zero exactly at the solution when the two curves already share the point: the equation touches zero rather than crossing it. PlaneGCS reads that as a dependent equation and names the constraint redundant. FreeCAD avoids it with `angle_via_point`, an angle between the two curves measured at the shared point, with the angle read from the geometry as drawn and snapped to 0 or pi.

**What was tried.** The planning spike (`docs/PHASE2-PLAN.md` section 2.2) found the mechanism; chunk 1 built the rule (`ede7ad5`); chunk 2's case 57 showed that a line whose end is held *on* a circle by a point-on-curve coincident needs the same form, because the distance form is degenerate there too (`d4c91cf`; `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Solver forms").

**Proven solution.** Tangent constraints are realised at the first solve, not when they are added, so every coincident they depend on is known. `jjcad/solver/planegcs_backend.py:1448-1460`:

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

`_shared_point` (`planegcs_backend.py`) finds the point through an endpoint constrained onto the other curve, the coincidence groups, and a Symmetry's point and image with the point held on the mirror line (N23's `_held_on_axis`); only then, and only for two kinds with no distance form (a spline's end: `EDGE_TANGENT_KINDS` names the others), by position: two endpoints within `SHARED_POINT_TOLERANCE` (1e-6 mm) count as one point; centres never do. Ends that only touch, joined by nothing, take the distance form since session PP19: an angle held at a point nothing keeps together let the solve part the curves, and the read-back held them grazing, which that geometry did not meet (the random-order run's seed 187728, item E5f). The module docstring states the rule (`planegcs_backend.py:1-20`).

**Proof.** `tests/unit/sketch/test_solver_cases.py:472` (`test_tangent_formulation_follows_the_shared_point`) and `:460` (`test_tangent_to_a_curve_the_line_ends_on_uses_the_angle_form`); solver case 57 in `tests/unit/sketch/cases/`. The hands-on steps: `p2c1` step 4 (the press-drag tangent arc) and `p2c4` step 2 (a line started on an arc's end), `handson_out/p2c4/REPORT.md`, 2026-10-22 (local, not in git).

**Pitfalls.** Realising a Tangent before its coincident is added puts it on the distance form and the redundancy comes back. The angle must be snapped to 0 or pi: an angle read as 0.3 rad and used as is would hold the curves at 0.3 rad apart. Curvature (G2) is realised the same lazy way and starts from the same angle (`_realise_curvatures`, called beside `_realise_tangents` in `solve` and `diagnose`). A Tangent without a shared point accepts a line and an ellipse; any other pair of general curves is refused with "join them at a point first" (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 1)").

---

## A2. Computed angles and pairings, and the degeneracy check after a solve

**Problem.** Two cases looked solved and were not: Parallel plus Perpendicular on the same two lines (or Horizontal plus Vertical on one line) "converged" by shrinking a line to zero length with no conflict reported; and a Symmetry between two lines could converge with the second line turned end for end.

**Why it is tricky.** PlaneGCS judges a solve by its equations, not by whether the geometry still exists: a zero-length line satisfies both Parallel and Perpendicular. And an equation such as symmetry or tangency has more than one solution; which one the solver lands on depends on how the equation was written, so a value or a pairing that is assumed instead of read from the drawing picks the wrong one.

**What was tried.** The chunk 2 spike `tools/spikes/sketch_symmetry.py` tried three pairings for two arcs and both candidates for Collinear before any expectation was written (`docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes"). The chunk 3 spike `tools/spikes/sketch_dimensions.py` measured what a negative or zero value does to each dimension form (a negative distance fails or collapses; 40 to -40 fails rather than flipping).

**Proven solution.** Rule 2 of the backend: values derived from the geometry are computed, never assumed, and the solved result is checked for degeneracy before anything is written back (`planegcs_backend.py:15-17`). The check, `planegcs_backend.py:1800-1826`:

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
            elif kind == "ellipse_arc":
                values = self.ellipse_arc(entity_id)
                if values[3] < DEGENERATE_LENGTH or abs(values[6] - values[5]) < DEGENERATE_LENGTH:
                    out.append(entity_id)
            elif kind == "spline":
                fit = [self.point(ref) for ref in self._splines[entity_id]["fit"]]
                if any(math.dist(a, b) < DEGENERATE_LENGTH for a, b in zip(fit, fit[1:])):
                    out.append(entity_id)  # two fit points on top of each other
        return out
```

A solve that passes PlaneGCS but lists a degenerate entity gets the status `"degenerate"` (`planegcs_backend.py:1751-1754`), and the constraint tools treat a failed **or degenerate** solve as a conflict and refuse it (`jjcad/core/sketch/editor.py`, `add_constraint`, line 960 onwards; `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Collapse instead of conflict"). Symmetry picks the pairing (start with start, or start with end) that the current geometry is nearest to (`_c_symmetric`, `planegcs_backend.py:1130-1158`; the docstring at lines 40-47; two arcs by the form of A17). The model refuses a negative or zero distance, radius or angle before the solver sees it (`jjcad/core/sketch/dimensions.py`, `check_value`; a labelled departure, Confirm row).

**Proof.** `tests/unit/sketch/test_solver_cases.py:492` (`test_degenerate_results_are_reported_not_committed`); the symmetry cases among 33 to 70 (`docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Solver cases 33 to 70"); `tests/unit/sketch/test_dimensions.py` for the refused values.

**Pitfalls.** A zero value on a distance dimension collapses the line instead of failing, so the model's refusal is the only thing that stops it. Two arcs mirrored by centres plus radius plus one endpoint pair carry a redundant equation (a point on a known circle has one degree of freedom): the two endpoint pairs plus equal radius is the clean form (five equations). Chunk 5 replaced that form too (decision 1, spike J): the two end pairs plus equal radius are named redundant at exactly a half-turn (a slot's caps, a double root as in A9), so two arcs are mirrored by their centres, one end pair and a shared sweep parameter, clean at every sweep (`_symmetric_arcs` in `planegcs_backend.py`; `tests/unit/sketch/test_constraints.py`, `test_symmetric_on_two_half_turn_arcs_is_accepted_and_mirrors_them`). A spline's degeneracy is two fit points on top of each other, not a zero length.

---

## A3. Redundancy and the DOF: diagnose at the solution, judge by the DOF, not the ID

**Problem.** Three things went wrong together: PlaneGCS counted "Collinear twice", "Parallel on two Horizontal lines" and "Equal plus two equal dimensions" as independent equations; it named only *one* member of a dependent group redundant, and not always the new one (a second Horizontal on a fully fixed line was named K1, the old one); and its own `equal_length` on two lines hid the redundancy of a second equal dimension (DOF 5 where the geometry has 6).

**Why it is tricky.** Those equations are only dependent *at the solution*: away from it they point in different directions, so a diagnosis before the solve sees independent equations. And a dependent group has no "new" member from the solver's point of view; any one of them can be dropped.

**What was tried.** Chunk 1 judged redundancy by the ID PlaneGCS named (`ede7ad5`). The chunk 2 spike (`b635975`, `tools/spikes/sketch_symmetry.py`) showed the ID was unreliable and the pre-solve count wrong; `d4c91cf` built the rules below. The chunk 3 spike (`f996a9e`, `tools/spikes/sketch_dimensions.py`) measured that a driving dimension added at the measured value to an already determined measure is named redundant before the solve with the DOF unchanged, so the same rule tells an over-constraining dimension from a conflicting constraint (`docs/status/phase-2-chunk-3.md`, "Chunk 3 spikes", "The downgrade rule").

**Proven solution.** Four pieces.

1. `solve()` diagnoses before the solve (for conflicts) and again after it, and takes the DOF and the redundant list from the solved geometry (`planegcs_backend.py:1734-1745`):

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

2. A constraint tool compares the DOF before and after adding: unchanged means redundant, refused with `REDUNDANT_NAMED` (Phase 2.5 item E9: "Already satisfied by the existing constraints (<what sets it>), so nothing was added", `REDUNDANT_MESSAGE` where none is named). PlaneGCS names only the last member of a dependent group redundant (session PP25's spike: Horizontal twice named the new one), so the names come from a deletion filter judged by the DOF on the new constraint's piece (`SketchEditor._already_setting`, S154 to S158). Fix is exempt (the end of a horizontal line with a fixed start has a determined y and a free x; Fusion adds the Fix).

3. Equal on two lines is two point-to-point distances sharing one free length parameter, FreeCAD's form (`planegcs_backend.py:1024-1034`, inside `_c_equal`):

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

   Fix on an arc pins the centre, the start point and the sweep angle, five equations for five degrees of freedom (`_c_fix`, `planegcs_backend.py:460` onwards); chunk 1's form fixed all three points plus the radius, seven equations, and PlaneGCS named the Fix itself redundant (cases 45, 52, 59, 61, 62).

4. A new dimension is created driving at the measured value; if it is named redundant **or the DOF does not drop**, it over-constrains and is created driven after the warning (`editor.py:1116-1154`, `add_dimension`; the test at line 1154 reads `if not driven and (on_copy or dimension.id in report.redundant or report.dof >= before.dof)`, where `on_copy` is chunk 5's rule that a dimension whose references include a pattern copy's geometry is driven always, decision 18, because the pattern's tie would let it drive the seed and the solver's test would not fire).

**Proof.** `tests/unit/sketch/test_solver_cases.py:416` (`test_redundancy_that_only_shows_at_the_solution_is_reported`), `:432` (`test_equal_lines_report_a_second_equal_dimension_redundant`), `:451` (`test_fix_on_an_arc_writes_five_equations`); solver cases 28 (redundant) and 29 (conflicting) and 87 to 89 and 100 for the downgrade; `tests/ui/sketch/test_sketch_chunk3_dimension_tool.py:289` (the dialog and Toggle Driving on screen). Hands-on: `p2c2` step 5, `handson_out/p2c2/REPORT.md`, 2026-10-18 (local).

**Pitfalls.** Comparing the redundant *IDs* before and after adding breaks as soon as PlaneGCS names an old member; compare the count or the DOF. A driven dimension is never named and leaves the DOF alone (A7). After a failed solve the second diagnosis is what names the conflicting set, so do not skip it on failure. A collapse is not a conflict in PlaneGCS's eyes (A2).

---

## A4. Which curves are constrained: the set-splitting probe with a time budget

**Problem.** The sketch colours each curve by whether it is fully determined (white) or still free (blue), and the Browser shows a padlock when the whole sketch is. PlaneGCS gives no list of dependent parameters; its `Diagnosis` has `dof`, `conflicting`, `redundant`, `partially_redundant` and nothing else (checked twice).

**Why it is tricky.** The only probe available is "fix a free parameter and see whether the DOF drops". Chunk 1 did that once per parameter: 0.01 to 0.53 ms on the 32 small cases, **110 ms at 50 free lines and 31 s at 400** (the chunk 2 spike, `tools/spikes/sketch_drag.py` and `docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes", "Constrained-flag probe is too slow").

**What was tried.** Chunk 1's per-parameter probe (`ede7ad5`); chunk 2 replaced it with the set-splitting probe (`d4c91cf`); run 140 (`a571bf2`) went red when the 20-point spline's probe stopped at the app's 50 ms budget on the runner (50.39 ms against 11.24 ms here), fixed in `d5e1c7f` by giving the probe its tier's limit as its budget; run 183 (`700f924`) went red when the fixed-constants test's *reference* path ran out of a fixed 10 s budget on the runner (10.69 s against 1.89 s here), fixed in `e19603a` with an unlimited budget for that reference path only.

**Proven solution.** Fix every parameter of a *set of entities* at once and re-diagnose: an unchanged DOF proves the whole set determined (fixing a free parameter always lowers the DOF), a lower DOF splits the set in two and recurses. The probe stops at its budget and says so. `planegcs_backend.py:1840-1885`:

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
        if (dof >= len(all_params) and not self._internal_params) or not self._anchored():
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

**Proof.** `tests/unit/sketch/test_solver_cases.py:309` (`test_set_splitting_probe_matches_the_per_parameter_probe`, the new probe against the old on every case), `:345` (`test_probe_stops_at_its_budget_and_says_so`), `:358` (`test_fully_constrained_sketch_probe_costs_one_diagnosis`); the tiers at `test_solver_cases.py:43-45` (`RUNNER`, `MAX_PROBE_S`).

**Pitfalls.** A B-spline's start and end points are tied to its poles and must count among its parameters: the old probe never fixed them and read them as determined (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 1)", "Solver cases 101 to 140"). An arc's start and end follow the arc rules; the old probe read them as determined on a free arc too. A fixed budget in a *test's* reference path is a red run waiting for a slow runner (run 183): give a reference computation all the time it needs and time only the app's own path, in two tiers ([07-tricky-code-solutions-b.md](07-tricky-code-solutions-b.md), B7).

---

## A5. Fixed geometry held as solver constants (exploded text in 7 ms, not 351)

**Problem.** A sketch holding "JJ CAD 42" exploded into 121 fixed pieces took 351 ms to solve and diagnose (chunk 4 item 12's known issue).

**Why it is tricky.** Every fixed piece went to PlaneGCS as free parameters plus the equations of its Fix (two per point, poles included), so both diagnoses factorised a large system that could only ever come out as "everything fixed". FreeCAD holds blocked geometry as constants instead. But holding **every** fixed entity that way is wrong: PlaneGCS skips a constraint whose parameters are all constants when the system has no other unknowns, so a violated Horizontal on a fixed tilted line reported "ok" with nothing named, and where a conflict was named the Fix dropped out of the list.

**What was tried.** The session 3d spike `tools/spikes/sketch_fixed_constants.py` (its docstring, lines 1-25, has the figures): `--dump` of all 142 solver cases and ten fixed-geometry sketches before and after, `--diff` between them; FreeCAD's literal approach changed 8 of 152 outcomes for the worse (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3d)", step 0(b)). Built in `2131264`; session 4d's Fix C (`fc81766`) added the joints by construction so exploded letters joined end to end still stay constants.

**Proven solution.** A fixed entity is held as constants only when a driving Fix on the entity itself is the only constraint or dimension naming it or any of its points, and no point of it is pinned by a drag. `planegcs_backend.py:1590-1603`:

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

`_hold_fixed_as_constants` (`planegcs_backend.py:1605-1636`) runs once before the first solve, diagnosis, pin or point move, after clearing the joints a Mirror or a pattern implies (A18): it holds the entity's parameters as constants and clears its own internal equations (a B-spline's ends on its poles, a spline's fit points on the curve) in `_hold_entity` (lines 1638-1660, shared since chunk 5 with an offset link's constant copies, A19), clears its Fix equations by tag, and records the entity in `constant_entities`. A joint between two fixed pieces whose points already meet (within `SHARED_POINT_TOLERANCE`) is satisfied by construction: its equations are cleared with the Fix equations and it is not a use of either entity (`_joints_by_construction`, `planegcs_backend.py:1573-1588`); a joint whose points do not meet is solved as usual, so its conflict is still named.

**Proof.** `tests/unit/sketch/test_fixed_constants.py:107` (the same report with and without the constants for seven sketches), `:112` (121 pieces held, DOF 0 unchanged), `:140` (a conflicting Horizontal on a piece is refused and names the Fix), `:152` (a joint that does not meet is solved and named), `:164` (the timed solve, two tiers: 50 ms here, 250 ms on the runner). Measured after: the solve with both diagnoses 0.23 ms, `solve_sketch` 6.68 ms.

**Pitfalls.** Hold nothing that anything refers to: a constraint on constants only is skipped silently. `set_point` and `set_radius` leave a constant where it is (before, the Fix equations pulled such a move back). The test's reference path (every Fix as equations) needs an unlimited probe budget (run 183, A4). A released pin leaves a constant fixed. Clearing an entity's internal equations frees any parameter only they held: an elliptical arc's hidden carrier ellipse (A19's carrier, `add_ellipse_arc`) has its own minor radius tied to the arc's by such an equation, so a fixed arc held as constants read one degree of freedom until `_hold_entity` held the carrier's minor radius too (chunk 6 item X16, S168; `tests/unit/sketch/test_insert_dxf_core.py::test_an_inserted_drawing_holding_an_elliptical_arc_reads_fully_constrained`).

---

## A6. Direct drag: the pinned hybrid and the residual check

**Problem.** Dragging a point had to keep it under the cursor where the constraints allow and let it slide where they do not, at one solve per mouse move. Plain set-and-solve left a rectangle's corner 8 mm off the cursor (the horizontal side held y); marking the point's parameters fixed failed every step on a horizontal line with a fixed start; FreeCAD's temporary move constraints are out of reach because the binding exposes no constraint tag argument.

**Why it is tricky.** Two different failures look alike: "the constraints forbid this move" (fall back and slide) and "the move is fine" (keep it). And without a diagnosis PlaneGCS reports **Success for a constraint whose parameters are all pinned**: it has no unknowns, so it is skipped rather than violated. A fully fixed line therefore "moved" with the cursor in the first build.

**What was tried.** The chunk 2 spike `tools/spikes/sketch_drag.py` measured three strategies on six sketches (`docs/status/phase-2-chunk-2.md`, "Chunk 2 spikes", the drag table); the hybrid won. The per-move cost at size (solve 1.0 ms at 400 lines, diagnose 19 to 26 ms) decided that a drag keeps one backend and solves without diagnosing.

**Proven solution.** `jjcad/core/sketch/drag.py:93-123`:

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

The residual check that makes a fully fixed line stay put, `planegcs_backend.py:1719-1726`:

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

`RESIDUAL_TOLERANCE` is 1e-6 (`planegcs_backend.py:73`); chunk 5's `relocate.settle` reads the same residuals through the backend's `residuals()` (A21). The diagnosis and the constrained probe run once, on the release; the release commits one undo step ("Drag"); an unmoved drag commits nothing.

**Proof.** `tests/unit/sketch/test_solver_cases.py:375` (`test_pinned_point_follows_the_cursor_and_the_rest_stretches`) and `:398` (`test_pinned_solve_fails_where_the_constraints_forbid_and_plain_slides`); `tests/unit/sketch/test_drag.py:36`, `:50`, `:62` (`test_fully_constrained_geometry_does_not_move`), `:148` (the move cost at size, two tiers); on screen `tests/ui/sketch/test_sketch_chunk2.py:261` (a free end stretches live and is one undo step). Hands-on: `p2c2` step 3 and the `diag_c2` run of 2026-10-18 (`handson_out/diag_c2/after_drag.png`, `after_undo.png`, local).

**Pitfalls.** The second failure path must put the points back and re-solve, or the display shows a half-moved sketch. A spline's other fit points must be held during a drag of one, or they move too (A8; `DragSession.held`). Never recompute profiles per drag frame: the region split runs once per commit and the fill is hidden during a drag (Dwayne's design note, `docs/status/phase-2-chunk-2.md`, "Chunk 2 decisions", "Profiles are the regions"). A drag that moved nothing commits nothing, so the next Ctrl+Z undoes the step before it (chunk 2 finding 2).

---

## A7. Driven dimensions stay out of the solver; the value-only solve path

**Problem.** Two related ones. A driven dimension whose stored value was stale pulled the geometry: a free line's end moved to (60, 0) with a driven length still reading 50 landed at (55, 0). And a parameter change on a chain of 400 dimensioned segments cost 2.1 s, of which the diagnosis was 0.86 s and the solve 1.0 s.

**Why it is tricky.** A driven dimension changes nothing, as the DOF shows, but loaded into the solver as an equation it is one more thing the solver tries to satisfy. And a value change leaves the structure of the sketch alone, so its diagnosis and constrained probe only repeat what the last structural solve found, at a cost that grows much faster than the constraint count (42 ms at 400 coincidents, 1.9 s with 400 length dimensions on top).

**What was tried.** The chunk 3 spikes `tools/spikes/sketch_dimensions.py` and `sketch_parameters.py` measured both before any limit was written (`docs/status/phase-2-chunk-3.md`, "Chunk 3 spikes": "Driven dimensions stay out of the solver" and "The 50 ms criterion").

**Proven solution.** Driven dimensions add no equation to the backend and are measured in core from the geometry after every solve (`jjcad/core/sketch/dimensions.py`, `measure` and `measure_driven`); `Dimension.value` of a driven one is that measurement. A value-only change solves with the previous report's structure carried over, `jjcad/core/sketch/solve.py:243-280` (a value-only solve that fails goes on to the full solve, piece by piece, A24):

```python
def solve_sketch(sketch: Sketch, write: bool = True, probe: bool = True, previous: SolveReport | None = None) -> SolveReport:
    ...
    seat(sketch)  # an offset's copies at their dimension's distance before the solve (chunk 5 item 5)
    ...
    if previous is not None and previous.status == "ok":
        backend = build_backend(sketch)  # one backend for the whole sketch: no diagnosis runs on this path
        quick = backend.solve(probe=False, diagnose=False)
        if quick.status == "ok":
            report = SolveReport(
                "ok", previous.dof, [], list(previous.redundant), list(previous.partially_redundant), [],
                dict(previous.constrained), previous.probe_complete, quick.seconds, 0.0, previous.message, previous.conflict_words,
            )
            if write and write_back(sketch, backend):
                _seat_again(sketch)
            return report
```

`SketchEditor.commit(structural=False)` uses it for a dimension's value or text offset, and `SketchFeature.execute` uses it on regeneration whenever the sketch's structure key (entities, constraints, dimension types, references, driven flags and quadrants) matches the last good solve's (`jjcad/plugins/sketch/feature.py`). That path costs 5.4 ms at 50 segments and 1.15 s at 400, against 58 ms and 2.1 s.

**Proof.** `tests/unit/sketch/test_solver_cases.py:516` (`test_driven_dimension_reads_back_the_measured_value`); `tests/unit/sketch/test_dimensions.py:426` (`test_a_parameter_change_takes_the_value_only_path_within_the_spike_limits`, two tiers: 50 ms here and 200 ms on the runner for 50 segments, a loose 10 s and 30 s for 400, the figures appended to `test-output/sketch_solve.txt`).

**Pitfalls.** A failed quick solve must fall back to the full solve, or the conflict is never named. The structure key must include the driven flags and the quadrant codes: toggling Driven or moving an angle's text to another quadrant is a structural change. The residual check of A6 is what judges the quick solve, so it needs `diagnose=False`, not a skipped check.

---

## A8. Splines in PlaneGCS: the form, the periodic start, held fit points, the handle knot

**Problem.** Four problems in one entity. Fit points held as free solver points with the curve interpolated in core (form 1) cannot take a point-on-curve coincident, because the solver never sees the curve. A free closed spline moved 2.56 mm on a solve with nothing holding it. Dragging one fit point moved the others by up to 1.80 mm. And a fit point between a spline's ends had no tangent of its own to drag.

**Why it is tricky.** The interpolating spline has two more poles than fit points, and a periodic one does not pass through its first pole, so a curve whose start point was put on that pole was pulled onto the curve by its own coincident. The solver shares a fit point's move between poles and fit points unless the others are held. Between its ends the interpolated cubic has simple knots, so the curve at a fit point depends on three poles.

**What was tried.** Spike B (`tools/spikes/sketch_spline.py`, `70ad420`) measured both forms: form 2 (a PlaneGCS cubic B-spline whose poles and knots are the ones `Geom2dAPI_Interpolate` produces, each fit point held on it by `point_on_bspline` at a fixed chord-length parameter) takes everything the tools need, 0.86 ms at 20 points. `bab4e86` fixed the moving closed spline (an item 3 defect found by item 4's face-area test). The session 3c spike raised a knot to multiplicity two for the fit-point handle (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3c)", step 0(b)).

**Proven solution.** The curve's own start and end points begin on fit point 0 (and the last fit point when open), never on the first pole, `planegcs_backend.py:247-256`:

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

`DragSession` pins a dragged spline's other fit points (`drag.py`, `held`). Fix on a spline fixes the poles, not the fit points, which follow from them (`_c_fix`, `planegcs_backend.py:469-474`). A clicked fit point's handle raises the knot at its parameter to multiplicity two (`jjcad/core/sketch/splines.py`, `tangent_knot`): the shape is kept to 1.4e-14 mm, one pole is added, and the point then depends on exactly two poles, so a handle can turn the tangent there.

**Proof.** Solver case 109 (the 20-point spline) in `tests/unit/sketch/test_solver_cases.py:255`; `tests/unit/sketch/test_spline_editing.py:204` (`test_a_fit_points_handle_raises_its_knot_without_moving_the_curve_and_a_drag_turns_it_there`); on screen `tests/ui/sketch/test_sketch_chunk4_spline.py:199` (Esc, Enter and Cancel) and the handle tests in the same module. Hands-on: `p2c4` step 10 (`handson_out/p2c4/REPORT.md`, 2026-10-22, local).

**Pitfalls.** OCCT's `InsertKnot(u, 2)` *sets* the multiplicity to 2; `InsertKnot(u, 1)` changes nothing and `Add` is False, so the multiplicity is not raised by the argument. An open spline has 2N + 4 degrees of freedom and a closed one 2N + 2 (the end tangents are the extra four), and the DOF label counts them. Insert Fit Point, Close/Open Spline and Deactivate Curvature Handle interpolate again and drop a turned handle (a known issue). A spline that crosses itself is not cut at its own crossing (backlog P16).

---

## A9. Curved slots: the parametric composite and the seating before the first solve

**Problem.** Every form of a curved slot built from joint coincidents failed the diagnosis (Equal, or the inner arc's concentric, named redundant), and once built as a composite, a sweep change from 45 to 300 degrees held the sweep but moved the whole slot about 50 mm.

**Why it is tricky.** At a tangent joint the shared point lies on two circles that touch: a double root, so the Jacobian loses rank and PlaneGCS names one member of the dependent group (A3's mechanism). And a `sweep` dimension's move before the solve set only the path arc, so the outer, inner and cap arcs started at the old sweep and the solver spread that residual over the free centre.

**What was tried.** Spike C (`tools/spikes/sketch_shapes.py`, `d8e2658`) built and diagnosed every set (`docs/status/phase-2-chunk-4.md`, "Chunk 4 spikes", C: the curved-slot paragraph); item 10 (`e76eb21`) fixed the large-sweep move at its root instead of recording it as a limit (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 3)").

**Proven solution.** One free half-width parameter and linear `difference` relations tie the five arcs (outer and inner concentric with the construction path, radius plus and minus the half-width, the same angles; the caps centred on the path's ends) with **no joint coincident**: the joints coincide by construction (at most 7e-15 mm apart), DOF 6, nothing redundant. Before the first solve every curved slot's members are put exactly where its path and half-width say, `planegcs_backend.py:1679-1705`:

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

**Proof.** `tests/unit/sketch/test_curve_types.py:269` (`test_a_free_curved_slot_keeps_its_place_and_side_when_its_sweep_goes_from_45_to_300`; the centre moved 50.1 mm with the seating stubbed) and the Slot tests in `tests/ui/sketch/test_sketch_chunk4_shapes.py` (typed 45, edited to 300 by double-click, the arcs checked on screen). Hands-on: `p2c4` step 7 (local report, 2026-10-22).

**Pitfalls.** A slot with a point pinned by a drag must be left alone, or the drag fights the seating. The same double-root mechanism bites any shape built from tangent joints: use a composite with shared parameters (the polygon is one too: equal centre distances plus equal sides, two shared parameters, DOF 4). Center Point Arc's `sweep` is measured on the arc as stored (counter-clockwise; a clockwise arc is stored with its ends swapped).

---

## A10. The region split: tangent contacts, the hash grid and exact areas

**Problem.** Three problems in the planar split that gives a sketch its shaded profiles. A 3-Tangent Circle inside a triangle gave one region whose face OCCT rejected, so nothing was shaded (`p2c4` step 6 review, session 4e, fix 2). A linear node lookup took 11 s on a 400-entity split. Twenty-four samples per curve piece read half a 20 x 10 ellipse as 313.26 instead of 314.16, enough to misjudge holes.

**Why it is tricky.** At a tangent contact the line and the arc leave the node in the *same direction*, and the walk round a region ordered the half-edges leaving a node by direction alone, so their order was whatever rounding gave. Worse, `_line_circle` decided a contact by the sign of a discriminant against -1e-9, a threshold in millimetres to the fourth power: the solver left the hypotenuse 7.1e-15 mm outside the incircle (read as no contact) and the vertical side 8.9e-15 mm inside (read as two cuts 7e-7 mm apart, a loop shorter than a node).

**What was tried.** Session 4f measured the two root causes with a throwaway headless spike of step 6's own geometry (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4f)", fix 2); a merge of a circle's close cuts, tried first, changed no outcome and was taken out. The hash grid came in `bfb9fef` (chunk 2); the Gauss areas with item 4 (`b6e60fd`).

**Proven solution.** A touching line is one cut, decided in millimetres, `jjcad/core/sketch/regions.py:397-416`:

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

Crossings on a circle or an arc that land on one node are one crossing (fault 3, decision 50, session 7c), as a line's (`_split_line`) and a general curve's (`_split_general`, "cuts closer than a node are one cut") already were. Two circles held tangent by the solver cross 1e-14 mm deep, which `_circle_circle` reads as two crossings about 3e-7 mm either side of the touch point, inside one node; `_split_circular` kept the pieces between crossings by their angle (more than 1e-9 rad apart), so a pattern of circles spaced at their diameter (session 7's random-order test, seeds 11 and 21) gave a sliver and a near-whole piece that began and ended on the same node, and the face builder raised `GC_MakeArcOfCircle::Value() - no result` inside the commit. `jjcad/core/sketch/regions.py:589-602`:

```python
    node_of = [nodes.get((cx + r * math.cos(b), cy + r * math.sin(b))) for b in ordered]
    kept, kept_nodes = [ordered[0]], [node_of[0]]
    for b, node in zip(ordered[1:], node_of[1:]):
        if node != kept_nodes[-1]:
            kept.append(b)
            kept_nodes.append(node)
    if full:
        if len(kept) > 1 and kept_nodes[-1] == kept_nodes[0]:  # the last and the first a hair apart across angle 0
            kept.pop()
        kept.append(kept[0] + 2 * math.pi)  # one crossing left: the whole circle, a loop at it, as with a tangent line
    ordered = kept
```

Half-edges leaving a node in the same direction (within `ANGLE_TIE`, 1e-6 rad, line 50) are ordered by their curvature leaving it, the one bending right first, `jjcad/core/sketch/regions.py:690-708` (`_leaving_order`; `SubEdge.curvature_at_start` at lines 110-120 gives a line 0, an arc plus or minus one over its radius, a general curve OCCT's `D2`). Nodes are found through a hash grid of cells `NODE_TOLERANCE` wide (`_Nodes`, `jjcad/core/sketch/regions.py:528-547`): 11 s became 118 ms at 400 entities. A piece's area against its chord is the Green integral by 4-point Gauss per polynomial span (`_spans`, `regions.py:197-221`; 16 fixed spans for a conic), so every face's OCCT area equals its region's net area to 1e-6.

**Proof.** `tests/unit/sketch/test_regions.py:131` (`test_a_closed_curve_touching_the_sides_of_a_rectangle_bounds_its_inside_and_the_four_corners`: exactly tangent, 1e-13 mm short, 1e-14 mm past, and an ellipse; five regions each) and the timing test in the same module (limits 25 ms at 50 entities, 1.2 s at 400); on screen `tests/ui/sketch/test_sketch_chunk4_shapes.py:373` (`test_tangent_circles_shade_their_discs_and_the_regions_round_them`). Fault 3: `tests/unit/sketch/test_regions.py:161` (`test_two_circles_held_tangent_a_hair_deep_bound_their_discs_and_their_faces_build`: seed 11's two circles alone, with a line across the small one and with a line across the big one; the faces build and the areas are the discs' and halves' to 1e-6; seen failing with the split by angle, which raised fault 3's error in all three, and with each of the two merges taken out, a region about 2e-6 mm² off). Hands-on: `p2c4` step 6 after fix 2 (`handson_out/p2c4/REPORT.md`, 2026-10-22, local) and Dwayne's check of 2026-10-23 (`docs/status/phase-2-chunk-4.md`, "Dwayne's hands-on check of chunk 4").

**Pitfalls.** The UI path's clicks land exactly tangent and cannot make the solver's 1e-14 mm residuals on demand, so the headless test is what covers them. Two circles held tangent come out right without any change to `_circle_circle` (its two cuts a hair apart give a sliver below the area floor when they are two nodes, and one cut when they are one node, since fault 3's fix); do not "fix" it there. A piece is kept or dropped by its ends' nodes, never by its angle or parameter span alone: an arc piece whose ends are one node cannot be built. An arc whose own two ends land on one node with no crossing between them now gives no piece, where it gave one that began and ended on that node (no case of it is known). A face OCCT rejects is logged and left out rather than refusing the sketch (chunk 2's rule). The split runs once per commit, never per drag frame (A6). The hole rule compares areas with a 1e-9 relative margin.

---

## A11. Picking priority: badge, dimension text, point, curve, profile

**Problem.** Several things can lie under one click: a constraint badge, a dimension's text, a curve's end, the curve itself and the shaded region it bounds. Fusion picks a point before its curve (reference U23), and a badge's generous hit box must win over the geometry it sits beside.

**Why it is tricky.** A badge is drawn 14 px beside the curve's midpoint on a 16 px hit box; a dimension text covers geometry; a double-click on a label that sits on a badge or a line end must select *that*, which the `p2c3` reruns saw (the script now tries the next plain label). The order has to be the same one the painter draws in, or a click lands on something that is not where it looks.

**Proven solution.** `jjcad/plugins/sketch/controller.py:208-231`:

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
            view = self.session.view
            painter = self._painter()
            texts = painter.offset_texts(self.editor) if painter is not None else None  # an offset's badge stands clear of its dimension's text (F21)
            badge = pick_badge(sketch, event.xy, self._project, (0.0, 0.0, float(view.width()), float(view.height())), texts)  # where the painter drew it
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

Inside the geometry, a point reference comes before any curve, `jjcad/core/sketch/hittest.py:128-149` (`nearest_point` and `pick`: the nearest point reference within `PICK_PIXELS`, 6 px, the sketch origin among the candidates since chunk 5 (P20) with a point of the geometry on it taken first, else the nearest curve). The badge rectangles are the same for the painter and the picker (`jjcad/core/sketch/badges.py:402`, `badge_rects`, and `:478`, `pick_badge`, which takes the canvas's bounds and the painter's offset texts as the painter gave them to `badge_rects`), so a click lands where the badge is drawn. Hidden construction geometry (Show Construction Geometries off) is excluded by `_visible`.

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

**Proven solution.** The reference `ORIGIN` (`jjcad/solver/backend.py:101-104`):

```python
# The sketch origin as a point reference (session 4g fix 6; reference 2.3, 6.9): every sketch
# has it at (0, 0), and a point snapped or typed onto it is joined to it by a coincident. A
# backend makes a fixed point for it on first use, so it adds no degrees of freedom.
ORIGIN = "origin"
```

The PlaneGCS backend makes a fixed point for it on first use (`planegcs_backend.py:315-323`, `_point_id` calls `_origin_point`), as it does for the axes. The snap context adds it to the point table (`jjcad/core/sketch/snaps.py:199-201`) and the point finder reads its distance 1e-9 mm longer so that a point of the geometry on it wins the tie, `snaps.py:54` and `:304-310`:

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

**Proof.** `tests/unit/sketch/test_origin.py:33` (held there, not a free end), `:49` (a drag cannot pull a point off it), `:60` (the snap yields to a point of the geometry on it, also 7e-15 mm off), `:146` (the plain-English conflict); on screen `tests/ui/sketch/test_sketch_chunk4_command_line.py:266` (a click 3 px off the origin and a typed `0,0`, each one badge-less coincident, 2 degrees of freedom, no hollow dot at the origin on the grab); `tests/unit/test_migrations.py:212` and `:243` (schema 5). Hands-on: `p2c4` step 14 after fix 6 (local report, 2026-10-22) and Dwayne's check of 2026-10-23, step 6.

**Pitfalls.** If the origin wins the tie, a curve's end lying on it loses its tangent inference and a typed chain cannot close on its own start there. The origin must stay out of `point_refs`, or it would be drawn and ringed. An older reader refuses the new reference, hence the schema bump (A15). Delete Coincident on the joined point frees it (`coincident_at` takes any point reference). Since chunk 5 (backlog P20, decision 22, `ccacfc6`) the origin *is* picked and drawn: `hittest.nearest_point` lists it after a point of the geometry on it, Select, the Dimension tool, the constraint tools, the patterns' Center Point, Scale's Point and Move/Copy's pivot take it, and the painter draws a small cross while it is hovered or selected; it is still never dragged, deleted or box-selected, and the snap and join rules above are unchanged (`tests/unit/sketch/test_origin.py:78, 112`; `tests/ui/sketch/test_sketch_chunk5_origin.py:30`; [03-command-reference-b.md](03-command-reference-b.md) section 13). The navigation test it broke on the runner is B24.

---

## A14. Typed points join exact hits only (departure 33 as changed)

**Problem.** A point typed into the command line onto an existing point placed a free point there, and a Line chain typed back to its start went on past it (departure 33 as first built: a typed point is a click with Ctrl held, and Ctrl gives no snap).

**Why it is tricky.** Fusion's command line (AutoCAD's, which it copies) makes a typed point exact: no snap may move it, no inference may add a Horizontal, yet a point that lands *exactly* on another should join it as a click would. The pick is synthetic, so the dwell timer must not re-run it either (B18 in part B).

**Proven solution.** While a typed point is placed, `find_snap` asks only the point finder with a tolerance of `EXACT_MM` = 1e-6 mm (`SketchTool.exact_hit`, `jjcad/plugins/sketch/tools.py:215` onwards), and the tool then does what a click on that snap does. The synthetic events still carry Ctrl, so nothing else snaps. `tools.py:186-213` (`typed_point`): a move, press and release at the point's projection with Ctrl held and the exact point as the plane point; `last_event` is put back afterwards so the dwell never re-runs the typed point.

**Proof.** `tests/unit/sketch/test_typed_points.py:42` (the tolerance), `:46` (a chain closes), `:63` (0.01 mm off joins nothing), `:87` (nothing but an exact hit is snapped to), `:101` (Concentric for a centre on a centre); `tests/ui/sketch/test_sketch_chunk4_command_line.py:315` (a rectangle typed back to its start closes without a badge). Hands-on: `p2c4` step 14 (local report, 2026-10-22).

**Pitfalls.** Converting a polar angle with 0.01745 instead of `math.radians` missed the start by 0.045 mm, outside the exact tolerance (seen in the stub runs). A typed point writes no dimension and no Fix (departures 2 and 33). `r<angle` without `@` is absolute polar from the origin (departure 34 as changed, AutoCAD's rule).

---

## A15. Schema migrations and the old-schema sample makers

**Problem.** Two problems. Chunk 3 finding 5: user parameters came back in alphabetical order after save and reopen, because `history.json` is written with sorted keys. And a sample file for a migration test must be written by the *old* code: the first `sketch_v3.jjcad` was silently written by the working tree, because the editable install's import hook maps `jjcad` to the main repository whatever `PYTHONPATH` says.

**Why it is tricky.** A JSON object's order is not part of the data; anything that depends on order must be stored on purpose. And `pip install -e` puts a finder (`.venv/Lib/site-packages/__editable___jjcad_0_0_1_finder.py`) on the path that resolves `jjcad` to the repository it was installed from, so a worktree or a clean checkout on `PYTHONPATH` still imports the main tree.

**What was tried.** `545d083` (schema 3, `parameter_order`); `030d140` (schema 4, the sample written in a clean checkout of `70ad420` with the hook removed, the first attempt discarded); `5f6af97` (schema 5, `sketch_v4.jjcad` written by `make_sketch_v4.py` at `b5776d3` with `jjcad.__file__` printed from the repository). Chunk 5 added three more the same way, each a migration that only records the version because an older reader would refuse the new content by an unknown field or constraint type rather than by its number (rule 6; decision 30): `e4f6297` (schema 6, `Constraint.params`; `sketch_v5.jjcad` by `make_sketch_v5.py` at `e2aadbb`), `ac5f031` (schema 7, a dimension that refers to an offset link; `sketch_v6.jjcad` at `f6923d7`) and `9a3449b` (schema 8, the `pattern` constraint type; `sketch_v7.jjcad` at `43af0fc`). Chunk 6b added two more, each for a value an older reader would refuse: `c35b845` (schema 9, item N7: a user parameter's own unit, where a version 8 file held `mm`, `deg` or none, so in a design not in millimetres each length takes the document's unit, S175; `params_v8.jjcad` by `make_params_v8.py`) and `16461dd` (schema 10, item N26: a design's unit may be `cm`, `m` or `ft`; `units_v9.jjcad` by `make_units_v9.py`, nothing in it changed).

**Proven solution.** The chain, `jjcad/core/fileformat.py:43-53` and `:219-234`:

```python
SCHEMA_VERSION = 10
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

The order fix, `fileformat.py:107-119` (`migrate_v2_to_v3`): the reader follows `parameter_order`, the names in creation order; a version 2 file holds only the sorted order, so that is what the migration records. A sample maker refuses to run at the wrong schema, `tests/data/make_sketch_v4.py:40-42`:

```python
def main() -> None:
    if fileformat.SCHEMA_VERSION != 4:
        raise SystemExit(f"This script writes a schema 4 file; the code is at schema {fileformat.SCHEMA_VERSION}")
```

The routine for a new sample: check out the last commit at the old schema into a clean folder, remove (or do not install) the editable finder there, print `jjcad.__file__` to prove which tree is imported, run the maker, then commit the file with the bump ([05-scripts-and-tools.md](05-scripts-and-tools.md) section 5 lists the makers).

**Proof.** `tests/unit/test_migrations.py:35` (the chain opens an older sample), `:111` (the v2 sample keeps the order it has), `:118` (creation order through a round trip), `:140` (the v3 sample), `:212` (the v4 sample, nothing joined to the origin), `:265` (the v5 sample, every constraint's `params` empty), `:316` (the v6 sample with its elliptical arcs), `:349` (the v7 sample with its offset dimension), `:389` (the v8 parameters sample, each length in the document's unit), `:417` (the v9 units sample, unchanged).

**Pitfalls.** `_dump_json` writes with `sort_keys=True` (`fileformat.py:249-250`): never rely on the order of a saved object. A field saved only when set (`Dimension.diametral`, `show_dimensions_outside`) needs no bump because an old reader ignores it and an old file reads it as unset; a new *reference* (`origin`) does, because an old reader refuses it. A migration that changes nothing still needs its function and its sample (`migrate_v3_to_v4`, `migrate_v4_to_v5`). The memory note "old-schema samples need the editable hook removed" is this entry.

---

## A16. Replacing a built-in snap finder by its ID (API 1.9)

**Problem.** API 1.9's `register_snap` promised that a finder registered under a built-in's ID replaces it, and `SketchTool.typed_point` asks "the registered `endpoint` finder, so a plugin's replacement counts". In the app an add-on's `endpoint` finder was refused ("Snap 'endpoint' already registered by 'sketch'"), and an add-on loaded *first* made the sketch plugin fail to activate.

**Why it is tricky.** Rule 2 makes the sketch plugin register its own built-ins through the same API, so from the registry's point of view the built-in and the add-on are two owners asking for one ID. The unit test of `snaps.finders()` passed because it ran with no sketch plugin loaded.

**What was tried.** Found while writing item 15's API tests; fixed first on Dwayne's decision (`db23ada`), test seen failing on the code before the fix, with the restore stubbed and with the registration path reverted.

**Proven solution.** `jjcad/core/registry.py:642-653`:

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

`unregister_owner` puts the built-in back when the add-on leaves (`registry.py:753-757`).

**Proof.** `tests/unit/sketch/test_snaps.py:287` (`test_an_add_on_finder_replaces_a_built_in_with_the_sketch_plugin_loaded_whichever_loads_first`); `tests/unit/test_api_1_9.py` (the typed-point case with an add-on finder that finds nothing).

**Pitfalls.** A registry test for a plugin-facing promise must run with the built-in plugin loaded, as the app has it. Two add-ons under one ID are still refused. The commit message of `db23ada` reads "the full suite FULL_COUNT", a placeholder left by an edit that failed while the commit ran beside it; the figure is 1180 passed (`docs/status/phase-2-chunk-4-decisions.md`, "Chunk 4 decisions (session 4b)"), and the pushed message was not rewritten.
---

## A17. Symmetric between two arcs: the half-turn double root and the shared-sweep form

**Problem.** Chunk 2's Symmetric form for two arcs (both end pairs mirrored plus equal radius, five equations) was named redundant by PlaneGCS at exactly a 180 degree sweep, so the Symmetric tool refused two half-turn arcs with "Already satisfied by the existing constraints, so nothing was added", and a mirrored slot's end caps, which are half-turns, would have carried a false redundancy. Found by chunk 5 spike J (2026-10-24), whose stop rule it met.

**Why it is tricky.** At a half-turn an arc's chord is a diameter: the two end pairs mirrored already fix the second arc's radius, so the equal-radius equation meets a double root exactly at the solution and is named redundant there and nowhere else (spike J measured 90, 120, 170, 179, 181 and 270 degrees clean). The mechanism is A9's (the slot's tangent joints) in another place, and no chunk 2 solver case mirrored a half-turn, so the form passed its tests for a week.

**What was tried.** Spike J (`a15f705`, run 238) measured chunk 2's form at each sweep and, for the report only, the form "centres mirrored, one end pair mirrored, a shared sweep parameter": clean at every sweep, 180 included. The session stopped at the stop rule as the prompt said ("A stop rule met: STOP the session and report; do not work round it"); Dwayne decided the new form (decisions 1 and 5, 2026-10-24) and session 1b built it as item 2's first commit (`e2aadbb`, run 241, 1232 passed), re-running chunk 2's Symmetric cases 39 to 48 and 70 on it; the chunk 2 known issue closed with it.

**Proven solution.** `jjcad/solver/planegcs_backend.py:1281-1307` (`_symmetric_arcs`, called from `_c_symmetric` at line 1152):

```python
        pairing = self._best_pairing(a, b, axis, ("start", "end"), ("end", "start"))
        first_pair = pairing[0]
        self._mirrored(axis, (f"{a}.center", f"{b}.center"), *pairing)
        pa, pb = self._params[a], self._params[b]
        s = self._sketch
        sweep_a = float(s.get_param(pa[4])) - float(s.get_param(pa[3]))
        sweep_b = float(s.get_param(pb[4])) - float(s.get_param(pb[3]))
        turns = round((sweep_a - sweep_b) / (2 * math.pi))
        if turns:
            s.set_param(pb[4], float(s.get_param(pb[4])) + turns * 2 * math.pi)
        sweep = s.add_param(sweep_a)
        self._internal_params.append(sweep)
        return [
            *self._symmetric_points(f"{a}.center", f"{b}.center", axis, driving),
            *self._symmetric_points(*first_pair, axis, driving),
            s.difference(pa[3], pa[4], sweep, driving=driving),
            s.difference(pb[3], pb[4], sweep, driving=driving),
        ]
```

The second arc's end angle is moved by whole turns to the first's sweep before the solve, which leaves its points where they are.

**A pair that mirrors onto itself** (fault 4, decision 51, session 7c). Every Symmetry about a line holds its point pairs by PlaneGCS's `symmetric_line`: a Perpendicular between the line and the segment joining the pair, scaled by one over the two lengths when the system is built, and the pair's midpoint on the line. A pair on the line or its extension (an end on the mirror line, U58; session 7's seed 33, an end on the extension held there by an Extend) joins a segment of no length: the copy lay 1e-14 mm off its original, a scale of about 1e14 and a residual of 0.7 before the first solve, which then left the two exactly equal, and the params read back (an undo, a redo, a reload) gave 0 x inf, so the solve failed with no residual over 1e-9; where the solve did pass, the Symmetry read as redundant (dof 11 for 4). A pair within `SHARED_POINT_TOLERANCE` (1e-6 mm) is held instead by a unit helper segment from the first point square to the line, the second point on it and the midpoint on the line: the same two equations, well conditioned there (`jjcad/solver/planegcs_backend.py:1105-1128`, `_symmetric_about_line`, used by every Symmetry form about a line):

```python
        if math.hypot(x2 - x1, y2 - y1) > SHARED_POINT_TOLERANCE:
            return [s.symmetric_line(pa, pb, line, driving=driving)]
        ends = s.get_line(line)
        (ax, ay), (bx, by) = ends.p1, ends.p2
        length = math.hypot(bx - ax, by - ay) or 1.0
        q = s.add_point(x1 - (by - ay) / length, y1 + (bx - ax) / length)
        helper = s.add_line(pa, q)
        return [
            s.perpendicular(helper, line, driving=driving),
            s.p2p_distance(pa, q, self._constant(1.0), driving=driving),
            s.point_on_line(pb, helper, driving=driving),
            s.midpoint_on_line(s.add_line(pa, pb), line, driving=driving),
        ]
```

The same cause made a V drawn about its centreline, its apex on the line, unsolvable with Symmetric (chunk 2's tool); it now solves (dof 8 unjoined; joined at the apex, dof 7 with the Symmetry named redundant, an open point of session 7c). Mirror (chunk 5 item 6) builds on this form; an elliptical arc mirrors by its centre, its focus, one end pair and a shared sweep the same way (the module docstring, lines 41-47).

**Proof.** `tests/unit/sketch/test_constraints.py:308` (`test_symmetric_on_two_half_turn_arcs_is_accepted_and_mirrors_them`: two half-turn arcs, drawn mirrored or the first fixed, accepted with the dof down by 5; seen failing on chunk 2's form); solver cases 39 to 48 and 70 unchanged; cases 159 (`159_mirrored_half_turn_arc_adds_no_freedom.json`) and 160 (a mirrored slot with its joints) in `tests/unit/sketch/cases/`; `docs/status/phase-2-chunk-5.md`, "Chunk 5 spikes", J, and "Open known issues", the closed bullet. The pair on the line: `tests/unit/sketch/test_mirror.py:76` (a line's end on the mirror line and on its extension, free and held there: the copies add no freedom and nothing redundant, the copy's end is a hollow free end, and the sketch solves the same after undo, redo and reload; seen failing on PlaneGCS's form for every pair and with each of the four helper equations taken out).

**Pitfalls.** Any form that ties a quantity the geometry fixes already at one special configuration meets a double root there: measure a new composite at its special sweeps (a half-turn, a full circle) before trusting it. A form that is clean at every sweep but one passes every ordinary test; spike J's table of sweeps is the check. PlaneGCS's Perpendicular (and so `symmetric_line`) is scaled by one over its segments' lengths when the system is built: a segment that can have no length (a pair on the axis) needs another form, and a read-back from the committed params is what shows it (the commit safety net, decision 52, refuses such an edit).

---

## A18. A composite that implies a joint: the copies' joints are cleared while it exists

**Problem.** The offset link, Mirror's Symmetry constraints and a pattern's ties each imply the joints between the copies when the sources are joined already. With the model's joint coincident loaded as well, PlaneGCS named the whole composite redundant: the bracket's offset link read dof 16 for 12, a mirrored slot's caps were named redundant (the stubbed K14 and K16), and spike J measured every point tied on a 3 x 2 pattern of a rectangle naming 32 equations.

**Why it is tricky.** Two equations for one fact. At a tangent joint the joint's coincident and the parallel-and-distance (or concentric-and-radius) forms meet at the same point with dependent gradients, A1's double root; at a corner the Symmetry or the tie of each end already puts the two copy ends on one point. Yet the joints must stay in the model: delete the badge, the Symmetry or the pattern and the copies must still be a joined chain with no hollow ends.

**What was tried.** Spike J (`a15f705`) measured the pattern forms with and without the copies' joints (a seed of joined curves must tie one point per joint). Item 5a built the offset link's rule (`3ac379e`, run 258; design point (t)), item 6 Mirror's (`1139db4`, run 262; design point (aa)) and item 7 the patterns' (`ff129f9`, run 278; design point (ww2)), each the same way: the joints cleared in the backend, kept in the model.

**Proven solution.** For an offset link the backend clears the joint between two copies and holds each joint end itself, on the other copy's curve at a corner and on the normal through the source joint at a tangent joint (`jjcad/solver/planegcs_backend.py:645-660`, inside `_c_offset`):

```python
        for jcid, a, b, ea, eb in joints:
            joined.update((a, b))
            if ea in constant and eb in constant:
                self._clear(jcid)  # two constants meet by construction
                continue
            if ea in constant or eb in constant:
                continue  # the joint's own equations pin the free copy's end to the constant one
            self._clear(jcid)  # implied by the link while it exists
            sa, sb = source_of[ea], source_of[eb]
            ja, jb = self._source_joint(sa, sb, self.point(a))
            if self._tangent_joint(sa, sb, ja, jb):
                for end_ref, source, source_end in ((a, sa, ja), (b, sb, jb)):
                    tags.append(self._on_normal(end_ref, source, source_end, driving))
            else:
                tags.append(self._on_curve(a, eb, driving))
                tags.append(self._on_curve(b, ea, driving))
```

For Mirror and the patterns the implied joint's equations are cleared before the first solve, the original's joint kept (`_clear_mirrored_joints`, lines 1206-1241; `_clear_pattern_joints`, lines 913-946, which also finds the pattern's seed-of relation by a union-find over the pairs), both called at the start of `_hold_fixed_as_constants` (lines 1615-1616) so nothing is solved before they run. The model keeps every joint, so deleting the badge brings them back into force.

A joint between a point and its own mirror image (a V joined at its apex on its centreline, chunk 6b item N23, backlog P27) cannot simply be cleared: the pair's mirroring alone lets the two points part symmetrically. A point joined to its own image lies on the axis, so `_hold_joint_on_axis` replaces the joint's equations by that one point-on-line equation (owned by the joint's id), or by nothing when the apex is held on the axis already (`_held_on_axis`: its joined set, the origin included, holds an end of the axis, or a point of it lies on the axis by a point-on-line coincident or a Midpoint, each how a snap writes the apex as the V is drawn; N23's review found the first form knew only the point-on-line coincident); the pair's mirroring then holds the two points together.

**Proof.** Solver cases 155 (`155_tangent_bracket_offset_keeps_its_dof_with_nothing_redundant.json`), 160 (the mirrored slot), 161 (a mirrored joined triangle) and 169 (`169_rectangular_2x2_of_a_joined_rectangle_adds_no_freedom.json`); `tests/unit/sketch/test_offset.py:293` (a tangent chain offsets with nothing redundant and its dof kept), `tests/unit/sketch/test_mirror.py:144` (a mirrored slot is a joined chain and deleting one copy's Symmetry frees that copy only), `tests/unit/sketch/test_pattern.py:165` (the badge deleted leaves the copies free, their joints back).

**Pitfalls.** Clear the equations, never the model's constraint, or the copies come apart when the composite goes. A joint between a line or arc copy and a constant copy (A19) keeps its own equations, which pin the free copy's end, and that copy drops its distance equation. The clearing runs once per backend (`_mirror_joints_checked`, `_pattern_joints_checked`); a backend built before the composite was added does not see it, which is why these run inside `_hold_fixed_as_constants`, before any solve, diagnosis, pin or point move.

---

## A19. An ellipse's or a spline's offset copy is held as constants and re-fitted after the solve

**Problem.** The offset of an ellipse, an elliptical arc, a spline or a B-spline is a fit-point spline through 96 equidistant samples (U41, spike F). PlaneGCS has no equidistant-curve constraint, so the copy could not be tied to its source by equations, and left free it would have added 192 degrees of freedom and read as unconstrained geometry.

**Why it is tricky.** Tying 96 fit points to a curve they are not on is not a constraint PlaneGCS has; tying them to sampled points of the source would be 192 equations re-derived on every solve. What the user expects (reference 6.5) is a copy that follows its source and cannot be moved on its own.

**What was tried.** Item 5a (`3ac379e`, run 258; design points (u) and (x)): the copy held as constants and recomputed from the solved source after every solve. Dwayne made the visible behaviour Confirm row U52 (decision 17, 2026-10-25).

**Proven solution.** The backend lists such copies in `_offset_constants` while building the link (`jjcad/solver/planegcs_backend.py:621-641`) and holds their parameters as constants with the fixed geometry, `planegcs_backend.py:1634-1636`:

```python
        for entity_id in self._offset_constants:  # an offset link's fit-point copies (chunk 5 item 5), re-fitted after the solve
            if entity_id not in self.constant_entities and entity_id in self._params:
                self._hold_entity(entity_id)
```

After each solve `write_back` calls `after_solve`, which re-fits every held copy from its source as it is now (`jjcad/core/sketch/offset.py:1007-1043`, `refit`; the copies it holds, `constant_copies`, lines 995-1005):

```python
    for k, copy in enumerate(copies):
        if not any(c == copy for c, _s in held):
            continue
        piece = raw[of[k]]
        fit = piece.samples(SAMPLES)
        spline = sketch.entities[copy]
        if len(fit) == len(spline.fit) and all(math.dist(a, b) <= 1e-9 for a, b in zip(fit, spline.fit)):
            continue
        try:
            made = splines.interpolate(fit, piece.closed)
        except ValueError:
            continue
        spline.fit, spline.closed, spline.params = list(fit), piece.closed, made.params
        spline.knots, spline.mults, spline.poles, spline.degree = made.knots, made.mults, made.poles, made.degree
        moved = True
```

The copy follows a dragged source exactly (4e-15 mm), adds no degrees of freedom, reads as constrained as its source and cannot be dragged on its own; a mixed chain keeps its dof (16 to 16 on three lines and a spline).

**Proof.** `tests/unit/sketch/test_offset.py:256` (`test_a_circle_offsets_to_a_concentric_circle_and_an_ellipse_to_a_fit_point_spline_that_follows_its_source`); `docs/status/phase-2-chunk-5.md`, "Session 2c hand-off", (u) and (x); Confirm row U52.

**Pitfalls.** `refit` returns False and leaves the copy when the raw offset of the moved source fails (the corner no longer meets); the sample count 96 was chosen for the fit (2.2e-4 mm on a 20 x 10 ellipse by 3, spike F), since the solver cost of a constant is nil. The copies are also *seated* at the dimension's distance before every solve (`solve.seat`, A9's lesson), so editing the offset dimension moves the copy, not a free source (design point (v)).

---

## A20. Fillet: the cut-back curves keep their IDs, the far-side radius, the fixed curve

**Problem.** Three findings. Spike H: a fully constrained 120 x 90 rectangle filleted at a corner kept dof 0, but its trimmed side's 90 mm length dimension pulled the geometry 5.0 mm on the solve, and reference 6.1 does not say what Fusion does with it. Found while building item 4: a 500 mm radius on a 40 mm corner was "found" on the far side of the picks and would have lengthened the lines' far ends. And Fusion's Fix "locks the geometry in place", with no source on Fillet itself.

**Why it is tricky.** Fusion loses a dimension to the moved endpoints when it fillets (Jeff Strater of Autodesk: "If you dimension to the line itself, instead, the dimension should survive"); JJ CAD's stable references keep it, so the shortened line must obey it and the user must be told. The fillet's geometry (the centre where the two curves offset by the radius cross, the curves as extended) has a solution beyond a curve's far end too, which rounds no corner. A fixed curve whose end the tool moves conflicts with its own Fix at the next solve.

**What was tried.** Spike H (`a8a83b7`, run 236; the 5.0 mm pull). Dwayne's decision 4 (2026-10-24): the dimension survives and the shortened line obeys it, the status bar naming it; dimensions to the moved endpoints stay attached (departure 44). Item 4 (`64c2637`, run 253) with the far-side refusal added when a draft "found" the 500 mm fillet (open point (q)). Decision 14 (`f6923d7`, run 257): a fixed curve refused with a plain message (U51), and an exploded letter's B-spline measured, not assumed: filleted to a line it is tangent within 4.4e-16 mm, clean, nothing redundant, so B-splines stay accepted.

**Proven solution.** The curves' ends are moved in place, so their IDs and the dimensions on them survive (`jjcad/core/sketch/modify.py:929-958`, `_cut_back`: `entity.set_point(role, *touch)` for a line, the start or end angle for an arc, the parameter for an elliptical arc; only a spline is split and its far piece removed). The corner's own coincidents at the moved ends are removed, or they would pull the ends back, and the dimensions that now measure a shortened line are returned for the message (`modify.py:961-997`, `fillet_entities`, the `remeasured` list). The far-side rule, `modify.py:814-838`:

```python
    role = "end" if g2.parameter_on(entity, touch) > g2.parameter_on(entity, pick) else "start"
    ends = entity.points()
    far = "start" if role == "end" else "end"
    if _gap(other, ends[role]) > _gap(other, ends[far]) + g2.END_TOLERANCE:
        raise SketchError(f"The fillet does not fit on the {noun}: it would reach past its far end")
    return role
```

Since X13 `_cut_role` (`modify.py:814-838`) takes the end the arc heads for as it leaves its touch point (`leaving`, from `_leaving`, `modify.py:805-811`), wherever the curve was clicked, keeps this far-end refusal for a fillet that does not fit on the curve, and refuses two lines that do not meet ("The lines do not meet: the fillet would touch ... beyond its near end, and Fillet does not lengthen a line", decision 177).

The fixed curve, `modify.py:779-792` (`fillet_pick_refusal`, one rule with Extend's decision 11):

```python
    if any(c.type == "fix" and c.refs == [item] for c in sketch.constraints.values()):  # decision 14, U51
        return f"The {g2._noun(sketch.entities[item])} is fixed, so it cannot be filleted"
```

**Proof.** `tests/unit/sketch/test_fillet.py:229` (a dimension on a filleted line survives, is obeyed and named, and one to a moved end stays attached), `:279` (a fixed curve refused, nothing changed), `:350` (an exploded letter's B-spline filleted tangent and clean), `:106` (parallel lines, a corner point and a line through a full circle refused); `tests/ui/sketch/test_sketch_chunk5_fillet.py:61` and `:88`; `docs/status/phase-2-chunk-5.md`, "Chunk 5 spikes", H, and the session 2b hand-off, (q).

**Pitfalls.** Departure 44 is a deliberate difference: JJ CAD keeps what Fusion loses, by Dwayne's decision; do not "fix" it towards Fusion. A spline's fillet splits it, so a dimension on a filleted spline does not survive (the piece has a new ID). The radius grip (`radius_toward`, lines 896-926) halves a radius that does not fit and keeps the last that fits (U48); a line is lengthened to its touch point rather than refused when the other curve is not a line (spike H); two lines that do not meet are refused (decision 177). Since X13 the fillet's centre must lie in the picked wedge (`geometry2d._side`) and the end cut back is the one the arc heads for as it leaves its touch point (`modify._leaving`), a spline's kept piece too, never chosen by the click; the far-end snippet above is chunk 5's form.

---

## A21. `relocate.settle`: the held solve, the boundary rule and the residuals as the second judge

**Problem.** Scale and Move/Copy rewrite the selection in place and must then drop only the constraints that forbid the change, naming them, and keep every other (reference 6.7: Rotate drops what would forbid it, Translate honours everything). With every parameter of the selection held and nothing else free, PlaneGCS reported "ok" on a violated Horizontal: a Rotate of a whole slot kept its Horizontal and the commit's free solve turned the slot back (item 9's smoke run).

**Why it is tricky.** A5 and A6 again: PlaneGCS skips a constraint whose parameters are all held when nothing else is free, instead of failing on it, so a held solve can say "ok" with a constraint unmet. And a failed solve's diagnosis names constraints without saying which cross the selection's boundary; the spike's first boundary rule dropped an outside line's own Fix, which is not the selection's to drop.

**What was tried.** Spike I (`2709938`, run 237): the held solve and the drop loop end in two rounds in every case, 0.3 to 0.9 ms; the boundary rule corrected while measuring (a constraint touching nothing selected is never dropped); the residuals judged as a second method and found to drop the same constraints. Item 8 built `settle` with the diagnosis first and the residuals where it names nothing crossing (`bdec707`, run 283; design point (bbb)); item 9 made the residuals judge an "ok" solve too (`5c8c957`, run 286; design point (rrr)).

**Proven solution.** `jjcad/core/sketch/relocate.py:49-58` (the boundary rule) and `:196-232` (`settle`); the heart of the loop:

```python
        result = backend.solve(probe=False, diagnose=True)
        known = items(sketch)
        unmet = [cid for cid, error in backend.residuals().items() if error > RESIDUAL and cid in known]
        if result.status == "ok" and not unmet:
            write_back(sketch, backend)
            return SettleResult("ok", dropped, rounds)
        # A solve that says "ok" with a constraint unmet: PlaneGCS skips a constraint whose parameters are all held
        # when nothing else is free (KB A5, A6), so a Horizontal on a turned line reads "ok" with nothing named when
        # the selection is the whole sketch (item 9's smoke run); the residuals judge an "ok" solve too.
        if not drop:
            return SettleResult(result.status if result.status != "ok" else "unmet", dropped, rounds)
        named = [cid for cid in result.conflicting if cid in known]
        crossing = [cid for cid in named if is_boundary(sketch, cid, held)]
        if not crossing:  # the second judge: each constraint's residual after the held solve
            named = unmet
            crossing = [cid for cid in named if is_boundary(sketch, cid, held)]
```

`is_boundary` (lines 49-58): a constraint touches the selection and either holds it to the frame (Horizontal, Vertical, Fix, a horizontal or vertical distance) or reaches outside it (another entity, the origin, an axis); one that touches nothing selected belongs to the rest. The backend's `hold_entity` and `residuals` are API 1.10 additions (`jjcad/solver/backend.py:155-156`; `RESIDUAL_TOLERANCE` at `planegcs_backend.py:73`).

**Proof.** `tests/unit/sketch/test_move.py:302` (a Rotate of a whole slot drops only its Horizontal and turns it), `:282` (Rotate drops exactly the links that forbid it and names them), `:63` (Translate held by a joint to a fixed outside line moves the selection whole or not at all, and drops nothing; since X15); `tests/unit/sketch/test_scale.py:64` and `:87` (a joint to a fixed outside line dropped and named, to a free one kept); `tests/unit/test_api_1_10.py:247`; solver cases 178 and 179.

**Pitfalls.** With `drop` False (Translate, Point to Point, Point to Position, a Free Move with no turn) `settle` returns "unmet" and Move/Copy moves the selection whole by the furthest share of the move `relocate.fits` still meets, or refuses (X15; the plain solve from the moved position, A6's fallback, turned and stretched a held line); `relocate.follow_offsets` first moves the selection's offset partners, and their partners, with it, since an offset link's form is read from positions (X15). Never drop a constraint among the selection, one touching nothing selected, or a driven dimension (it holds nothing). `MAX_ROUNDS` is 20; the spike never needed more than two.

---

## A22. The large-pattern cost (**OPEN**: Phase 2.5)

**Problem.** A 10 x 10 pattern of a four-line rectangle (792 copied points, within departure 43's cap of about 800) takes 2.1 s to solve and diagnose on Dwayne's PC against spike J's 532 ms for its raw form, and 2.8 s with the constrained probe, which stops at its 50 ms budget on patterns past about 5 x 5, so the copies are coloured as free until the next full solve. A 10 x 10 pattern of a circle takes 53 ms.

**Why it is tricky.** The diagnosis is cubic in the equation count and runs before and after the solve (A3), a seed of joined curves ties one point per joint per copy (A18), and the probe's budget is fixed (A4), so the cost grows much faster than the copy count and the colouring gives up first.

**What was tried.** Spike J measured 400 copies of a circle at 0.3 s and 99 copies of a four-line rectangle at 0.53 s, 399 of them at 32 s, so Dwayne's correction F (a cap of 400 copies) became decision 3 (a cap of about 800 copied points, whatever the seed). Item 7 built the cap and found the 2.1 s (`ff129f9`, design point (xx2)); `e69931b` (session 8e, decision 77(d), run 340) made its message name the picked geometry ("copies of this circle"), where it said "copies of 1 point" for a picked circle (decision 55's explore pass, row 8); Dwayne deferred the cost to Phase 2.5 with the cap (decision 38, 2026-10-25), recorded under `STATUS.md`'s open known issues because the close-out planning prompt is not in the repository.

**What stands (not a solution).** The cap and its message, `jjcad/core/sketch/pattern.py:39` and `:220-227`:

```python
MAX_COPIED_POINTS = 800  # departure 43: spike J measured about half a second here for this many, whatever the seed
```

```python
    points = copied_points(sketch, objects)
    if copies * points > MAX_COPIED_POINTS:
        from jjcad.core.sketch.describe import describe_entities

        allowed = max(1, MAX_COPIED_POINTS // max(1, points))
        what = describe_entities(sketch, objects, objects) if len(objects) == 1 else f"these {len(objects)} objects"  # the picked geometry (decision 77(d))
        return (f"A pattern of {copies} copies of {what} would add {copies * points} copied points; "
                f"JJ CAD allows about {MAX_COPIED_POINTS}, so at most {allowed} cop{'ies' if allowed != 1 else 'y'} of {what}")
```

**Proof.** `tests/unit/sketch/test_pattern.py:273` (`test_a_pattern_over_the_point_cap_is_refused_naming_the_picked_geometry_and_the_copies_asked_for_and_allowed`: "A pattern of 811 copies of this circle would add 811 copied points; JJ CAD allows about 800, so at most 800 copies of this circle", and "these 4 objects" for a rectangle's four lines; seen failing with the old wording), `:348` (a 10 x 10 pattern of a circle solves and diagnoses within the spike limits, two tiers, the figure printed); `STATUS.md`, "Open known issues", "The large-pattern cost".

**Pitfalls.** Do not raise the cap without measuring a four-line seed again. The free colouring of the copies past about 5 x 5 is the probe's budget running out, not a failed solve; the next full solve colours them. Whether the budget should grow with the sketch is the Phase 2.5 question.

---

## A23. An arc of negative sweep bounds the profile it draws: `Arc.span`, the one reading of an arc as drawn

**Problem.** Decision 170 (Dwayne, 2026-11-02, from the planner chat's reading of p2c6's views `step_04_drawn`, `step_04_constrained` and `step_06_reopened`): the card holder's thumb notch was drawn right, but its profile filled the whole circle of the notch's half-turn arc, the half disc cut out of the card shaded as well as the one inside it. p2c6 had passed all six steps by real input (`1c171c5`); the fill was found by reading the views.

**Why it is tricky.** The model lets an arc keep a negative sweep: `Arc`'s docstring says the sweep from `start_angle` to `end_angle` "is counter-clockwise when positive" (`jjcad/core/sketch/model.py:142-145`), and X8's export tests write such arcs on purpose. Center Point Arc, 3-Point Arc, the Slot tools, Fillet and Mirror store their arcs counter-clockwise, but the tangent-arc tools (Line's press-drag tangent arc, Tangent Arc) keep an arc turning right as `tangent_arc` returns it, end `a0 + sweep` with the sweep negative (`jjcad/plugins/sketch/tools.py:602-604`): p2c6's notch is stored start 0, end -pi. The edge and the 2D curve read it as drawn (`_arc_edge` passes through the middle angle, `_arc_curve` trims from end to start for a negative sweep: `jjcad/core/sketch/entity_types.py:110-116` and `:137-140`), so the screen showed the right arc; the region split (A10's `_profile_curves` and `_circle_params`) and the snaps' two arc readers read every arc counter-clockwise from its start, an end below the start wrapped by a full turn, which for a negative sweep is the arc's complement. A half turn's complement is the circle's other half, so it looked like a half-turn fault (decision 170's own reading); it is not one: a clockwise quarter gave three slivers of 21.46 (S147). Only an arc turning right shows it, so the same outline drawn the other way round hides it.

**What was tried.** X11 was added before the close-out (`a81dde4`, run 503). A throwaway spike measured the misreading (S147): p2c6's card holder 4907.08 mm² for 4592.92 without its corners, both half discs inside. Two fixes were weighed (S147): storing every arc counter-clockwise at the source, as the other tools do, would swap the tangent arcs' start and end roles, and the arcs already saved in Dwayne's files would need a migration rewriting every constraint's and dimension's `.start`/`.end` reference; reading the arc as drawn needs no data change. `e315a6d` (run 504 green; the full gate 2055 passed) added `Arc.span` and put it in the region split and the snaps, the tests seen failing against `Arc.span` stubbed back to the old reading (4 failed, 5 passed). One review round, 0 blocker, 0 major, 5 notes, each answered (S149); the modify tools' share of the misreading went to its own item as a finding (S148).

**Proven solution.** `jjcad/core/sketch/model.py:165-170`:

```python
    @property
    def span(self) -> tuple[float, float]:
        """The angles the drawn arc covers, counter-clockwise from the first to the second: start to end for a
        positive sweep, end to start for a negative one (an arc turning right, as the tangent-arc tools keep it),
        as the drawn edge reads it (X11, decision 170)."""
        return (self.start_angle, self.end_angle) if self.sweep >= 0 else (self.end_angle, self.start_angle)
```

Its four readers. The region split's curves, `jjcad/core/sketch/regions.py:355-357`, and its intersections, `:376-381` (`_angle_in_arc`, `:175-181`, wants the counter-clockwise pair):

```python
        elif isinstance(entity, Arc):
            a0, a1 = entity.span  # an arc of negative sweep covers end to start, never its complement (X11)
            c = _Curve(entity.id, "arc", center=entity.center, radius=entity.radius, a0=a0, a1=a1)
```

```python
def _circle_params(entity) -> tuple[tuple[float, float], float, float, float]:
    if isinstance(entity, _Curve):
        return entity.center, entity.radius, entity.a0, entity.a1
    if isinstance(entity, Circle):
        return entity.center, entity.radius, 0.0, 2 * math.pi
    return (entity.center, entity.radius, *entity.span)
```

The snaps' curve list, `jjcad/core/sketch/snaps.py:221-223`, and the tangent snap's filter, `:388-391`:

```python
        elif isinstance(entity, Arc):
            a0, a1 = entity.span  # an arc of negative sweep covers end to start (X11)
            c = _Curve(entity.id, "arc", center=entity.center, radius=entity.radius, a0=a0, a1=a1)
```

```python
    if isinstance(entity, Arc):
        from jjcad.core.sketch.regions import _angle_in_arc

        candidates = [p for p in candidates if _angle_in_arc(math.atan2(p[1] - cy, p[0] - cx), *entity.span)]
```

So the profile, the click's pick and the face all follow the drawn arc.

**Proof.** `tests/unit/sketch/test_regions.py:260` (`test_a_half_turn_arc_drawn_either_way_round_bounds_the_profile_it_draws`, six cases parametrised at `:245`: p2c6's card holder with its R5 corners and the notch from the Line tool's own `tangent_arc` both ways round, a slot drawn by Line both ways, the Slot tool both ways; one region of the drawn area and a valid face of that area; with the stub the card holder turning right read [4885.619449] for 4571.46, the notch's whole circle, and the slot by Line turning right [221.460184] for 378.54), `tests/unit/sketch/test_snaps.py:219` (the intersection snap on the drawn half at (6, 8) and none on the undrawn half; with the stub `Snap(kind='on_curve', ...)` where the intersection is), `tests/ui/sketch/test_sketch_chunk2_profiles.py:244` (the notch drawn by a real press-drag both ways round, its circle unshaded on screen; with the stub, turning right, both half discs read 57, the fill, against 40, the background); `e315a6d`'s message; X11's pass in `docs/progress/log.md` (2026-11-02: p2c6 by real input 6 PASS, the three notch views retaken).

**Pitfalls.** A new reader of an arc's angles takes `Arc.span` (or the sign of `sweep`), never `start_angle` to `end_angle` with a wrap. Until X12 the modify tools misread it (S148): `geometry2d` read an arc's parameter counter-clockwise from its start (`drawn_range` returned `(entity.end_angle - entity.start_angle) % TAU`, the complement for a negative sweep), so on an arc turning right Trim refused it, Break and a line's Trim cut it on its undrawn side, Extend took the wrong end, Fillet refused and Trim's hover lit nothing; `Arc.set_point`'s bare `atan2` turned an arc seated past a half turn to its other side, either way round; the Spline tool left such an arc's end back into it; an arc-angle dimension turned it to its start's other side. X12 (decision 174, S152, S153) reads each as drawn: `geometry2d`'s parameter along an arc runs from its start the way it turns (`angle_at`, its direction from `Arc.span`), so pieces, cut-backs and extended ends keep the arc's way round and the start stays at 0; `Arc.set_point` seats an end as near its old angle as it can, as `EllipseArc.set_point` does; the Spline tool takes `end_direction`; `_c_sweep` holds the signed value; the arc's 2D curve, the DXF export and the arc-angle dimension's layout take `Arc.span`. The proof is `tests/unit/sketch/test_arc_as_drawn.py` and the two either-way-round UI tests (Trim, `test_sketch_chunk5_trim.py`; the Spline, `test_sketch_chunk4_spline.py`). Storing every arc counter-clockwise instead is a schema change (architecture rule 6): swapping an arc's start and end breaks every `.start`/`.end` reference in a saved file unless a migration rewrites them. A split arc of negative sweep numbers its pieces from its end (`E:<sketch>:<arc>#1` is the piece at the end), harmless while no feature refers to a piece, a note for Phase 4's face names (S147). The snap test's lower tangent assert holds with or without the fix and stays as a guard, not as the proof (S149, note 5). A hands-on step that passes does not prove the fill right: decision 170 came from reading the views.

---

## A24. Each connected piece solved and diagnosed on its own: the split, the probes' own budget, the unanchored piece (decision 104)

**Problem.** A large DXF arrives as fixed lines and arcs joined end to end (X3), and `solve_sketch` loaded the whole sketch into one backend: the spike measured 2,000 segments in 500 free slots at 52.7 s, 8,000 segments in 2,000 fixed slots at 16.6 s, and one slot unfixed among 400 fixed segments at 132.4 ms with the probe out of its budget and all 400 coloured free (S115). Decision 104 (Dwayne, 2026-10-29) asked for imported geometry to be diagnosed per connected piece, measured by a spike before any limit.

**Why it is tricky.** The diagnosis grows about cubically with a system's equations (A3), so pieces that share no equation are each cheap, but the merged report must say what one backend says: the dof is the pieces' sum, the conflicts and redundancies their union, the constrained flags only when every piece solved (`_merge`, `jjcad/core/sketch/solve.py:213-223`). One exception the tests found: PlaneGCS counts an over-determined system below zero (equations minus parameters), while one system with free parameters elsewhere nets it, so a conflict beside a free line reads dof 2 where one backend read 3 (S115). The probe's 50 ms budget (A4) is wall-clock, so a budget shared across the pieces was spent by the earlier pieces' loads and solves. And the spike found two costs the split did not touch: holding a constant looked its points up by prefix among every point (1.0 s of 1.06 s at 2,000 fixed segments), and a piece nothing anchors (no Fix, constant, pin, origin or axis reference, offset or pattern) is free everywhere under a translation, yet its probe ran past its budget to say so (256 ms at 400 free segments).

**What was tried.** The spike `tools/spikes/sketch_import_pieces.py` (2026-10-31, this PC) timed 400, 2,000 and 8,000 segments whole and per piece, and solved 191 solver cases and sketches both ways: 0 differ (S115). `2b10e74` (X1, run 463 green) built the split, the reference index and `_anchored`, each seen failing against a stub: `_split` returning one piece (9 failed), `_anchored` returning True (5 failed), the old prefix search (2 failed: 1,181.9 ms against 511, 18,501.4 ms against 4,750). The review (one round, 0 blocker, 2 major, S116) found the shared budget counting the pieces' loads and solves (a line from the origin after 500 fixed slots went unprobed and read free) and the offset link's map untested; both fixed in `4b1b733`, each new test seen failing first (`probe_complete` False; 4.0 against 6.0 with the map emptied). Run 464 on `4b1b733` went red on solver case 174's probe, a slow runner and not this code (B33, S117). Decision 168's commit `9394475` made the `probe_complete` asserts judge the faster of two solves (`faster_of_two`, `tests/unit/sketch/test_pieces.py:29-39`).

**Proven solution.** The split, one union-find pass, `jjcad/core/sketch/solve.py:115-146`:

```python
def _split(sketch: Sketch) -> list[_Piece]:
    """The pieces with the constraints and dimensions each holds, in one pass over each (a pass per piece took
    0.7 s at 500 pieces in X1's spike). A constraint naming no entity of the sketch goes with the first piece,
    where the backend refuses it as it did before the split."""
    parent = {e: e for e in sketch.entities}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    items = [*sketch.constraints.values(), *sketch.dimensions.values()]
    owners = [[e for e in _owners(sketch, item.refs) if e in parent] for item in items]
    for named in owners:
        for other in named[1:]:
            a, b = find(named[0]), find(other)
            if a != b:
                parent[b] = a
    out: dict[str, _Piece] = {}
    for e in sketch.entities:
        out.setdefault(find(e), _Piece([], [], [])).entities.append(e)
    if not out:
        return []
    first = next(iter(out.values()))
    for item, named in zip(items, owners):
        piece = out[find(named[0])] if named else first
        if isinstance(item, Constraint):
            piece.constraints.append(item)
        else:
            piece.dimensions.append(item)
    return list(out.values())
```

`_owners` (`solve.py:94-106`) maps a reference to its entity, so the origin and the axes join nothing (each backend makes its own fixed copy), an offset distance joins its link's curves, and a driven dimension joins what it names though it adds no equation. The pieces' loop, `solve.py:281-289`, each piece on its own backend, the probes given what is left of 50 ms after their own time:

```python
    solved: list[tuple[_Piece, SketchSolverBackend]] = []
    results: list[SolveResult] = []
    for piece in _split(sketch):
        backend = _load(create_backend(), sketch, *piece)
        # one probe budget for the whole sketch, spent by the probes alone: the pieces' loads and solves before
        # a piece never count against it (X1's review, finding 1: a line after 500 fixed slots went unprobed)
        spent = sum(r.probe_seconds for r in results)
        results.append(backend.solve(probe=probe, probe_budget_s=max(0.0, DEFAULT_PROBE_BUDGET_S - spent)))
        solved.append((piece, backend))
```

`_anchored`, `jjcad/solver/planegcs_backend.py:1828-1838`, lets the probe report an unanchored piece free without searching:

```python
    def _anchored(self) -> bool:
        """Whether anything can hold this system in place: a Fix, a constant, a pinned or held parameter, a reference
        to the origin or an axis, or an offset link or a pattern (kept here to be safe). Without one every equation
        is unchanged by a translation, so every point moves with it and no entity is determined: the probe has
        nothing to find (chunk 6 item X1's spike: a free imported piece's probe ran past its budget to say so)."""
        solver = self._sketch.solver
        for _cid, type_, refs, _value, _driving in self._constraints:
            if type_ in ("fix", "offset", "pattern") or any(ref == ORIGIN or ref in AXES for ref in refs):
                return True
        params = [p for ps in (*self._params.values(), *self._point_params.values(), *self._handle_params.values()) for p in ps]
        return any(solver.is_param_fixed(p) for p in params)
```

`_refs_by_entity` (`planegcs_backend.py:86-88`, filled at `:131` and `:262`) gives `_hold_entity` and `hold_entity` an entity's point and handle references without a search (`:1643`, `:1794`). The value-only path (A7) keeps one backend (`solve.py:270-280`): no diagnosis runs there.

**Proof.** `tests/unit/sketch/test_pieces.py:140` (the pieces: a constraint or a dimension joins, the origin and an axis join none), `:158` (free, one unfixed, a conflict and a redundancy against one backend's report; the conflict's dof 2 against 3), `:202` (an offset link's distance read from its own piece's backend), `:220` (a piece after a large import gets the whole probe budget), `:237` (twelve timed imports of 400, 2,000 and 8,000 segments, the limit three times the spike's figure on this PC and four times that on the runner, each figure appended to `test-output/sketch_solve.txt`), `:255` (one free outline of 400 segments still costs its diagnosis, within 1.5 s), `:272` (500 free slots free everywhere, the probe complete); runs 463 and 465 green; the full gate 1898 passed at `4b1b733` (X1's pass, `docs/progress/log.md`, 2026-10-31).

**Pitfalls.** One large free piece still costs its diagnosis (0.47 s at 400 segments, 47 s at 2,000): the split cannot help it, an open known issue (`STATUS.md`, "One large free piece still costs its diagnosis") for Phase 2.5 beside the large-pattern cost (A22). One fixed outline of 8,000 segments still takes 1.6 s, 1.2 s of it PlaneGCS clearing each constant's Fix and joint equations one tag at a time; realising those equations late would reorder the system the diagnosis names its members from (A3), so it was not done (S115). A failed sketch's dof is the pieces' sum and can read negative in the Browser's tooltip, the only place it shows (S116, note 5). The probes' budget is their own time (`spent`), never the clock since the first piece. A constraint naming no entity of the sketch goes with the first piece, where the backend refuses it as before. A backend costs about 0.24 ms, so 8,000 free segments in 2,000 pieces take 0.6 s (S116, note 3). Whether the split lifts departure 43's pattern cap is a Phase 2.5 item (decision 104).

## A25. A spline whose two ends are joined: OCCT gives the closed edge one vertex, named once with a second name, and its loop piece needs its two parameters (F17)

**Problem.** A spline or control-point curve whose two ends are one place made the sketch refuse every later change: the regeneration raised "Sub-shape already named" and the commit safety net refused the commit. JJ CAD's own Export DXF (R2010) of a closed control-point spline, inserted again, reached it (S154).

**Why it is tricky.** OCCT's `BRepBuilderAPI_MakeEdge` gives a curve whose two ends are one place a closed edge with one vertex for both, and `build_result` named that vertex twice (`NameMap.assign`). Behind it stood a second fault: the region split's loop piece of such a curve, `BRepBuilderAPI_MakeEdge(curve, v, v)`, is refused by OCCT when the curve has no period ("line through identic points": both ends found at the first parameter). The plain form must still come first, because an ellipse's loop piece needs it (S154). The ways in were few and odd: a model-level Coincident, both ends joined to one third point, and Insert DXF of a closed control-point spline, which arrives as one curve whose first and last poles are one place (S154; S155 corrects "not the Coincident tool"). Fusion's side is Autodesk's `SketchFittedSpline.isClosed` page: merged end points leave an open spline physically closed, not periodic (reference 5.8; what it leaves open is Confirm row U109).

**What was tried.** Throwaway spikes measured OCCT before any assert (2026-11-12, S154). `c50c56b` (run 770 green) built the second name, the edge's two parameters and `find_loops` counting the curve a loop of one, and fixed three faults the same spikes found on the joined spline, each at its cause: a drag of the joint did nothing, Trim lost the joint (`_point_map` found the last fit point by position), and Offset to the inside was refused (the one piece's offset crosses itself at the joint, which a curve intersected with itself does not report: `_self_crossings`, `jjcad/core/sketch/offset.py:477`). The review `f9d0777` (run 771 green; 0 blockers, 2 majors, S155): the Coincident tool takes a curve's own two ends only at four poles or more (three joined are a line run out and back with no profile), and Offset's copy of a joined spline is joined at its own corner.

**Proven solution.** The shared vertex is named once by the start's role and the end's name is a second name for it, `jjcad/core/sketch/profiles.py:463-468`:

```python
            if first.IsSame(last):
                # The curve's two ends are one place (a spline whose ends are joined to each other, F17): OCCT gives
                # the closed edge one vertex for both, so it is named once and the end's name resolves to it too.
                result.names.assign(first, f"V:{name}:{entity.id}.{start_role}")
                result.names.alias(first, f"V:{name}:{entity.id}.{end_role}")
                continue
```

`NameMap.alias` (`jjcad/core/naming.py:83-94`): both names resolve through `shape_of` and `in`, while `id_of` and `ids` keep giving the first. The profile's edge is given its two parameters when the plain form is not done, `profiles.py:379-384`:

```python
                maker = BRepBuilderAPI_MakeEdge(curve, v0, v0)
                if not maker.IsDone():
                    # An open curve whose ends meet (F17): with no period OCCT finds both ends at the first parameter
                    # and refuses ("line through identic points", measured 2026-11-12), so the ends are given.
                    maker = BRepBuilderAPI_MakeEdge(curve, v0, v0, curve.FirstParameter(), curve.LastParameter())
                return maker.Edge()
```

**Proof.** `tests/unit/sketch/test_spline_joined_ends.py:56` (rebuilds as a closed profile of one curve with both end names), `:73` (a second name only for a named sub-shape, never twice), `:96` (a closed spline written to DXF and inserted again rebuilds), `:158` (the joint's drag), `:174` (Trim keeps the joint), `:196` (Offset round the joint), `:213` and `:227` (the review's cases); `tests/ui/sketch/test_chunk6b_spline_joined_ends.py:50`; p2c6b step 34; each seen failing against a stub of its part (S154).

**Pitfalls.** Read `IsDone()` before `Edge()` on a `MakeEdge` for a closed piece, and keep the plain form first (an ellipse's loop needs it, S154). A reference to either end resolves, but a reverse lookup gives the start's name only: only `profiles.py` reads a sketch result's names today (S155). Where the joint lands is the solve's: the Coincident moves the second pick onto the first, which a spline's fit point does not follow exactly (S154). Close Spline on such a spline is a separate step (F25, S180).

## A26. A closed spline turned sharply at its seam: OCCT's periodic interpolation estimates one tangent, so the seam's tangent is solved and given to it (N12)

**Problem.** A closed spline through four points turned sharply at its last fit point (chunk 4's review finding (c), `STATUS.md`, "Open known issues"). Measured through p2c4's four points: a radius of 0.04 mm at the last fit point, the curve all but stopping there (speed 0.075), the curvature jumping at the seam; four corners of a rectangle drew a lopsided curve (S53).

**Why it is tricky.** It is not what a periodic curve through those points does. `Geom2dAPI_Interpolate` estimates the tangent at the first point from its neighbours and leaves the rest of the curve to pay. The cubic that closes on itself with equal second derivatives at every fit point has a radius of 0.84 mm there and draws the rectangle evenly (S53). N + 1 poles and one tangent have one solution, and the smooth curve lies among them (S54): given the right tangent, OCCT returns that curve in the form it always had (one more pole than fit points, a double knot at the seam, 2N + 2 degrees of freedom, the same chord-length parameters), so the solver, the saved form and the schema do not change. The trap in the fix: three points in a line, a retraced A B C B and a last point on the first gave `Load` a zero or a NaN tangent, and OCCT's `Standard_ConstructionError` is no `ValueError`, so no caller caught it, on a preview's paint as well (S54, major 1).

**What was tried.** `4d41b25` (run 619 green) solved for the seam's tangent; centripetal and uniform parameters were drawn beside it and read much the same, so the parameters stay chord-length (S53). The review `839df25` (run 620 green; 0 blockers, 4 majors, S54) fixed the degenerate inputs. `b7fd7b8` promoted the 162 hands-on views the session's changes moved.

**Proven solution.** The seam's first derivative from the closed cubic's own equations, `jjcad/core/sketch/splines.py:51-58` (`steps` are the chord lengths and `slopes` the chords' directions, `:47-48`):

```python
    for i in range(n):  # second derivatives equal at every fit point, the seam among them
        system[i, i - 1] += steps[i - 1]
        system[i, i] += 2.0 * (steps[i - 1] + steps[i])
        system[i, (i + 1) % n] += steps[i]
        rhs[i] = 6.0 * (slopes[i] - slopes[i - 1])
    second = np.linalg.solve(system, rhs)
    tangent = slopes[0] - steps[0] * (2.0 * second[0] + second[1]) / 6.0
    return (float(tangent[0]), float(tangent[1]))
```

It is given to OCCT unscaled, at the first point alone, `splines.py:84-93`:

```python
    seam = periodic_tangent(list(points)) if closed and len(points) >= 3 else None
    if seam is not None and math.hypot(*seam) > 1e-6:  # points in a line or retraced stop dead at the seam: Load refuses that, OCCT's own estimate stands
        vecs = TColgp_Array1OfVec2d(1, len(points))
        flags = TColStd_HArray1OfBoolean(1, len(points))
        for i in range(1, len(points) + 1):
            vecs.SetValue(i, gp_Vec2d(1.0, 0.0))
            flags.SetValue(i, False)
        vecs.SetValue(1, gp_Vec2d(*seam))
        flags.SetValue(1, True)
        interp.Load(vecs, flags, False)  # not scaled: this is the derivative itself
```

**Proof.** `tests/unit/sketch/test_closed_spline.py:37` (smooth at its seam, through every fit point), `:49` (p2c4's four points), `:58` (the rectangle's corners), `:66` (the form kept), `:76` (points whose smooth curve stops at the seam still close), `:84` (a last point on the first refused in the words of any two together); five of the review's tests seen failing on the code before its fix (S54).

**Pitfalls.** `Load`'s last argument is False: the tangent is the derivative itself, where an open spline's end tangents are scaled to the chord (`splines.py:94-104`). A tangent under 1e-6 is left to OCCT's own estimate, as before N12. A saved closed spline keeps its poles until an edit interpolates it again. Those four points still cross once, as their order asks. No Autodesk page was read on the curve: Confirm row U91. Decision 291 makes the fit point spline degree 5 in Phase 3 chunk 1's first item; this entry describes the cubic, and A8 the form the solver holds.

## A27. A saved field that gains allowed values needs a schema bump, even with nothing to migrate (N26, schema 10)

**Problem.** N26 let a design's unit be cm, m or ft as well as mm or in, and saved `display_unit` under file schema 9. A schema 9 reader fails on such a file by the unit's name, not by the schema number (S137, the review's blocker).

**Why it is tricky.** Nothing in an old file changes, so the change looks additive, and S135 argued "no file-format bump". That was wrong against architecture rule 6 and its own precedent, `migrate_v8_to_v9` (S137). The schema number is what gives an older build its plain refusal, "newer than this build supports"; a new value under the old number reaches the older reader's own parsing instead. The second trap is the order of work: the old-schema sample must be written by the code as it stands before the number moves, or no test can open a true version 9 file (A15).

**What was tried.** `b285054` and `46e682d` built the units and saved them under schema 9. The review of `9acf518..46e682d` raised the blocker; `16461dd` (run 752 green) fixed it, a failing test first: `tests/data/units_v9.jjcad` written by `tests/data/make_units_v9.py` at `46e682d`, before the bump, then `SCHEMA_VERSION` 10 and the pass-through migration (S137).

**Proven solution.** `jjcad/core/fileformat.py:43` reads `SCHEMA_VERSION = 10`, and the migration changes nothing, `fileformat.py:207-216`:

```python
def migrate_v9_to_v10(manifest: dict[str, Any], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Schema 10 (chunk 6b item N26, backlog P33): a design's ``display_unit`` may be ``cm``, ``m`` or ``ft``,
    Fusion's other unit types, where it was ``mm`` or ``in``. An older reader would fail on the unit's name rather
    than by its schema number, which is why the version moves (rule 6); a version 9 file is in millimetres or inches
    (or, saved by this branch's build between b285054 and the bump, already in one of the three, which reads the
    same), so nothing in it changes."""
    return manifest, history


MIGRATIONS[9] = migrate_v9_to_v10
```

**Proof.** `tests/unit/test_migrations.py:417` (`test_v9_units_sample_opens_through_the_migration_unchanged`: the sample's unit, parameters and dimension as written), `:434` (`test_a_design_in_one_of_the_new_units_saves_at_schema_10_and_reopens_in_it`, for cm, m and ft, with the older reader's refusal "newer than this build supports" shown by `migrate` run with `SCHEMA_VERSION` at 9, `:451-456`), `:459` (`test_v9_to_v10_changes_nothing`); run 752.

**Pitfalls.** Before calling a change to the saved form additive, ask whether a file saved after it could hold a value the previous reader does not know: a unit's name, a type name, an enum's new member. If so: the sample first, tests that fail on the number and on the missing migration, then the bump. S135's case for no bump did not stand: rule 6 holds for every schema change (S137). Files saved by this branch's build between `b285054` and the bump say schema 9 and may hold a new unit; they read the same (the docstring above). A sample of a schema older than the checkout needs the editable finder removed (A15).
