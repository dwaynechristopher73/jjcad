# Licences of the pinned libraries

**Who this is for:** Dwayne, the planner chat and every build session that moves a pin.
**Read this when:** an upgrade is planned (decision 236, step 2), or a licence question comes up (the licensing firewall, decision 196; invariant 3).

Back to [INDEX.md](INDEX.md). Written by chunk 6b item M-I on 2026-11-09 from PyPI's JSON at each pin's exact version (the `pyproject.toml` pins, read by `tools/upstream_digest.py`) and, for the runtime and hands-on pins, the project's own LICENSE file at that version's tag or sdist (read by a read-only subagent, decision 142). An aggregator's label (libraries.io, GitHub's detection) is an alert only, never the record (decision 236). A licence change, and any disagreement below, goes to Dwayne (decision 236's never-without-Dwayne list); a pin move updates its row in the same build item and adds its line to the root `CHANGELOG.md` (decision 236's step 8; S103 of chunk 6b).

## The pins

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

### The dev extra (`dev`)

| Package | Version | PyPI's field at the version | The LICENSE file at the version | Note |
|---|---|---|---|---|
| pytest | 9.2.0 | MIT | not read (a dev or test tool, never shipped) |  |
| pytest-qt | 4.5.0 | MIT | not read (a dev or test tool, never shipped) |  |
| pytest-split | 0.11.0 | MIT (`License: MIT` and the classifier `License :: OSI Approved :: MIT License` in the wheel's METADATA) | MIT (the wheel's `licenses/LICENSE`: the MIT text, "Copyright (c) 2024 Jerry Pussinen") | Added by Phase 2.5 item M-Q on 2026-11-14 (decisions 288 and 289): it deals the hosted ui job's tests out to three shards; a test tool, never shipped, used on the runner only. A pure-Python wheel (`py3-none-any`); it requires `pytest (>=5,<10)` and nothing else. |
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

## Not pinned yet

- smlibpy: `MIT AND Apache-2.0 AND OFL-1.1` on PyPI (decision 241), recorded here at its exact version when Phase 4 item 2 pins it; usd-brep's six-part field only if usd-brep is ever pinned.
