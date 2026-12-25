# Motion & Function Report — Working Gearbox Assembly (Project 01, Rev C2)

Status: **PASS** (live Inventor 2027 assembly + independent kinematic sweeps ±180° + animation).

## 1. Function implemented
- **Input:** worm shaft `05a_Input_Shaft.ipt` (GB-105A): integral **2-start left-hand ZA worm**, m = 2 mm, q = 12 (pitch Ø24, tip Ø28, root Ø19.2, threaded length 28 mm, lead 12.566 mm, groove half-width 1.76 mm at pitch), journals Ø40 in 2× 6208, collars Ø48, Ø18 necks, seal journals Ø36; volume 169.35 cm³, material C45.
- **Output wheel (Rev C2 CONJUGATE):** `08_Worm_Wheel.ipt` (GB-113): z2 = 20, m = 2 mm, face 18 mm, **tooth flank generated as the TCA envelope of the ZA worm ridge flank** (11-section loft z −9…+9, 20× circular pattern, 0.285 mm/flank thinning = 0.57 mm total backlash, radial root extension to r 17.65, tip r 21.2, sharp unfilleted root), hub Ø34 × 20, bore Ø26 H7 + DIN 6885 keyway 8 × 3.3; volume **12.714 cm³**, mass **0.1119 kg** (CuSn12-C); mesh phase baked 0° (zero-interference window ±0.81° centred at −0.003°).
- **Shaft 2:** `05b_Output_Shaft.ipt` (GB-105B): wheel seat Ø26 between Ø32 shoulders, bearing seats Ø45, collars Ø54, seal journals Ø40, keyseat 8 × 4 × 16; torque through parallel key `HW16_Key_8x7x16.ipt` (GB-114, C45) in both keyways. Volume 212.43 cm³.
- **Sealing & lubrication:** 2× oil seal 36×52×7 (GB-115) in the Ø52×6 seats of input retainers GB-103A, 2× oil seal 40×55×8 (GB-116) in the Ø55×6 seats of output retainers GB-103B; fill ≈ 0.40 L ISO VG 220 EP mineral oil to level Z = 68 (wheel axis), filled/checked through the cover breather-filler port GB-112 (dipstick 94 mm from cover top face), drained at GB-111 (Z = 29.5). Details: `Lubrication_Report.md`.
- **Power flow:** input worm (about global X, Y=0, Z=100) → wheel teeth (conjugate contact) → wheel + key → output shaft (about global Y, X=0, Z=68; 90° shaft angle, 32 mm offset).

## 2. Assembly constraints (live `00_Main_Assembly.iam`, 45 occurrences, 19 BOM items)
| Group | Count | Health |
|---|---|---|
| Structural constraints (housing/cover/retainers/bearings/shafts, wheel hub Insert & flush, key plane locks, 4 seal Insert constraints, fasteners, plugs) | 97 (24 Mate, 38 Flush, 35 Insert) | all UpToDate, 0 rejected |
| `Gear_Ratio_10to1` — native **Rotate-Rotate** constraint, Input_Shaft axis ↔ Output_Shaft axis, ratio **0.1**, same direction | 1 | healthy |
| `Drive_InputAngle` — Angle constraint, Input_Shaft XZ plane ↔ assembly XZ plane = **139.0°**, parameter **`d102`** | 1 | healthy |
| **Total** | **99, 0 unhealthy** | DOF: all occurrences 0/0 except the 4 rotating members (1 rotational DOF each, coupled by the drive) |

## 3. Kinematics evidence (Rev C2 assembly rebuilt from placements, 2026-12-23)
- `work/asm_report.json` **STATUS PASS** (13/13 checks): 45 occurrences, 19 BOM items (quantities match), all constraints healthy, DOF as expected, bbox 200 × 180 × 174 mm, **0 interference (no slivers)**, mass **10.5176 kg**, reopen persistence PASS.
- `work/revB_drive_verification.json` (Rev C2 rebuild): drive parameter `d102` = 139.0°, 31 poses −180…+180° → **θ_out/θ_in = 0.1000 exactly** at every pose, wheel + key follow the output shaft, **max interference 0.000000 cm³**, 0 unhealthy constraints, STEP `05_Exports/00_Main_Assembly.step` = **7 148 016 bytes** (larger due to the 752-face conjugate wheel).
- Independent phase scan of the new wheel against the worm: zero interference over δ ∈ [−0.812°, +0.805°] (δ measured about the wheel axis), centre −0.003° → the 0.57 mm backlash is split symmetrically between the two flanks at the assembled phase (`work/conj_phase_scan.json`, `work/conj_phase_fine.json`).
- Sign convention: input +θ about +X → output +θ/10 about +Y (same sense; left-hand worm + left-hand wheel).
- Build history: Rev C (seals/retainers) first had an oil-level plug GB-117 that clashed 0.886 cm³ with the input retainer; plug/pad/hole removed (oil level check via GB-112). Rev C2 replaced the straight-flank wheel with the conjugate wheel; the phase-0 conjugate profile meshed with zero interference without changing the worm.

## 4. How to see it working
1. Open `03_Assembly/00_Main_Assembly.iam` in Inventor 2027.
2. In **Parameters** (fx) change **`d102`** (e.g. 139° → 175°): the worm turns and the output shaft + conjugate wheel + key follow at exactly 1/10 with zero interference; all 99 constraints stay healthy over the full ±180° verified range (360° by symmetry).
3. Or right-click constraint **`Drive_InputAngle`** → **Drive**.
4. Recorded animation: `06_Renders/06_Gearbox_Working_Animation.gif` (100 frames, cutaway; made before the Rev C2 wheel rebuild, so the wheel teeth in the GIF are the old straight-flank form — kinematics/ratio identical) + stills 07–09. Rev C2 stills 01/04 updated from the new assembly previews.

## 5. Deliverables (Rev C2)
| File | Content |
|---|---|
| `03_Assembly/00_Main_Assembly.iam`, `05_Exports/00_Main_Assembly.step` | 45 occ, 19 BOM, 99 constraints, conjugate wheel, seals, revised retainers; STEP 7.15 MB |
| `03_Assembly/Exploded_Display.iam` | exploded display rebuilt with Rev C2 parts (45 occ; not a BOM item) |
| `04_Drawings/00_Main_Assembly_Drawing.*` | Rev C2: 2 sheets A2, 19-item BOM, 19 balloons, seal/lubrication notes, declared rating 0.16 kW / T_out 8.73 N·m, mass 10.52 kg; 11/11 dims OK |
| `04_Drawings/08_Worm_Wheel_Drawing.*` | Rev C2: conjugate wheel, 8/8 dims OK, mass 0.112 kg |
| `06_Renders/01_Assembly_ISO_Front.png`, `04_Exploded_ISO.png` | Rev C2 shaded previews |

## 6. Motion limits / notes
- Continuous-rotation shafts & gears: full 360° input sweep verified (±180° driven, 31 poses); no rotational stop (correct for continuous rotation); axial/radial location by shoulders, collars and bearings; wheel locked to output shaft by key + hub Insert + flush constraints + key plane locks.
- Conjugate mesh: total backlash 0.57 mm at pitch (0.285 mm/flank thinning of the envelope flank; worm groove widened 0.38 mm); contact line pattern, contact ratio 1.58 and Hertz pressure in `TCA/TCA_Report.md`.
- Strength rating after conjugate rebuild + re-FEA: **declared continuous P_in = 0.16 kW @ 1400 rpm → T_out = 8.73 N·m** (wheel root FEA 66.96 MPa, SF 2.54 rated / 1.27 at 2× peak); the previous 0.21 kW is not supported by the conjugate wheel FEA without a root fillet. See `Stress_Report.md`, `Torque_Report.md`, `Durability_Rating_Report.md`.
- Rev B1 defects (inverted wheel taper & wide worm grooves) were superseded by Rev B2; Rev C2 delivers the true conjugate wheel. Historical backups were removed in the Rev C2 cleanup.
