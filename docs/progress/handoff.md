# Hand-off note: build session PL1 (chunk 6b's first session: N1, F1, N2), 2026-11-04

The last session's state in ten lines or fewer, written at its hand-off and read by `tools/make_prompt.py` for the next prompt's open points (chunk 6 item M-C). Earlier hand-offs are in STATUS.md's hand-off tables and the chunk archives.

## State

- Branch `phase-2-chunk-6b` from `main` at `38729a1`; decisions 1 to 200, S1 to S13 and M1 of `docs/status/phase-2-chunk-6b-decisions.md` in force. No merge: the chunk's close-out session merges.
- N1 passed: `python tools/handson_check.py --all` twice by real input, 560 screenshots read, none a FAIL; the second run 553 views PASS, 0 FAIL, 0 NEW-VIEW; 296 goldens promoted, the causes in S6.
- F1 passed: an app fault N1's reading found, a new dimension's expression read `40.0`.
- N2 passed: PySide6 `==6.12.0`; `tools/gate_reach.py`; quick's base is the last push. A green `gate.py full` writes the record `.gate/reach.json`.
- Hand-off gate: `python tools/gate.py full`, in the report. Run 555 red, fixed by `fbec10c`.

## Items left

- N3, N7 and N8, the rest of PL1's list, first; then decision 199's session 2 (N4, N5, N6, N9, N10), `tools/make_prompt.py` taking them in file order. F1 took PL1's fifth place (S7).

## Open points for Dwayne

- N7's one unsettled Fusion behaviour: no Autodesk source says how a bare number reads in a user parameter whose unit differs from the document's (searched 2026-11-04; the help's "Create or edit parameters" and "Understanding Units in Fusion" do not). By the charter's rule it is a Confirm row built to the least mechanism: the parameter's own unit, which also settles S150 for N8. For the research assistant if a source exists.
- N8's Autodesk words, found for the S-entry (`help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/BasicConcepts_UM.htm` and `Units_UM.htm`; the `Parameter_value.htm` page answers 404): "Real values are always interpreted as Fusion's database units; lengths are always centimeters and angles are always radians."; "The real value is assumed to be in database units for whatever unit type is associated with the parameter."; "This will override the existing expression and Fusion will create the equivalent expression to display in the dialog."
- N3's two causes, found by reading: BC1's three false FAILs are the word "red" in the verifier's own row, "a hand-off or a red run's fix", read back as a claim; AP1's is a 12-digit tree id after the word `record`. This report leaves the table out and writes no such id for that reason.
- A later method item: reading a module constant name by name would take the cut from 6.1 to about 3.9 minutes a code commit (S11). Not a stop-list point.
- `p2c5.step_13_distance_d`: with `d` in Offset position the preview stays at the cursor's distance, a large circle; it matches its golden (S8). Worth a look with the status-bar family at N5.

## Minors decided

- N1 round 2's seven notes, F1's notes and N2's notes: taken or answered in S9, S10 and S13, one line each in the report.

## Method changes

- M1: quick's base is the branch's last push and its list is cut by the record of what each test file ran; `gate.py keep_printing` (S12).
