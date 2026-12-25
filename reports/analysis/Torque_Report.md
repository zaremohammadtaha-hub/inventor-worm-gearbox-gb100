# Torque, Power & Load Assessment — Right-Angle (Worm) Gearbox (Project 01, Rev C2)

Values from `scripts/calc_gearbox.py` → `06_Analysis/gearbox_calc.json`. Companion reports: `Stress_Report.md`, `Motion_Report.md`, `Lubrication_Report.md`, `TCA/TCA_Report.md`, `Durability_Rating_Report.md`, `Lubrication_Thermal_Film_Report.md`, `Virtual_Test_Report.md`.

**Rev C2 change (honest re-rating):** the worm wheel `08_Worm_Wheel.ipt` was rebuilt with the true **conjugate** tooth flank (TCA envelope of the ZA worm, 0.285 mm/flank thinning, sharp unfilleted root). The re-run 3D FEA of this wheel gives **104.62 MPa** root stress at the 0.25 kW reference (SF 1.625 rated / 0.812 at 2× peak), 34 % higher than the old simplified straight-flank wheel (78.02 MPa, SF 2.18 / 1.09) because the conjugate tooth is thinner at the root. The declared continuous rating supported by the as-built conjugate wheel is therefore **P_in = 0.16 kW @ 1400 rpm → T_in = 1.091 N·m, T_out = 8.73 N·m** (governing 2× peak criterion: T2 ≤ 8.87 N·m = 0.1625 kW; rated-only limit 0.203 kW). The previous 0.21 kW (11.46 N·m) applied to the simplified straight-flank wheel and is **not** supported by the conjugate-wheel FEA without a root fillet/relief redesign.

## 1. Gear train (Rev C2)
| Parameter | Value | Source |
|---|---|---|
| Type | Cylindrical worm gear set, ZA worm 2-start, left-hand pair | Rev B design |
| Module `m` / worm quotient `q` | 2.0 mm / 12 → d1 = 24 mm (tip 28, root 19.2) | DERIVED to fit a = 32 mm |
| Starts `z1` / wheel teeth `z2` | 2 / 20 → **ratio i = 10 : 1**, lead angle 9.462°, lead 12.566 mm | DERIVED |
| Centre distance `a = m(q+z2)/2` | 32.0 mm (= brief axis offset) | SPECIFIED offset 32 |
| Wheel (Rev C2) | d2 = 40 mm; tip r 21.2, root r 17.65, face 18 mm; **conjugate flank = TCA envelope of the ZA worm ridge flank** (11-section loft, 20× pattern), thinned 0.285 mm/flank (0.57 mm total backlash), radial root extension, sharp unfilleted root; volume 12.714 cm³, mass 0.1119 kg | DERIVED (`TCA/TCA_Report.md`, `ext_build_conj_wheel.py`) |
| Materials (custom document-local definitions) | Worm C45 (1.0503, Rp0.2 430 MPa); Wheel CuSn12-C (Rp0.2 170 MPa, Rm 300 MPa); Key C45; Housing/Cover AlSi7Mg0.3-T6; Retainers S235JR; Bearings 100Cr6; Hardware Steel 8.8; Seals/gasket NBR 70 Shore A | ASSUMED allowables (register REVC-05) |
| Kinematics | input +θ about +X → output +θ/10 about +Y; native Rotate-Rotate ratio 0.1 + Angle drive `d102` = 139° | VERIFIED (`Motion_Report.md`: 45 occ, 99 constraints, ratio 0.1000, max interference 0) |

## 2. Duty
| Item | Reference FEA case | **Declared continuous rating (Rev C2, conjugate wheel)** | Previous straight-flank wheel (superseded) |
|---|---|---|---|
| Input power / speed | 0.25 kW, 1400 rpm | **0.16 kW, 1400 rpm** | 0.21 kW |
| Input torque T1 | 1.705 N·m | **1.091 N·m** | 1.433 N·m |
| Output torque T2 (η = 0.80, n2 = 140 rpm) | 13.64 N·m | **8.73 N·m** | 11.46 N·m |
| Peak factor | 2.0 | 2.0 (≤ 0.32 kW / 17.46 N·m short-time) | 2.0 |
| Governing check | wheel root FEA SF 1.625 rated / 0.812 peak → both fail | **SF 2.54 rated / 1.27 at 2× peak → PASS** (98.5 % of the 0.1625 kW governing capacity) | SF 2.52 / 1.26 (straight-flank wheel only) |

## 3. Gear forces
| Force | Formula | Declared 0.16 kW (N) | 0.25 kW reference (N) |
|---|---|---|---|
| Wheel tangential `Ft2` = worm axial `Fa1` | 2·T2/d2 | 436.6 | 682.1 |
| Radial `Fr2 = Fr1` | Ft2·tan 20° | 158.9 | 248.3 |
| Wheel axial `Fa2` = worm tangential `Ft1` | 2·T1/d1 | 91.0 | 142.1 |

## 4. Verdict table (declared 0.16 kW / T_in 1.091 N·m / T_out 8.73 N·m)
| Check | Load / result | Capacity / allowable | SF / margin | Verdict |
|---|---|---|---|---|
| Wheel tooth root — 3D FEA of the **conjugate wheel** (M1, sharp unfilleted root) | **66.96 MPa** rated; 133.91 MPa at 2× peak (0.25 kW: 104.62 / 209.24 MPa) | Rp0.2 = 170 MPa | **2.54** rated / **1.27** at 2× | **PASS at 0.16 kW**; at 0.21 kW: 87.88 MPa → SF 1.93 / 0.97 → **FAIL**; at 0.25 kW ref: SF 1.625 / 0.812 → **FAIL** (reason for derating) |
| Worm thread root — 3D FEA (unchanged worm) | **26.02 MPa** rated; 52.03 MPa at 2× | 430 MPa | 16.5 / 8.3 | **PASS** |
| Wheel root fillet option (not built) | R0.4–0.6 expected −20…−35 % peak → SF rated ~2.2–2.5, peak ~1.1–1.3 | — | — | recommended to restore ≥0.21 kW (needs re-FEA) |
| Wheel tooth bending — hand Lewis (old straight-flank root, reference only) | 25.66 MPa | 170 MPa | 6.63 | PASS (FEA governs; conjugate root is thinner) |
| Hertzian contact — hand line contact (L = 10 mm, E* = 80.4 GPa, R_eq 7.5 mm) | **398 MPa** (498 MPa at 0.25 kW) | CuSn12 surface durability (400–500 MPa assumed) | ~1.0 | **WATCH / NOT VERIFIED BY TEST** (see next rows) |
| TCA Hertz pressure on the conjugate flank | pitch **309 MPa**; interior per-phase mean max **464 MPa**; root-end peak **893 MPa** (at 0.21 kW: 354 / 532 / 1023 MPa) | as above | — | WATCH — local root-end spike requires tip/end relief; pitting/wear life NOT VERIFIED BY TEST |
| EHL film / lubrication regime (`Lubrication_Thermal_Film_Report.md`) | h_min 0.220–0.249 µm at pitch → λ ≈ 0.20–0.22 (boundary/mixed; 0.08–0.24 over all TCA points) | λ ≥ 1 for full film | — | **FAIL for full-film EHL → boundary/mixed; EP oil essential** |
| Flash temperature (Jaeger, μ 0.03/0.05/0.07) | +11/19/26 K at pitch; worst TCA point +19/31/44 K → max contact ≈ 122 °C | assumed scuffing limit 250–350 °C | > 2× margin | PASS analytical (NOT VERIFIED BY TEST) |
| Efficiency / loss budget | η_mesh = 0.763, η_total ≈ 0.751 at μ = 0.05; η 0.80 requires μ ≈ 0.037 | declared η 0.80 | — | **WATCH** (0.80 optimistic; at μ = 0.05 loss ≈ 55 W at 0.21 kW → sump ≈ 60 °C, still < 90 °C) |
| Contact / pitting rating (simplified ISO/TR 14521-style, `Durability_Rating_Report.md`) | at 0.21 kW: S_H 1.15 pitch (infinite), 0.77 interior mean (life 3 130 h), 0.33–0.40 at root-end peaks (life 6–75 h); at 0.25 kW worse (S_H 0.70, 1 700 h); at 0.16 kW: ×(0.16/0.21)^0.5·… → higher S_H, life scales (σ^−7): interior mean life ≈ 3 130×(0.21/0.16)^3.5 ≈ 8 100 h still < 20 000 h at interior mean pressure | 20 000 h | — | **FAIL at 20 000 h for interior-mean/peak stresses; WATCH at pitch; relief + fillet + test required** |
| Wear (Archard estimate, K = 1e-6…1e-4) | K = 1e-6: 3.9 mm³/h → 0.2 mm flank wear in ~6.6 h at 0.21 kW (K = 1e-4 → 0.07 h); 20 000 h at 0.2 mm requires K ≤ 3.3e-10 | 0.2 mm flank wear / 20 000 h | — | **WATCH / NOT VERIFIED BY TEST** (K must be measured; EP oil & running-in critical) |
| Cyclic bending fatigue (`Durability_Rating_Report.md`) | wheel 66.96 MPa rated → under σ_FL 105–135 MPa: rated pass/infinite; 2× peak 133.9 MPa → 48–161 h (infinite only if σ_FL > 134 MPa); worm 26–52 MPa ≪ 228–293 MPa → infinite | 20 000 h | — | PASS rated; **WATCH at 2× peak** (Miner 90/10: 485–1 614 h at 0.21 kW; fillet needed) |
| Output shaft torsion Ø26 / input Ø18 | 2.53 / 0.95 MPa | C45 shear ≫ 150 MPa | ≫ 50 | PASS |
| Parallel key 8×7×16 shear / bearing | 5.25 / 11.99 MPa | ≈ 174 MPa allowable shear (assumed) | 33 | PASS |
| Bearings 6208 (2×, input) | Fr each = 91.5 N; P_eq = 0.188 kN | C = 32.5 kN | L10h ≈ 6.2×10⁷ h at 1400 rpm | PASS |
| Bearings 6209 (2×, output) | Fr each = 232.3 N; P_eq = 0.267 kN | C = 35.1 kN | L10h ≈ 2.7×10⁸ h at 140 rpm | PASS |
| Seals / breather / thermal transient (`Virtual_Test_Report.md`) | seal speeds 2.64 / 0.29 m/s (limit 10–12); head 2.3 mbar; τ = 76.7 min; rated 32 W → ΔT 20.4 K → 45.4 °C at 25 °C ambient (at μ = 0.05 loss 42 W → ~52 °C); unvented overpressure 9–13 kPa → vented breather GB-112 required | 90 °C limit; DIN 3760 | — | PASS analytical; leak/run-in/life **NOT RUN (hardware)** |
| Cover screws 4× M8 8.8 | T_tight ≈ 22.8 N·m guidance (K = 0.20, F_pre = 14.3 kN) | 14 mm Al engagement | — | Guidance only (ASSUMED) |

## 5. Thermal (steady state, natural convection, h = 12 W/m²K, A = 0.131 m²)
| Item | Declared 0.16 kW (η = 0.80) | With μ = 0.05 friction integral (scaled) | 0.25 kW reference |
|---|---|---|---|
| Power loss | 32.0 W | ≈ 42 W (55.0 W at 0.21 kW) | 50 W |
| ΔT | 20.4 K | ≈ 26.7 K | 31.8 K |
| Oil temperature at 25 °C ambient (limit 90 °C) | **≈ 45.4 °C → PASS** | ≈ 52 °C → PASS | ≈ 56.8 °C (Lubrication_Thermal_Film: ≈ 60 °C at μ = 0.05) |

Transient (lumped, `Virtual_Test_Report.md`): C = 7 235 J/K (oil-filled), τ = 76.7 min, t50 = 53 min, t80 = 123 min; continuous 2× (84 W at 0.21 kW basis) needs ambient ≤ 36.6 °C; at 40 °C ambient 90 °C reached in 157 min; rated continuous max ambient 63.3 °C (for 42 W loss). Oil: ISO VG 220 EP ≈ 0.40 L to level Z = 68; first change 300 h, then 2500–5000 h/1 yr.

## 6. Limitations
- Duty point, efficiency, material allowables, lubricant/roughness/hardness/fatigue strength and ISO/TR 14521 factors are engineering assumptions (no motor/load/customer standard in the brief; no rig tests).
- The conjugate wheel is modelled with a sharp unfilleted root; FEA root peak is mesh-sensitive (M0→M1 +31.6 %), so 104.62 MPa is a conservative lower-bound trend; root fillet R0.4–0.6 + tip/thread relief are recommended and require re-FEA.
- Contact fatigue (pitting), wear, scuffing, oil/seal life and cyclic fatigue are analysed only with simplified/screening methods (`Durability_Rating_Report.md`, `Lubrication_Thermal_Film_Report.md`); **NOT VERIFIED BY TEST**. Pitting rating at 20 000 h fails for the interior-mean/peak TCA pressures; wear coefficient K is unknown within two orders of magnitude; EHL film is boundary (λ ≈ 0.2) → EP oil mandatory.
- Physical leak / run-in / life / overload tests are **NOT RUN** (no hardware); executable protocol + acceptance criteria are in `Virtual_Test_Report.md`.
