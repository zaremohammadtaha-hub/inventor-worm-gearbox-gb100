# Project 01 — Right-Angle Gearbox Housing · DESIGN SPEC (single source for build)

Source: `<USERPROFILE>\Downloads\Project_01_Gearbox_Housing.pdf` (v21 A, Dec 2026).
All dimensions **mm**. Inventor 2027 (COM bridge: `python inventor_bridge.py run <script.py>` from `<WORKSPACE>`).
Single source of numbers: `output/gearbox/scripts/gb_dims.py` (import it, do not duplicate numbers).
Shared helpers: `output/gearbox/scripts/gb_common.py` (paths, `add_rounded_rect`, `apply_material`, `set_iprops`, `info`, `pbox`).
Preflight: `python output/gearbox/scripts/gb_preflight.py` → 66 checks ALL OK; analytic volumes in `output/gearbox/work/preflight.json`.

## 0. Coordinate system (assembly / housing)
Origin = centre of base underside (Z=0). **X** along input shaft, **Y** along output shaft, **Z** up.
Input axis: parallel X at `Y=0, Z=100`. Output axis: parallel Y at `X=0, Z=68`. Offset 32 mm, 90°.
Base Z 0..12; body Z 12..152 (140 tall incl. flange); cover Z 152..162. Overall 200×180×162 (+ plugs).

## 1. Deliverable files (exact names)
| File | Folder | Part No | Description |
|---|---|---|---|
| `01_Housing.ipt` | `01_Models` | GB-101 | Gearbox Housing |
| `02_Top_Cover.ipt` | `01_Models` | GB-102 | Top Cover |
| `03a_Bearing_Retainer_Input.ipt` | `01_Models` | GB-103A | Bearing Retainer Input (6208) |
| `03b_Bearing_Retainer_Output.ipt` | `01_Models` | GB-103B | Bearing Retainer Output (6209) |
| `04_Gasket.ipt` | `01_Models` | GB-104 | Gasket, flat 2.4×1.5 (free state) |
| `04_Gasket_Installed.ipt` | `01_Models` | GB-104 | Gasket installed/compressed 3.2×1.1 (assembly model) |
| `05a_Input_Shaft.ipt` | `01_Models` | GB-105A | Input Shaft simplified |
| `05b_Output_Shaft.ipt` | `01_Models` | GB-105B | Output Shaft simplified |
| `06a_Bearing_6208.ipt` | `01_Models` | GB-106A | Bearing 6208 simplified |
| `06b_Bearing_6209.ipt` | `01_Models` | GB-106B | Bearing 6209 simplified |
| `HW10_SHCS_M8x25.ipt` | `02_Hardware` | GB-107 | SHCS ISO 4762 M8×25 |
| `HW11_Washer_ISO7089_8.ipt` | `02_Hardware` | GB-108 | Washer ISO 7089 8 |
| `HW12_SHCS_M5x12.ipt` | `02_Hardware` | GB-109 | SHCS ISO 4762 M5×12 |
| `HW13_SHCS_M5x16.ipt` | `02_Hardware` | GB-110 | SHCS ISO 4762 M5×16 |
| `HW14_Plug_M12x1.5.ipt` | `02_Hardware` | GB-111 | Drain plug M12×1.5 |
| `HW15_Breather_M10x1.5.ipt` | `02_Hardware` | GB-112 | Breather/filler M10×1.5 |
| `00_Main_Assembly.iam` | `03_Assembly` | GB-100 | Main Assembly (39 occurrences) |

iProperties for every part: `Part Number` = Part No, `Title`, `Description` (table above), `Revision Number` = "A", `Material` text = requested spec (AlSi7Mg0.3-T6 / NBR 70 Shore A / S235JR zinc / C45 / 100Cr6 / 8.8 zinc).
Physical material via `gb_common.apply_material(doc, key)`:
`AlSi7Mg0.3-T6`→"Aluminum 6061" (library lacks cast Al; note on drawing "AlSi7Mg0.3-T6 or equivalent"), `NBR`→"Rubber", `S235`→"Steel, Mild", `C45`→"Steel, Mild", `BEARING`→"Steel, Alloy", `8.8`→"Steel, Mild".

**Threads are simplified**: tapped holes are modeled at nominal major diameter (M8→Ø8, M5→Ø5, M12→Ø12, M10→Ø10); no helical threads. Tap-drill/thread depth values in the tables below go into drawing notes.

## 2. 01_Housing.ipt (built in GLOBAL coordinates, origin = base underside centre)
Material: `AlSi7Mg0.3-T6` (library Aluminum 6061), mass ≈ 3.3 kg. **One solid body.**

Feature order (robust; verify bbox/volume after every group):
1. **Base**: XY, rounded rect 200×180 R10 centred (0,0); extrude +12 (new body).
2. **Body block**: XY, rounded rect 140×120 R6 centred; from Z=12 to Z=142 (height 130), join. (Sketch on XY and extrude 142, or offset plane Z=12 extrude 130.)
3. **Top flange**: XY, rounded rect 150×130 R8 centred; from Z=142 to Z=152 (10 thick), join.
4. **Cavity cut**: XY (offset plane Z=24 or plane Z=0 with start offset), rounded rect 124×104 R5 centred (X ±62, Y ±52); **cut from Z=24 up to Z=142 only** (depth 118, +Z). Floor = Z=24 (12 thick). Do NOT cut through the flange.
5. **Top window cut**: XY at Z=142, rounded rect 87×67 R5 centred (X ±43.5, Y ±33.5); cut +10 (through flange, Z 142..152).
6. **Corner pads** (under flange, for cover screw thread depth): XY at Z=142, 4 circles Ø18 at (±60, ±50); extrude −10 (down to Z=132), join.
7. **Input boss pads**: on planes X=+62 and X=−62: circle Ø100 at (Y=0, Z=100) [YZ-parallel sketch: sketch x→Y, y→Z]; extrude toward cavity 12 mm (to X=±50), join. Local thickness 20.
8. **Output boss pads**: on planes Y=+52 and Y=−52: circle Ø106 at (X=0, Z=68) [XZ-parallel sketch: sketch x→X, y→Z]; extrude toward cavity 13 mm (to Y=±39), join. Local thickness 21.
9. **Drain pad**: on plane X=−62: circle Ø26 at (Y=0, Z=29.5); extrude +14 toward +X (to X=−48), join.
10. **Ribs (8 gussets, 8 mm thick, triangles)**:
    - ±X walls at Y=±25 (4 ribs): profile in XZ-parallel plane at Y=+25: (70,12)-(94,12)-(70,54); at Y=−25: (−70,12)-(−94,12)-(−70,54); extrude symmetric 4 mm each side (thickness 8), join.
    - ±Y walls at X=±62 (4 ribs): profile in YZ-parallel plane at X=+62: (Y,Z) (60,12)-(84,12)-(60,100); at X=−62: (−60,12)-(−84,12)-(−60,100); extrude symmetric 4 mm each side, join.
11. **Gasket groove cut**: XY on Z=152: closed ring between two rounded rects — outer 101.8×81.8 R7.9, inner 94.2×74.2 R4.1 (both centred, centreline 98×78 R6, width 3.8); cut **1.1 deep** (down to Z=150.9). Two nested closed loops in one sketch → ring profile.
12. **Bearing seats (4 cuts)**:
    - Input: plane X=+70, circle Ø80 at (Y=0,Z=100), cut −X (inward) depth 20 (to X=50). Plane X=−70, same circle, cut +X depth 20 (to X=−50).
    - Output: plane Y=+60, circle Ø85 at (X=0,Z=68), cut −Y depth 21 (to Y=39). Plane Y=−60, same, cut +Y depth 21 (to Y=−39).
    Shoulder = inner face of each boss. Seats are Ø80 H7 / Ø85 H7, Ra 1.6.
13. **Retainer tapped holes (nominal Ø5)**:
    - Input (±X faces): 4 per face at R45 from (Y=0,Z=100), angles 45/135/225/315° → (Y,Z) = (±31.8198, 131.8198) and (±31.8198, 68.1802); Ø5 cut **10 deep** from X=±70. (M5, tap drill Ø4.2, thread depth 8.)
    - Output (±Y faces): 4 per face at R47.5 from (X=0,Z=68), angles 45/135/225/315° → (X,Z) = (±33.5877, 101.5877) and (±33.5877, 34.4123); Ø5 cut **12 deep** from Y=±60. (M5, tap drill Ø4.2, thread depth 11.)
14. **Cover tapped holes (nominal Ø8)**: XY on Z=152, 4 circles Ø8 at (±60, ±50); cut **16 deep** (to Z=136). (M8×1.25-6H, tap drill Ø6.8, thread depth 14.)
15. **Drain hole (nominal Ø12)**: plane X=−70, circle Ø12 at (Y=0, Z=29.5); cut +X (inward) **17 deep** (to X=−53). (M12×1.5, tap drill Ø10.5, thread depth 14.)
16. **Chamfers** (1 mm): seat mouths (circles Ø80 on X=±70, Ø85 on Y=±60); drain hole mouth; top flange outer perimeter edge (optional); base top perimeter edge (optional).
17. **Fillets (best effort, after all cuts)**: base-body junction at Z=12 (edges around body footprint on base top) R2.0; boss pad root edges on planes X=±62 (Ø100) and Y=±52 (Ø106) R3.0 if stable — if a fillet fails, skip it and record "cast fillets simplified" (do not fail the build). Do not fillet anything that would bridge the retainer-plate seat zones.
18. Optional: user parameters (UserParameters) for key dims: `BaseL=200`, `BaseW=180`, `BaseT=12`, `BodyL=140`, `BodyW=120`, `BodyH=140`, `WallT=8`, `FloorT=12`, `FlangeL=150`, `FlangeW=130`, `FlangeT=10`, `BoltPitchX=120`, `BoltPitchY=100`, `InAxisZ=100`, `OutAxisZ=68`, `InSeatD=80`, `OutSeatD=85`, `InSeatDepth=20`, `OutSeatDepth=21`, `GrooveDepth=1.1`. At minimum create the parameters; link feature dimensions where straightforward.

Expected checks: 1 body; bbox X −100..100, Y −90..90, Z 0..152; volume ≈ **1262 cm³ analytic − corner radii/fillets ≈ 1210–1265 cm³** (record actual; must be plausible, give exact actual in the report). Mass ≈ 3.3 kg.
Naming: name major sketches/features (Base, Body, TopFlange, Cavity, Window, Boss_In_*, Seat_80_*, Groove, etc.).

## 3. 02_Top_Cover.ipt (LOCAL coordinates: origin centre of underside, Z 0..10)
- XY rounded rect 150×130 R8 centred → extrude +10.
- 4×Ø9 through holes at (±60, ±50).
- Breather hole Ø10 through at **(X=34, Y=0)** (M10×1.5; tap drill Ø8.5, through 10).
- Chamfer 1 mm top outer perimeter (and 0.5–1 on hole edges optional).
- Material AlSi7Mg0.3-T6. 1 body. bbox X ±75, Y ±65, Z 0..10; volume ≈ **191.7 cm³** (~190).
- iProps: GB-102, "Top Cover".

## 4. 04_Gasket.ipt (free) and 04_Gasket_Installed.ipt (installed)
Local XY, origin centre, Z from 0.
- Free (`04_Gasket.ipt`): ring between rounded rects outer **100.4×80.4 R7.2** and inner **95.6×75.6 R4.8** (centreline 98×78 R6, width 2.4), extrude **1.5**. Volume ≈ 1.23 cm³. Material "Rubber" (NBR 70 Shore A).
- Installed (`04_Gasket_Installed.ipt`): ring outer **101.2×81.2 R7.6** / inner **94.8×74.8 R4.4** (centreline 98×78 R6, width 3.2), extrude **1.1** (compressed 26.7 %). Volume ≈ 1.20 cm³.
- Description: "Gasket NBR flat 1.5 mm, closed loop 98x78 R6 (free 2.4x1.5; installed model 3.2x1.1)".

## 5. 03a/03b Bearing retainers (LOCAL: origin at bearing axis, plate on Z=0..+6, spigot Z=−2..0)
- **03a Input**: plate = rounded rect 100 (local X) × 84 (local Y) R14 centred at local **(0, −2)** → local X ±50, Y −44..+40; extrude Z 0..6. Central hole Ø64 through (Z −2..6). Spigot annulus OD 79.6 / ID 64, Z −2..0. 4×Ø5.5 clearance holes through plate at R45, angles 45/135/225/315° around (0,0). Chamfer 0.5 outer edges optional.
  bbox local X ±50, Y −44..40, Z −2..6. Volume ≈ **33.0 cm³**. Material steel mild (S235JR). iProps GB-103A "Bearing Retainer Input (6208)".
- **03b Output**: plate = circle Ø106 centred (0,0), Z 0..6. Central hole Ø70 through (Z −2..6). Spigot annulus OD 84.6 / ID 70, Z −2..0. 4×Ø5.5 through holes at R47.5, angles 45/135/225/315°.
  bbox local X ±53, Y ±53, Z −2..6. Volume ≈ **32.8 cm³**. Material steel mild. iProps GB-103B "Bearing Retainer Output (6209)".

## 6. 06a/06b Bearings simplified (LOCAL: axis = Z, axial Z 0..W, rings concentric at (0,0))
- **06a 6208**: outer ring OD80/ID62, Z 0..18; inner ring OD54/ID40, Z 0..18; web (seal) OD62/ID54, Z 4..14. One joined solid. Volume ≈ **62.0 cm³**. Material "Steel, Alloy". iProps GB-106A "Ball bearing 6208 (simplified) 40x80x18".
- **06b 6209**: outer ring OD85/ID67, Z 0..19; inner ring OD59/ID45, Z 0..19; web OD67/ID59, Z 4..15. Volume ≈ **71.3 cm³**. iProps GB-106B "Ball bearing 6209 (simplified) 45x85x19".
- Small chamfers 1 mm on outer/inner ring corners optional.

## 7. 05a/05b Shafts simplified (LOCAL: axis = Z, centred, symmetric; stacked cylinders)
- **05a Input shaft** (local Z −86..+86), segments `(z0,z1,Ø)`: (−86,−68,36), (−68,−50,40), (−50,−44,48), (−44,−22,40), (−22,+22,28), (+22,+44,40), (+44,+50,48), (+50,+68,40), (+68,+86,36). Volume ≈ **186.0 cm³**. Chamfer 1 mm at both ends (optional shoulders). Material C45→"Steel, Mild". iProps GB-105A "Input Shaft (simplified, relieved neck D28)".
- **05b Output shaft** (local Z −82..+82): (−82,−58,40), (−58,−39,45), (−39,−33,54), (−33,−22,45), (−22,+22,26), (+22,+33,45), (+33,+39,54), (+39,+58,45), (+58,+82,40). Volume ≈ **206.6 cm³**. iProps GB-105B "Output Shaft (simplified, relieved neck D26)".
- Note: the mid-span relief is engineering proposal EP-01 (reference Ø40/Ø45 through-shafts interfere by 10.5 mm at the crossing; relieved necks give 5 mm clearance). Journals Ø40/Ø45 are full size at the bearings.

## 8. Hardware — 02_Hardware (all LOCAL axis = Z; head/washer at Z≤0 or specified)
Build as **extruded/revolved solids along +Z with origin at the head bearing face** unless noted.
- **HW10_SHCS_M8x25** (qty 4): head cylinder Ø13 from Z=0 to Z=−8; shank Ø8 from Z=0 to Z=+25; tip chamfer 1×45°; hex socket AF6 (circumradius 6/√3) cut into head top from Z=−8 to Z=−4. Volume ≈ **2.19 cm³**.
- **HW11_Washer_ISO7089_8** (qty 4): annulus OD16 / ID8.4, Z 0..1.6. Volume ≈ 0.233 cm³.
- **HW12_SHCS_M5x12** (qty 8): head Ø8.5 Z 0..−5; shank Ø5 Z 0..+12; tip chamfer 0.8; hex socket AF4 depth 2.5 from head top. Volume ≈ 0.485 cm³.
- **HW13_SHCS_M5x16** (qty 8): same head; shank Ø5 Z 0..+16; socket AF4×2.5. Volume ≈ 0.563 cm³.
- **HW14_Plug_M12x1.5** (qty 1): origin = sealing face, local +Z = outward. Shim/bonded seal washer OD20 / ID12.2, Z 0..1.5; hex head AF18 (circumradius 18/√3) Z 1.5..9.5; shank Ø12 from Z=−12 to Z=1.5; tip chamfer 1 mm. Volume ≈ 4.07 cm³.
- **HW15_Breather_M10x1.5** (qty 1): origin = cover top face, local +Z outward. Bonded seal OD16 / ID10.2, Z 0..1; shank Ø10 from Z=−10 to Z=+1; hex head AF17 (circumradius 17/√3) Z 1..8; top cap cylinder Ø8, Z 8..12. Volume ≈ 2.94 cm³.
- Materials: `8.8` (Steel, Mild lib), seal washers "Rubber" (separate from steel head? if multi-body needed keep 1 solid body by using steel for shank/head and noting bonded seal; simpler: single solid, seal portion included as part of solid, material steel mild, description mentions bonded seal NBR). **One body each.**

## 9. Assembly 00_Main_Assembly.iam
Placements: `scripts/placements.json` (39 occurrences: origin + local X/Y/Z axes in mm, mapping `global = origin + x*lx + y*ly + z*lz`).
Use `acomp.Occurrences.Add(path, matrix)` then `matrix.SetCoordinateSystem(tg.CreatePoint(ox/10, oy/10, oz/10), tg.CreateVector(lx...), tg.CreateVector(ly...), tg.CreateVector(lz...))` — OR place at identity and add constraints. **Ground the Housing.**
Apply functional constraints where practical (all must be healthy, no over-constraint):
- Cover: Mate cover underside with flange top face (Z=152) + flush/center (2 flush to housing side planes) or equivalent; cover is seated through the gasket (contact).
- Gasket: Mate onto groove bottom (Z=150.9) + centered.
- Retainers: Mate plate back face with wall face (X=±70 / Y=±60) + concentric/axis flush with seat axis (insert on seat bore edge or axis mate).
- Bearings: Mate outer ring inner face with boss shoulder face (X=50 / Y=39) + concentric with seat bore.
- Shafts: Mate collar face with bearing inner ring face (X=50 / Y=39) + concentric with journal/bearing bore.
- Screws: Mate head underside (or washer underside) with seat face + concentric shank with hole. Washers: Mate on cover top (Z=162).
- Drain plug: Mate seal underside with X=−70 face at (−70, 0, 29.5) + concentric. Breather: Mate seal with cover top (Z=162) + concentric.
If a constraint is redundant/conflicting, keep the occurrence matrix placement and add only the non-redundant constraints; report constraint count & health.
Verify:
- 39 occurrences, all referenced files resolved.
- `aDoc.ComponentDefinition.AnalyzeInterference(...)` (or equivalent) = **0 mm³**; document any contact-only items.
- RangeBox: X −100..100, Y −90..90, Z 0..~174 (cover top 162, breather top ≈174).
- BOM in assembly: 15 items (see `placements.json` → `bom`); set iProperties so BOM rows show Part Number / Description / Qty / Material.
- Export STEP: `05_Exports/00_Main_Assembly.step` (AP214) via `export_file(app, aDoc, path)`.
- Optional: exploded presentation/IPN or exploded display state for renders (see drawing task).

## 10. Drawings (04_Drawings; IDW + PDF + PNG; ISO first-angle, ISO 2768-mK general tolerance)
Use `inv_fast_draw.py` (checked dims with manifest) and `inv_templates.py`/`inv_drawing_kit.py`. Sheet size A2 for housing & assembly; A3 for the rest. Title block auto (ISO.idw template). English text on drawings.
1. `01_Housing.idw/.pdf/.png`: views front (−Y), side (+X), top, iso; **Section A-A** through input axis (plane Y=0 → shows both Ø80 seats, drain hole at Y=0) and **Section B-B** through output axis (plane X=0 → both Ø85 seats). Dimensions: base 200×180×12; 4×Ø13 pattern 170×150; body 140×120; overall body height 140 (Z 12..152); flange 150×130×10; 4×M8-6H↘14 (tap drill Ø6.8×16) pattern 120×100; groove centreline 98×78 R6 width 3.8 depth 1.1; window 87×67 R5; seats 2×Ø80H7 depth 20 / 2×Ø85H7 depth 21 with axis heights 100 and 68 from base underside (A), offset 32; bosses Ø100 / Ø106; drain M12×1.5-6H↘14 (Ø10.5×17) at (−X wall, Y=0, Z=29.5); M5↘8 (input, 8 places) / M5↘11 (output, 8 places); R2 base fillet, R3 boss roots, ribs 8 thick; chamfers 1. Material AlSi7Mg0.3-T6. GD&T (preliminary): A = base underside, B = top flange face (flatness 0.10), coaxiality Ø0.05 between each seat pair, perpendicularity/90°±0.1° between axes, position of axes ±0.1, Ra 1.6 seats, Ra 3.2 elsewhere machined. Notes: cast draft 1–2° not modeled; threads simplified (tap drill table).
2. `02_Top_Cover.idw/.pdf/.png` (A3): top/front/iso; 150×130×10 R8, 4×Ø9 at 120×100, M10×1.5 through at (34, 0), chamfer 1, flatness 0.10 underside, material.
3. `03_Bearing_Retainer.idw/.pdf/.png` (A3, both variants): two groups of views; input 100×84×6 R14 plate offset −2, hole Ø64, spigot Ø79.6/Ø64×2, 4×Ø5.5 on R45 45°; output Ø106×6, hole Ø70, spigot Ø84.6/Ø70×2, 4×Ø5.5 on R47.5 45°; material S235JR zinc; qty 2 each.
4. `00_Main_Assembly.idw/.pdf/.png` (A2, multi-sheet allowed): sheet 1 — assembly views + **Section A-A** showing bearing/shaft/retainer stack + overall dims 200×180×162 + axis direction arrows (INPUT along X, OUTPUT along Y, 90°, offset 32); sheet 2 — **exploded isometric** with **balloons 1..15** and **BOM table** (item, Part No, description, qty, material) + assembly notes (gasket in groove, bearings seated on shoulders, retainers 4×M5, cover 4×M8×25 + washers, drain/breather, service clearances). Exploded view: use Inventor Presentation (.ipn) or a separate exploded-display assembly if needed; fallback = exploded display assembly used only for the drawing view/renders (not part of 00_Main_Assembly.iam).
5. Optional: `04_Gasket.idw` (A3/A4) free + installed sections.

## 11. Renders (06_Renders, PNG ≥ 1400×900)
3–5 images from main views: (1) front iso, (2) rear iso, (3) cutaway/section view, (4) exploded view, (5) housing-only or top view. Use `iso_view`/`save_view_image` with clean background, or PyMuPDF renders of drawing sheets.

## 12. Reports / QA
- `07_Docs/Design_Report.pdf` (+ `.md`) — max 2 pages Persian: design basis, assumptions, EP-01 (shaft relief), EC-01 (groove 3.8×1.1), EA-1 (flange 10 + corner pads), materials, checks, limitations.
- `07_Docs/Assumption_Register.csv`, `07_Docs/BOM.csv` (from placements.json bom), `07_Docs/README.md` manifest.
- `Reports/QA_Report_RevC2.md` by independent QA auditor (Rev A report superseded and removed); closure notes `Reports/QA_Closure.md`.
- `05_Exports/00_Main_Assembly.step` (required), optional part STEPs, optional merged PDF package `05_Exports/Gearbox_Package.pdf`.

## 13. Verification gates (must be recorded with actual numbers)
- gb_preflight.py ALL OK (66 checks).
- Each part: 1 solid body (except none multi-body), bbox within ±0.3 mm of expected, volume within ±2 % of analytic value above (fillets/radii may reduce housing/cover slightly).
- Assembly: 39 occurrences, 15 BOM items, interference = 0 mm³, constraints healthy.
- Drawings: PDF 1 page per sheet set, dimension manifests all OK, PNG previews visually checked.
- Export STEP re-import/validate header & size (> 100 KB).

## 14. Known pitfalls (from project skills)
- Polymorphic COM returns: `cast(obj, "PartDocument")` etc.; `open_doc` returns concrete class.
- `Point`/`Vector` wrappers cannot be printed (`__str__` fails) — print `.X/.Y/.Z`.
- On XZ sketch plane: sketch x→X, y→Z; on YZ: x→Y, y→Z. Offset workplanes may flip normal — ALWAYS verify with `comp.RangeBox` after each extrude; wrong sign creates mirrored geometry.
- `FilletFeatures.AddSimple` needs an EdgeCollection (use `edge_collection(comp, edges)`). Fillet AFTER cuts; if an edge predicate yields 0 edges, print edge coordinates once and adjust.
- Extrude cut direction: check which side was cut via `info(comp)` volume change.
- Do NOT call `close_all(app)` in parallel-agent scripts — close only documents you created (by FullFileName).
- Drawings: `AddSectionView(parent, sketch, pos, style, scale, ...)` — see `scripts/gear_pump/probe_section.py`; `inv_fast_draw` checked dims (`ModelValue×10`, tolerance 0.02 mm) + `fail_dump`; multi-sheet PDF merges with PyMuPDF.
- Scripts must run at top level (no `if __name__ == "__main__"` needed when executed by the bridge; `inventor_bridge.py run script.py`).


---

# REV B ADDENDUM — Working worm-gear set + drive + analysis (2026-12-22)  [HISTORICAL - superseded by REV C / REV C2 where conflicting: drive parameter is d102, declared rating 0.16 kW, wheel is conjugate]

Rev A delivered the housing/cover/retainers/gasket/hardware plus **simplified layout shafts** (no gears; brief scope). On user request Rev B turns the assembly into a **working gearbox**:

## B1. Gear train (conceptual, fits the unchanged housing: a = 32 mm, 90° skew axes)
- Worm gear set, **left-hand pair**, module m = 2 mm, q = 12, z1 = 2 starts, z2 = 20 → **ratio 10:1**, lead angle 9.462°, lead 12.566 mm, d1 = 24 (tip 28, root 19.2), d2 = 40 (tip r 21.2 trimmed, root r 17.65), face width 18 mm, backlash 0.38 mm; tooth profile = simplified straight-flank 20° (functional mesh, not an involute rating model).
- `01_Models/05a_Input_Shaft.ipt` GB-105A **Rev B**: worm shaft with integral 2-start worm (X −14..+14), journals Ø40, collars Ø48, Ø18 necks, stubs Ø36; symmetric grooves (extended coil sweeps) → 2-fold symmetric worm pattern; volume 164.05 cm³, mass 1.288 kg (Steel, Mild).
- `01_Models/08_Worm_Wheel.ipt` GB-113: twisted-tooth wheel (5-section loft, twist −HELIX_K·z + 8.1° assembly phase baked), hub Ø34 × 20, bore Ø26, DIN 6885 keyway 8 × 3.3; volume 11.44 cm³, mass 0.1015 kg (Bronze, Cast).
- `01_Models/05b_Output_Shaft.ipt` GB-105B **Rev B**: stubs Ø40, journals Ø45, collars Ø54, body Ø40, shoulders Ø32, wheel seat Ø26 (Y −10..+10), keyseat 8 × 4 × 16; volume 212.43 cm³ (Steel, Mild).
- `02_Hardware/HW16_Key_8x7x16.ipt` GB-114: parallel key DIN 6885-A 8×7×16 (C45).
- Assembly mesh phases: worm occurrence rotated 131.0° about its axis; wheel phase baked in part; input +θ about +X → output +θ/10 about +Y (same sense).

## B2. Assembly (`03_Assembly/00_Main_Assembly.iam`) — 41 occurrences, 17 BOM items, 91 constraints
- Added constraints: `Worm_Wheel` Insert (hub rim circle r17 ↔ Output_Shaft shoulder circle r16 at local z=+10) + flush rotation lock; `Key_Wheel` 3 plane locks to Output_Shaft; **`Gear_Ratio_10to1`** native Rotate-Rotate constraint (input axis ↔ output axis, ratio 0.1, same direction); **`Drive_InputAngle`** Angle constraint (Input_Shaft XZ plane ↔ assembly XZ plane = 139.0°, parameter **d108**).
[HISTORICAL Rev B2 - drive parameter later renamed d102 in Rev C; values superseded] - Verified (`work/revB_drive_verification.json`): 0 unhealthy constraints, all DOF 0/0, driving d108 through −180..+180° (31 poses) gives ratio exactly 0.1000 with **0.000000 cm³ interference at every pose**; fine scan 180 poses × 1° worst 0.00000 cm³. STEP exported (2.27 MB, AP214).
- Operate: change parameter **d108** (or Drive constraint `Drive_InputAngle`).

## B3. Animation / renders
- `06_Renders/06_Gearbox_Working_Animation.gif` (100 frames, 10 s: worm 360° → output+wheel+key 36°, cutaway display `work/Animation_Display.iam`), stills `07..09_Working_Cutaway_theta*.png`.
- `03_Assembly/Exploded_Display.iam` rebuilt with Rev B parts (41 occurrences).

## B4. Analysis (mandatory per AGENTS rules)
- `06_Analysis/Torque_Report.md`, `Motion_Report.md`, `Stress_Report.md`, `FEA_Report.md`, `gearbox_calc.json`, `Stress/*`.
- Duty assumed: 0.25 kW @ 1400 rpm, η 0.80 → T1 1.705 N·m, T2 13.64 N·m, n2 140 rpm; peak 2×. Wheel hand bending 40.1 MPa (SF 4.24 rated / 2.12 peak); worm thread rough hand 200 MPa; Hertz contact ~498 MPa (watch: surface durability NOT CHECKED); bearings L10h > 3×10⁵ h; oil temperature rise 31.8 K → ≈57 °C. FEA values see Stress_Report / FEA_Report.
- **Not covered:** involute/AGMA gear rating, contact fatigue/wear/scuffing, shaft/bearing/housing FEA, thermal transient; gear teeth simplified straight-flank; see assumption register REVB-01..07.

## B5. Superseded Rev A items
- 05a/05b Rev A shafts + Rev A assembly/exploded/STEP/assembly drawing/BOM historically backed up (backup removed in the Rev C2 cleanup). Drawings `00..04` remain valid for housing/cover/retainers/gasket; the assembly drawing BOM (15 items) predates Rev B (17 items) — see Rev B addendum report/drawing for the gear-set items.


## REV B2 CORRECTION NOTE (2026-12-23)
Independent FEA caught two generator defects in Rev B: (1) wheel tooth taper inverted (tooth widened toward tip) -> corrected external taper + radial flank below base circle (root 4.66 mm -> tip 2.08 mm); (2) worm groove half-width wrong (3.33 mm) cutting away the crest -> corrected to pi*m/4+B/2 = 1.76 mm (crest r = 14.00). Corrected parts: 05a_Input_Shaft (169.35 cm3), 08_Worm_Wheel (11.83 cm3); assembly rebuilt and re-verified (91 constraints, drive param d108 = 139 deg, ratio 0.1000, max interference 5e-6 cm3 over +-180 deg). Corrected-geometry FEA at 0.25 kW: wheel root 78.0 MPa (SF 2.18 rated / 1.09 at 2x peak), worm root 40.6 MPa (SF 10.58 / 5.29). Declared continuous rating for as-built gears: P_in <= 0.21 kW @ 1400 rpm, T_out <= 11.8 Nm (wheel SF 2.52 rated / 1.26 peak, worm 12.2 / 6.1). See 06_Analysis/Stress_Report.md, Torque_Report.md, Motion_Report.md, FEA_Report.md (section 13), 07_Docs/RevC_Addendum.pdf.

---

# REV C ADDENDUM (2026-12-23) - defect closure after user review [rating values in C1 superseded by C2.2: final declared rating 0.16 kW]

Rev C closes the six defects listed by the user. Gear geometry (worm / wheel / output shaft) is unchanged from Rev B2; the assembly, retainers, materials, drawings, reports and added hardware were revised.

## C1. Declared rating made exact & consistent (defect 4) - NOTE: the 0.21 kW below was superseded by Rev C2 (see C2.2): the conjugate sharp-root wheel FEA supports 0.16 kW (T_out 8.73 N.m); 0.21 kW withdrew for the conjugate wheel.
- **P_in = 0.21 kW @ 1400 rpm, eta = 0.80 -> T_in = 1.433 N.m, T_out = 11.46 N.m, n_out = 140 rpm** (2x peak <= 0.42 kW / 22.92 N.m). The earlier mixed values (0.21 kW with T_in 1.48 N.m / T_out 11.8 N.m) were removed everywhere.
- Governing FEA capacity (wheel 2x peak SF >= 1.25): T2 <= 11.89 N.m = 0.218 kW -> the declared 0.21 kW sits at **96.4 %** of capacity.
- At the declared rating: wheel root 65.54 MPa (SF 2.59 rated / 1.30 at 2x peak), worm root 34.15 MPa (SF 12.6 / 6.33), wheel hand bending 33.68 MPa (SF 5.05), Hertz 456 MPa (watch, surface durability NOT CHECKED), key shear/bearing 6.89/15.74 MPa, shafts 1.25/3.32 MPa, bearing L10 2.73e7 h (6208) / 1.2e8 h (6209), oil loss 42 W -> dT 26.7 K (51.7 degC at 25 degC ambient). Source: `scripts/calc_gearbox.py` -> `06_Analysis/gearbox_calc.json`, reports `Torque_Report.md`, `Stress_Report.md`, `Motion_Report.md`.

## C2. Sealing & lubrication definition (defect 3)
- New hardware: 2x **GB-115** oil seal DIN 3760 36x52x7 NBR (input, `HW17_OilSeal_36x52x7.ipt`), 2x **GB-116** oil seal 40x55x8 NBR (output, `HW18_OilSeal_40x55x8.ipt`).
- Retainers GB-103A / GB-103B rebuilt: plate bore = seal seat **D52 H8 x 6** / **D55 H8 x 6**; spigot bores unchanged D64 / D70; volumes 39.597 / 41.669 cm3; masses 0.311 / 0.327 kg.
- Oil: **ISO VG 220 EP mineral worm-gear oil** (yellow-metal compatible, AGMA 5 EP / CLP 220 / CKD 220); fill **~0.40 L** to oil level **Z = 68** (wheel axis, half-immersed wheel); fill/level check through top cover breather/filler **GB-112** (X=34, Y=0) with dipstick: wet length 94 mm from cover top face Z=162; drain **GB-111** at Z=29.5; first oil change 300 h, then 2500-5000 h / 1 year per supplier. Production GB-112 shall be a vented breather (DIN 3401 type).
- An oil-level plug GB-117 was designed on the -X wall (Y=45, Z=68) but the live interference check showed a **0.886 cm3 real clash** with retainer GB-103A; pad/hole/plug were removed and the housing returned to 1232.99 cm3.
- Details, procedures and acceptance/status: `06_Analysis/Lubrication_Report.md`.

## C3. Custom material definitions (defect 5)
- Document-local custom materials assigned to every part (`scripts/ext_custom_materials.py`, log `work/ext_custom_materials2.log`, table `work/custom_materials.json`): AlSi7Mg0.3-T6 (2.67 g/cm3, E 71 GPa, nu 0.33, Rp0.2 220, Rm 300), CuSn12 (CuSn12-C) (8.8, 110, 0.33, 170, 300), C45 (1.0503) (7.85, 210, 0.30, 430, 650), S235JR (1.0038) (7.85, 210, 0.30, 235, 360), 100Cr6 (7.81, 210, 0.30, 1100, 1600), Steel 8.8 zinc (7.85, 200, 0.29, 640, 800), Steel 200 HV, NBR 70 Shore A (1.35).
- Properties are assumed handbook values; the materials are document-local copies (not added to the Inventor library) and their names now appear in part Material iProperty, BOM and drawings. Part masses changed accordingly (assembly 10.510 kg).

## C4. Assembly Rev C
- `03_Assembly/00_Main_Assembly.iam` rebuilt from `scripts/placements.py` (45 occurrences, 19 BOM items, **99 constraints** = 97 structural + `Gear_Ratio_10to1` ratio 0.1 + `Drive_InputAngle` = parameter **`d102`** = 139 deg). Mass 10.510 kg, bbox 200 x 180 x 174 mm.
- Verification (`work/asm_report.json` STATUS PASS; `work/revB_drive_verification.json`): all constraints healthy, DOF 0/0 except 4 rotating members, driven sweep -180..+180 deg ratio exactly 0.1000, max interference 5e-6 cm3 (contact graze), 0 real clashes. STEP `05_Exports/00_Main_Assembly.step` 2.42 MB AP214. `Exploded_Display.iam` rebuilt with 45 occurrences (seals and level-pad updated offsets).
- Kinematic fine scan of the gear pair unchanged (gear geometry identical to Rev B2).

## C5. Drawings (defects 1 and 6)
- `04_Drawings/00_Main_Assembly_Drawing.*` regenerated **Rev C**: 2 sheets A2; 19-item / 45-occurrence BOM, balloons 1..19 (wheel 16, key 17, seals 18-19), updated assembly notes (seal pressing, wheel/key mounting, lubrication & rating) and engineering data; 11 checked dims OK.
- `04_Drawings/03_Bearing_Retainer_Drawing.*` updated Rev C: seal seats D52 / D55 dimensioned, spigot bores D64 / D70 (hidden), notes and masses updated; 20 checked dims OK.
- New part manufacturing drawings: `05a_Input_Shaft_Drawing.*` (worm shaft GB-105A), `08_Worm_Wheel_Drawing.*` (GB-113), `05b_Output_Shaft_Drawing.*` (GB-105B, 21 checked dims), `HW16_Key_Drawing.*` (GB-114), `09_Oil_Seals_Drawing.*` (GB-115/GB-116 purchased part data sheet, 6 dims). See `07_Docs/README.md` for the full manifest and dims manifests.
- `01_Housing_Drawing`, `02_Top_Cover_Drawing`, `04_Gasket_Drawing` remain valid (housing geometry back to Rev A = 1232.99 cm3).

## C6. Conjugate profile and surface contact analysis (defect 2) - COMPLETED in Rev C2: the CAD wheel was rebuilt from the envelope (see C2.1)
- Delivered under `06_Analysis/TCA/`: the ZA worm flank envelope in the wheel body frame, contact lines/points over a mesh cycle, contact ratio, relative normal curvature, Hertz contact stress at 0.21 kW and 0.25 kW reference, comparison against the delivered simplified CAD tooth form, plots, results JSON and report `TCA_Report.md`; see that report for the honest verdict (what is proven analytically and whether/when the CAD gear solid remains simplified).

## C7. Documentation set refreshed
- `07_Docs/BOM.csv` (19 items, from placements.json), `Assumption_Register.csv` (REVC-01..08), `RevC_Addendum.md/.pdf` (retitled Rev C content), `README.md` manifest, `Reports/QA_Closure.md`, `05_Exports/Gearbox_Package.pdf`.



---

# REV C2 ADDENDUM (2026-12-23) - conjugate wheel rebuilt, re-FEA, durability & virtual validation

Follow-up to the Rev C defect closure (user requested the remaining NOT CHECKED / NOT DONE items):

## C2.1 Conjugate wheel rebuilt in CAD + re-verified
- `01_Models/08_Worm_Wheel.ipt` (GB-113) replaced by the true **conjugate** wheel: flank = TCA envelope of the ZA worm ridge flank (`06_Analysis/TCA/_core.py`), 11-section loft z -9..+9 (edge sections extended from |z|=8.4), 20x circular pattern, 0.285 mm/flank thinning (0.57 mm total backlash), radial root extension to RF2 17.65, tip RA2 21.2, sharp unfilleted root; hub D34x20, bore D26 H7, keyway 8x3.3, bore chamfer 0.8 unchanged; material CuSn12-C; volume **12.714 cm3**, mass **0.1119 kg**, 752 faces. Generator `scripts/conj_wheel_gen.py`, builder `scripts/ext_build_conj_wheel.py`.
- Mesh phase baked 0.000 deg: live zero-interference window vs worm [-0.812, +0.805] deg (centre -0.003 deg) = symmetric 0.57 mm backlash; assembly rebuilt (`scripts/build_assembly.py`, `ext_add_drive.py`, `ext_verify_revB.py`): **45 occurrences, 19 BOM items, 99 constraints, 0 unhealthy, 0 interference** over 31 driven poses -180..+180 deg, ratio exactly 0.1000, drive param **d102 = 139 deg**, mass **10.5176 kg**, bbox 200x180x174 mm, `00_Main_Assembly.step` 7 148 016 bytes. `Exploded_Display.iam` rebuilt. Assembly drawing & wheel drawing regenerated (11/11 and 8/8 dims OK).

## C2.2 Wheel FEA re-run & rating revised (honest re-rating)
- New conjugate wheel 3D FEA (gmsh + scikit-fem, M1 328 670 tets / 205 014 DOF): root **104.62 MPa** at 0.25 kW reference (p95 31.49, disp 3.736 um) -> SF **1.625 rated / 0.812 at 2x peak**; old straight-flank wheel 78.02 MPa (SF 2.18 / 1.09) -> **+34.1 %** because the conjugate tooth root is thinner (half-angle 5.03 deg vs 5.84 deg); mesh M0->M1 root +31.6 % (sharp-corner mesh-sensitivity). Worm unchanged 40.65 MPa (SF 10.58 / 5.29).
- **Declared continuous rating revised: P_in = 0.16 kW @ 1400 rpm -> T_in 1.091 N.m, T_out 8.73 N.m** (140 rpm; 2x peak <= 0.32 kW / 17.46 N.m); = 98.5 % of governing capacity 0.1625 kW (T2 <= 8.87 N.m); rated-only limit 0.203 kW. At 0.16 kW: wheel 66.96 MPa (SF 2.54 / 1.27), worm 26.02 MPa (SF 16.5 / 8.3), disp 2.39 um, Hertz hand 398 MPa / TCA pitch 309 MPa / TCA interior mean 464 MPa, loss 32 W -> dT 20.4 K (45.4 degC at 25 degC). At 0.21 kW: wheel 87.88 MPa -> SF 1.93 / 0.97 FAIL (0.21 kW withdrawn for the conjugate wheel). At 0.25 kW: FAIL both criteria.
- Root fillet R0.4-0.6 mm + tip/end relief recommended to restore >= 0.21 kW and to remove the TCA root-end pressure spikes (re-FEA required).

## C2.3 Durability, lubrication film, thermal & virtual validation (replaces NOT CHECKED items by screening, tests still NOT RUN)
- `06_Analysis/Lubrication_Thermal_Film_Report.md` (+ calc_lubrication.py, json, 2 plots): v1 1.759, v2 0.293, vs 1.784 m/s, entrainment u 0.289 m/s; eta(51.7 degC) 116.8 cSt; Dowson-Higginson h_min 0.220-0.249 um at pitch -> lambda 0.20-0.22 (0.08-0.24 over contact) = boundary/mixed, EP oil essential; flash (Jaeger) +11/19/26 K at pitch, max contact ~122 degC (mu 0.07) vs 250-350 degC assumed limit -> PASS analytical; eta_mesh 0.763 / eta_total 0.751 at mu 0.05 (0.80 needs mu 0.037) -> WATCH; mu 0.05 friction integral 55 W at 0.21 kW -> sump ~60 degC.
- `06_Analysis/Durability_Rating_Report.md` (+ calc_rating_fatigue.py, json, 2 plots): simplified ISO/TR 14521-style contact: sigma_HP,eff 439 MPa, at 20 000 h 407.8 MPa (336-480); S_H at 0.21 kW: pitch 354 MPa 1.15 (infinite), hand 456 MPa 0.89 (~9 120 h), interior mean 532 MPa 0.77 (~3 130 h), root-end peaks 1023-1136 MPa 0.33-0.40 (6-75 h); at 0.25 kW worse (interior mean 580 MPa life 1 700 h) -> **FAIL at 20 000 h for interior/peak pressures, WATCH at pitch**; wear (Archard, K 1e-6..1e-4): 3.92 mm3/h, 0.2 mm flank wear in 6.6 h (K 1e-6) at 0.21 kW -> WATCH/NOT VERIFIED BY TEST; cyclic bending: wheel rated 65.5-67 MPa infinite, 2x peak 131-134 MPa 48-161 h without fillet (PASS predicted after R0.4-0.6 fillet 85-98 MPa), worm infinite -> rated PASS / peak WATCH.
- `06_Analysis/Virtual_Test_Report.md` (+ calc_virtual_tests.py, json, 2 plots): thermal lumped C 7235 J/K, tau 76.7 min, t50 53.2 min, t80 123.5 min; steady rated 51.7/66.7/81.7 degC and 2x 78.4/93.4/108.4 degC at 25/40/55 degC ambient; max continuous ambient 63.3 degC (42 W) / 36.6 degC (84 W); seals speeds 2.64/0.29 m/s vs 10-12 limit, head 2.32 mbar, interference 0.10 mm, lip heat 1.3-7.9 W input seal; bearings 6208 dn 56 000 / 6209 6 300, viscosity ratio 9.0/2.3 at rated; unvented breather overpressure 9.1-13.0 kPa -> vented GB-112 required; oil oxidation life estimate 52 degC 55 300-162 900 h, 78.4 degC 5 980-13 330 h -> WATCH; virtual leak 0.05 mm gap 1.36 mL/h; full executable leak/run-in/load-step/overload test protocol + acceptance criteria + record sheet; physical tests **NOT RUN (no hardware)**.

## C2.4 Still open
- Root fillet/relief redesign + re-FEA; contact/wear/fatigue rig tests; physical leak/run-in/life tests; independent QA re-audit of Rev C/C2 (see `Reports/`).
