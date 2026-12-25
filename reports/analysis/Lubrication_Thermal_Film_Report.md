# Lubrication, Film, Flash-Temperature & Efficiency Report — GB-100 Worm Gear Pair (Rev C2)

Status: **offline analytical estimate** (no Inventor, no EHL solver, no hardware test). Script `calc_lubrication.py` → `lubrication_results.json`, `film_lambda.png`, `flash_temp.png`. Inputs: `gearbox_calc.json`, `TCA/tca_results.json` (conjugate ZA worm / wheel envelope: contact ratio 1.58, L 11.8–26.1 mm, R_eq 0.79–10.47 mm, f′ 23.6–52 N/mm), `TCA/_stress_pts.npy` (4 845 contact points). **Scope (Rev C2):** the film/flash numbers apply to the TCA conjugate-envelope line contact. The delivered Rev C2 CAD wheel is now built from this envelope (11-section loft, 0.285 mm/flank thinning, sharp unfilleted root; `TCA_Report.md §4.4`), so the analysis describes the delivered conjugate tooth form (up to loft discretisation and the sharp-root relief caveat). Loads: Rev C2 declared rating is **0.16 kW / T_out 8.73 N·m**; values quoted at 0.21 kW (previous rating, withdrawn) and 0.25 kW reference are conservative screening cases. At 0.16 kW the declared loss (η = 0.80) is 32 W → ΔT 20.4 K → 45.4 °C at 25 °C ambient; the μ = 0.05 friction integral scales from 55 W at 0.21 kW to ≈ 42 W at 0.16 kW → sump ≈ 52 °C.

## 1. Verdict table
| # | Item | Method | Result | Criterion | Verdict |
|---|---|---|---|---|---|
| 1 | Kinematics / sliding | v1, v2, vs = v1/cos γ, contact-line decomposition | v1 = 1.759 m/s, v2 = 0.293 m/s, vs = 1.784 m/s, u⊥ = 0.289 m/s, vs/u⊥ = 6.17 | vs/v1 = 1/cos γ; v2 = v1 tan γ | **PASS** (kinematic check) |
| 2 | Viscosity at sump | ASTM D341 Walther (ν40 220, ν100 19 cSt) | ν(51.7 °C) = 116.8 cSt, η0 = 0.0998 Pa·s (ρ 854 kg/m³) | η at operating sump | **PASS** (calculated) |
| 3 | Base-oil EHL film, pitch | Dowson–Higginson line contact, α = 20–25 GPa⁻¹, u_e = u⊥ = 0.289 m/s | h_min = 0.220–0.249 µm, h_c = 0.229–0.258 µm | — | **PASS** (thin film predicted) |
| 4 | Film ratio λ at pitch | λ = h_min/Rq, Rq = √(Rq1²+Rq2²), Ra 0.4/0.8 µm (Rq 1.12 µm) | λ = **0.20** (α 20) / **0.22** (α 25); 0.10–0.85 over all variants | λ ≥ 1 boundary/mixed; ≥ 3 full EHL | **FAIL for full-film EHL → BOUNDARY/MIXED; EP oil essential** |
| 5 | Film ratio over contact | DH at all 4 845 TCA points (local R_eq, f′) | λ = 0.07–0.25 at cases; 4 845 pts: min 0.08, median 0.17, max 0.24; **100 % λ < 1** | λ ≥ 1 | **FAIL (boundary)** — root-end R_eq 0.79 mm gives h_min 0.082 µm |
| 6 | Flash temperature, pitch | Jaeger moving-band (full Green's function), μ = 0.03/0.05/0.07, bulk 66.7 °C | ΔT_f = 11.2 / 18.7 / 26.2 K → T_contact = 77.9 / 85.4 / 92.9 °C | T_contact < 250–350 °C (assumed EP limit) | **PASS (analytical)** |
| 7 | Flash, worst TCA point / root-end asset | full Jaeger on TCA pts; root-end f′ = 52 N/mm, R = 0.788 mm | TCA worst ΔT_f = 18.8 / 31.3 / 43.8 K; root-end asset 23.5 / 39.2 / 54.9 K → T_contact max 110.5 °C (TCA) / 121.6 °C (asset) | T_contact < 250–350 °C | **PASS (analytical margin) — NOT VERIFIED BY TEST** |
| 8 | Efficiency | η_mesh = tan γ / tan(γ + atan μ), +1.5 % bearing/seal | μ 0.05: η_mesh 0.763, η_total **0.751** (μ 0.03: 0.831; μ 0.07: 0.686) | declared η_total = 0.80 | **WATCH** — 0.80 needs μ = **0.037** (mesh-only 0.040) |
| 9 | Friction power / thermal balance | μ·vs·⟨f′L⟩ from TCA; linear housing hA = 1.573 W/K | μ 0.05: 55.0 W (rated T2) vs 42 W (withdrawn 0.21 kW basis; 0.16 kW declared loss = 32 W) → sump **60.0–60.3 °C** at T2 = 11.46 N·m (58.2 °C at fixed P_in 0.21 kW) | sump ≤ 90 °C | **WATCH** (+6.5 … +8.6 K over declared 51.7 °C; still < 90 °C) |
| 10 | Film at corrected sump (μ 0.05) | DH at 60.3 °C (ν 77.6 cSt) | h_min = 0.165 µm, λ = **0.15** (was 0.20) | λ ≥ 1 | **FAIL (more boundary) → WATCH** |
| 11 | Scuffing / wear / pitting | no FZG or gear test, no wear model | not tested | ISO/TR 14521 / AGMA 6016 / FZG | **NOT VERIFIED BY TEST** |

## 2. Kinematics (pitch point)
Axes crossed 90° (worm X, wheel Y); γ = 9.462°, ω1 = 146.61 rad/s, ω2 = 14.66 rad/s.

| Quantity | Formula | Value |
|---|---|---|
| Worm pitch speed | v1 = π d1 n1/60 | 1.759 m/s |
| Wheel pitch speed | v2 = π d2 n2/60 = v1 tan γ | 0.293 m/s |
| Sliding speed | vs = √(v1²+v2²) = v1/cos γ | **1.784 m/s** |
| Entrainment (rolling) normal to contact line | u⊥ = v1 sin γ = v2 cos γ | **0.2892 m/s** (identical both bodies) |
| Alt. gear convention (upper bound) | u_mean = (v1+v2)/2 | 1.026 m/s (sensitivity only) |
| Velocity along contact line | v1 cos γ (worm), −v2 sin γ (wheel) | 1.735 / −0.048 m/s (mean 0.84 m/s, not film-forming) |
| Sliding ratios | vs/v1, vs/v2, vs/u⊥ (slide-to-roll) | 1.014, 6.08, **6.17** |

Contact line at pitch is taken along the tooth helix (angle γ to the worm circumferential velocity); with the band invariant along the line, only the normal component u⊥ enters film formation and flash heating. The contact is strongly sliding-dominated (slide/roll ≈ 6.2).

## 3. Viscosity — ASTM D341 (Walther)
log10(log10(ν + 0.7)) = A − B log10(T[K]); A = 8.8255, B = 3.388, fitted to ν40 = 220 cSt, ν100 = 19 cSt (VI 95). Dynamic viscosity η = ν·ρ(T), ρ15 = 875 kg/m³, β = 0.00065 K⁻¹.

| T (°C) | 40 | 51.7 (sump) | 60.3 (μ=0.05) | 70 | 90 | 100 |
|---|---|---|---|---|---|---|
| ν (cSt) | 220.0 | **116.8** | 77.6 | 51.7 | 25.6 | 19.0 |
| η (Pa·s) | 0.185 | **0.0998** | 0.066 | 0.0433 | 0.0212 | 0.0157 |

## 4. EHL line-contact film (Dowson–Higginson)
h_min = 2.65 R U^0.70 G^0.54 W^−0.13, h_c = 2.69 R U^0.67 G^0.53 W^−0.067; U = η0 u_e/(E*R), G = αE*, W = f′/(E*R); E* = 80.42 GPa, η0(51.7 °C) = 0.0998 Pa·s. At pitch: U = 5.19×10⁻¹¹, G = 1 608 (α=20) / 2 011 (α=25), W = 6.11×10⁻⁵.

**Pitch point, α/Rq/u_e matrix (h_min µm / λ):**

| u_e (m/s) | α (GPa⁻¹) | Rq 1.12 µm (Ra 0.4/0.8, base) | Rq 0.71 µm (Ra 0.4/0.4) | Rq 2.24 µm (Ra 0.8/1.6) |
|---|---|---|---|---|
| 0.289 | 20 | 0.220 / **0.20** | 0.220 / 0.31 | 0.220 / 0.10 |
| 0.289 | 25 | 0.249 / **0.22** | 0.249 / 0.35 | 0.249 / 0.11 |
| 1.026 | 20 | 0.535 / 0.48 | 0.535 / 0.76 | 0.535 / 0.24 |
| 1.026 | 25 | 0.603 / 0.54 | 0.603 / 0.85 | 0.603 / 0.27 |

**Across the contact (α = 20 / 25, Rq 1.12 µm, u_e = 0.289 m/s):**

| Case (R_eq mm, f′ N/mm) | h_min (µm) α20 / α25 | h_c (µm) α20 | λ α20 / α25 | Regime |
|---|---|---|---|---|
| Pitch (6.92, 34.0) | 0.220 / 0.249 | 0.229 | 0.20 / 0.22 | boundary |
| Median R (5.36, 29.2) | 0.201 / 0.227 | 0.209 | 0.18 / 0.20 | boundary |
| Root-end worst (0.79, 52.0) | 0.082 / 0.092 | 0.094 | 0.07 / 0.08 | boundary |
| Tip best (10.46, 23.6) | 0.276 / 0.311 | 0.277 | 0.25 / 0.28 | boundary |
| All 4 845 TCA points | min 0.085 / median 0.19 / max 0.264 | — | 0.08 / 0.17 / 0.24 (min/med/max) | 100 % boundary |

Temperature effect at pitch (α 20, u_e 0.289, Rq 1.12 µm): h_min 0.54 µm at 30 °C → 0.22 µm at 51.7 °C → 0.12 µm at 70 °C → 0.075 µm at 90 °C; λ falls 0.48 → 0.20 → 0.11 → 0.07. Even the most generous combination (α 25, u_mean 1.026 m/s, Rq 0.71 µm) gives λ = 0.85 < 1.

**Interpretation.** The base-oil film (0.08–0.3 µm) is one order of magnitude thinner than the composite roughness; the pair runs in **boundary lubrication** (λ ≈ 0.1–0.35, comfortably below the λ = 1 mixed/boundary limit) over the whole mesh cycle, worst at the root-end where R_eq collapses to 0.8 mm. DH is a smooth, isothermal, fully-flooded EHL formula applied outside its validity range (λ ≪ 1); roughness asperity contact, thermal thinning and possible splash starvation (worm runs above the oil level) would only reduce the real film → treat 0.22 µm as an upper-bound indicator. **EP/AW additives (yellow-metal compatible, S–P) are essential to carry the load via a boundary reaction film; the oil choice (ISO VG 220 EP) is appropriate and should not be downgraded in viscosity.** Roughness lay: sliding is along the contact line (across the wheel face); the worm surface moves mostly along the line (1.735 vs 0.289 m/s) while the wheel moves mostly across it — the rougher wheel (bronze, Ra 0.8) is the surface that sweeps across the contact, so its roughness controls film breakdown. A lay parallel to sliding would lower the effective Rq by ~20–30 % but cannot lift λ above ~0.3. Recommended production finish: worm Ra ≤ 0.4 µm, wheel Ra ≤ 0.8 µm, plus running-in (EP oil, 300 h first change).

## 5. Flash temperature (Jaeger moving-band solution)
**Model.** Hertzian band of half-width b = √(4 f′ R/(πE*)), parabolic pressure p(x) = p0√(1−(x/b)²), p0 = 2f′/(πb) = √(f′E*/(πR)); friction heat flux q(x) = μ p(x) vs. Each surface sweeps through the band normal to the contact line at u⊥ = 0.289 m/s with thermal properties steel k = 45 W/mK, ρ = 7850 kg/m³, c = 470 J/kgK (κ = 1.22×10⁻⁵ m²/s), bronze k = 60, ρ = 8800, c = 380 (κ = 1.79×10⁻⁵ m²/s). Surface temperature of body i: T_i(x) = (1/(πk_i)) ∫ q_i(x′) exp(a_i) K0(|a_i|) dx′, a_i = u_i(x−x′)/(2κ_i). Heat partition q1 + q2 = q with T1(x) = T2(x) on the band is solved as a linear system (301 panels, convergence < 10⁻⁶ between 101/201/401 panels). The peak occurs near the trailing edge x/b → +1.

**Dimensional check of the quoted closed form.** 0.785·μ·q·vs/Σ (Σ = √(k1ρ1c1u1)+√(k2ρ2c2u2), q = load per length) has dimensions √m·K — it lacks a √(length). The consistent high-Pe (Blok/Jaeger) closed form is **ΔT_f,max = 1.0638 · μ p0 vs √b / (√(k1ρ1c1u1) + √(k2ρ2c2u2))** (coefficient from ∫√(1−t²)/√(1−t)dt = 1.8856 over √π; equivalently 0.677 μ f′ vs/(Σ√b)). Here the Peclet number Pe = u⊥b/κ is only 1.45 (steel) / 0.98 (bronze), so the **full Green's-function solution is used as primary**; the high-Pe closed form agrees at pitch (18.0 vs 18.7 K at μ = 0.05) and is conservative at the root-end (42.8 vs 39.2 K).

Pitch: b = 0.0610 mm, p0 = 354.2 MPa. Root-end asset: R = 0.788 mm, f′ = 52 N/mm, b = 0.0255 mm, p0 = 1 300 MPa.

| μ | Pitch ΔT_f full / high-Pe (K) | Root-end asset ΔT_f full / high-Pe (K) | TCA worst point ΔT_f (K) | TCA phase-max mean / interior max (K) |
|---|---|---|---|---|
| 0.03 | 11.2 / 10.8 | 23.5 / 25.7 | 18.8 | 13.3 / 17.5 |
| 0.05 | **18.7** / 18.0 | **39.2** / 42.8 | **31.3** | 22.2 / 29.2 |
| 0.07 | 26.2 / 25.3 | 54.9 / 59.9 | 43.8 | 31.1 / 40.9 |

TCA worst point: θ = 56°, R_eq = 0.79 mm, f′ = 39.7 N/mm (root-end of a short line, same zone as the 1 023 MPa Hertz spike). Bulk tooth temperature assumed **sump + 15 K = 66.7 °C** (range +10…20 K → 61.7–71.7 °C). Maximum contact temperatures:

| Location | μ = 0.03 | μ = 0.05 | μ = 0.07 |
|---|---|---|---|
| Pitch | 77.9 °C | **85.4 °C** | 92.9 °C |
| TCA worst point | 85.5 °C | 98.0 °C | 110.5 °C |
| Root-end asset (f′ = 52 N/mm) | 90.2 °C | 105.9 °C | 121.6 °C |

**Verdict.** Against an **assumed** EP-oil scuffing critical contact temperature of 250–350 °C (not measured, no FZG/FeS-MA test), the analytical margin is large: worst case 121.6 °C at μ = 0.07 → margin ≥ 128 K. **PASS (analytical) / NOT VERIFIED BY TEST.** Caveats: (i) μ = 0.07 in a boundary film may be optimistic if EP additives are depleted or the oil is starved — μ = 0.10 would give ≈ 164 °C at the root-end asset, still below 250 °C; (ii) local asperity (micro-contact) flash temperatures are not modelled; (iii) two roots of the uncertainty are the assumed bulk rise and the assumed α/Ra.

## 6. Efficiency and thermal feedback
η_mesh = tan γ / tan(γ + atan μ), γ = 9.462°; auxiliary bearing + seal loss 1.5 % of output power (range 1–2 %). Rated output power at T2 = 11.46 N·m, n2 = 140 rpm: P_out = 168.0 W.

| μ | φ = atan μ | η_mesh | η_total (aux 1.5 %) | Loss at fixed P_in 210 W → sump | P_in at fixed T2 11.46 N·m / loss → sump | Friction integral μ·vs·⟨f′L⟩ |
|---|---|---|---|---|---|---|
| 0.03 | 1.72° | 0.843 | 0.831 | 35.6 W → 47.6 °C | 202.3 W / 34.3 W → 46.8 °C | 33.0 W |
| 0.05 | 2.86° | **0.763** | **0.751** | 52.2 W → 58.2 °C (+6.5 K) | 223.6 W / **55.6 W** → **60.3 °C** (+8.6 K) | **55.0 W** |
| 0.07 | 4.00° | 0.696 | 0.686 | 66.0 W → 67.0 °C | 245.1 W / 77.1 W → 74.0 °C | 76.9 W |

- **Which μ gives η_total = 0.80?** With 1.5 % bearing/seal loss, **μ = 0.0373**; mesh-only (no aux loss) μ = 0.0403. Both are below the 0.05 used everywhere else in the design → **the assumed η = 0.80 is optimistic at the declared μ = 0.05**; the consistent values are η_mesh = 0.763, η_total ≈ 0.75.
- **Consistency check with contact mechanics:** integrating friction over the TCA contact lines (⟨f′L⟩ = 616 N mean normal force) gives 55.0 W mesh friction at μ = 0.05 and rated T2 — agreeing within 5 % with the efficiency-formula mesh loss P_out(1/η_mesh − 1) = 52.2 W (+2.5 W aux = 55.6 W total). At 0.05 the friction loss alone (55 W) already exceeds the declared *total* loss of 42 W.
- **Thermal implication (WATCH):** using the declared linear housing conductance hA = 42 W / 26.7 K = 1.573 W/K and 25 °C ambient: at fixed rated output torque T2 = 11.46 N·m the sump rises to **≈ 60 °C** (+8.6 K, loss 55.6 W; friction integral gives 55.0 W → 60.0 °C); at fixed input power 0.21 kW it rises to **58.2 °C** (+6.5 K) with output torque dropping to 10.76 N·m. Either way the sump stays well below the 90 °C oil limit, but the declared 51.7 °C / 42 W is not consistent with μ = 0.05. [Rev C2 note: declared rating is now 0.16 kW -> loss 32 W, dT 20.4 K, 45.4 degC at eta 0.80; with mu=0.05 friction integral ~42 W -> sump ~52 degC; 42 W / 26.7 K is the withdrawn 0.21 kW screening basis]
- **Coupling with the film:** at 60.3 °C the viscosity is 77.6 cSt (η = 0.066 Pa·s); the pitch film drops to h_min = 0.165 µm and **λ = 0.15** (from 0.20) — the boundary-lubrication verdict is reinforced. A self-consistent thermal run-down (viscosity-dependent μ, housing nonlinearities, transient) was not solved and is recommended as a test check.
- Reference 0.25 kW: friction integral scales to 65.4 W (μ 0.05) → sump ≈ 66.6 °C (vs 56.8 °C declared with 50 W), still < 90 °C.

## 7. Assumptions and limitations
| Item | Value used | Status |
|---|---|---|
| Pressure-viscosity coefficient α | 20 and 25 GPa⁻¹ | assumed typical mineral VG 220 at ~52 °C; not measured |
| Roughness | Ra 0.4 µm worm / 0.8 µm wheel, Rq ≈ 1.25 Ra, Rq = √(Rq1²+Rq2²) | assumed; lay direction, running-in and EP film not modelled |
| Friction coefficient μ | 0.03 / 0.05 / 0.07 | assumed; not measured on C45/CuSn12 with EP oil; boundary regime could be higher |
| Entrainment velocity | u_e = u⊥ = 0.289 m/s at pitch, held constant along contact lines | contact-line direction not evaluated per TCA point; sensitivity u_mean = 1.026 m/s shown |
| Film model | Dowson–Higginson smooth, isothermal, fully flooded | no EHL solver (no roughness/thermal/starvation/EP boundary film); indicative only at λ ≪ 1 |
| Flash model | 2D Jaeger band, full Green's function, parabolic Hertz pressure, constant isotropic properties | no asperity micro-flash, no EP additive reaction kinetics; contact-line ends not modelled (root-end asset added) |
| Bulk tooth temperature | sump + 15 K (66.7 °C) | assumed range +10…20 K |
| Scuffing limit | 250–350 °C critical contact temperature | assumed for EP mineral oil; no FZG/FeS-MA or gear test |
| Housing thermal model | linear hA = 1.573 W/K from 42 W / 26.7 K; ambient 25 °C | no thermal FEA, no natural-convection/radiation split, no transient |
| Auxiliary losses | 1.5 % bearings + seals (range 1–2 %) | estimated; seal friction at 1400 rpm not measured |
| Geometry scope | TCA conjugate-envelope contact; delivered Rev C2 CAD wheel is built from this envelope (11-section loft, 0.285 mm/flank thinning, sharp root; `TCA_Report.md §4.4`) | results describe the delivered Rev C2 conjugate tooth form (loft discretisation only); root-end peaks require tip/end relief |

Not done: EHL numerical solver, ISO/TR 14521 / AGMA 6016 scuffing/wear/pitting rating, FZG or gear bench test, oil analysis, thermal FEA, self-consistent viscosity–temperature–friction iteration. **Overall verdict: kinematics and flash-temperature margin PASS analytically; base-oil film is boundary (λ ≈ 0.15–0.22, WATCH, EP oil mandatory); efficiency 0.80 and 42 W loss are optimistic at μ = 0.05 (WATCH: η ≈ 0.75, sump ≈ 60 °C); scuffing/wear/pitting NOT VERIFIED BY TEST.**

## 8. Files
| File | Content |
|---|---|
| `calc_lubrication.py` | full calculation (kinematics, D341 viscosity, DH film, Jaeger band flash, TCA point integration, efficiency/thermal, plots) |
| `lubrication_results.json` | all numeric results, tables, verdicts, assumptions |
| `film_lambda.png` | h_min/h_c and λ vs oil temperature at pitch (α 20/25, Rq cases, u_e sensitivity) |
| `flash_temp.png` | flash rise across the Hertz band (pitch vs root-end) and contact temperature bars by location and μ vs assumed EP limits |
