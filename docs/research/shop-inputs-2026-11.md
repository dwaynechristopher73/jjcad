# Shop inputs: what only Dwayne can supply, set beside what the repo already records (23 Nov 2026)

Written by an outside Claude chat (the Project "SJ Cad read only check and research") at Dwayne's request of 23 Nov 2026. It carries the shop answers he gave the SJ Cad build that day into JJ CAD's terms, as he asked ("carry all"), and marks where JJ CAD's own record already says something different. Companion to `benchmark-parity-targets-2026-11.md` (the `BM-` metrics and the D points) and `shop-reference-specs-2026-11.md` (published figures to design against until his own are known).

Research only: nothing here is a decision for JJ CAD. Every `SJ-23NOV` row was answered for another build; the planner chat confirms it with Dwayne before it becomes a numbered decision. Read from `main` at `b1910ec`; the roadmap gaps in section 5 (shrink, layered leather, tooth forms) were searched again on the working branch `phase-2-5` at `f15deb5` and are absent there too.

| Tag | Meaning |
|---|---|
| `REPO` | Already recorded in JJ CAD (the file is named). It wins over anything else here |
| `SJ-23NOV` | Dwayne's answer to the SJ Cad build's questions on 23 Nov 2026. To confirm for JJ CAD |
| `OWNER` | Stated by Dwayne about his shop in earlier chats |
| `WEB` | A public source (section 8) |
| `PROPOSED` | This chat's proposal. Dwayne confirms or replaces it |
| `OPEN` | Only Dwayne, a purchase or a measurement can fill it |

## 1. Where the two records differ

| Topic | His SJ Cad answer (`SJ-23NOV`) | JJ CAD's record (`REPO`) | Point for the planner chat |
|---|---|---|---|
| Order of work | Leather first, industrial machinery second, watches third | Leather patterns, then 3D solids and printing on four families (buckles and hardware, holster gun forms, watch parts, leather in 3D), then cutting and CAM (charter section 3; decisions 105 to 107) | Agree on leather first. "Industrial machinery" is not a JJ CAD product family: D8 |
| Machines | Laser, clicker press and dies, CNC mill or router, resin (DLP) printer; "own or buying" | 3D printer, CO2 laser, CNC knife or plotter, CNC mill or router expected within about three months of 29 Oct 2026; a plasma table (decision 222); clicker dies; a 10 x 20 ft gantry (charter sections 1 and 3) | JJ CAD's list is the wider one. New detail for it: the printer is resin (DLP) and its prints are casting patterns |
| Controllers | Not known | grblHAL on an Ethernet board for routers, mills, the knife, the plotter and the gantry; LinuxCNC with a Mesa card for plasma (decision 254); the laser through Send to LightBurn (decision 187) | Settled in JJ CAD. The SJ Cad request "first post is the owner's controller" is already met |
| Watch work | A case and one wheel-and-pinion pair first, a full movement later | Watch parts are a product family; the ladder holds W1, W2 and H1 | Compatible. Tooth forms, fits and stacks have no roadmap row: D5 |
| Assembly size | 500 parts must stay smooth | No figure | D4 |
| Reference seats | Neither SolidWorks nor Fusion | "He has no Fusion install" (`docs/kb/08-fusion-parity.md`) | Agree; hence the Fusion replay, D3 |
| Test PC | Not known | Windows 11, Python 3.12.10, RTX 3060 Ti 8 GB, about 1366 x 768, two monitors (`CLAUDE.md`) | CPU and RAM are `OPEN` (section 7) |

## 2. Machines

| Machine | Status | Model | Control, per JJ CAD | What JJ CAD writes for it | Roadmap home |
|---|---|---|---|---|---|
| Knee mill, Bridgeport type, mist coolant | `OWNER`: in use, manual | `OPEN` (and whether it has a DRO) | by hand | A hole-coordinate table from a chosen datum, depths and a tool list. No G-code | none: section 5, row 4 |
| CO2 laser | `REPO`: expected | `OPEN` | LightBurn | Layered DXF and SVG with the line roles as named layers | Phase 3's thin lane; Phase 5.5 |
| Knife cutter or plotter | `REPO`: expected, Summa class | `OPEN` | its own port, then JJ Control | HPGL and DMPL | Phase 3 (JJ Control v0); Phase 5.5 |
| Clicker press and dies | `SJ-23NOV`: own or buying | `OPEN`: tonnage, bed, die maker | n/a | Clicker-die outlines: closed, no kerf | Phase 3 |
| CNC mill or router | `REPO`: expected | `OPEN`: travel, axes, spindle | grblHAL | G-code through the grblHAL post | Phase 9 part 1 |
| Plasma table | `REPO`: decision 222 | `OPEN` | LinuxCNC with a Mesa card; a Mach4 plasma post also listed | 2D Profile with the plasma tool kind | Phase 5.5 |
| Gantry, 10 x 20 ft (3,048 x 6,096 mm) | `REPO`: the app will drive it | built in the shop | grblHAL with ganged, auto-squared axes | Toolpaths through JJ Control | Phase 5.5b |
| 3D printer | `SJ-23NOV`: resin (DLP), prints used as casting patterns | `OPEN`: build volume, pixel size, layer heights | the slicer as a subprocess | 3MF and STL; the resin step (hollow, drains, supports) | Phase 5 |
| Leather sewing machine | `OWNER`: Cobra; belts are machine stitched | `OPEN`: class | n/a | Stitch lines by stitches per inch | Phase 3 (already listed) |
| Casting | `OWNER`: in-house; brass and stainless hardware first | `OPEN`: flask sizes | n/a | A pattern model with draft and shrink | none for shrink: D6 |

Note `WEB`: a Cobra Class 4 is published at 3 to 22 stitches per inch on leather from 6 oz up to 7/8 in (2.4 to 22.2 mm).

## 3. Materials

### 3.1 Leather (`WEB`; 1 oz = 1/64 in, about 0.4 mm)

| Weight (oz) | Thickness (mm) | Typical use |
|---|---|---|
| 2 to 3 | 0.8 to 1.2 | Wallet interiors, watch straps |
| 3 to 4 | 1.2 to 1.6 | Wallet exteriors, small bags |
| 5 to 6 | 2.0 to 2.4 | Medium belts |
| 7 to 8 | 2.8 to 3.2 | Heavy belts, holsters |
| 8 to 9 | 3.2 to 3.6 | Sheaths, saddlery |
| 9 to 10 | 3.6 to 4.0 | Heavy straps |

`OPEN`: the leathers in use (tannage, temper, weight), the thickness tolerance accepted from the supplier, stretch along and across the backbone, and the wet-moulding stretch limit for holsters (it feeds Phase 7's moulded leather).

### 3.2 The belt line

| Item | Value |
|---|---|
| Widths (`OWNER`) | 30, 35, 40 mm and 1, 1.25, 1.5 in (25.4, 31.75, 38.1 mm) |
| Construction (`OWNER`) | Machine stitched; two layers of full grain; an option with a thin stainless core |
| Size (`WEB`, common practice) | From the buckle fold to the centre hole; five holes |
| Hole pitch, tip length, buckle-fold allowance | `OPEN`. Defaults: 1 in; 139.7 mm; 50.8 mm (`shop-reference-specs-2026-11.md` section 1.2) |
| Keeper positions, hole diameter, stitch margin | `OPEN` |
| Size run | US 26 to 60 in and EU 70 to 130 cm, tabulated in the reference specs |

### 3.3 Stitching

Machine pitch in mm is 25.4 divided by stitches per inch: 5 gives 5.080, 6 gives 4.233, 7 gives 3.629, 8 gives 3.175, 9 gives 2.822, 10 gives 2.540. His standard per product is `OPEN`; defaults by product are in the reference specs, section 2.1.

### 3.4 Kerf (`OPEN`, measured per machine, material and thickness)

One published study gives about 0.14 mm for a CO2 laser on 1.4 mm leather (`WEB`); use it until a coupon is cut. Coupon method: cut one 50.00 mm square and one 50.00 mm square hole with no compensation; kerf = (hole size minus part size) / 2. JJ CAD applies kerf in the toolpath, never in the geometry (`ROADMAP.md` Phase 5.5), so the measured table belongs in the shop library.

### 3.5 Metals

Casting alloys (`OWNER`): silicon bronze C65500, leaded red brass C83600, casting brass C85700, aluminium bronze C95400, sterling silver, pewter or britannia, zinc alloys; stainless hardware planned. Published contraction (`WEB`): 0.6 to 2.5 percent across metals, brass about 1.30 to 1.55, bronze about 1.05 to 2.10. The number JJ CAD would apply is the whole chain's factor (resin print, investment, metal) per alloy, measured on a test bar: `OPEN`.

Watch materials (`WEB`): plates, bridges and wheels in brass or nickel silver (CuNi12Zn24, CuNi18Zn20); brass wheels on steel pinions. Friction jewels: the hole is reamed 0.01 mm under the jewel's outside diameter.

## 4. Proving projects, mapped to JJ CAD's families and templates

A proving project is a real product taken from an empty design to shop files, then made and measured. JJ CAD already uses the idea: Phase 3's card holder, Phase 4's "real part from the shop". All rows are `PROPOSED` unless tagged.

| ID | Product | JJ CAD home (`REPO`) | What it proves | Metrics |
|---|---|---|---|---|
| LG-1 | Belt family: one design drives every width and size | Phase 3 template "belt with buckle" | Size-driven families, stitch line by spi, hole pattern, strips longer than a laser bed | `BM-L1`, `BM-L5`, `BM-X10` |
| LG-2 | Front-pocket card holder, then a bifold | Phase 3's own test part and templates | Panels, seam allowance, hole pairing on mating edges | `BM-L1`, `BM-L2`, `BM-L7` |
| LG-3 | Tote or gusseted bag | Phase 3 template "tote" (bags are "later" in the charter) | Gussets, hardware placement | `BM-L7` |
| LG-4 | OWB pancake and IWB holster over a gun form | Phase 3 templates; Phase 7's moulded leather; the gun-form family | Outline from a gun, moulded stretch | Phase 7's flatten criteria |
| LG-5 | Watch strap, 20 and 22 mm lugs | no template listed | Small radii, skive zones | `BM-L1`, `BM-L2` |
| HW-1 | A belt buckle from model to printed pattern to casting | Buckles and hardware family; Phases 4 and 5 | Draft, shrink scale, resin output | `BM-X8`, `BM-K9`; D6 |
| HW-2 | A holster gun form as a hollow shell | Gun-form family; ladder parts B2 and P4 | Shell after fillets | `BM-F4` |
| WG-1 | Watch case: middle, bezel, caseback, lugs | Watch-parts family; the ladder's groove parts | Revolve, grooves, threads at small scale | `BM-K3`, `BM-H5` |
| WG-2 (`SJ-23NOV`) | One wheel and pinion with arbors and jewel seats | no row | Tooth forms and overlap at module 0.05 mm | `BM-H1`, `BM-H2`; D5 |
| WG-3, later | A hand-wound movement in the 6497 class | Phase 6 | Whole-movement assembly and motion | `BM-A8` |
| MG-1 to MG-4 (`SJ-23NOV`) | Sheet-metal hopper; two-stage gear reducer; fixture plate for the knee mill; a Voron 2.4 import as the 500-part test | Phases 7, 6, 4 and 6 | Flat patterns, joints and fits, hole features, assembly capacity | `BM-A3`, `BM-P8`; pending D8 |

Reference envelope for WG-3 (`WEB`, ETA 6497-1): 16½ lignes, 36.60 mm across, 4.50 mm high, 17 jewels, 18,000 beats an hour, 46 h. A proprietary design: its published envelope is a yardstick, its drawings are not copied.

Outside files for tests (downloaded by pinned version, never committed; licence recorded first): openmovement OM10 and Marco Lang's Zweigesicht-1 as STEP movements (licences not read); Voron 2.4 (GPLv3); NIST's models; the Fusion 360 Gallery. His own files (belt and wallet patterns, die-maker DXFs, vendor STEP for buckles and snaps, casting STLs): `OPEN`, and the best import corpus there is.

## 5. What these inputs ask of JJ CAD, checked against the roadmap

| # | Need | In `ROADMAP.md` at `b1910ec`? | Point |
|---|---|---|---|
| 1 | Stitch lines by stitches per inch | Yes: Phase 3 ("pricking-iron pitch, machine stitches per inch, or laser hole diameter") | none |
| 2 | Clicker-die DXF | Yes: Phase 3 ("clicker-die outlines") | The die maker's DXF version, layer rules and tonnage factor are `OPEN` |
| 3 | Print output with per-alloy shrink and a draft check | Partly: Phase 5 exports, Phase 4 has Draft and Body Scale; no shrink row | D6 |
| 4 | A manual-mill sheet: hole table from a datum, depths, tools | No. The roadmap's setup sheet is the CNC job package's | Fusion's drawings have a hole table [not verified]: a research row for Phase 8's planning |
| 5 | One design, every size | Yes: templates at three sizes; the configurations table closes Phase 4 | `BM-L5` asks for the whole run |
| 6 | Layered construction: two leathers and a core, each with its own offset | No | D7 |
| 7 | Kerf by machine, material and thickness | Partly: kerf is a cut setting (Phase 5.5); the shop library holds cut settings | The measured table of section 3.4 seeds it |
| 8 | First post for the machine he owns | Yes: decision 254 | none |

## 6. Watch standards (only if D5 is yes)

| Standard | For | Found on 23 Nov 2026 (`WEB`) |
|---|---|---|
| NIHS 20-02 | Wheel and pinion tooth forms | Not in the Swiss watch federation's list of available NIHS standards valid from October 2025; the one gear document seen there is NIHSG 20-30 (2022, ogival tooth forms). The list was read through an automated summary: confirm by eye, or ask `nihs@fhs.swiss` |
| NF S80-525, -526, -541 (AFNOR) | Corrected cycloidal toothing | Listed as current |
| NIHS 04-04; 06-10 | Radial and axial fits; miniature threads | In the list; about CHF 35 to 38 each |
| ISO 286-1 and -2 | Limits and fits | On sale; needed for `BM-H3` |

Licensed text and tables are never committed; only the parameters a licence allows, each with its citation.

## 7. Open blanks, soonest first

| # | Blank | Who | What waits on it |
|---|---|---|---|
| 1 | The PC's CPU and RAM (Settings, System, About; or `systeminfo`) | Dwayne, two minutes | `BM-P10`; every group P figure's hardware line |
| 2 | Confirm or replace the `SJ-23NOV` rows of section 1 for JJ CAD | Dwayne, through the planner chat | D4, D5, D8 |
| 3 | Belt hole pitch, tip length, stitches per inch, stitch margin, keeper positions | Dwayne | Phase 3's belt template and its goldens |
| 4 | Machine models as each is bought: bed or travel, controller board, laser software version | Dwayne | Phase 5.5's machine definitions |
| 5 | Measured kerf per machine, material and thickness (section 3.4) | Dwayne, once the laser is in | the shop library; `BM-X10` uses a set value until then |
| 6 | Shrink factor per alloy on a test bar | Dwayne | D6 |
| 7 | Die maker's DXF rules | Dwayne's die maker | Phase 3's clicker-die output |
| 8 | Leathers in use and their stretch | Dwayne | Phase 7 |
| 9 | His own pattern, STEP and STL files for the import corpus | Dwayne | `BM-X5`'s shop half |

## 8. Sources (read 23 Nov 2026)

| Topic | Source |
|---|---|
| Leather weight and thickness | https://tandyleather.com/blogs/tandy-blog/leather-weight-thickness-chart ; https://weaverleathersupply.com/pages/leather-thickness |
| Belt sizing practice | https://www.tannerbates.co.uk/blogs/knowledge-base/your-perfect-leather-belt-fit-a-simple-guide-to-measuring-belt-size |
| Cobra Class 4 | https://tandyleather.com/products/cobra-class-4-dream-machine |
| Casting contraction | https://en.wikipedia.org/wiki/Pattern_(casting) ; https://casting-china.org/?p=7271 |
| Watch materials; friction jewels | https://horopedia.org/german-silver ; https://boley.de/en/shop/1685.reamers/609525.reamers |
| NIHS list; AFNOR; prices | https://www.fhs.swiss/file/34/normes_disponibles.pdf ; https://www.boutique.afnor.org/en-gb/standard/nf-s80526/horology-corrected-cycloidal-toothing-gears-step-up-or-reducting-gears/fa037890/12104 ; https://connect.snv.ch/en/ics/horology |
| ETA 6497-1 | https://shopb2b.eta.ch/technicaldocuments/index/pdf/id/1631 |
| OM10; Marco Lang; Voron | https://hackaday.com/2025/06/03/open-source-watch-movement-really-ticks-all-the-boxes ; https://watchesbysjx.com/2023/09/marco-lang-open-source-movement.html ; https://github.com/VoronDesign/Voron-2 |
| JJ CAD's own records | the repo at `b1910ec`: `CLAUDE.md`, `docs/research/jjcad-charter.md`, `ROADMAP.md`, `docs/kb/08-fusion-parity.md` |
