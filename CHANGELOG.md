# Changelog

What changed in JJ CAD that a user or a later session would want to know about without reading `git log`. Phase 14's installers carry the released sections; until then everything is under "Unreleased". Decision 236 (step 8) gives every pin move one line here and a note in the KB (`docs/kb/licences.md`, the moved pin's row).

## Unreleased

### Dependencies

- 2026-11-09: Pillow 12.3.0 to 13.0.0 (chunk 6b item UP1, decision 259). Pillow reads and compares the screenshots of the hands-on scripts and the tests; it is in the `dev` and `handson` extras only, never in the app. OSV listed 59 advisories against 12.3.0 and none against 13.0.0. No API JJ CAD calls changed in 13.0.0's release notes. Licence unchanged (MIT-CMU). Rollback: the local tag `pin/pillow-12.3.0` on `c25e0c7`.
