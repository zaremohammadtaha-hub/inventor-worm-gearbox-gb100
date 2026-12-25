# Lubrication & Sealing Report — GB-100 Worm Gearbox (Rev C2)

Status: **DEFINED in CAD and documents** (seals + seats + fill/level/drain definition); **leak/life tests NOT RUN** (no hardware). Related: `Motion_Report.md` (assembly state), `Torque_Report.md §5` (thermal), drawings `03_Bearing_Retainer_Drawing` (Rev C), `09_Oil_Seals_Drawing`, `00_Main_Assembly_Drawing` (sheet 1 notes 9, sheet 2 BOM items 18–19).

## 1. Why this revision (defect closed)
Rev B2 had no lubrication or sealing definition: shaft passages through the retainers were open bores (Ø64 / Ø70), no oil seals, no oil type/level/fill definition, no inspection method. Rev C closes this:
| Item | Rev C definition | CAD / document evidence |
|---|---|---|
| Oil seals | 2× **GB-115** oil seal DIN 3760 / ISO 6194 **36×52×7** NBR (input shaft) + 2× **GB-116** oil seal **40×55×8** NBR (output shaft) | `02_Hardware/HW17_OilSeal_36x52x7.ipt` (7.661 cm³), `HW18_OilSeal_40x55x8.ipt` (8.853 cm³), NBR 70 Shore A |
| Seal seats | Input retainers GB-103A: plate bore **Ø52 H8 × 6** (seal seat); output retainers GB-103B: plate bore **Ø55 H8 × 6**; spigot bores unchanged Ø64 / Ø70 (clear the seal body) | `01_Models/03a_Bearing_Retainer_Input.ipt` (39.597 cm³), `03b_Bearing_Retainer_Output.ipt` (41.669 cm³); drawing 03 Rev C |
| Seal journals | Worm shaft GB-105A ends Ø36 × 18 (z ±68…±86); output shaft GB-105B ends Ø40 × 24 (z ±58…±82) | drawings 05a / 05b |
| Oil grade | **ISO VG 220 EP mineral worm-gear oil** (AGMA 5 EP; DIN 51517-3 CLP 220 or ISO 12925-1 CKD/CKC 220; EP additive package must be **yellow-metal compatible** — CuSn12 bronze wheel) | This report; drawings 00 and 09 |
| Oil quantity / level | **≈ 0.40 L** to oil level **Z = 68 mm** above the base underside (= output/wheel axis; wheel dipped ≈ 21.8 mm = half of its radius) | Calculated §3 |
| Fill / level / drain | Fill and level check through the top cover breather/filler port **GB-112** (M10×1.5 at X=34, Y=0, cover top Z=162) with a dipstick (wet length **94 mm** from cover top face); drain through **GB-111** (M12×1.5, −X wall, Y=0, Z=29.5) | `00_Main_Assembly_Drawing` sheet 1 notes; this report |
| Breather | Production part for GB-112 shall be a **vented breather** (DIN 3401 type) — the simplified CAD solid has no vent hole; venting is required for thermal expansion air | BOM / drawing note |

## 2. Oil selection
| Property | Requirement | Reason |
|---|---|---|
| Viscosity grade | ISO VG 220 (η40 ≈ 220 mm²/s; η100 ≈ 19 mm²/s) | Worm sliding velocity at 1400 rpm: v_s ≈ 2.0 m/s, lead angle 9.46°, CuSn12 / C45 pair, oil sump ≈ 52 °C at rated load → η at operating temperature gives λ ≈ 0.5–1.0 (mixed/boundary-to-EHD), η_mesh ≈ 0.75–0.85 consistent with the assumed η = 0.80 |
| Base oil / type | Mineral, worm-gear oil with EP/AW additives (S-P), anti-oxidation, anti-foam, demulsifying | High sliding ratio + bronze wheel; EP must not corrode copper alloys (yellow-metal safe, ASTM D130 ≤ 1b) |
| Standards | AGMA 9005-E02 5 EP; ISO 12925-1 CKD 220 (or CKC 220); DIN 51517-3 CLP 220 | Procurement specification; brand chosen by supplier |
| Service temperature | Sump −10 … +90 °C (limit 90 °C); rated steady sump ≈ 45.4 °C at 25 °C ambient for the 0.16 kW declared rating (32 W, η = 0.80); 51.7 °C on the withdrawn 0.21 kW basis; 52–60 °C with μ = 0.05 friction integral (`Lubrication_Thermal_Film_Report.md`) | `gearbox_calc.json` thermal_declared (42 W loss, ΔT 26.7 K, h = 12 W/m²K assumed) |
| Compatibility | Compatible with NBR 70 Shore A seals/gasket | Seal material |
| Oil change | First change after 300 h run-in; then every 2500–5000 h or 1 year (whichever first), or per oil supplier / oil analysis | Maintenance instruction (assumed, to be confirmed by supplier) |

## 3. Oil volume calculation (level Z = 68)
| Element | Volume (cm³) |
|---|---|
| Gross cavity below Z = 68: inner 124 × 104 mm minus R5 inner corners (12874.5 mm²) × (68 − 24 = 44 mm) | 566.5 |
| − lower half of output shaft (axis at Z = 68; half of 212.43 cm³) | −106.2 |
| − wheel material below axis (half of wheel outside the shaft) | −0.6 |
| − bearing bosses protruding into cavity below Z = 68 (2× Ø106/Ø85 × 13 at Y walls ≈ 41 cm³; 2× Ø100/Ø80 × 12 at X walls partial ≈ 23 cm³) | −64 |
| − corner fillets / small features (≈ 5 cm³) | −5 |
| **Net oil volume at Z = 68** | **≈ 0.39–0.40 L** |
The worm (axis Z = 100, tip radius 14 → lowest point Z = 86) runs **above** the oil surface and is lubricated by splash/fling from the partially immersed wheel. The fill quantity is therefore controlled **by level (dipstick), not by volume**; 0.40 L is the nominal service fill.

## 4. Fill / level-check / drain procedure
1. Place the gearbox on a level surface (base underside horizontal).
2. Remove the breather/filler plug **GB-112** from the top cover (X = 34, Y = 0). If the unit is new, pour in ≈ 0.35 L of the specified oil first to avoid overfill.
3. Check with a clean dipstick inserted vertically through the GB-112 port: oil level is correct when the wet length measured **from the cover top face (Z = 162)** is **94 mm** (oil surface Z = 68 ± 2 mm). Top up until correct.
4. Refit GB-112 with its bonded seal (hand tight + 1/4 turn; do not over-torque the Al thread).
5. Run the unit without load for 5 min at input speed, stop, wait 5 min for drain-back, re-check level and top up.
6. Oil change: warm up the unit, remove drain plug **GB-111** at the lowest point (−X wall, Z = 29.5), drain completely into a tray, refit GB-111 with a new bonded seal, refill as above. Dispose of used oil per local regulations.
7. Monthly: check level and look for leaks at seals, gasket and plugs. Visual oil condition: replace if milky (water) or heavily discoloured.

## 5. Sealing system (oil retention)
| Location | Seal | Seat / shaft | Assembly rule |
|---|---|---|---|
| Input shaft, +X and −X retainers | GB-115 36×52×7 NBR, DIN 3760 B (single lip + garter spring) | Retainer seat Ø52 H8 × 6 (Ra 1.6); shaft journal Ø36 h11, Ra 0.4 plunge ground | Press square, **lip toward oil side**, outer face flush with retainer outer face; 1 mm of the 7 mm body projects into the Ø64 spigot bore |
| Output shaft, +Y and −Y retainers | GB-116 40×55×8 NBR, DIN 3760 B | Retainer seat Ø55 H8 × 6; shaft journal Ø40 h11, Ra 0.4 plunge ground | Press square, lip inward, outer face flush; 2 mm of the 8 mm body projects into the Ø70 spigot bore |
| Housing–cover joint | GB-104 NBR 70 flat gasket 2.4×1.5 free in groove 3.8×1.1 (squeeze 26.7 %) | Machined groove on flange top Z = 150.9 | Clean faces, gasket in groove, no sealant required |
| Drain plug GB-111 / breather GB-112 | Bonded seal (NBR) under hex head (simplified solid) | M12×1.5 / M10×1.5 tapped pads | New bonded seal at each refit |
| Output shaft internal leakage path | Oil reaching bearing cavities is blocked by the lip seals at the retainer outer side; the spigot bore Ø64/Ø70 is relieved so the seal body does not touch rotating parts | — | — |

## 6. Verification and acceptance criteria
| Check | Method | Acceptance | Status |
|---|---|---|---|
| Seal seating / no interference | Live assembly interference check + swept drive ±180° | 0 real clashes, 0 slivers (max interference 0 cm³; Rev C2 assembly) | **PASS** (`work/revB_drive_verification.json`) |
| Seal / shaft interface geometry | CAD check: shaft Ø36 / Ø40 journals pass through Ø52/Ø55 seats with 1–2 mm body in clear spigot bore Ø64/Ø70 | Clearance ≥ 7 mm radially | **PASS** (CAD) |
| Static oil tightness | 30 min standing filled at Z = 68, no wet spots at seals, gasket, plugs | No leakage | **NOT RUN** (no hardware) |
| Dynamic leak test | 10 min run-in at rated speed; no drips at seals | No leakage | **NOT RUN** |
| Run-in temperature | 30 min no-load run-in, measure sump/housing | < 80 °C | **NOT RUN** (predicted +1.65 K in 30 min at 8 W; rated steady 45.4 °C at 0.16 kW and 25 °C ambient) |
| Oil life / seal life / wear / pitting | Analytical screening (`Durability_Rating_Report`, `Lubrication_Thermal_Film_Report`, `Virtual_Test_Report`) + long-term test | Per supplier / rating standard | **ANALYSED (screening) — NOT VERIFIED BY TEST; rig test NOT RUN (hardware)** |
| Thermal transient, breather flow rate | Lumped thermal model + isochoric overpressure (`Virtual_Test_Report`) | τ = 76.7 min; unvented Δp 9.1–13.0 kPa → vented GB-112 required | **ANALYSED (virtual) — physical test NOT RUN** |

## 7. Files
- Parts: `02_Hardware/HW17_OilSeal_36x52x7.ipt` (GB-115), `02_Hardware/HW18_OilSeal_40x55x8.ipt` (GB-116); modified `01_Models/03a_Bearing_Retainer_Input.ipt`, `03b_Bearing_Retainer_Output.ipt`.
- Drawings: `04_Drawings/03_Bearing_Retainer_Drawing.pdf` (Rev C, seal seats), `04_Drawings/09_Oil_Seals_Drawing.pdf` (data sheet), `04_Drawings/00_Main_Assembly_Drawing.pdf` (notes 9/10, BOM items 18–19).
- Assembly: `03_Assembly/00_Main_Assembly.iam` (45 occurrences, 19 BOM items), `05_Exports/00_Main_Assembly.step`.
- Note: an oil-level plug GB-117 was designed on the −X wall and removed after the live interference check showed a 0.886 cm³ clash with retainer GB-103A; the level is checked at the top filler port with the dipstick method (§4).
