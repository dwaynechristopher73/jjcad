# What the core asserts today, and a proposal (Phase 2.5 item E20 (d))

**Who this is for:** the planner chat and Dwayne. **Read this when:** deciding whether the core should check more of what it believes about itself. Written by build session PP20, 2026-11-19, on `phase-2-5`. Nothing was added to `jjcad/core`, `jjcad/kernel` or `jjcad/solver` for this count (the item's rule); the proposal is a proposal.

## The count

`python tools/assert_count.py` (read from the source with `ast`; `--files` gives one row for each file; `tests/unit/test_assert_count.py` holds the tool to a made file):

```
                                   files   lines  assert  raise re-raise  finite  shape  functions  with no check
jjcad/core                            62   22791       3    367       18       5      1       1504           1244
jjcad/kernel                          10    1065       0     24        2       1      2         53             41
jjcad/solver                           3    2224       0     33        0       0      0        143            116
all                                   75   26080       3    424       20       6      3       1700           1401
```

The columns: `assert` statements; `raise` statements (a bare re-raise apart); calls of `math.isfinite`, `isnan` and `isinf`; calls of OCCT's `BRepCheck_Analyzer`; functions and methods, and how many hold none of these.

## What the figures say

- **The core refuses; it does not assert.** 424 `raise` sites say no to what a caller or a file hands in. Three `assert` statements in 26,080 lines check what the code itself believes: two in `core/commands.py`, one in `core/preferences.py`. An invariant that breaks inside the core (an id named twice, a counter behind an id, a constraint naming what is gone) is found only when something downstream fails on it, or by a test that happens to look.
- **Numbers are checked at the doors, not inside.** Six finite checks: the schema validator (every typed command's numbers, `core/schema.py`), the expression evaluator (two), the grid, the text kernel and, from this item, the importers' one door (`ImportedDrawing.add`). A design file's numbers are not checked on load, and `Sketch`'s own methods (`add_line` and the rest) take any float.
- **Shapes are checked in one place**, as architecture rule 5 wants: `kernel/validate.py`, with the sketch profiles and the text kernel calling OCCT's check for their own faces.
- **The checks that exist are in the tests.** The editor's property test (`tests/unit/sketch/test_sketch_properties.py`) and this item's property over the create operations hold the sketch to its invariants after every step; the replay-parity fixture and the working-copy guard do the same for the window. They are the invariants written down, but outside the code they describe, and only where a test walks.

## The proposal (for the planner chat; three options, the recommendation first)

1. **One invariant check for each model object, called at the seams (recommended).** `Sketch.check()` and `Document.check()` return what is wrong in plain words (every reference names something; every id is under its counter; every number is finite; a constraint's and a dimension's arity; a body for every feature that makes one). Called (a) by `fileformat.load` after the migrations, where a failure is a coded refusal of the file, the first check a design file's contents get; (b) at the end of every commit, undo and redo when `JJCAD_CHECKS=1` (set by the test suite and the hands-on runs, off for the user until its cost is measured); (c) by the property tests in place of their own copies, so the tests and the code hold one list. The tests' `dangling` and the property's checks are the first draft of both functions. Cost: one item of E6b's size; its timing measured on the 400-segment chain before (b) is ever switched on for the user.
2. **Asserts at five internal seams only.** The undo stack's depth, the journal's `seq`, the name map's uniqueness, the solver's parameter index and the region split's half-edge pairing each get `assert` lines where the belief is used. Cheap, and it stops a wrong state where it starts; it checks nothing a file brings in, and Python's asserts are silent about what they cover.
3. **Leave it to the tests.** The property and deep steps keep finding what breaks (three sketcher faults in E5f's, the importers' in this item's). No cost; a broken invariant in the user's session still shows as a later, unrelated failure.

Whichever is taken, the count above is the baseline: `tools/assert_count.py` gives the figure again after it.
