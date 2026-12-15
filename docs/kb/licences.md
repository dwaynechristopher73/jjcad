# Licences of the pinned libraries

**Who this is for:** Dwayne, the planner chat and every build session that moves a pin.
**Read this when:** an upgrade is planned (decision 236, step 2), or a licence question comes up (the licensing firewall, decision 196; invariant 3).

Back to [INDEX.md](INDEX.md). Written by chunk 6b item M-I on 2026-11-09 from PyPI's JSON at each pin's exact version (the `pyproject.toml` pins, read by `tools/upstream_digest.py`) and, for the runtime and hands-on pins, the project's own LICENSE file at that version's tag or sdist (read by a read-only subagent, decision 142). An aggregator's label (libraries.io, GitHub's detection) is an alert only, never the record (decision 236). A licence change, and any disagreement below, goes to Dwayne (decision 236's never-without-Dwayne list); a pin move updates its row in the same build item and adds its line to the root `CHANGELOG.md` (decision 236's step 8; S103 of chunk 6b).

## The pins

The rows item E16 added (marked "Pinned by item E16") were read from the installed wheel's own metadata (PyPI's field at the version) and the licence file the wheel carries in its `.dist-info`, not from a source tag.

### Runtime (`dependencies`)

| Package | Version | PyPI's field at the version | The LICENSE file at the version | Note |
|---|---|---|---|---|
| cadquery-ocp | 7.8.1.1.post1 | not stated | Apache-2.0 (OCP tag `7.8.1.1`; no `.post1` tag, no sdist) | PyPI states none at this version (8.0.1.1.0 states Apache-2.0). The wheel bundles 46 OCCT `TK*.dll` files but ships no OCCT licence text (LGPL-2.1 with the Open CASCADE exception): for the planner chat. |
| PySide6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Qt-Commercial OR LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only in the source headers (`LICENSES/` at mirror tag `v6.12.0`) | The installed pyside6, pyside6_essentials and shiboken6 wheels ship only `LicenseRef-Qt-Commercial.txt`, no LGPL-3.0 text: for the planner chat (kept dynamically linked, decision 196). |
| planegcs | 0.9.6 | LGPL-2.1-or-later | LGPL-2.1-or-later: a short LGPL-2.1 header naming FreeCAD's code (tag `v0.9.6`; the sdist's copy identical) | libraries.io labels it SSPL-1.0, a known metadata error (decision 236): nothing in the sdist says SSPL or Server Side Public; GitHub's detection reads NOASSERTION because the file is a header, not the full text. |
| pyclipr | 0.1.8 | Boost Software License - Version 1.0 - August 17th, 2003 | BSL-1.0 (tag `v0.1.8`; the bundled Clipper2 file the same) | PyPI's field holds the Boost licence's full text. |
| ezdxf | 1.4.5 | MIT License | MIT (tag `v1.4.5`) | PyPI states it by classifier. |
| numpy | 2.5.4 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | BSD-3-Clause (tag `v2.5.4`); the other terms cover bundled code |  |
| typing-extensions | 4.16.0 | PSF-2.0 | PSF-2.0, the full Python licence stack (tag `4.16.0`) |  |
| pyparsing | 3.3.3 | MIT | MIT (tag `3.3.3`) |  |
| fonttools | 4.67.0 | MIT | MIT (tag `4.67.0`); `LICENSE.external` covers bundled OFL-1.1, BSD-3-Clause, Apache-2.0 and MIT parts |  |
| PySide6_Essentials | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | `LicenseRef-Qt-Commercial.txt`, the commercial terms' file alone | PySide6's own wheel, taken by its LGPL-3.0 arm and kept dynamically linked (decision 196), as PySide6; `tests/unit/test_licensing.py`'s `ALLOWED`. Pinned by item E16. |
| PySide6_Addons | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | `LicenseRef-Qt-Commercial.txt`, the commercial terms' file alone | As PySide6_Essentials, for its modules Qt offers under the LGPL; it also ships modules Qt offers under GPL-3.0 or commercial terms only (Qt Charts, Data Visualization, Graphs, Quick 3D, HTTP Server, Network Authorization, Virtual Keyboard among them, Qt's pages read 2026-12-15), none of which JJ CAD imports: `tests/unit/test_licensing.py` holds every Qt module loaded or named to its `QT_LGPL` list (S348 (4)). |
| PySide6_Pdf | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | `LicenseRef-Qt-Commercial.txt`, the commercial terms' file alone | As PySide6_Essentials. |
| PySide6_WebEngine | 6.12.0.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | `LicenseRef-Qt-Commercial.txt`, the commercial terms' file alone | As PySide6_Essentials. |
| shiboken6 | 6.12.0 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | `LicenseRef-Qt-Commercial.txt`, the commercial terms' file alone | PySide6's binding runtime; as PySide6_Essentials. |
| vtk | 9.3.1 | BSD (classifier) | `LICENSE`: VTK's BSD-3-Clause notice | cadquery-ocp's requirement; found unpinned and pinned by item E16. |
| matplotlib | 3.11.2 | the matplotlib licence for 1.3.0 and later (classifier: Python Software Foundation License); the field also lists the code it bundles, FreeType under FTL OR GPL-2.0-or-later, taken under the FTL (`tests/unit/test_licensing.py`'s `ARMS`); the FTL asks for a credit in the documentation of anything that ships it | `LICENSE`: the matplotlib licence (PSF-based); the DejaVu and STIX fonts' own licences beside it | VTK's. Pinned by item E16. |
| contourpy | 1.4.0 | BSD-3-Clause | `LICENSE`: BSD-3-Clause | Matplotlib's. Pinned by item E16. |
| cycler | 0.12.1 | BSD (classifier) | `LICENSE`: BSD-3-Clause, the matplotlib project | Matplotlib's. Pinned by item E16. |
| kiwisolver | 1.5.1 | BSD (classifier) | `LICENSE`: the Kiwi licensing terms, BSD-3-Clause | Matplotlib's. Pinned by item E16. |
| python-dateutil | 2.9.0.post0 | Dual License (classifiers: BSD, Apache) | `LICENSE`: Apache-2.0 and BSD-3-Clause | Matplotlib's. Pinned by item E16. |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause | `LICENSE`, `LICENSE.APACHE`, `LICENSE.BSD`: either | Matplotlib's and pytest's (pinned in both groups). Pinned by item E16. |


### The hands-on extra (`handson`)

| Package | Version | PyPI's field at the version | The LICENSE file at the version | Note |
|---|---|---|---|---|
| pyautogui | 0.9.54 | BSD | BSD-3-Clause (the sdist; the repository has no tags) | PyPI says BSD, less specific. |
| Pillow | 13.0.0 | MIT-CMU (`License-Expression: MIT-CMU` in the wheel's METADATA) | MIT-CMU (tag `13.0.0`, `293218ad059d`) | Moved from 12.3.0 by chunk 6b item UP1 (decision 259; OSV listed 59 advisories against 12.3.0, none against 13.0.0). The `cp312-cp312-win_amd64` wheel's LICENSE carries the same twelve bundled libraries as 12.3.0's at patch versions (harfbuzz 14.5.0, libjpeg-turbo 3.2.0, tiff 4.7.2, xz 5.8.4), their licences unchanged; libjpeg-turbo's text names libspng for its cjpeg and djpeg programs, which the wheel does not ship. Rollback: the local tag `pin/pillow-12.3.0` (S103). For the next move: 13.0.0 deprecates `Image.getdata()` for removal in 14 (its replacement `get_flattened_data()`), called at `tools/handson/p2c3.py:207` and `:739` and `p2c5.py:291` and `:295` (p2c2's call went when `tick_state` moved to `tools/handson/marks.py`, S168). |
| winrt-runtime | 3.2.1 | MIT | MIT (pywinrt tag `v3.2.1`); the sdist and the wheel ship no licence file |  |
| winrt-Windows.Media.Ocr | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| winrt-Windows.Graphics.Imaging | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| winrt-Windows.Storage.Streams | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| winrt-Windows.Foundation | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| winrt-Windows.Foundation.Collections | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| winrt-Windows.Globalization | 3.2.1 | MIT | not read: the same pywinrt project as winrt-runtime (MIT at tag `v3.2.1`) |  |
| pywinauto | 0.6.9 | BSD 3-clause | BSD-3-Clause (tag `0.6.9`) |  |
| comtypes | 1.4.17 | MIT | MIT (tag `1.4.17`) |  |
| pywin32 | 312 | PSF | no root file at tag `b312`: win32, com and pythonwin BSD-3-Clause; adodbapi LGPL-2.1; MAPIStubLibrary MIT; IDLE the PSF stack; Scintilla its own | **Disagrees**: PyPI's PSF matches the IDLE part only: for the planner chat. |
| six | 1.17.0 | MIT | not read (a dev or test tool, never shipped) |  |
| MouseInfo | 0.1.3 | GPLv3+ | none in the wheel | pyautogui's. GPL: test tooling, run in the hands-on driver's process (`tools/handson`) alone, never in JJ CAD's (decision 304); `tests/unit/test_licensing.py` holds that JJ CAD's process loads neither it nor pyautogui. Pinned by item E16. |
| PyMsgBox | 2.0.1 | `Copyright (c) 2014, Al Sweigart` (classifier: GPLv3+) | `LICENSE.txt`: BSD-3-Clause, Al Sweigart | **Disagrees**: the classifier says GPLv3+, the file BSD-3-Clause: for Dwayne. pyautogui's. Taken as GPLv3+, its classifier: test tooling as MouseInfo (decision 304). Pinned by item E16. |
| PyGetWindow | 0.0.9 | BSD | none in the wheel | pyautogui's. Pinned by item E16. |
| PyRect | 0.2.0 | BSD | `LICENSE.txt`: Al Sweigart's notice | PyGetWindow's. Pinned by item E16. |
| PyScreeze | 1.0.1 | MIT | `LICENSE.txt`: BSD-3-Clause, Al Sweigart | **Disagrees**: PyPI's MIT, the file BSD-3-Clause (both permissive): for Dwayne. pyautogui's. Pinned by item E16. |
| pytweening | 1.2.0 | MIT | `LICENSE.txt`: BSD-3-Clause, Al Sweigart | **Disagrees**: PyPI's MIT, the file BSD-3-Clause (both permissive): for Dwayne. pyautogui's. Pinned by item E16. |
| pyperclip | 1.11.0 | BSD | `LICENSE.txt`: Al Sweigart's notice | MouseInfo's. Pinned by item E16. |


### The dev extra (`dev`)

| Package | Version | PyPI's field at the version | The LICENSE file at the version | Note |
|---|---|---|---|---|
| pytest | 9.2.0 | MIT | not read (a dev or test tool, never shipped) |  |
| pytest-qt | 4.5.0 | MIT | not read (a dev or test tool, never shipped) |  |
| pytest-split | 0.11.0 | MIT (`License: MIT` and the classifier `License :: OSI Approved :: MIT License` in the wheel's METADATA) | MIT (the wheel's `licenses/LICENSE`: the MIT text, "Copyright (c) 2024 Jerry Pussinen") | Added by Phase 2.5 item M-Q on 2026-11-14 (decisions 288 and 289): it deals the hosted ui job's tests out to three shards; a test tool, never shipped, used on the runner only. A pure-Python wheel (`py3-none-any`); it requires `pytest (>=5,<10)` and nothing else. |
| pytest-xdist | 3.8.0 | MIT (`License-Expression: MIT`) | MIT (tag `v3.8.0`: the MIT text, "Copyright (c) 2010 Holger Krekel and contributors.") | Added by Phase 2.5 item M-R25 on 2026-12-11 (decision 549 (b)): it runs the headless tests across workers in the local gates; a test tool, never shipped and never imported by JJ CAD; the hosted runs do not use it. A pure-Python wheel (`py3-none-any`) that installs clean in a fresh Python 3.12 environment with pytest 9.2.0; it requires `execnet>=2.1` and `pytest>=7.0.0`. |
| execnet | 2.1.2 | MIT (`License-Expression: MIT` and the classifier `License :: OSI Approved :: MIT License`) | MIT (tag `v2.1.2`: the MIT permission notice) | What pytest-xdist starts and speaks to its workers with, the one package it brings; a pure-Python wheel (`py3-none-any`) that requires nothing. |
| ruff | 0.17.3 | MIT | not read (a dev or test tool, never shipped) |  |
| import-linter | 2.15 | BSD 2-Clause License | not read (a dev or test tool, never shipped) |  |
| pyright | 1.1.414 | MIT | not read (a dev or test tool, never shipped) |  |
| grimp | 3.18 | BSD 2-Clause License | not read (a dev or test tool, never shipped) |  |
| click | 8.5.0 | BSD-3-Clause | not read (a dev or test tool, never shipped) |  |
| rich | 15.0.0 | MIT | not read (a dev or test tool, never shipped) |  |
| markdown-it-py | 4.2.0 | MIT License | not read (a dev or test tool, never shipped) |  |
| mdurl | 0.1.2 | MIT License | not read (a dev or test tool, never shipped) |  |
| nodeenv | 1.11.0 | BSD | not read (a dev or test tool, never shipped) |  |
| nodejs-wheel-binaries | 24.19.0 | MIT License | not read (a dev or test tool, never shipped) |  |
| pygments | 2.21.0 | BSD-2-Clause | not read (a dev or test tool, never shipped) |  |
| hypothesis | 6.170.14 | MPL-2.0 | not read (a dev or test tool, never shipped) |  |
| mutmut | 2.5.1 | BSD | not read (a dev or test tool, never shipped) |  |
| glob2 | 0.7 | BSD | not read (a dev or test tool, never shipped) |  |
| junit-xml | 1.9 | MIT | not read (a dev or test tool, never shipped) |  |
| parso | 0.8.7 | MIT | not read (a dev or test tool, never shipped) |  |
| pony | 0.7.20 | Apache-2.0 | not read (a dev or test tool, never shipped) |  |
| toml | 0.10.2 | MIT | not read (a dev or test tool, never shipped) |  |
| colorama | 0.4.6 | BSD (classifier) | `LICENSE.txt`: BSD-3-Clause, Jonathan Hartley | pytest's, on Windows. Pinned by item E16. |
| iniconfig | 2.3.1 | MIT | `LICENSE`: MIT | pytest's. Pinned by item E16. |
| pluggy | 1.6.0 | MIT | `LICENSE`: MIT | pytest's and pytest-qt's. Pinned by item E16. |
| sortedcontainers | 2.4.0 | Apache 2.0 | `LICENSE`: Apache-2.0, Grant Jenks | Hypothesis's. Pinned by item E16. |


### The MCP add-on's group (`mcp`, Phase 2.5 item E8, decision 303)

Used only by the MCP add-on's own process (`python -m jjcad.plugins.mcp`). Read on 2026-11-20 from each installed distribution: PyPI's field (`License-Expression`, else `License`) and the licence file the wheel ships at that version, its first words. click 8.5.0, typing-extensions 4.16.0 and pywin32 312 are the versions the dev and handson groups pin, recorded above. Every licence is permissive; none stops the item (decision 303).

| Package | Version | PyPI's field at the version | The LICENSE file at the version | Note |
|---|---|---|---|---|
| mcp | 2.3.0 | MIT | `LICENSE`: MIT, Copyright (c) 2024 Anthropic, PBC | the official MCP SDK |
| mcp-types | 2.3.0 | MIT | `LICENSE`: MIT, Copyright (c) 2024 Anthropic, PBC | the SDK's types |
| annotated-types | 0.8.0 | MIT | `LICENSE`: MIT |  |
| anyio | 4.16.0 | MIT | `LICENSE`: MIT, Copyright (c) 2018 Alex Grönholm |  |
| attrs | 26.1.0 | MIT | `LICENSE`: MIT |  |
| cffi | 2.1.1 | MIT-0 | `LICENSE`: MIT-0 for the whole but files that state otherwise |  |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause | `LICENSE`, `LICENSE.APACHE`, `LICENSE.BSD`: either licence |  |
| h11 | 0.16.0 | MIT | `LICENSE.txt`: MIT |  |
| httpcore2 | 2.16.2 | BSD-3-Clause | `LICENSE.md`: BSD-3-Clause (Pydantic Services Inc., Encode OSS) |  |
| httpx2 | 2.16.2 | BSD-3-Clause | `LICENSE.md`: BSD-3-Clause (Pydantic Services Inc., Encode OSS) |  |
| idna | 3.20 | BSD-3-Clause | `LICENSE.md`: BSD 3-Clause |  |
| jsonschema | 4.26.0 | MIT | `COPYING`: MIT, Copyright (c) 2013 Julian Berman | excluded from the core by decision 188; allowed here by decision 303 |
| jsonschema-specifications | 2025.9.1 | MIT | `COPYING`: MIT |  |
| opentelemetry-api | 1.45.2 | Apache-2.0 | `LICENSE`: Apache License 2.0 |  |
| pycparser | 3.12 | BSD-3-Clause | `LICENSE`: BSD-3-Clause, Eli Bendersky |  |
| pydantic | 2.14.4 | MIT | `LICENSE`: MIT |  |
| pydantic-core | 2.50.5 | MIT | `LICENSE`: MIT |  |
| PyJWT | 2.15.1 | MIT | `LICENSE`: MIT |  |
| python-multipart | 0.0.34 | Apache-2.0 | `LICENSE.txt`: Apache License 2.0 |  |
| referencing | 0.37.0 | MIT | `COPYING`: MIT |  |
| rpds-py | 2026.9.1 | MIT | `LICENSE`: MIT |  |
| sse-starlette | 3.7.0 | BSD-3-Clause | `LICENSE`: BSD-3-Clause |  |
| starlette | 1.10.0 | BSD-3-Clause | `LICENSE.md`: BSD-3-Clause, Encode OSS |  |
| truststore | 0.10.5 | MIT | `LICENSE`: MIT |  |
| typing-inspection | 0.4.5 | MIT | `LICENSE`: MIT |  |
| uvicorn | 0.54.0 | BSD-3-Clause | `LICENSE.md`: BSD-3-Clause, Encode OSS |  |

## Installed, required by no pin (listed, not pinned; item E16, S348)

The local `.venv` holds these, and no pinned package requires them, so a pin would add them to every install, the hosted runs' too: a dependency change (invariant 3). Textual, libcst, coverage and setproctitle are what mutmut 3.x requires (mutmut is pinned at 2.5.1, decision 154), left from a trial of it, with Textual's linkify-it-py, mdit-py-plugins and platformdirs and libcst's PyYAML; pyflakes is required by nothing installed; pip is the installer. The hosted runner's Python holds its own tools beside pip, installed before the project, never part of JJ CAD's install and changing with the runner's image (pipx and what it brings, runs 1365 and 1367): so on a hosted run (`GITHUB_ACTIONS` or `CI` set) `tests/unit/test_licensing.py` reads as installed only JJ CAD's own requirements with its installed extras (`dev`, `mcp`), followed through, and on the PC the whole environment (item E16b, decision 629). A row only listed here records the local `.venv`'s version and is checked for its version on the PC alone: a hosted runner's own copy may differ (run 1367's platformdirs). Each is listed with its licence, read from the installed wheel's own metadata and licence file, so `tests/unit/test_licensing.py` finds every installed distribution pinned or listed; none is GPL or AGPL.

| Package | Version | PyPI's field at the version | The licence file in the wheel | Note |
|---|---|---|---|---|
| textual | 8.2.8 | MIT | `LICENSE`: MIT | mutmut 3.x's. |
| linkify-it-py | 2.2.0 | MIT | `LICENSE`: MIT | Textual's (markdown-it-py's linkify extra). |
| mdit-py-plugins | 0.6.1 | MIT | `LICENSE`: MIT | Textual's. |
| platformdirs | 4.14.0 | MIT | `LICENSE`: MIT | Textual's. |
| libcst | 1.9.0 | MIT | `LICENSE`: MIT, parts derived from the standard library under its licence | mutmut 3.x's. |
| PyYAML | 6.0.3 | MIT | `LICENSE`: MIT | libcst's. |
| coverage | 7.17.0 | Apache-2.0 | `LICENSE.txt`: Apache-2.0, with `NOTICE.txt` | mutmut 3.x's. |
| setproctitle | 1.3.8 | BSD-3-Clause | `LICENSE`: BSD-3-Clause | mutmut 3.x's. |
| pyflakes | 4.0.3 | MIT | `LICENSE`: MIT | Required by nothing installed. |
| pip | 26.2.1 | MIT | `LICENSE.txt`: MIT | The installer; the hosted runs upgrade it at each run, so its version is the local one. |

## Not pinned yet

- smlibpy: `MIT AND Apache-2.0 AND OFL-1.1` on PyPI (decision 241), recorded here at its exact version when Phase 4 item 2 pins it; usd-brep's six-part field only if usd-brep is ever pinned.
