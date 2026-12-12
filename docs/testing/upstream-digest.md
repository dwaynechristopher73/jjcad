# The weekly upstream digest

The note for `.github/workflows/upstream-digest.yml` (decisions 235 and 245, chunk 6b item M-I).

## What it does

Every Monday at 06:17 UTC, and on a manual dispatch, a job on `ubuntu-latest` runs `python tools/upstream_digest.py --post` (about a minute, the standard library only). It reads:

- **every exact pin in `pyproject.toml`** from PyPI's JSON: the latest version, whether that version has a `cp312 win_amd64` wheel (or an abi3, any-Python-3 or pure Python one), the licence field and `requires-python` at the pinned and the latest version, and OSV's published advisories against the pinned version;
- **the watched projects** in `tools/upstream_watch.toml`, by group (kernel, UI, sketch and 2D, nesting, CAM and mesh, AI and install, references): PyPI's latest version, its licence, its requires-python and its Windows wheel, and GitHub's latest release, else its latest tag. Each is compared with the values the watch list records for that project. A difference stays bold until a build session reads it and records the new value (decision 236, step 1; a licence change goes to Dwayne);
- **the lessons** (decision 245) from four public repositories through GitHub's API with the workflow's own token: SolidCraft's issues labelled `area:kernel` or `kernel-perf` and titled FILLET, CHAMFER, SHELL, DRAFT, THREAD or STEP, its PRs naming solidcore, the commits touching each repository's known-failing and patch files, and the releases of all four, for the last eight days. Each item is one line with the challenge-ladder parts that cover its failure class; a class with none is listed as a proposed new part for the planner chat. SolidCraft's Discord is not read.
- **the lessons' first sources** (decision 308, added 2026-11-15): Open CASCADE's own issue tracker (`Open-Cascade-SAS/OCCT`: its issues labelled `2. Bug` and one of `1. Modeling`, `1. Shape Healing` or `1. Data Exchange`, or labelled `2. Bug` with Boolean, fillet, chamfer, offset, shell, healing or STEP as a word of the title) and the binding JJ CAD installs (`CadQuery/OCP`: its issues labelled `bug` or `OCCT8`), read before the four above. SolidCraft and solidcore stay watched for information only: their issues are leads, never evidence. A project read from its tags is named at the highest plain version of its recorded tag's kind, so a beta of the recorded release, or a tag of another kind, is not named as newer.

It writes one GitHub issue, titled "Upstream digest", keeping its body current: its own open one (by its number when `DIGEST_ISSUE` gives it, else the open one with that title written by `github-actions[bot]`) is edited, or one is opened; a stranger's issue of the same title is never touched (item M-R31). Every GitHub link goes through `redirect.github.com`, so the issue leaves no backlink upstream, and an upstream title, subject, name, version or licence that Markdown or GitHub would read (an @ mention, a #reference, a link, emphasis) is printed as a code span. **Bold** marks what changed. A source that cannot be read is said in its row and the run goes on.

## What it never does

- It never commits, pushes or opens a branch or a PR, and there is no Dependabot. A bot commit would start a tests run and move the chunk branch under a live session. A pin moves only through a build item under decision 236's eight steps ("Moving a pin", below).
- Its permissions are `issues: write` and `contents: read`. The read was set while the repository was private, so the job could check out its own files (S102); the repository is public since 2026-12-07.
- Its runs are never a sha's run. `tools/run_count.py`, `tools/make_prompt.py`, `tools/verify_report.py`, `tools/lint_prompt.py`, `tools/items.py` and the push gate read the `tests` workflow's runs alone: run lists with `--workflow tests.yml`, and a run named by id must be a `tests` run.

## Running and reading it

- GitHub runs a scheduled or dispatched workflow from the default branch only, so the digest's first run follows chunk 6b's merge into `main`. After that: `gh workflow run upstream-digest.yml`, then the issue.
- On the PC, to see a digest without writing the issue: `python tools/upstream_digest.py`. Set `GITHUB_TOKEN` (for example from `gh auth token`) first, or GitHub's unauthenticated limit of 60 calls an hour may cut the lessons short.
- The weekly read and the monthly reference read follow decision 236's cadence (below). The monthly read copies the lessons rows worth keeping into `docs/kb/kernel-lessons.md` in a build session's docs commit.

## Moving a pin (decisions 235, 236 and 245; moved here from CLAUDE.md)

A pin moves only through a build item, in eight steps:

1. The digest names it.
2. The licence is re-checked against the project's LICENSE file and PyPI's field at the exact version and recorded in `docs/kb/licences.md` (an aggregator's label is an alert only).
3. A `cp312 win_amd64` wheel installs clean in a fresh venv on the Windows runner.
4. The move is its own build item on the chunk branch, the previous pin tagged for rollback.
5. A compat module for a risky library (`ocp_compat` planned; `qt_compat`, `gcs_compat`, `clip_compat` only when a move needs one).
6. Tests in tiers: unit, pytest-qt, decision 229's benchmark set for a kernel library, the hands-on smoke run.
7. Rollback by the previous pin's tag (Velopack keeps the previous release from Phase 14).
8. A changelog line and a KB note.

Cadence: weekly, the digest read and patch updates of low-risk libraries (ezdxf, numpy patch, mcp patch) after a green run; monthly, minor UI and 2D updates through the full gate and a reference read (SolidCraft, solidcore, usd-brep, FreeCAD); per phase, kernel and Qt majors, decision 233's six re-run, the charter's SolidCraft re-survey at a named commit. What never moves without Dwayne's decision is in CLAUDE.md, "Upgrades".
