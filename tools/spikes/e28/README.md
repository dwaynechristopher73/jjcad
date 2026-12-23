# Item E28's measuring scripts

Kept because S352, S353, S354 and S357 quote their figures (decision 617 (d)). Each is run by hand from the repo root with the
`.venv`'s python, under `tools/time_limit.py`; none is a test. They were written against the code of their day
(`.gate/` paths, a plugin loaded with `PYTHONPATH`), and are the record of how a figure was got, not tools kept working.

| Script | Session | What it measured |
|---|---|---|
| `stages.py`, `shapes.py`, `same.py`, `transfer.py`, `sampler.py` | PP75 | the insert's stages; the four drawings that showed the square steps; the two splits compared over 12,000 drawings; a build carried between processes; the window's stack sampled |
| `regen.py`, `carry_check.py` | PP76 | a design's regeneration with a large insert in it; a carried build against the one made here |
| `no_worker.py`, `gc_force.py`, `force_cases.py` | PP77 | the crash of S353 (6): one collection forced on the reading thread and on the window's |
| `worker_stages.py`, `solve_mem.py`, `mem.py`, `peaks.py` | PP77 | the worker's stages, their time and memory; what the solve keeps; what a build weighs in the app |
| `paths_window.py`, `stalls.py` | PP77 | the open sketch's insert and File > Open in the real window, the event loop's waits and where each thread stood in them |
| `pairs.py` | PP77 | decision 635 (b)'s search: every sketch command asked two far numbers at once |
| `same.py ... mixed`, `same.out` | PP79 | the two splits compared once more on the final code: PP75's 12,000 drawings, and 6,000 with splines, ellipses and a text's outlines at three sizes; the output kept |
| `handover.py` | PP79 | what giving a large open sketch to the worker cost the window's thread in one piece, and costs in parts |
| `rational.py` | PP79 | a DXF of rational splines by its size on the disk, read here and by the dialog's worker, beside as many arcs |
| `large_into_large.py`, `run_window.py` | PP79 | a large text into a sketch that holds one, the window's waits; the app's memory after an insert and after File > New |
