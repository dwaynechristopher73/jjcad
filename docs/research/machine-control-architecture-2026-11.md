# Machine control: a separate program that hands off flawlessly from JJ CAD (8 Nov 2026)

**Checked by the planner chat (2026-11-08 ~21:10 ET) and decided by Dwayne the same evening (decisions 251 to 256, each as section 7 recommends; M7 left as a later option).** Two claims re-read on their primary pages: (1) carbide3d.com/carbidemotion: "Carbide Motion loads files directly from Carbide Create so you can cut your project without generating intermediate G-code files." Confirmed; the page does not use the words "lightweight" or "lower-powered computer" that this doc's bottom line and section 9 give it: it says "Runs on Windows, Mac, and Raspberry Pi." (2) Moonraker's file manager page (moonraker.readthedocs.io/en/latest/external_api/file_manager/): upload (`POST /server/files/upload`) and start (`POST /printer/print/start`) are separate by default, but the upload takes a `print` argument, default `false`: "When set to `true` Moonraker will command Klippy to start the print after the upload has successfully completed." So the two steps can be one call; decision 255 keeps that out of JJ Control. Everything below is the research assistant's text as written.

Written by the JJ CAD research assistant (a chat in the CAD/CAM BUILD Project) at Dwayne's request of 8 Nov 2026: running CNC, plotters and the other machines "should be like an add-on, maybe completely separate ... the packages should complement each other and work flawlessly when using them in a hand-off manner". His answers before the work ran: the machine software is the **sender and operator screen** (motion stays in proven controllers: grblHAL boards he chooses, LinuxCNC for plasma); **one program with machine profiles**, not one per machine type; it runs on **the design PC and on shop PCs** (cross-platform from day one); a **thin first version arrives with Phase 3's output lane**, the full one in Phase 5.5.

Read: ROADMAP.md (Phases 3, 5, 5.5, 9, 12, 14; the three tiers), the charter (section 4 stack table, the companions tier), CLAUDE.md (the layout: `jjcad/core, kernel, solver, ui, api, plugins, companions`), the capability blueprint (section 5's output chain, 6's Phase 3.5 proposal, the `machine.send` human-only hook), file-format-map.md section 4, scope-blender-electronics-cloud.md (the companion pattern), the Windows research of 8 Nov 2026 (machine-connection risks), decisions 106, 187, 194, 196, 198, 232 to 245. Research only: nothing here changes code or a rule. Section 7 is what the planner chat puts to Dwayne.

Tags: **[V]** read on the primary source 8 Nov 2026; **[P]** from the plan as it stands; **[W]** from the Windows research report of 8 Nov 2026; **[U]** not verified.

## Bottom line

1. **Yes, split it.** Build the machine software as a separate program (working name **JJ Control**), not as code inside JJ CAD and not as an in-process add-on. This is how the proven products work: Fusion posts G-code and never talks to a machine [V]; Carbide 3D ships Carbide Create (CAD/CAM) and Carbide Motion (control) as two programs, Motion "lightweight" enough for a low-powered computer at the machine [V].
2. **Flawless hand-off comes from three shared things, not from one program:** a shared library both programs import (`jjshop`, working name: the toolpath format, the G-code/HPGL/Ruida readers, the machine-definition schema), a **job package** file (`.jjjob`) that carries the posted file plus the toolpath it came from, and a small **local API** copied from the 3D-printing world (Moonraker and PrusaLink let a slicer upload a job and start it over HTTP [V]).
3. **The separation is also a safety and reliability line** [W]: a CAD crash or a Windows Update on the design PC never stops a cut; the sender runs beside the machine, on Windows or on a cheap Linux box; JJ Control never closes a control loop (torch height, probing), which stays in grblHAL or LinuxCNC.
4. **JJ CAD still feels like one program.** A thin Machines panel inside JJ CAD (an add-on on E12's manifest) shows the machines JJ Control knows, their state, and a Send button. Carbide Motion opens Create's project files directly, with no G-code file in between [V]; the `.jjjob` package gives JJ Control the same.
5. **What moves in the plan:** Phase 5.5 splits into 5.5a (toolpaths, operations, machine definitions, posts, preview: JJ CAD) and 5.5b (connect, stream, resume, jog, probe, job queue: JJ Control v1); Phase 3's thin lane gains JJ Control v0 (the knife and plotter over the port) instead of a sender inside JJ CAD; Phase 9's streaming lines move to JJ Control; Phase 14 ships two installers. The charter's "no Linux" line is amended for JJ Control only.
6. **For the machines Dwayne builds and retrofits:** grblHAL boards with Ethernet (Teensy 4.1 class) as the standard controller [V]; LinuxCNC with a Mesa card for plasma, where QtPlasmaC runs the torch height [V]; Ruida stays on CO2 lasers (whole-job upload); printers through Moonraker or PrusaLink. JJ Control speaks all of these; everything else (Mach4, Masso, vendor controllers) gets a file.

## 1. What the plan says today [P]

| Where | What it puts in JJ CAD's process |
|---|---|
| Phase 3 thin lane (decision 187) | HPGL and DMPL "sent over the machine's port where the vendor documents it, else a file"; Send to LightBurn by DXF |
| Phase 5 | "send (OctoPrint/Moonraker/vendor)" after slicing; one "Make it" entry shared with the output lane |
| Phase 5.5 | the toolpath format, laser/knife/plotter operations, machine definitions, posts, preview, **and** "machine connect and streaming: the sender with resume from line, the G-code parser, level of detail for huge files; the 10 x 20 ft gantry's ganged auto-squared axes" |
| Phase 9 | 2.5D and 3D CAM, posts, backplot, G-code import; part 2 "huge-file streaming" |
| Phase 2.5 E4 and decision 198 | a `machine` permission class: confirms in JJ CAD's own window, refused on the headless and MCP paths; `machine.*` never exposed by the MCP add-on |
| The three tiers | base platform; modules on the plugin API; **companion programs: "separate free tools launched from the app with automatic file handoff"** (Blender, KiCad, the slicers, Git) |
| Capability blueprint 6 | a "Phase 3.5: Machine connect and streaming" proposal: GRBL/grblHAL/FluidNC sender, Ruida upload, job resume, camera alignment |

So the sender is planned inside JJ CAD, but the plan already has the right drawer for it: the companion tier. Blender and KiCad were put there for the same reasons that apply here (another process, its own window, a bridge).

## 2. Three ways to build it

| | A. Inside JJ CAD (as planned) | B. In-process add-on on the plugin API | **C. Separate program + shared library + thin panel (recommended)** |
|---|---|---|---|
| Where it runs | the design PC only | the design PC only | the design PC **or** a shop PC (Windows or Linux, a Pi for light duty) |
| A CAD crash or update mid-cut | stops the job | stops the job | the job keeps running; JJ CAD can be closed |
| Long jobs (the gantry, million-move files) | the design PC must stay awake and untouched for hours | same | the shop PC does it; the design PC is free |
| Real-time boundary | easy to blur ("just a quick probing loop in Python") | same | a wall: JJ Control talks to controllers, never times motion |
| Dependencies | the sender drags pyserial, zeroconf, HTTP into JJ CAD | same | JJ Control carries them; JJ CAD stays a CAD program |
| Testing | GUI tests need the machine or a fake inside JJ CAD's suite | same | its own suite against a grblHAL simulator, a Ruida fake and an HPGL loopback; JJ CAD's suite untouched |
| One-program feel | yes | yes | yes, through the Machines panel and "Send to JJ Control" |
| Fusion parity | Fusion has no sender; a sender in JJ CAD is a departure | same | matches Fusion's shape (post, then a control program) |
| Cost | lowest at first, highest later (every machine quirk lands in JJ CAD) | middle | one more program, one shared library, one contract; the cheapest to grow |

**Why not B.** An add-on in JJ CAD's process shares its Qt event loop, its crashes and its Windows-only life. The gain over C is only "one install", which the Machines panel gives anyway.

## 3. The recommended shape

```
 JJ CAD (Windows)                      JJ Control (Windows or Linux)        Machines
 design + CAM + post + preview         sender + operator screen             (own controllers)
 ┌──────────────────────┐   .jjjob    ┌──────────────────────────┐  serial/TCP   grblHAL router, knife, gantry
 │ Phase 5.5a, Phase 9  │ ──────────▶ │ job queue, DRO, jog,     │ ───────────▶  Ruida laser (UDP upload)
 │ Machines panel (thin)│ ◀────────── │ home, probe, run, pause, │ ───────────▶  Summa knife/plotter (HPGL/DMPL)
 └──────────────────────┘  machines,  │ resume-from-line, alarms │ ───HTTP────▶  Moonraker / PrusaLink printers
            │              status     └──────────────────────────┘ ───file────▶  LinuxCNC (plasma), Mach4, Masso
            ▼                                     ▲
     jjshop (shared library, pure Python): toolpath format, G-code/HPGL/.rd read and write,
     machine-definition schema, .jjjob package, backplot geometry. No OCCT, no Qt.
```

### 3.1 The three parts

| Part | What it is | Rules |
|---|---|---|
| **jjshop** (working name) | a Python package both programs import: the editable toolpath format (Phase 5.5's), its JSON reader and writer; the posted-file readers (G-code with the dialects, HPGL and DMPL, Ruida .rd); the machine-definition schema and validator (TOML); the `.jjjob` package; backplot geometry (moves to polylines and arcs) and time estimate | **imports neither JJ CAD nor JJ Control, and never OCCT or Qt** (an import-linter contract), so a Pi can run it; one version number; every change seen by both suites |
| **JJ CAD** | design, CAM, posts, preview: Phase 5.5a and Phase 9 as planned minus the sender; the **Machines panel**, a thin add-on on E12's manifest: machine list and state from JJ Control, "Send to JJ Control", "Open in JJ Control" | JJ CAD never opens a serial port or a machine socket; "send" is `external` class (a file or an API call, nothing moves) |
| **JJ Control** | PySide6 program with the same dark theme and the same command registry shape (E1's registry pattern, its own MCP server): connect, job queue, backplot, DRO, jog, home, probe, run, pause, resume from line, alarms and messages in plain words, machine library, the pre-job checks [W] | never times motion or closes a control loop; starts a job only from its own screen (section 5); cross-platform: Windows and Linux (x64 and ARM) |

### 3.2 The hand-off contract: what makes it flawless

| Piece | Design | Copied from |
|---|---|---|
| **`.jjjob` package** | a ZIP: `job.json` (schema version, machine id and profile, post id and version, units, bounding box, estimated time, tool list, stock, checksums), the posted file (`.nc`, `.plt`, `.rd`), the toolpath JSON it was posted from (so JJ Control's backplot equals JJ CAD's preview, move for move), a thumbnail, a setup sheet | Carbide Motion opening Create's project file directly, "without generating intermediate G-code files" [V] |
| **Delivery, two ways** | (1) a file: double-click, drag in, or a watched folder; (2) **the local API**: JJ CAD finds JJ Control instances on the LAN (mDNS/zeroconf), `POST /jobs` uploads the package, `GET /jobs/{id}` and `GET /status` report; **starting is never remote by default** | Moonraker's `POST /server/files/upload` then `POST /printer/print/start`; PrusaLink's upload with "does not start printing automatically" [V]; gSender's remote mode: a computer at the machine runs it, others connect [V] |
| **Machine library** | the truth about a machine (travel, axes, feeds, dialect, port, tolerances) lives in JJ Control, which is wired to it; `GET /machines` hands it to JJ CAD, which caches it and posts against it; a job for a machine whose definition changed is flagged before it runs | LightBurn's device library; Fusion's machine definitions (authoring side) |
| **Versioned contract** | `job.json` and the API carry a schema version; a contract test suite of `.jjjob` fixtures runs in both programs' CI; an old JJ Control refuses a newer package with its sentence, never guesses | the rule 6 migration tests already in JJ CAD |
| **Round trip** | JJ Control writes a run record (start, end, pauses, alarms, actual time, resume points) back to the package; JJ CAD shows it on the setup | shop practice; no product does this well |
| **Discovery of the design PC's files** | not needed: the package carries everything; no shared folders required | — |

### 3.3 Machine profiles in JJ Control v1

| Machine | Controller | Link | JJ Control does | Source |
|---|---|---|---|---|
| Routers, mills, knife, plotter, the 10 x 20 ft gantry that Dwayne builds or retrofits | **grblHAL** on a Teensy 4.1-class board with Ethernet (telnet port 23, a WebUI); motion planning on the board | Ethernet first, USB serial second | stream (character counting), resume from line, `$` settings screens incl. the ganged auto-squared axes, tool change macros, probing macros | grblHAL networking docs; phil-barrett T41 boards; ioSender [V] |
| CO2 laser | Ruida | UDP (port 50200, replies on 40200; same /24) | **upload the whole job**, then run from the controller's memory; later an optional "JJ Bridge" on a Pi, LightBurn's idea for Wi-Fi shops [V] | ruida-laser protocol; LightBurn Bridge docs [V][W] |
| Summa-class knife and plotters | the machine's own | USB serial | send HPGL/DMPL with pacing, pause, stop | vendor manuals [U per model] |
| FDM and resin printers | Klipper (Moonraker), Prusa (PrusaLink), vendor | HTTP | upload, optional start, status | Moonraker and PrusaLink APIs [V] |
| Plasma | **LinuxCNC + Mesa**, QtPlasmaC for torch height | file delivery to the LinuxCNC PC | copy the posted file into its `nc_files`; status later through `cnckit`-class REST [U] | LinuxCNC QtPlasmaC docs [V]; cnckit on PyPI [V] |
| Mach4, Masso, Centroid, Fanuc on used machines | theirs | file (USB stick, network share) | write the file, the setup sheet; nothing else | — |

**Later, not now (Dwayne chose "sender and UI" only):** a JJ-styled operator screen on the LinuxCNC machines. LinuxCNC's QtVCP builds custom screens from a Qt Designer `.ui` and Python; QtPlasmaC is built on it [V]. Because JJ Control is PySide6 with the same theme, a QtVCP screen could share its look. A pack after Phase 5.5, if the plasma table is retrofitted to LinuxCNC.

## 4. Where it lands in the plan

| Phase | Today [P] | Proposed |
|---|---|---|
| **3, last chunk** (thin lane, decision 187) | layered DXF/SVG, Send to LightBurn, HPGL/DMPL "over the port" from JJ CAD | the files as planned; **JJ Control v0**: `jjshop` v0 (HPGL/DMPL writer and reader, `.jjjob` v1), JJ Control's first window (connect to a serial port, load a package or file, backplot, send, pause, stop), one knife/plotter profile; a Machines panel stub ("Send to JJ Control" by file). About one chunk of 6 to 8 items |
| **5** (3D printing) | slicer companion; "send (OctoPrint/Moonraker/vendor)" | the slicer companion unchanged; the send goes through JJ Control's printer profile (Moonraker, PrusaLink) so every machine shares one queue; the slicer's own upload stays allowed |
| **5.5** | one phase: format, operations, definitions, posts, preview, **connect and streaming** | **5.5a (JJ CAD):** format, operations, machine-definition authoring, posts, preview, "Make it" → Send. **5.5b (JJ Control v1):** grblHAL serial and Ethernet, Ruida upload, printers, the job queue, DRO/jog/home/probe, resume from line, level of detail for huge files, alarms, the pre-job checks (USB suspend, sleep, pending reboot, firewall rule for Ruida) [W], the machine library and `GET /machines`, the contract tests. The gantry's ganged-axis settings move here |
| **9** | posts, backplot, G-code import; part 2 "huge-file streaming" | CAM, posts and the preview stay; backplot geometry lives in `jjshop`; streaming is JJ Control's; "the preview equals the post" becomes "the preview equals the post equals the backplot" (one shared geometry) |
| **12** (companions) | Blender, KiCad, Git | JJ Control listed as a companion built by us, on the same bridge rules (local socket or HTTP on 127.0.0.1 or the LAN) |
| **14** | one Windows installer | two installers (Velopack: JJ CAD; JJ Control for Windows) plus a Linux build of JJ Control (deb or AppImage) and a Pi image later |
| **Charter section 4** | "Target platform Windows 10/11 only; no effort on macOS or Linux" | unchanged for JJ CAD; **JJ Control: Windows and Linux (x64, ARM)**; `jjshop`: pure Python |

**Repository.** One repo, three packages, so one build method, one CI and one hand-off chain: `jjcad/` (unchanged), `jjshop/`, `jjcontrol/` as sibling top-level packages, each its own distribution and PyInstaller spec; import-linter contracts: `jjshop` imports nothing of the other two and no OCP or Qt; `jjcontrol` never imports `jjcad`; `jjcad` never imports `jjcontrol` (the Machines panel talks HTTP). JJ Control's hands-on scripts and goldens follow decisions 181 to 186 on its own window; a Linux headless job runs `jjshop`'s and JJ Control's non-screen tests (the Windows research's option, now with a reason) [W].

**Testing without machines.** The grblHAL simulator (ioSender's README points to it) over TCP [V]; a Ruida fake speaking the documented UDP protocol; an HPGL loopback (a virtual serial pair); the `.jjjob` fixture suite shared by both programs. Shop steps (a real cut) stay logged, never gating (decision 195).

## 5. Safety and AI rules (for E4, decision 198 and JJ Control's own MCP)

1. JJ Control never times motion, never closes a control loop (torch height, probing, squaring): those live in grblHAL or LinuxCNC [W].
2. **A job starts only from JJ Control's screen** (or a physical button wired to the controller). The API's `start` is off by default and, when a machine's profile turns it on, still requires a confirmation on JJ Control's screen.
3. JJ Control's MCP server offers status, the queue, backplot and simulation, and `load`; **start, jog, home, unlock and settings are human-only**, the same line E4 draws today. JJ CAD's MCP keeps `machine.*` out (decision 198 stands); "Send to JJ Control" is `external` class because nothing moves.
4. The pre-job checklist from the Windows research runs in JJ Control before a long job: USB selective suspend, sleep, a pending reboot, the FTDI latency timer, the firewall rule [W].
5. Resume from line is offered after any disconnect; JJ Control never reconnects and continues on its own.

## 6. Size and risk

| | Estimate | Risk | Contained by |
|---|---|---|---|
| JJ Control v0 (Phase 3's last chunk) | one chunk, 6 to 8 items | the knife's HPGL pacing differs by model [U] | a loopback test; the vendor manual quoted per model |
| `jjshop` extraction | small: the format and readers were going to exist anyway | drift between the two programs | one package, one version, the fixture suite in both CIs |
| JJ Control v1 (Phase 5.5b) | two chunks | grblHAL Ethernet quirks, Ruida UDP loss on Wi-Fi [V] | Ethernet cable first; the whole-job upload; the Pi bridge later |
| Linux build | one item per release | a second platform to test | `jjshop` has no OCCT or Qt; JJ Control's Linux tests run headless in CI; the hands-on pass stays Windows until a Linux shop PC exists |
| Two installers | one item in Phase 14 | — | Velopack already chosen |

## 7. Decisions for the planner chat to put to Dwayne (recommendation first)

| # | Question | Recommended | Alternatives |
|---|---|---|---|
| M1 | Shape of the machine software | **C: JJ Control, a separate companion program; `jjshop` shared library; a thin Machines panel add-on in JJ CAD** (section 3) | A: the sender inside JJ CAD as planned; B: an in-process add-on |
| M2 | The hand-off contract | **`.jjjob` package (posted file + toolpath + manifest) delivered by file or by a Moonraker-style local HTTP API with mDNS discovery; the machine library's truth in JJ Control, read by JJ CAD; versioned schema with a shared fixture suite in both CIs** (3.2) | file hand-off only (no API); API only |
| M3 | Platforms | **JJ CAD Windows-only as today; JJ Control Windows + Linux (x64, ARM); `jjshop` pure Python, no OCCT or Qt** (an amendment to the charter's platform line, invariant 3) | JJ Control Windows-only; everything Windows-only |
| M4 | Controller standard for machines Dwayne builds or retrofits | **grblHAL with Ethernet (Teensy 4.1 class) as the default; LinuxCNC + Mesa for plasma and anything needing torch height or real-time; Ruida kept on lasers; printers via Moonraker/PrusaLink; everything else by file** (3.3) | FluidNC/ESP32 for small machines; LinuxCNC everywhere |
| M5 | Safety and AI lines | **section 5's five rules: no control loops in JJ Control; start only from its screen; its MCP read/queue/simulate only; JJ CAD's send is `external` class; pre-job checks** | allow remote start per machine from the start |
| M6 | Placement and timing | **JJ Control v0 in Phase 3's last chunk with the thin lane; Phase 5.5 split into 5.5a (JJ CAD) and 5.5b (JJ Control v1); Phase 9's streaming lines to JJ Control; Phase 14 two installers; repo as three packages with import-linter contracts** (section 4) | JJ Control starts in Phase 5.5; a separate repo |
| M7 | Later option, no decision now | a JJ-styled LinuxCNC screen through QtVCP as a pack after Phase 5.5, if the plasma table runs LinuxCNC | — |

## 8. Not verified

- Summa-class HPGL/DMPL pacing and handshake per model [U]; read the manual of the machine Dwayne buys.
- `cnckit` (REST over LinuxCNC) maturity [U]; LinuxCNC status in JJ Control is a later item either way.
- The grblHAL simulator's current state [U]; ioSender's README names it.
- Whether a Pi 4 is enough for JJ Control with backplot of million-move files [U]; `jjshop` without Qt is the fallback (a headless sender).

## 9. Sources (read 8 Nov 2026)

- Carbide 3D: carbide3d.com/carbidemotion ("loads files directly from Carbide Create"; "lightweight program ... lower-powered computer"); guides.carbide3d.com/start-here/download-software; community threads on running Create and Motion on separate computers.
- Fusion: cncarena forum, "CAM software does not communicate with machines"; Autodesk forums on Post Process output.
- LightBurn Bridge: docs.lightburnsoftware.com/LightBurnBridge (Ruida UDP "not reliable enough to use over WIFI"; the Pi relay).
- grblHAL: petervanderwalt.github.io/grblhal_docs/Advanced-Topics/networking (Ethernet, telnet 23, WebUI); grbl.org "Networking the T41U5XBB"; github.com/phil-barrett/grbl-teensy-4; github.com/terjeio/ioSender (the simulator).
- Moonraker: `POST /server/files/upload`, `POST /printer/print/start` (moonraker web_api docs); Mainsail/Fluidd slicer-upload pages; PrusaLink OpenAPI (upload "does not start printing automatically").
- gSender remote mode: sienci.com and forum.sienci.com ("a remote computer to connect to an inline computer that runs the machine"); start-from-line.
- LinuxCNC: linuxcnc.org/docs QtPlasmaC and QtVCP pages; cnckit on PyPI.
- The plan: ROADMAP.md, CLAUDE.md, the charter, capability-blueprint.md, file-format-map.md, scope-blender-electronics-cloud.md, the Windows research report of 8 Nov 2026.
