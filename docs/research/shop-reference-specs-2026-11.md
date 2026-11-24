# Shop reference specifications from leading makers (23 Nov 2026)

Written by an outside Claude chat (the Project "SJ Cad read only check and research") at Dwayne's request of 23 Nov 2026: fill the shop blanks with **published** figures from respected makers, in every size, so the build has real numbers to design against now. First prepared that day for the SJ Cad build; the figures do not depend on the platform, so they are carried here unchanged with JJ CAD's homes added. Companion to `shop-inputs-2026-11.md`, whose `REPO` and `OWNER` values always win over a default here.

Research only: nothing here is a decision. Design-envelope rule (`PROPOSED`): JJ CAD should be able to model the hardest published product in each class below, in every listed size, from one design.

| Tag | Meaning |
| :--- | :--- |
| `REFERENCE` | Published by the named maker or source (section 9). A default until Dwayne overrides it. |
| `STANDARD` | From a formal standard, quoted from general knowledge and not re-checked on 23 Nov. Confirm before freezing. |
| `DERIVED` | Calculated here from `REFERENCE` values. The formula is shown. |
| `PROPOSED` | This chat's assumption where no published figure was found. Dwayne confirms. |
| `TODO-OWNER` | No public source can answer this. |

## 0. Where each table lands in JJ CAD (`ROADMAP.md` at `b1910ec`)

| Section | Feeds | Metric |
| :--- | :--- | :--- |
| 1 Belts | Phase 3's "belt with buckle" template and its golden DXFs; D7 (layered construction) | `BM-L5` |
| 2 Stitching and thread | Phase 3's stitch holes by stitches per inch and by pricking-iron pitch | `BM-L1` |
| 3 Small goods and straps | Phase 3's card holder, bifold, long wallet and trifold templates | `BM-L2`, `BM-L7` |
| 4 Machines | Phase 5.5's machine definitions; Phase 5's printer profiles; Phase 9's shop library | `BM-X10`, `BM-X11` |
| 5 Kerf | The shop library's cut settings (kerf lives in the toolpath, Phase 5.5) | `BM-X10` |
| 6 Casting shrink | D6 (no roadmap row yet) | `BM-X8` |
| 7 Watch envelopes | Decision 107's watch-parts family; D5 | `BM-H1` to `BM-H5` |

Not covered here, because JJ CAD's own research already holds them: the knife cutter and plotter, the plasma table and the 10 x 20 ft gantry (`docs/research/machine-control-architecture-2026-11.md`; decisions 222 and 254).

---

## 1. Belts

### 1.1 Published specifications (`REFERENCE`)

| Maker and product | Class | Width | Construction | Thickness | Holes | Other published detail |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Hanks "The Gunner" | Gun / work, single ply | — | One piece full-grain steer hide, about 14 oz | 0.21–0.23 in (5.3–5.8 mm) | 8 at 1 in | Interchangeable buckle on 3/8 in Chicago screws |
| Hanks "Steel Core" | Gun, tri-layer | 1.25 in and 1.5 in | Two 10 oz harness-leather layers with a spring-steel core | about 0.37 in (9.4 mm), about 20 oz | 6 at 1 in (1.25 in model) | Sizes 32–60 |
| Alien Gear steel-core gun belt | Gun, tri-layer | — | Two 7 oz English bridle layers with a spring-steel core | about 1/4 in (6.4 mm) | — | Tex 270 thread |
| CrossBreed Executive | Dress / carry, two-ply | 1.25 in and 1.5 in | 7 oz face glued cross-grain to a 7 oz liner; bevelled, burnished, recessed stitch | about 1/4 in (6.4 mm) | — | Size 277 thread |
| Hidden Hybrid heavy-duty | Gun / work, single ply | 1.5 in | 12/13 oz full grain | 1/4 in (6.4 mm) | 7 at 3/4 in | — |
| Bullhide bison "max thickness" | Gun, dual layer | — | Bison face on leather backing, steel-core option | — | 9 at 3/4 in | Heavy nylon thread, stainless roller buckle |
| Loewe | Luxury dress | — | — | — | Holes at 2.5 cm intervals | Size in cm, buckle to middle hole |
| Louis Vuitton 35 mm lines | Luxury dress | 35 mm | Leather strap | — | — | Sizes 85, 90, 95, 100, 110 cm |
| Meermin | Dress | 35 mm | Vegetable-tanned calf, solid brass buckle | — | — | Sizes 70–130 cm in 5 cm steps; measured middle hole to end of buckle |
| Berluti | Luxury dress | — | — | — | — | Sizes 80–120 cm in 5 cm steps (32–48 in); measured end of buckle to central notch |
| Dalgado | Dress | — | — | — | Pin sits in the middle hole | Middle hole to tip is 15 cm, so total length = size + 15 cm |
| US retail convention | General | — | — | — | 5 holes, fit at the middle hole | Size = buckle heel to middle hole; middle hole to tip 5 1/2 in |

Width classes seen across these makers: 1.25 in and 1.5 in for carry and work belts, 35 mm for European dress belts. The owner's own range (30, 35, 40 mm; 1, 1.25, 1.5 in) covers all of them.

### 1.2 Parametric rules for the belt family (`DERIVED`)

| Symbol | Meaning | Default | Tag |
| :---: | :--- | :--- | :--- |
| `S` | Size: buckle fold to centre hole | by size table | `REFERENCE` (shared by every maker above) |
| `n`, `p` | Hole count and pitch | 5 at 1 in (US); 5 at 2.5 cm (EU) | `REFERENCE` |
| `T` | Centre hole to tip | 5.5 in = 139.7 mm (US); 150 mm (EU) | `REFERENCE` |
| `F` | Buckle fold allowance | 2 in = 50.8 mm (US); 50 mm (EU) | `PROPOSED` (one US how-to source uses 2 in; depends on the buckle) |
| `L` | Cut length | `L = F + S + T` | `DERIVED` |
| `A` | Adjustment span | `A = (n − 1) × p` | `DERIVED` |

Hole options published by the makers above:

| Option | Pitch (mm) | Adjustment span `A` (mm) |
| :--- | :---: | :---: |
| 5 at 1 in | 25.40 | 101.6 |
| 5 at 3/4 in | 19.05 | 76.2 |
| 5 at 2.5 cm | 25.00 | 100.0 |
| 6 at 1 in | 25.40 | 127.0 |
| 7 at 3/4 in | 19.05 | 114.3 |
| 8 at 1 in | 25.40 | 177.8 |
| 9 at 3/4 in | 19.05 | 152.4 |

US sizes (5 holes at 1 in, `T` = 139.7 mm, `F` = 50.8 mm):

| Size (in) | `S` (mm) | Hole range from fold (mm) | Cut length `L` (mm) | `L` (in) |
| :---: | :---: | :---: | :---: | :---: |
| 26 | 660.4 | 609.6 – 711.2 | 850.9 | 33.5 |
| 28 | 711.2 | 660.4 – 762.0 | 901.7 | 35.5 |
| 30 | 762.0 | 711.2 – 812.8 | 952.5 | 37.5 |
| 32 | 812.8 | 762.0 – 863.6 | 1003.3 | 39.5 |
| 34 | 863.6 | 812.8 – 914.4 | 1054.1 | 41.5 |
| 36 | 914.4 | 863.6 – 965.2 | 1104.9 | 43.5 |
| 38 | 965.2 | 914.4 – 1016.0 | 1155.7 | 45.5 |
| 40 | 1016.0 | 965.2 – 1066.8 | 1206.5 | 47.5 |
| 42 | 1066.8 | 1016.0 – 1117.6 | 1257.3 | 49.5 |
| 44 | 1117.6 | 1066.8 – 1168.4 | 1308.1 | 51.5 |
| 46 | 1168.4 | 1117.6 – 1219.2 | 1358.9 | 53.5 |
| 48 | 1219.2 | 1168.4 – 1270.0 | 1409.7 | 55.5 |
| 50 | 1270.0 | 1219.2 – 1320.8 | 1460.5 | 57.5 |
| 52 | 1320.8 | 1270.0 – 1371.6 | 1511.3 | 59.5 |
| 54 | 1371.6 | 1320.8 – 1422.4 | 1562.1 | 61.5 |
| 56 | 1422.4 | 1371.6 – 1473.2 | 1612.9 | 63.5 |
| 58 | 1473.2 | 1422.4 – 1524.0 | 1663.7 | 65.5 |
| 60 | 1524.0 | 1473.2 – 1574.8 | 1714.5 | 67.5 |

European sizes (5 holes at 2.5 cm, `T` = 150 mm, `F` = 50 mm):

| Size (cm) | Inch label | `S` (mm) | Hole range from fold (mm) | Cut length `L` (mm) |
| :---: | :---: | :---: | :---: | :---: |
| 70 | 28 | 700 | 650 – 750 | 900 |
| 75 | 30 | 750 | 700 – 800 | 950 |
| 80 | 32 | 800 | 750 – 850 | 1000 |
| 85 | 34 | 850 | 800 – 900 | 1050 |
| 90 | 36 | 900 | 850 – 950 | 1100 |
| 95 | 38 | 950 | 900 – 1000 | 1150 |
| 100 | 40 | 1000 | 950 – 1050 | 1200 |
| 105 | 42 | 1050 | 1000 – 1100 | 1250 |
| 110 | 44 | 1100 | 1050 – 1150 | 1300 |
| 115 | 46 | 1150 | 1100 – 1200 | 1350 |
| 120 | 48 | 1200 | 1150 – 1250 | 1400 |
| 125 | 50 | 1250 | 1200 – 1300 | 1450 |
| 130 | 52 | 1300 | 1250 – 1350 | 1500 |

Still `TODO-OWNER` for belts: hole diameter and shape, keeper positions, edge margin of the stitch line, tip shape, and `F` for each buckle the owner stocks.

### 1.3 Leather weight to thickness (`DERIVED` from 1 oz = 1/64 in)

| Weight (oz) | Thickness (in) | Thickness (mm) |
| :---: | :---: | :---: |
| 2 | 0.031 | 0.79 |
| 3 | 0.047 | 1.19 |
| 4 | 0.062 | 1.59 |
| 5 | 0.078 | 1.98 |
| 6 | 0.094 | 2.38 |
| 7 | 0.109 | 2.78 |
| 8 | 0.125 | 3.17 |
| 9 | 0.141 | 3.57 |
| 10 | 0.156 | 3.97 |
| 12 | 0.188 | 4.76 |
| 14 | 0.219 | 5.56 |
| 20 | 0.312 | 7.94 |

---

## 2. Stitching and thread

### 2.1 Machine stitch density by product (`REFERENCE`: experienced machine-sewing practitioners)

| Product | Stitches per inch | Thread size |
| :--- | :---: | :--- |
| Thick belts | 4 | #346 |
| Belts, straps, holsters | 5–6 | #207 or #277 |
| Thin wallets | 6–7 | — |
| Shoes, watch bands | 8–9 | #69 |
| Holsters up to 1/2 in thick | — | #277 top and bobbin, #25 leather-point needle |

### 2.2 Bonded thread data (`REFERENCE`)

| Size | Breaking strength (lb) | Diameter (mm) |
| :---: | :---: | :---: |
| 138 | 22 | 0.414 |
| 207 | 32 | 0.508 |
| 277 | 45 | 0.587 |
| 346 | 50 | 0.633 |

### 2.3 Hand-stitch density for fine goods (`REFERENCE`: stitching-chisel maker's guide)

| Leather | Typical goods | Stitches per inch |
| :--- | :--- | :---: |
| Very fine, lambskin or nappa | Gloves, small pouches | about 9 |
| Fine veg-tan calf, 0.8–1.0 mm | Watch straps, fine wallets | about 8 |
| Lightweight calf, 0.9–1.1 mm | Watch straps, wallets, card cases | about 7 |

### 2.4 Pitch conversion (`DERIVED`: pitch = 25.4 / spi)

| Stitches per inch | Pitch (mm) |
| :---: | :---: |
| 4 | 6.350 |
| 5 | 5.080 |
| 6 | 4.233 |
| 7 | 3.629 |
| 8 | 3.175 |
| 9 | 2.822 |
| 10 | 2.540 |
| 12 | 2.117 |

---

## 3. Small leather goods and watch straps

### 3.1 Objects a wallet must fit (`STANDARD`)

| Object | Size |
| :--- | :--- |
| Payment / ID card (ISO/IEC 7810 ID-1) | 85.60 × 53.98 mm, 0.76 mm thick |
| US banknote | 6.14 × 2.61 in (156.0 × 66.3 mm) |

Slot widths, pocket depths and turn allowances are the maker's own design: `TODO-OWNER`.

### 3.2 Watch straps (`REFERENCE`)

| Parameter | Published values |
| :--- | :--- |
| Lug widths in common use | 18, 20, 22, 24 mm |
| Full stocked range (one specialist maker) | 16, 17, 18, 19, 20, 21, 22, 24, 26 mm |
| Width notation | Lug width – buckle width, for example 20-16 or 20/18 |
| Length notation | Tail piece / buckle piece, buckle excluded |
| Standard length | about 115 / 75 mm; 120 / 80 mm is also common |
| Short length | about 105 / 65 mm |
| Example heavy strap | 22 mm wide, 4 mm thick, 115 / 75 mm |
| Spring bar | 1.5 mm diameter is the standard |
| Strap width to case diameter | About half: 36 -> 18, 38 -> 19, 40 -> 20, 44 -> 22, 48 -> 24 mm |

Hole pitch, hole count, taper profile and padding height: `TODO-OWNER`.

---

## 4. Reference machines (class envelopes)

Until the owner names his own machines, JJ CAD targets these published envelopes. A part or sheet that fits the smaller machine in a class fits most shops.

### 4.1 Laser cutters (`REFERENCE`)

| Machine | Working area | Source and power | Published accuracy |
| :--- | :--- | :--- | :--- |
| Trotec Speedy 400 | 1016 × 610 mm (40 × 24 in); workpiece height to 305 mm | CO2 60–120 W; "flexx" adds fiber 20–50 W | ±0.015 mm over the whole working area; 5 µm addressable |
| Trotec Speedy series, smallest | 457 × 305 mm (18 × 12 in) | CO2 | — |
| Epilog Fusion Pro 48 | 1219 × 914 mm (48 × 36 in) | CO2, fiber or dual | — |
| Epilog Fusion Pro 36 | 914 × 610 mm (36 × 24 in) | CO2, fiber or dual | — |

Consequence (`DERIVED` from §1.2): belt blanks from size 34 up are longer than the 1016 mm bed, and from size 42 up longer than the 1219 mm bed; a size 60 blank is about 1714 mm. Long straps need pass-through, tiling with registration, or laser-cut ends on a strap-cut body (`PROPOSED`; JJ CAD should support split-and-register output).

### 4.2 Clicker presses (`REFERENCE`)

| Machine | Force | Cutting area | Die height | Other |
| :--- | :---: | :--- | :--- | :--- |
| Tippmann Clicker 700 | 7 ton | 12 × 12 in | 0.937 in and 1.25 in | Air, 80–110 psi |
| Tippmann Clicker 1500 | 15 ton | 12 × 24 in | 1.25 in recommended | Deck clearance 2.0 in; deck travel adjustable to 1.0 in; air, 80–110 psi |
| Weaver Mighty Wonder, 8 ton | 8 ton, hand operated | 12 × 24 in bed | — | Swivel head |
| Atom SE-25 swing arm | 25 ton | 1000 × 500 mm | — | 500 mm beam |
| Atom SP588/40 travelling head | 40 ton | 63 × 26 in | — | 26 × 26 in head |

Consequence: die outlines must fit the bed with margin, and JJ CAD should report the cutting-rule length of each die so press tonnage can be checked (`PROPOSED`). The rule-length-to-tonnage factor is `TODO-OWNER` from the die maker.

### 4.3 CNC mills (`REFERENCE`)

| Machine | Travel X × Y × Z | Spindle | Control |
| :--- | :--- | :--- | :--- |
| Haas Mini Mill (current) | 406 × 356 × 381 mm (16 × 14 × 15 in) | 8,000 rpm | Haas |
| Haas Mini Mill (earlier generation) | 406 × 305 × 254 mm (16 × 12 × 10 in) | 6,000 rpm, CAT-40 | Haas |
| Tormach 1100MX | 457 × 279 × 413 mm (18 × 11 × 16.25 in) | 10,000 rpm, BT30, 2 hp | PathPilot (LinuxCNC-derived) |
| Tormach 1500MX | 500 × 351 × 356 mm (19.7 × 13.8 × 14 in) | 10,000 rpm, BT30 | PathPilot |

Consequence for JJ CAD: its controllers are already settled (decision 254: grblHAL, and LinuxCNC for plasma), so these rows give part and fixture envelopes only. A Haas or PathPilot post would be a new backlog row for Dwayne to decide if he buys one of these. Watch-class machines (jig-borer accuracy, Swiss-type lathes) were not researched in this pass.

### 4.4 Resin printers for casting patterns (`REFERENCE`)

| Machine | Build volume | XY pixel |
| :--- | :--- | :--- |
| Formlabs Form 4 | 200 × 125 × 210 mm | 50 µm |
| Asiga Ultra 50 | 189 × 106 × 130 mm | — |
| RapidShape Pro 20 | 133 × 75 × 115 mm | — |
| Elegoo Saturn 4 Ultra | about 218 × 122 × 220 mm | 19 µm |

Consequence: STL / 3MF export tolerance should default to no coarser than one quarter of the printer's XY pixel (`PROPOSED`: 0.005–0.012 mm chord error for these machines).

---

## 5. Kerf (`REFERENCE`, to be replaced by the owner's coupon measurements)

| Process | Material | Conditions | Reported kerf |
| :--- | :--- | :--- | :---: |
| CO2 laser | Buffalo leather, 1.4 mm | 20–30 W, 10–30 m/min, stand-off 1.5–1.9 mm | 0.139 mm average |
| Ultrasonic knife | Same leather | — | 0.290 mm average |
| Fiber laser | Thin steel sheet, 0.5–3 mm | — | 0.10–0.25 mm |
| Laser, sheet metal in general | — | — | 0.1–0.2 mm |

Default for leather until measured: **0.14 mm** (`REFERENCE`), with a test sweep from 0.10 to 0.25 mm (`PROPOSED`).

---

## 6. Casting shrink (`REFERENCE`, to be replaced by the owner's test-bar measurements)

| Source | Metal | Allowance | As a percentage |
| :--- | :--- | :---: | :--- |
| Copper Development Association alloy data | C83800 leaded red brass (sister alloy to C83600) | 3/16 in per ft | 1.56% (scale pattern x 1.0156) |
| Traditional patternmaker's table | Heavy brass, cast iron | 1/8 in per ft | 1.04% (scale pattern x 1.0104) |
| Traditional patternmaker's table | Thin brass, steel | 3/16 in per ft | 1.56% (scale pattern x 1.0156) |
| Traditional patternmaker's table | Aluminum | 7/32 in per ft | 1.82% (scale pattern x 1.0182) |
| Foundry reference | Brass | — | 1.30–1.55% |
| Foundry reference | Bronze | — | 1.05–2.10% |
| Jewelry casters' practice | Sterling silver from resin patterns | Models scaled 103–105%, smaller parts needing more | 2–3% lost through casting and polishing |

Defaults until measured (`PROPOSED`): copper alloys × 1.0156; sterling × 1.03. The Copper Development Association publishes a patternmaker's-shrinkage figure on each alloy page; the pages for C83600, C85700, C95400 and C87300 could not be opened in this pass and should be read next.

---

## 7. Horology reference envelopes (`REFERENCE`)

| Item | Value |
| :--- | :--- |
| Case-design movement, 11½ lignes (ETA 2824-2) | Diameter 25.60 mm, height 4.60 mm, 25 jewels, 28,800 vibrations per hour |
| Teaching movement, 16½ lignes (ETA 6497-1) | Diameter 36.60 mm, height 4.50 mm, 17 jewels, 18,000 A/h |
| Friction-jewel fit | Hole reamed 0.01 mm under the jewel's outside diameter |
| Jewel sizes stocked (one supplier's range) | Holes from 0.14 mm in 0.01 mm steps; outside diameters 2.60 and 3.00 mm among others |
| Strap interface | §3.2 |

---

## 8. What no public source can supply

| Item | Why |
| :--- | :--- |
| The test PC's CPU and RAM | `CLAUDE.md` records the GPU and the display only |
| The owner's actual machine models | Purchases not yet named |
| Measured kerf and shrink on the owner's machines and alloys | Process-specific |
| Belt hole diameter, keeper positions, edge margins, buckle fold per buckle | House design decisions |
| Wallet slot and pocket dimensions | House design decisions |
| Die maker's DXF rules and tonnage factor | Supplier-specific |

---

## 9. Sources (retrieved 2026-11-23)

| Topic | Source |
| :--- | :--- |
| Hanks belt specification sheets | https://cdn.shopify.com/s/files/1/1171/6948/files/Gunner_Stitched_Belt_Brochure.pdf ; https://cdn.shopify.com/s/files/1/1171/6948/files/Steel_Core_1.25_Belt_Brochure.pdf ; https://cdn.shopify.com/s/files/1/1171/6948/files/Steel_Core_1.5_Belt_Brochure.pdf |
| Alien Gear gun belt | https://aliengearholsters.com/gun-belt-features |
| CrossBreed Executive belt | https://www.sportsmans.com/shooting-gear-gun-supplies/gun-parts-accessories/gun-holsters-belts/holster-belts-ammo-pouches-cartridge-holders/crossbreed-executive-gun-belts/p/p56700 |
| Hidden Hybrid, Bullhide belts | https://hiddenhybridholsters.com/collections/belts/products/1-5-heavy-duty-leather-gun-belt ; https://www.bullhidebelts.com/products/black-american-bison-max-thickness-gun-belt |
| European belt sizing | https://www.berluti.com/en-it/beltSizeGuide.html ; https://meermin.com/pages/size-guide-belt ; https://dalgado.de/en/pages/size-guide-gurtel ; https://www.loewe.com/eur/it/uomo/accessori/cinture/cintura-double-roller-curve-in-pelle-scamosciata-pressata/E619Z20X80-8845.html ; https://eu.louisvuitton.com/eng-e1/products/tailor-pin-35mm-belt-nvprod5880128v/M8837T |
| US belt conventions | https://www.walmart.com/ip/440596352 ; https://www.artofmanliness.com/skills/craftsmanship/how-to-make-a-leather-belt/ |
| Machine stitch density and needles | https://leatherworker.net/forum/topic/55351-ideal-stitch-length-for-specific-thread-size ; https://leatherworker.net/forum/topic/72534-new-to-industrial-sewing-machines-juki-lu-562/page/4 |
| Thread strength and diameter | https://www.weaverleathersupply.com/pages/frequently-asked-questions |
| Hand-stitch chisel guide | https://cdn.shopify.com/s/files/1/0577/8253/4343/files/Hand_Sttiching_Chisel_Needle_Guide.pdf |
| Watch strap sizing | https://cnswatchbands.com/blog/watch-strap-sizing-guide-lug-width-length-buckle-size/ ; https://delugs.com/pages/does-your-strap-fit-my-watch ; https://www.strapcode.com/blogs/watch-bands-classroom/watch-bands-what-is-the-standard-watch-band-width ; https://www.watchgecko.com/en-ca/collections/20mm-watch-straps ; https://www.carlfriedrik.com/magazine/watch-band-sizes |
| Trotec and Epilog lasers | https://www.troteclaser.com/static/pdf/speedy-400/datasheet-speedy400X-8086-flexx-en.pdf ; https://troteclaser.com/en-gb/laser-machines/laser-engravers-speedy-series ; https://www.epiloglaser.com/laser-machines/product-line/ |
| Clicker presses | https://makehaven.org/system/files/manuals/Clicker-Manual.pdf ; https://www.crossco.com/products/tft/fabric-garment-testing/king-model-1500-pneumatic-clicker-press/ ; https://www.weaverleathersupply.com/pages/choosing-the-right-clicker-press-for-your-leather-projects-4-ton-vs-8-ton ; https://surplusrecord.com/listing/40-ton-atom-sp588-40-traveling-head-hydraulic-die-cutting-clicker-press-6-stroke-2015-1104309/ |
| Haas and Tormach mills | https://www.haascnc.com/Vertical-Mills/MiniMill/ ; https://tormach.com/support/mill/1100mx-technical-specifications ; https://www.machinetools.com/en/for-sale/764817-tormach-1500mx-vertical-machining-centers |
| Resin printers | https://formlabs.com/global/3d-printers/resin/tech-specs ; https://all3dp.com/2/3d-printer-for-jewelry-how-they-work-which-to-choose/ |
| Leather kerf study | https://pmc.ncbi.nlm.nih.gov/articles/PMC12219600 |
| Metal kerf ranges | https://www.durmapress.com/laser-cutting-kerf/ ; https://www.rapiddirect.com/blog/what-is-laser-cutting/ |
| Shrink allowances | https://alloys.copper.org/alloy/C83800 ; https://chestofbooks.com/crafts/mechanics/Mechanical-Processes/237-Shrinkage-Allowance.html ; https://casting-china.org/?p=7271 ; https://forum.formlabs.com/t/casting-shrinking-printing-shrinkage/9452 |
| ETA movement envelopes | https://www.eta.ch/sites/default/files/downloads-items/ETA_Catalogue_Mecaline_2016_0.pdf ; https://shopb2b.eta.ch/technicaldocuments/index/pdf/id/1631 |
| Jewel fit and sizes | https://boley.de/en/shop/1685.reamers/609525.reamers ; https://www.hswalsh.com/watch-parts-straps-batteries/jewel-holes-endstones-roller-pins-pallet-stones/jewel-holes/cat-8 |
