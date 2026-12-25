# Stress Report — Worm Gear Set (Worm Shaft GB-105A & Worm Wheel GB-113, Rev C2 conjugate wheel)

Companion files: `Torque_Report.md` (torque/power/bearings/thermal), `Motion_Report.md` (working assembly & kinematics), `Lubrication_Report.md` (sealing & oil), `Lubrication_Thermal_Film_Report.md` (EHL/flash/efficiency), `Durability_Rating_Report.md` (ISO/TR 14521-style contact/wear/fatigue), `Virtual_Test_Report.md`, `TCA/TCA_Report.md` (conjugate profile & contact), `FEA_Report.md` (+ §13, + Rev C note), `Stress/*` (scripts, plots, JSON), `gearbox_calc.json`.

**Rev C2 change:** the wheel `08_Worm_Wheel.ipt` was rebuilt with the true **conjugate** tooth flank generated from the TCA envelope of the ZA worm (11-section loft + 20× pattern, 0.285 mm/flank thinning = 0.57 mm total backlash, radial root extension, sharp unfilleted root; volume 12.714 cm³, mass 0.1119 kg). The gear FEA was re-run on the new STEP (`work/fea/wheel.step`, `06_Analysis/Stress/wheel_results.json`). The conjugate tooth is thinner at the root (root half-angle 5.03° vs 5.84° for the old straight-flank wheel at z = 0; pitch thickness unchanged 2.95 mm), so the root stress is higher and the declared rating was reduced accordingly (see §5). The worm is unchanged (FEA still valid). CAD materials are the defined project materials carrying the assumed allowables.

## 1. Question and acceptance criteria
"Are the two gears strong enough (not fragile) in the Rev C2 configuration under the assumed duty?"
- Reference load case (FEA): P_in = 0.25 kW @ 1400 rpm, η = 0.80 → T1 = 1.705 N·m, T2 = 13.64 N·m, n_out = 140 rpm; forces Ft2 = 682 N, Fr = 248 N, Fa2 = 142 N; 2× peak = 2.0 × rated.
- Material allowables (ASSUMED, homogeneous isotropic): wheel CuSn12 Rp0.2 = 170 MPa, Rm = 300 MPa, E = 110 GPa, ν = 0.33; worm C45 Rp0.2 = 430 MPa, Rm = 650 MPa, E = 210 GPa, ν = 0.30.
- Criteria: **SF = Rp0.2/σ_vm(root) ≥ 2.0 at rated** and **SF ≥ 1.25 at 2× peak**.

## 2. FEA history (Rev B1 defects found & fixed → Rev B2; see FEA_Report.md §13)
The first Rev B1 build had an inverted wheel tooth taper (root stress 268.8 MPa → SF 0.63) and overlapping worm grooves cutting the crest; both were fixed in Rev B2 (external taper + radial flank; groove half-width 1.76 mm). The Rev B2 straight-flank wheel FEA gave 78.02 MPa at 0.25 kW (SF 2.18 / 1.09) and allowed the 0.21 kW rating; that wheel was a simplified straight-flank approximation, not conjugate (TCA_Report.md §4.3).

## 3. Hand calculations (reference, old straight-flank root; `scripts/calc_gearbox.py`)
| Item | At 0.16 kW declared (conjugate) | At 0.21 kW (for comparison) | At 0.25 kW reference |
|---|---|---|---|
| Wheel Lewis bending (old root thickness 4.66 mm, b = 18, h = 3.55) | 25.66 MPa (SF 6.63) | 33.68 MPa (SF 5.05) | 40.1 MPa |
| Hertz line contact (L = 10 mm, E* = 80.4 GPa, R_eq 7.5 mm) | 398 MPa | 456 MPa | 498 MPa |
| TCA Hertz pitch / interior mean phase-max / root-end max | 309 / 464 / 893 MPa | 354 / 532 / 1023 MPa | 386 / 580 / 1116 MPa (×1.091) |
| Shafts torsion Ø18 / Ø26; key 8×7×16 shear/bearing | 0.95 / 2.53 MPa; 5.25 / 11.99 MPa | 1.25 / 3.32; 6.89 / 15.74 MPa | — |

## 4. 3D FEA (independent solver: gmsh + scikit-fem P1 tets + pyamg SA-CG; same mesh controls, BC and load as Rev B2)
### 4.1 Models, loads, boundary conditions
| | Wheel GB-113 (CuSn12) — **Rev C2 conjugate** | Worm GB-105A (C45) |
|---|---|---|
| Geometry | full new conjugate wheel STEP (20 teeth, hub Ø34×20, bore Ø26 keyed), V = 12 709 mm³ | central segment \|z\| ≤ 8 (unchanged) |
| Fixture | all translations fixed on hub bore r = 13 mm | both cut end faces fixed |
| Load (rated ref) | traction on one loaded conjugate flank patch (54.8 mm², r 18.3–21.18, z ±8.95): total (−682, −248, +142) N at the top tooth (+90.0° centre) | distributed traction on one thread flank patch: (+142, −248, −682) N |
| Equilibrium | 0.0000 % force/moment error | 0.0000 % |
| Peak case | 2.0 × rated (linear scaling) | 2.0 × rated |

### 4.2 Results (finest mesh M1)
| Gear / case | Root σ_vm rated (MPa) | p95 root zone (MPa) | Disp (µm) | SF rated | SF 2× peak | Verdict at 0.25 kW |
|---|---|---|---|---|---|---|
| **Wheel Rev C2 conjugate (M1: 328 670 tets, 205 014 DOF)** | **104.62** (max) | 31.49 | 3.736 | **1.625** | **0.812** | **FAIL both criteria** |
| Wheel — mesh M0 for convergence (coarser) | 79.49 | 30.62 | 3.608 | — | — | M0→M1: root **+31.6 %** (sharp-corner mesh sensitivity), p95 +2.85 %, disp +3.53 % |
| Wheel old straight-flank (superseded; M1 280 176 tets) | 78.02 | 34.06 | 3.576 | 2.18 | 1.09 | rated PASS, 2× peak FAIL marginal |
| **Worm C45** (M1 349 438 tets, unchanged) | **40.65** (max 47.47) | 13.70 | 0.75 | **10.58** | **5.29** | **PASS** |

Root peaks sit at the **sharp, unfilleted root corners** of the conjugate flank (now the thinnest root section) and remain mesh-sensitive (wheel +31.6 % M0→M1; p95 converged to 2.9 %). The 104.62 MPa value is used conservatively for the verdict; the true filleted-wheel stress will be lower.

### 4.3 At the previous 0.21 kW declared duty (conjugate wheel, 0.84 × reference)
Wheel root 87.88 MPa → SF **1.93 rated** (< 2.0) and **0.97** at 2× peak (< 1.25) → **not acceptable**. The 0.21 kW rating belonged to the simplified straight-flank wheel and is withdrawn for the conjugate wheel.

## 5. Declared continuous rating for the Rev C2 as-built conjugate wheel (honest re-rating)
The wheel root bending at the sharp unfilleted root of the conjugate tooth governs the 2× peak criterion. Scaling linearly from the 0.25 kW FEA:
- rated SF ≥ 2.0 → T2 ≤ 11.08 N·m (P_in ≤ 0.203 kW); 2× peak SF ≥ 1.25 → **T2 ≤ 8.87 N·m → P_in ≤ 0.1625 kW (governs)**.
- **Declared continuous rating: P_in = 0.16 kW @ 1400 rpm → T_in = 1.091 N·m, T_out = 8.73 N·m, n_out = 140 rpm** (98.5 % of governing capacity; 2× short-time peak ≤ 0.32 kW / 17.46 N·m).
- At this rating: wheel σ_root = **66.96 MPa** (SF **2.54** rated, **1.27** at 2× peak), worm σ_root = **26.02 MPa** (SF 16.5 / 8.3), wheel displacement ≈ 2.39 µm, Hertz hand 398 MPa / TCA pitch 309 MPa / TCA interior mean 464 MPa, oil loss 32 W (η = 0.80) → ΔT 20.4 K (≈ 45.4 °C at 25 °C ambient; ≈ 52 °C with μ = 0.05 friction integral), bearing L10 ≈ 6.2×10⁷ h (6208).
- **All static strength criteria PASS at 0.16 kW.** However, the durability screening (`Durability_Rating_Report.md`) shows pitting life at 20 000 h is not met at the TCA interior-mean/root-end pressures and the EHL film is boundary (λ ≈ 0.2) → the gear set is **not released for 20 000 h continuous service** on analysis alone.

## 6. How to recover / raise the rating (recommended, NOT yet implemented — requires redesign + re-FEA)
1. **Root fillet R0.4–0.6 mm** on the conjugate wheel tooth root (and worm groove root): expected −20…−35 % peak stress; the bending-fatigue screening predicts 85–98 MPa after fillet → restores ≥ 0.21 kW with 2× peak (re-run wheel_fea.py + drive/interference check).
2. **Tip / thread end relief** on the worm and flank relief to remove the TCA root-end pressure spikes (1.0–1.1 GPa at 0.21 kW) that fail any pitting/wear criterion.
3. Stronger bronze (CuAl10Fe5Ni5, Rp0.2 ≈ 280–330 MPa assumed), wider face (b2 22 mm) or positive profile shift.
4. Full gear rating to ISO/TR 14521 / AGMA 6016 + rig endurance test (see `Virtual_Test_Report.md` protocol) before any catalogue rating.

## 7. Verdict table
| Check | Criterion | Result | Verdict |
|---|---|---|---|
| FEA wheel Rev C2 conjugate at 0.16 kW declared (rated / 2× peak) | SF ≥ 2.0 / ≥ 1.25 | 66.96 MPa → 2.54 / 1.27 | **PASS** |
| FEA wheel Rev C2 at 0.21 kW (previous declared) | ≥ 2.0 / ≥ 1.25 | 87.88 MPa → 1.93 / 0.97 | **FAIL** → rating reduced to 0.16 kW |
| FEA wheel Rev C2 at 0.25 kW reference | ≥ 2.0 / ≥ 1.25 | 104.62 MPa → 1.625 / 0.812 | **FAIL** (mesh-sensitive sharp root; +34 % vs old straight-flank wheel) |
| FEA worm (C45) at 0.25 kW / at 0.16 kW | ≥ 2.0 / ≥ 1.25 | 40.65 MPa (10.58 / 5.29) / 26.02 MPa (16.5 / 8.3) | **PASS** |
| Mesh convergence (new wheel) | ≤ ~10 % change | disp 3.5 %, p95 2.9 %, sharp-corner root peak +31.6 % (mesh-sensitive) | PARTIAL (documented) |
| Wheel bending fatigue (S-N screening) | 20 000 h | rated 66.96 MPa → infinite (σ_FL 105–135 MPa); 2× peak 133.9 MPa → 48–161 h unless filleted | rated PASS / peak **WATCH** |
| Contact / pitting rating (simplified ISO/TR 14521-style) | S_H ≥ 1.0–1.3 for 20 000 h | pitch S_H 1.15 → infinite; interior mean S_H 0.77 → ~3 130 h (at 0.21 kW); root-end peaks S_H 0.33–0.40 → 6–75 h | **FAIL at 20 000 h for interior/peak; WATCH at pitch** |
| EHL film / lambda (`Lubrication_Thermal_Film_Report`) | λ ≥ 1 | λ ≈ 0.20–0.22 at pitch, 0.08–0.24 over contact | **FAIL (boundary/mixed) → EP oil essential** |
| Flash temperature | < 250–350 °C assumed | max contact ≈ 122 °C (μ = 0.07) | PASS analytical (NOT VERIFIED BY TEST) |
| Wear (Archard screening) | 0.2 mm flank wear / 20 000 h | K = 1e-6 → 0.2 mm in 6.6 h at 0.21 kW; requires K ≤ 3.3e-10 (boundary regime) | **WATCH / NOT VERIFIED BY TEST** |
| Conjugate flank contact (TCA) | — | contact ratio 1.58, L 11.8–26.1 mm, R_eq 0.8–10.5 mm; CAD wheel now built from the envelope (Rev C2) | DONE (analytical + CAD) |
| Cyclic fatigue, impact, thermal transient, housing/bearing FEA | — | shafts/key/bearings hand checks only; thermal transient checked analytically in `Virtual_Test_Report` | NOT CHECKED (FEA) / analytical |

## 8. Limitations
Linear static FEA only; sharp-corner peaks are conservative and mesh-sensitive (no root fillets in the conjugate profile); single-tooth / single-flank loading (no load sharing), rigid bore boundary; material allowables, lubricant, roughness, hardness, fatigue strength and ISO/TR 14521 factors are assumed; keyway stress concentration not included; no residual stress, wear/pitting test, thermal transient FEA, impact or fatigue test. Do not raise the rating without root fillets, flank/end relief, a qualified gear rating and rig validation.
