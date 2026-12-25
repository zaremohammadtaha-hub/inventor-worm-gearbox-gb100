# TCA Report — Conjugate Worm/Wheel Profile & Tooth Contact Analysis (GB-100 Rev C2, priority 2)

| `_stress_pts.npy`, `_stress_theta.npy` | raw stress-scan arrays (180 phases x 17 stations) used by `tca_worm_gear.py` (exploration scripts removed after use) |

## 1. Verdict in one table
| Item | Result | Verdict |
|---|---|---|
| Conjugate wheel flank designed analytically (envelope of the ZA worm flank in the wheel body frame, meshing condition n·v_rel = 0) | Envelope equations + contact/curvature/Hertz analysis implemented and run; flank coordinates exported (`flank_coordinates.csv`) | **DONE (analytical)** |
| Surface contact analysis of the conjugate pair | Contact lines over one tooth pitch, contact ratio 1.58, contact line length 11.8–26.1 mm, R_eq 0.8–10.5 mm, Hertz p0 354 MPa at pitch, 386–580 MPa typical interior band, local root-end peaks up to ~1.0–1.1 GPa at 0.21 kW | **DONE (analytical)** — see §4 for the warning |
| Delivered CAD wheel `08_Worm_Wheel.ipt` = conjugate profile? | **YES — rebuilt in Rev C2** from this envelope: 11-section loft, 20× circular pattern, 0.285 mm/flank thinning (0.57 mm total backlash), radial root extension, tip 21.2, sharp unfilleted root; volume 12.714 cm³, mass 0.1119 kg. Old straight-flank comparison retained in §4.3 as superseded history | **DONE (CAD rebuilt)** |
| CAD solid / STEP + FEA + interference re-check | Assembly with the conjugate wheel: 45 occ / 19 BOM / 99 constraints, 0 unhealthy, **0 interference** over ±180° drive, ratio 0.1000, wheel phase window ±0.81° centred; STEP 7.15 MB; new wheel 3D FEA: root **104.62 MPa** at 0.25 kW ref (SF 1.625 rated / 0.812 at 2× peak) → declared rating revised to **0.16 kW (T_out 8.73 N·m; 66.96 MPa, SF 2.54 / 1.27)**; sharp unfilleted root (mesh M0→M1 +31.6 %) | **DONE** (rating reduced from 0.21 kW; root fillet/relief not yet implemented) |
| EHL film, flash temperature, contact (pitting) & wear rating, cyclic bending fatigue | EHL λ ≈ 0.20–0.22 boundary/mixed (EP oil essential); flash max contact ≈ 122 °C (μ 0.07) PASS analytical; simplified ISO/TR 14521-style pitting: pitch S_H 1.15 (infinite), interior mean S_H 0.77 (~3 130 h at 0.21 kW), root-end peaks S_H 0.33–0.40 (6–75 h) → **FAIL at 20 000 h** for interior/peak; wear K-dependent 3.9 mm³/h at K = 1e-6 → WATCH; bending fatigue rated pass, 2× peak 48–161 h (fillet needed) | **ANALYSED (screening, NOT VERIFIED BY TEST)** — see `Durability_Rating_Report.md`, `Lubrication_Thermal_Film_Report.md` |

**Honest summary:** the real conjugate profile of the ZA worm pair was designed analytically, contact-analysed, and **built into the CAD wheel in Rev C2**; the live assembly meshes with zero interference and exact 10:1 ratio. The re-run FEA of the conjugate wheel shows a higher root stress than the old straight-flank wheel (thinner root, sharp corner), so the declared rating was reduced from 0.21 to **0.16 kW** and pitting/wear/fatigue screening shows the set is **not qualified for 20 000 h** without a root fillet, tip/end relief and rig testing (see `Durability_Rating_Report.md`).

## 2. Gear data and coordinate frames
| Parameter | Value |
|---|---|
| Worm | ZA (straight axial profile), 2-start, **LH**, axial module m = 2 mm, q = 12 → d1 = 24 mm, da1 = 28 mm, df1 = 19.2 mm, axial profile angle αx = 20°, lead 12.566 mm, lead angle γ = 9.462°, threaded length 28 mm, groove half-width at pitch πm/4 + B/2 = 1.7608 mm (backlash B = 0.38 mm), ridge half-width at pitch H_R = πm/2 − 1.7608 = 1.3808 mm |
| Wheel | z2 = 20, d2 = 40 mm, da2 = 42.4 mm (r 21.2), df2 = 35.3 mm (r 17.65), face b2 = 18 mm, mating axis distance a = 32 mm, ratio i = 10 |
| Materials | worm C45 (E = 210 GPa, ν = 0.30), wheel CuSn12 (E = 110 GPa, ν = 0.33) → E* = 1/[(1−ν1²)/E1 + (1−ν2²)/E2] = 80 423 MPa |
| Frames | wheel axis = Y axis through the origin; worm axis = X axis at (Y = 0, Z = a = 32). Worm flank point: `P = (x, r cosψ, a + r sinψ)`; axial ridge flank `x = u0 + s·(H_R − (r − r1)·tan αx) − K·(ψ − θ)` with `u0 = n·px`, `K = lead/2π = 2.0 mm/rad` (left-hand sign), `px = πm = 6.283 mm`, s = ±1, n = thread index |
| Loads | Rev C2 declared rating **P = 0.16 kW @ 1400 rpm, η = 0.80 → T1 = 1.091 N·m, T2 = 8.73 N·m** (140 rpm), Ft2 = 436.6 N, Fr2 = 158.9 N, Fa2 = 91.0 N. The previous 0.21 kW duty (T1 1.433, T2 11.46 N·m, Ft2 573 N — withdrawn for the conjugate wheel after FEA, see Stress_Report) and the 0.25 kW reference (T2 13.64 N·m) are kept as comparison cases; scale factors: ×√(0.16/0.21) = 0.873 for 0.16 kW, ×√(0.25/0.21) = 1.091 for 0.25 kW |

## 3. Method (envelope / conjugate flank + contact)
1. **Relative velocity** (input ω = 1 rad/s about +X, output ω = 1/i about +Y, same sense): `v_rel = (−Z/i, a − Z, Y + x/i)`.
2. **Meshing condition** `n·v_rel = 0` with the worm unit normal `n(r, ψ, s)` gives, at every worm phase θ, a quadratic in r along each circumferential station ψ whose physical root (r in [df1/2, da1/2]) defines the **contact line/points** (`_core.segments_at`, ψ sampled at 2 881 stations over 360°, threads n = −5…3, clipped to the worm thread length |x| ≤ 14 mm, wheel face |Y| ≤ 9 mm and wheel radius ρ ∈ [rf2, ra2]).
3. **Envelope (conjugate) flank**: solving `n·v_rel = 0` for the phase θ(r, ψ) at which a worm flank point becomes a contact point and mapping it into the wheel body frame (`Xb = x cos θ2 − Z sin θ2`, `Zb = x sin θ2 + Z cos θ2`, θ2 = θ/i; ρ = √(Xb²+Zb²), β = atan2(Zb, Xb)) gives the wheel flank that is conjugate to the worm flank (zero backlash reference; zero transmission error by construction because every point satisfies the meshing condition at its own phase).
4. **Relative normal curvature** `k_rel = k1 − k2` along the contact-line normal gives the equivalent radius `R_eq = 1/|k_rel|` (`_core.curvature_point`; check: n1·n2 = 1.000000, envelope phase residual ~10⁻¹⁵).
5. **Load sharing / Hertz**: the normal load per unit contact-line length is assumed uniform on all simultaneous contact lines, `f' = T2 / M_geom` with the geometric moment capacity `M_geom = ∫ (Z·n_x − x·n_z) ds` over all active lines at the phase; Hertzian line-contact pressure `p0 = √(f'·E* / (π·R_eq))`, half contact width `b = √(4 f' R_eq / (π E*))`.
| `_stress_pts.npy`, `_stress_theta.npy` | raw stress-scan arrays (180 phases x 17 stations) used by `tca_worm_gear.py` (exploration scripts removed after use) |

## 4. Results
### 4.1 Contact pattern and contact ratio (fig1, fig2)
| Quantity | Value |
|---|---|
| Mean number of simultaneously contacting wheel tooth spaces (= contact ratio over the mesh cycle) | **1.581** (1 space in 151/360 phases, 2 spaces in 209/360 phases; min 1, max 2) |
| Mean total contact line length | **18.60 mm** (min 11.83 mm at θ ≈ 130°, max 26.15 mm at θ ≈ 174°) |
| Contact region | wheel radius ρ ≈ 18.8 … 21.2 mm (from just above root circle to tip circle); worm radius r ≈ 11.1 … 14.0 mm (near pitch 12 to tip 14); across the full face Y ≈ −8.7 … +8.4 mm of the 18 mm face |
| Contact line shape (fig1) | oblique lines sweeping across the face; each line starts near the root (ρ ≈ 18.8 mm) as the pair enters contact and runs toward the tip (ρ ≈ 21.2 mm); a new line enters at the tip before the previous one leaves at the root (overlap ≈ 0.58 of a pitch) |
| Equivalent radius R_eq | 0.79 … 10.47 mm, median 5.36 mm; at the pitch point 6.92 mm (k_rel = −0.1444 1/mm); interior range 0.88 … 10.46 mm — the small values occur at the root end of a line where the conjugate flank curvature is high |

### 4.2 Hertzian pressure at P = 0.21 kW (T2 = 11.46 N·m; previous declared duty - for the revised 0.16 kW rating scale by sqrt(0.16/0.21) = 0.873) (fig3)
| Quantity | 0.21 kW (previous duty; ×0.873 for the 0.16 kW declared rating) | 0.25 kW ref. (×1.091) |
|---|---|---|
| Pitch point (r = 12 mm, ρ = 20 mm, R_eq = 6.92 mm; f' ≈ 33.9 N/mm at the pitch contact phase) | **354 MPa** (328 MPa at the cycle-median f' = 29.2 N/mm) | 386 MPa |
| Mean of all sampled contact points | 448.6 MPa (interior 440.9 MPa) | 489 / 481 MPa |
| Per-phase max, all sampled points: min / mean / max | 418 / 547 / **1136** MPa | 456 / 597 / 1240 MPa |
| Per-phase max, interior only (segments ≥ 2 mm, 10–90 % of the line): min / mean / max | 386 / 532 / **1023** MPa | 421 / 580 / **1116** MPa |
| Global interior maximum location | θ = 53°, Y = 0.85 mm, ρ = 18.87 mm (root end of the line), R_eq = 0.876 mm, f' = 35.8 N/mm, b = 0.022 mm | same point |
| f' range / half-width b range | 23.6 … 52.0 N/mm / 0.022 … 0.088 mm | — |

Interpretation:
- Over most of the mesh cycle (θ outside ≈ 50–57° and ≈ 128–132°) the maximum pressure per phase is **≈ 390–580 MPa**, of the same order as the simplified hand estimate 456 MPa (L = 10 mm, `Torque_Report.md`). That is at / slightly above the typical CuSn12 surface-durability band (≈ 400–500 MPa assumed, unverified) → **surface durability is a WATCH item**; pitting/wear life is screened in `Durability_Rating_Report.md` (pitting **FAIL at 20 000 h** for interior-mean and root-end pressures; EHL λ ≈ 0.2 boundary in `Lubrication_Thermal_Film_Report.md` → EP oil essential) — **NOT VERIFIED BY TEST**.
- The pressure **spikes to ≈ 1.0–1.1 GPa in a narrow phase window (θ ≈ 50–57°)** when a contact line reaches the root region where the conjugate flank curvature radius collapses (R_eq < 1 mm) and the line is still short (≈ 0.6–1 mm). This is a genuine geometric warning of the zero-relief conjugate flank: rigid line-contact theory + sharp line ends + high curvature at the root. It must be removed in a production design by **tip/end relief on the worm, flank relief, a root fillet and lead correction**; it is consistent with the FEA finding that the sharp unfilleted wheel root is the weak point (`Stress_Report.md`).
- The 0.25 kW reference exceeds the declared rating by 9 % in pressure (19 % in load) and is **not recommended** without the relief/fillet redesign (stress criterion also fails at 2× peak, see Stress_Report).

### 4.3 Old straight-flank CAD tooth form vs the conjugate envelope (fig4) — historical, superseded by Rev C2
The delivered Rev B2/C `08_Worm_Wheel.ipt` is a 5-section loft of the straight-flank 20° outline (`ext_gear_lib.wheel_outline`, tip r 21.2, root r 17.65, tooth thickness at pitch πm/2 − B/2 = 2.9516 mm, twist −8.6° over the face, sharp roots); the delivered `05a_Input_Shaft.ipt` worm is the coil-cut ZA groove used as the input of the envelope. The core angle centre is a **tooth centre** (zero-backlash envelope tooth thickness at pitch = 2×5.044°×20 mm = 3.522 mm = worm groove width πm/2 + B ✓). Comparing each envelope contact point with the delivered CAD tooth flank in the tooth-centre frame (`offset = half_tooth_angle_CAD(ρ) − |β_rel|`; negative = CAD tooth thinner than the envelope tooth, i.e. clearance):
| Quantity | Value |
|---|---|
| CAD tooth minus envelope flank (1 002 sampled points, 24 phases) | **−0.034 … −1.551 mm** per flank, mean −0.413 mm; all points negative (CAD tooth always thinner than the zero-backlash envelope tooth) |
| Pitch point (ρ = 20 mm) | envelope flank at β_rel = 5.044°; CAD tooth half-angle 4.228° → **−0.816° = −0.285 mm** per flank = the intended 0.57 mm total backlash (groove widened 0.38 mm + tooth thinned 0.19 mm) |
| Deviations from a uniformly thinned (−0.285 mm/flank) envelope | +0.25 mm too thick at the tooth root (θ = 45°, Y ≈ 0, ρ = 18.82 mm: CAD 5.796° vs envelope 5.900° → clearance only 0.034 mm); up to −1.27 mm too thin at the face-edge tip (θ = 135°, Y = −8.66 mm, ρ = 21.19 mm: CAD 2.816° vs envelope 7.008° → clearance 1.55 mm) |
| Interpretation | the delivered straight-flank CAD tooth matches the conjugate tooth only near the pitch line (by the designed backlash thinning); its flank curvature differs from the envelope (root/face-edge deviations up to ~1.3 mm). The CAD set is a **kinematic approximation** that meshes without solid interference because of the backlash; its real contact would be local/edge-like, not the full line contact analysed here. A conjugate wheel rebuilt from this envelope (with a uniform backlash offset) removes the deviation |

[Historical - superseded by §4.4 Rev C2 rebuild] Consequence: the delivered CAD pair (Rev B2/B2 geometry, unchanged in Rev C) remains a **functional kinematic approximation** (zero interference, ratio 0.1000 verified); real conjugate contact would require rebuilding `08_Worm_Wheel.ipt` from the envelope flank (plus a defined backlash offset, tip/root relief and root fillet), regenerating the worm groove if needed, re-running the assembly interference/drive checks and the FEA. That work is **not done** in Rev C.

### 4.4 Rev C2 CAD rebuild = conjugate envelope (final state)
`08_Worm_Wheel.ipt` (GB-113) was rebuilt from this envelope by `scripts/conj_wheel_gen.py` + `scripts/ext_build_conj_wheel.py`:
- teeth: 20× circular pattern of a single-tooth loft through 11 sections z = −9…+9 (edge sections at |z| = 9 extended from |z| = 8.4 to stay inside the tip radius where the envelope flank exists only for |z| ≤ 8.66); flank = envelope flank (s = ±1) thinned uniformly by 0.285 mm arc per flank (0.57 mm total backlash); radial extension from the smallest envelope radius (~18.82 mm) down to root RF2 = 17.65 mm; tip trimmed at RA2 = 21.2 mm; sharp unfilleted root (fillet recommendation: see §6);
- hub Ø34×20, bore Ø26 H7, keyway 8×3.3, bore chamfer 0.8×45° unchanged; material CuSn12-C; volume 12.714 cm³, mass 0.1119 kg, 752 faces;
- mesh phase baked = 0.000°; live assembly phase scan (wheel rotated about its axis) zero-interference window [−0.812°, +0.805°] (centre −0.003°), i.e. the 0.57 mm backlash is split symmetrically; full drive sweep ±180°: ratio 0.1000, **0 interference**, 0 unhealthy constraints;
- residual deviation of the CAD loft from the analytic envelope is limited to loft linearisation between the 11 sections and angular chordalisation of the flank points (not separately quantified; the interference/backlash window ±0.81° is consistent with the intended 0.57 mm backlash);
- re-run wheel FEA on this solid: 104.62 MPa at 0.25 kW (SF 1.625 / 0.812), 66.96 MPa at the revised 0.16 kW declared rating (SF 2.54 / 1.27) — details `Stress_Report.md`, `Torque_Report.md`.

## 5. Limitations / scope
- Analytical geometry & Hertz line contact only (rigid, frictionless, smooth elastic half-spaces, uniform load sharing f' = T2/M_geom). EHL film (λ ≈ 0.2 boundary), flash temperature, efficiency, pitting/wear/bending-fatigue screening and virtual thermal/seal checks are in the companion Rev C2 reports — all **screening, NOT VERIFIED BY TEST**.
- Edge/root pressure spikes are outside the validity of the ideal line-contact model; they are reported as a design warning, not as a fatigue prediction.
- Simplified ISO/TR 14521-style rating only (`Durability_Rating_Report.md`, not certified); FEA was re-run on the envelope-conjugate solid (104.62 MPa at 0.25 kW; see Stress_Report); no manufacturing tolerances / flank quality grade specified yet.
- Envelope flank is a zero-backlash theoretical surface; the CAD applies a uniform 0.285 mm/flank thinning as backlash; tip/root relief and root fillet are not yet designed (recommended: R0.4–0.6 mm + end relief).
- Rev C2 CAD wheel is built from the envelope (sharp unfilleted root, 11-section loft); Rev C2 assembly verification: 45 occurrences, 99 constraints, 0 interference, ratio 0.1000.

## 6. Recommendations
1. The Rev C2 wheel is already built from the envelope flank (11-section loft, 0.285 mm/flank thinning). Next: add R0.4-0.6 mm root fillet, tip/end relief and lead correction; keep tip radius trimmed (<= 21.2 mm).
2. Re-run the live drive sweep / interference check and the FEA on the filleted/relieved solids (the Rev C2 conjugate sharp-root FEA already led to a reduced declared rating of 0.16 kW); target restoring ≥ 0.21 kW.
3. First-article rig tests: leak, run-in, load steps, endurance and oil analysis (`Virtual_Test_Report.md` protocol); validate the screening results (EHL λ ≈ 0.2, pitting life, wear K).

## 7. Files
| File | Content |
|---|---|
| `_core.py` | envelope + contact + curvature engine (ZA worm, 2-start LH) |
| `tca_worm_gear.py` | reproducible driver: geometry scan (360 phases), CAD margin, stress statistics, plots, JSON, CSV |
| `tca_results.json` | all numbers of this report |
| `flank_coordinates.csv` | envelope contact points (theta, Y, rho, worm x, beta_rel, CAD margin) |
| `fig1_contact_lines.png` | conjugate contact lines in the tooth-centre frame vs the old straight-flank CAD tooth (historical), and across the face |
| `fig2_contact_ratio.png` | total contact line length and number of contacting tooth spaces vs worm phase |
| `fig3_hertz_stress.png` | Hertzian pressure per phase (all / interior) and along contact lines |
| `fig4_cad_vs_conjugate.png` | offset between envelope contact flank and delivered CAD tooth flank vs radius (negative = CAD tooth thinner → clearance) |
| `_stress_pts.npy`, `_stress_theta.npy` | raw stress-scan arrays (180 phases x 17 stations) used by `tca_worm_gear.py` (exploration scripts removed after use) |
