# Durability, Contact Rating, Wear & Cyclic Fatigue Screening - GB-100 Worm Gear Pair (Rev C2)

> **REV C2 BASIS UPDATE (read first).** The declared continuous rating is now **0.16 kW @ 1400 rpm (T_in 1.091 N·m, T_out 8.73 N·m)** after the conjugate wheel was rebuilt in CAD and re-analysed by FEA; the previous 0.21 kW is withdrawn for the conjugate sharp-root wheel (`Stress_Report.md`, `Torque_Report.md`). This report was originally computed at **0.21 kW** and **0.25 kW** using the OLD straight-flank wheel FEA stresses (65.54 / 78.02 MPa). Those cases are retained as **conservative higher-load screening cases** (contact stresses at 0.16 kW scale by ×√(0.16/0.21) = 0.873; bending by ×0.64). Updated key numbers for the Rev C2 as-built conjugate wheel:
> - **Contact/pitting at 0.16 kW** (σ_HP(20 000 h) = 407.81 MPa): TCA pitch 309 MPa → S_H = **1.32** (N = ∞); hand nominal 398 MPa → S_H = **1.02** (≈ 24 000 h); TCA interior phase-mean 464 MPa → S_H = **0.879**, life ≈ **8 100 h**; TCA interior max 893 MPa → S_H = 0.457, life ≈ 83 h; all-points max 992 MPa → S_H = 0.411, life ≈ 40 h. Verdict unchanged in kind: **pitch PASS/WATCH, interior-mean and root-end peaks FAIL 20 000 h** → root fillet + tip/end relief + rig test required.
> - **Bending fatigue at 0.16 kW** (conjugate wheel FEA): rated 66.96 MPa (< σ_FL 105–135 MPa) → N = ∞ (PASS); 2× peak **133.91 MPa** (133.9 MPa < Rp0.2 170 MPa → yield OK, SF 1.27) → continuous 2× peak life **40–133 h** for σ_FL 105–120 MPa (∞ only if σ_FL > 134 MPa); Miner 90 % rated + 10 % at 2× → **400–1 331 h**; a root fillet R0.4–0.6 (peak ×0.65–0.75 → 87–100 MPa) is predicted to restore infinite life. Worm unchanged: 26.0 MPa rated / 52.0 MPa at 2× → N = ∞ (PASS).
> - **At 0.21 kW with the new conjugate wheel** (for comparison): rated 87.88 MPa (< σ_FL → infinite); 2× peak **175.76 MPa > Rp0.2 170 MPa → yield risk (SF 0.97)**; hence the withdrawal of 0.21 kW.
> - **Wear at 0.16 kW**: V̇ scales ×0.762 → 2.98 mm³/h at K = 1e-6, 0.2 mm flank wear in ≈ 8.7 h; allowable K for 20 000 h at 0.2 mm ≤ 4.3e-10 (still requires measured K / rig test).
> - **CAD geometry caveat (§5.2 below) is superseded:** the delivered Rev C2 wheel IS the conjugate envelope loft (11 sections, 0.285 mm/flank thinning, sharp root); the required action is the root fillet + tip/end relief + re-FEA, not rebuilding the flank.
>
> Sections below keep their original 0.21 / 0.25 kW straight-wheel numbers as the conservative screening basis; where they say "rated" read "0.21 kW screening case (previous rating)".


**Project:** GB-100 worm gear pair (2-start LH ZA worm, m=2, q=12, z1=2; CuSn12 wheel z2=20, d2=40 mm, a=32 mm)  
**Author / Designer:** Taha Zare  
**Date:** 2026-12-23  
**Status:** Simplified analytical screening — **NOT a certified ISO/TR 14521:2010 or AGMA 6016 calculation**; no rig/endurance test exists for this unit.

## 0. Files, inputs and scope

| Item | Value / source |
|---|---|
| Reproducible script | `calc_rating_fatigue.py` |
| Machine-readable results | `rating_fatigue_results.json` |
| Plots | `sn_curves.png`, `pitting_life.png` |
| Inputs | `gearbox_calc.json`; `TCA/tca_results.json`; `TCA/TCA_Report.md`; `Lubrication_Report.md` |
| Load cases | 0.21 kW rated: T1=1.433 N·m, T2=11.46 N·m, n1=1400 rpm, n2=140 rpm, Ft2=573.0 N, Fn=609.8 N. 0.25 kW reference: ×1.1905 torque, ×1.0911 Hertz stress (p0 ∝ √load), Fn=726.0 N. |
| Wheel / worm | CuSn12: Rp0.2=170 MPa, Rm=300 MPa, E=110 GPa, ρ=8.8 g/cm³, HB≈100–120 (H≈1000–1200 MPa assumed). C45 worm: Rp0.2=430 MPa, Rm=650 MPa. |
| Kinematics | Wheel cycles/h = 140×60 = **8400**; design life 20,000 h = **1.68×10⁸ cycles**; 50,000 h = 4.20×10⁸ cycles. Sliding velocity vs = πd1n1/(60000·cos γ) = **1.784 m/s** (TCA brief 1.78 m/s). |
| TCA summary | Contact ratio ε=1.581; contact line L=11.83–26.15 mm, mean 18.60 mm; R_eq 0.79–10.47 mm, median 5.36 mm, pitch 6.92 mm; pitch p0=354.2 MPa (0.21 kW), per-phase interior max mean 531.6 MPa (range 386–1023), interior max 1022.6 MPa, all-points max 1136.1 MPa; ×1.0911 at 0.25 kW. |
| FEA root stresses | Wheel: 65.54 MPa (0.21 rated), 131.07 MPa (2× peak), 78.02 MPa (0.25 rated), 156.04 MPa (0.25 2× peak). Worm: 34.15 MPa rated, 68.3 MPa 2× (0.21); 40.65 MPa rated, 81.31 MPa peak (0.25). Sharp unfilleted root corner. |
| Lubricant | ISO VG 220 EP mineral worm-gear oil: ν40=220 mm²/s, ν100≈19 mm²/s assumed; rated sump 51.7 °C; yellow-metal-safe EP required. |

**Headline verdicts:** Contact/pitting **FAIL at 20,000 h** for the hand nominal stress (S_H=0.82–0.89) and TCA interior mean/upper band/root-end peaks (S_H≈0.33–0.77); pitch point is **WATCH** (S_H=1.05–1.15). Root-end TCA peaks 1.02–1.24 GPa **fail any pitting criterion** unless tip/end relief + root fillet are applied. Wear is **WATCH / NOT VERIFIED BY TEST** (conditional **FAIL** if boundary K=10⁻⁶–10⁻⁴ applies; measured/credited EHD K must be ≤3.3×10⁻¹⁰ for 20,000 h). Wheel bending is **PASS** at rated stress, **FAIL** for 2× peak at the sharp unfilleted root (Miner 90/10 life 0.5–1.6 kh at 0.21 kW unless σ_FL>131 MPa), **PASS predicted** after R0.4–0.6 root fillet; worm bending **PASS**. Overall: **NOT READY for 20,000 h service on analysis alone.**

---

## 1. Contact / pitting rating (simplified ISO/TR 14521-style)

> **Disclaimer:** This is a transparent screening calculation using an ISO/TR 14521-style factor structure with several assumed factors (σ_Hlim, Z_NT, Z_L, Z_v, Z_R). It is **not** a certified ISO/TR 14521:2010 or AGMA 6016 rating and must be replaced by certified software + test data for release.

### 1.1 Method

- **Permissible contact stress:** σ_HP = σ_Hlim · Z_NT · Z_L · Z_v · Z_R · Z_W
- **Safety factor / utilization:** S_H = σ_HP / σ_H ; U = 1/S_H (U≤1 passes S_H≥1.0)
- **S-N life (without life factor in σ_HP,eff):** N = N_ref · (σ_H / σ_HP,eff)^(−p) for σ_H > σ_HP,eff, else N = ∞; hours = N / 8400; p = 6–8 (nominal 7); N_ref = 10⁸ wheel cycles (11,905 h at 140 rpm). This is the same exponent used in Z_NT = (N_ref/N)^(1/p) for N>N_ref, Z_NT=1 below.
- **Criterion:** S_H,min = 1.0–1.3 at 20,000 h (S_H≥1.3 PASS; 1.0≤S_H<1.3 WATCH; S_H<1.0 FAIL) and pitting life ≥20,000 h. Peak root-end TCA pressures are outside ideal line-contact validity and are treated as a design warning that fails if taken literally.

### 1.2 Factor assumptions (CuSn12 wheel / C45 worm, ISO VG 220 EP)

| Factor | Nominal | Sensitivity / range | Basis / formula |
|---|---|---|---|
| σ_Hlim | **425 MPa** | 400–450 assumed band; **350–500 MPa** sensitivity envelope | Assumed for CuSn12 bronze; unverified by test. |
| Z_NT (20,000 h) | **0.9286** | p=6–8: 0.937–0.917; at 50,000 h 0.8146 | Z_NT=(N_ref/N)^(1/7) for N>N_ref; N_ref=10⁸ cyc; N(20 kh)=1.68×10⁸, N(50 kh)=4.20×10⁸. |
| Z_L | **1.0156** | clamp 0.80–1.10 | clamp((ν_op/ν_ref)^0.10); ν_op(51.7 °C)=**116.8 mm²/s** from ASTM D341 (ν40=220, ν100=19); assumed reference ν_ref=100 mm²/s at vs≈1.8 m/s. |
| Z_v | **1.0596** | clamp 0.85–1.10 | clamp((vs/vs_ref)^0.10); vs=1.784 m/s, assumed vs_ref=1.0 m/s. |
| Z_R | **0.9603** | 1.000 (Ra 0.8 µm) to 0.933 (Ra 1.6 µm) | clamp((Ra_ref/Ra)^0.10); Ra_ref=0.8 µm, nominal flank Ra=1.2 µm assumed. |
| Z_W | **1.000** | — | Bronze wheel material factor; no credit/penalty. |
| Product without Z_NT | **1.0334** | — | Z_L·Z_v·Z_R·Z_W |
| **σ_HP,eff** (no life factor) | **439.2 MPa** | 361.7–516.7 MPa (σ_Hlim 350–500) | Used in life equation. |
| **σ_HP (20,000 h)** | **407.8 MPa** | 335.8–479.8 MPa (σ_Hlim 350–500); 396.2–424.7 MPa for Ra 0.8–1.6 µm | σ_Hlim·Z_NT,20k·Z_L·Z_v·Z_R·Z_W (product 0.9596). |
| σ_HP (50,000 h) | 357.8 MPa | — | Z_NT,50k=0.8146. |

**Cycle-count note:** the task brief cites “20,000–50,000 h = 2.52×10⁸–6.3×10⁸ wheel cycles”. At 8400 cycles/h the correct values are **1.68×10⁸ (20,000 h) and 4.20×10⁸ (50,000 h)**. The cited 2.52×10⁸–6.30×10⁸ correspond to 30,000–75,000 h; for that range Z_NT=0.876–0.769. This report uses the physically correct 20,000 h and 50,000 h values.

### 1.3 Results at 20,000 h and stress-life estimates

σ_H values in MPa; S_H = σ_HP(20 kh)/σ_H; U = 1/S_H; life = N/8400 h (p=7 nominal, p=6–8 range in brackets; “∞” means σ_H≤σ_HP,eff).

| σ_H case | 0.21 kW σ_H | S_H | U | Life @0.21 kW [h] | 0.25 kW σ_H | S_H | U | Life @0.25 kW [h] |
|---|---:|---:|---:|---|---:|---:|---:|---|
| Hand Hertzian (L=10 mm) | 456.2 | **0.894** | 1.12 | **9,120** (8,780–9,480) | 497.8 | **0.819** | 1.22 | **4,960** (4,370–5,620) |
| TCA pitch point | 354.2 | **1.151** | 0.87 | ∞ | 386.5 | **1.055** | 0.95 | ∞ |
| TCA typical interior band, low | 390.0 | **1.046** | 0.96 | ∞ | 425.5 | **0.958** | 1.04 | ∞ |
| TCA typical interior band, high | 580.0 | **0.703** | 1.42 | **1,700** (1,290–2,240) | 632.8 | **0.644** | 1.55 | **923** (641–1,330) |
| TCA interior per-phase max, mean | 531.6 | **0.767** | 1.30 | **3,130** (2,580–3,780) | 580.0 | **0.703** | 1.42 | **1,700** (1,290–2,240) |
| TCA interior maximum (root end) | 1022.6 | **0.399** | 2.51 | **32.1** (13.8–74.7) | 1115.8 | **0.365** | 2.74 | **17.4** (6.9–44.3) |
| TCA all-points maximum (root end) | 1136.1 | **0.359** | 2.79 | **15.4** (5.9–39.7) | 1239.6 | **0.329** | 3.04 | **8.3** (3.0–23.5) |

**Sensitivity:** S_H scales linearly with σ_Hlim (350–500 MPa). At 0.21 kW: hand S_H=0.74–1.05; pitch=0.95–1.35; interior mean max=0.63–0.90; interior max=0.33–0.47. At 0.25 kW all values are 9.1% lower. Thus only the pitch point reaches S_H≈1.0 at the σ_Hlim=350 MPa lower bound; the hand nominal and interior mean do not meet S_H≥1.0 even at σ_Hlim=500 MPa.

### 1.4 Discussion and verdict

- **Pitch point (354/386 MPa):** meets S_H≥1.0 but is below 1.3; life is infinite only because σ_H<σ_HP,eff=439 MPa. Margin is thin (Ra 1.6 µm lowers σ_HP to ~396 MPa; σ_Hlim=350 MPa gives S_H=0.95). **WATCH.**
- **Most of the mesh cycle (≈390–580 MPa at 0.21 kW):** mean per-phase peak 532 MPa gives S_H=0.77 and pitting life ~3,100 h (p6–8: 2,600–3,800 h); the 580 MPa upper band gives ~1,700 h. This is **FAIL** against 20,000 h for the mean/upper interior band, with only the low end (≤~408 MPa) passing. At 0.25 kW the mean peak 580 MPa gives ~1,700 h (1,290–2,240 h) — **FAIL**.
- **Root-end pressure peaks (1023–1240 MPa):** occur in a narrow phase window (~50–57°) where R_eq collapses to 0.79–0.88 mm and the contact line is short (~0.6–1 mm). Rigid line-contact theory exaggerates them (no edge relief, no plastic shakedown, no running-in), so they are not a literal fatigue-life prediction; they are, however, a genuine geometric warning of the zero-relief conjugate flank and are consistent with the sharp unfilleted FEA root corner. Taken at face value they give S_H≈0.33–0.40 and life **3–75 h**, i.e. **FAIL any pitting criterion**. They must be removed by **worm tip/end relief + wheel root fillet + lead correction**, then TCA/FEA re-run.
- **Contact/pitting verdict: WATCH-to-FAIL (FAIL at 20,000 h for hand nominal, interior mean/upper band and peaks; WATCH at pitch point); FAIL-at-edge unless relief + fillet are applied.** NOT verified by test.

---

## 2. Wear rating (Archard-type / ISO/TR 14521 wear spirit)

### 2.1 Method and assumptions

- **Archard rate:** V̇ = K · Fn · s / H with s = vs · 3600 · 1000 [mm/h] (vs in m/s), with V̇ in mm³/h. Unit check: K [–] × Fn [N] × s [mm/h] / H [N/mm²] → mm³/h; H[MPa]=H[N/mm²]; 1.784 m/s = 1,784 mm/s = **6.4208×10⁶ mm/h** (6,421 km per 1000 h).
- **Area-averaged flank wear depth rate:** ḋ = V̇ / A_nom; **specific wear rate** k = K/H [mm³/(N·mm)] = (K/H)·1000 [mm³/(N·m)]; depth per sliding distance = K·Fn/(A_nom·H) [mm/mm].
- **Nominal working flank area:** A_nom = L_mean × working depth × contact ratio = 18.605 mm × 4.4 mm × 1.581 = **129.39 mm²** (assumed nominal swept working-flank area per active contact line). This is generous: the instantaneous Hertz strip is L×2b = 18.6×(0.044–0.175 mm) = **0.82–3.26 mm²**; if load is not redistributed over the working flank, local depth would be ~40–160× higher.
- **Loads:** Fn=609.8 N (0.21 kW), 726.0 N (0.25 kW). **Hardness:** H=1000 MPa nominal (HB≈100), 1200 MPa sensitivity (HB≈120); higher H reduces wear by 1.2×. **vs=1.784 m/s** (same both loads).
- **K range:** 1×10⁻⁶, 1×10⁻⁵, 1×10⁻⁴, dimensionless Archard K assumed for boundary-lubricated, EP-additised bronze/steel contact (uncertainty range; **not measured** for this oil/bronze pair). If K is alternatively quoted as specific wear rate mm³/(N·m), at H=1000 MPa the dimensionless K is numerically equal, so the table is unchanged.
- **Wear limit:** 0.2 mm flank wear (normal depth), assumed end-of-life for pitting/backlash; initial total pitch backlash **0.57 mm** per TCA report (0.38 mm groove widening + 0.19 mm wheel thinning; `gearbox_calc.json` lists only the 0.38 mm groove widening).

### 2.2 Results (H=1000 MPa, A_nom=129.39 mm²)

| K [–] | k=K/H [mm³/(N·m)] | V̇ @0.21 kW [mm³/h] | Depth @0.21 kW [mm/1000 h] | Time to 0.2 mm @0.21 kW [h] | V̇ @0.25 kW [mm³/h] | Depth @0.25 kW [mm/1000 h] | Time to 0.2 mm @0.25 kW [h] |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1×10⁻⁶ | 1×10⁻⁶ | 3.92 | **30.3** | **6.61** | 4.66 | **36.0** | **5.55** |
| 1×10⁻⁵ | 1×10⁻⁵ | 39.15 | **302.6** | **0.661** | 46.61 | **360.3** | **0.555** |
| 1×10⁻⁴ | 1×10⁻⁴ | 391.5 | **3,026** | **0.066** | 466.1 | **3,603** | **0.056** |

- **Depth rate** at K=10⁻⁶: 0.0303 mm/h (0.21 kW) and 0.0360 mm/h (0.25 kW); per km of sliding: 0.00472 mm/km (0.21 kW) and 0.00561 mm/km (0.25 kW). At H=1200 MPa (HB 120) times to 0.2 mm are ×1.2: **7.93 h, 0.79 h, 0.08 h** at 0.21 kW.
- **Backlash increase at 0.2 mm normal flank wear:** Δj ≈ 0.2/cos20° = **+0.213 mm** on one loaded flank, so backlash grows from 0.57 mm to **0.783 mm** (+37%); if both flanks wear, to **0.996 mm** (+75%).
- **Allowable K for 0.2 mm in 20,000 h:** V̇_allow = 0.2×129.39/20,000 = **1.294×10⁻³ mm³/h** (= **0.010 mm per 1000 h**). This requires **K ≤ 3.30×10⁻¹⁰** at 0.21 kW (3.97×10⁻¹⁰ at H=1200 MPa) and **K ≤ 2.78×10⁻¹⁰** at 0.25 kW (3.33×10⁻¹⁰ at H=1200 MPa). The assumed boundary range 10⁻⁶–10⁻⁴ is **3.5 to 5.5 orders of magnitude too high** for 20,000 h.

### 2.3 Maintenance interval and verdict

- **If effective K ≤ K_allow (EHD/mixed film):** 0.010 mm/1000 h → 0.10 mm at 10,000 h (backlash ≈0.68 mm) and 0.2 mm at 20,000 h. Recommended: first oil change at 300 h run-in, then every 2,500–5,000 h or 1 year; inspect backlash and oil condition at ~10,000 h; replace/refurbish wheel at 0.2 mm wear or backlash >~0.8 mm. Oil analysis (Fe/bronze particles, viscosity, water) is the condition-monitoring trigger.
- **If boundary K (10⁻⁶–10⁻⁴) applies:** 0.2 mm is reached in **6.6 h down to 0.07 h** at 0.21 kW — immediate catastrophic wear. The gearbox can only survive 20,000 h if the oil film/lubrication regime keeps effective K ~10⁻¹⁰ or lower; this is **not demonstrated** by the present data (Lubrication_Report indicates mixed/boundary-to-EHD λ≈0.5–1.0).
- **Wear verdict: WATCH / NOT VERIFIED BY TEST (conditional FAIL if boundary K applies; K to be measured in a rig wear test and/or EHD film thickness demonstrated).**

---

## 3. Cyclic bending fatigue

### 3.1 Method

- S-N for wheel CuSn12: **σ_FL = (0.35–0.45)·Rm = 105 / 120 / 135 MPa** (nominal 0.40·Rm=120 MPa; Rm=300 MPa); **m=9**, **N_ref=3×10⁶ cycles**: N = 3×10⁶·(σ_FL/σ)^m for σ>σ_FL, else N=∞; hours = N/8400.
- FEA root stresses are static peak values at the sharp unfilleted root corner (already include the elastic notch); they are treated as fully-reversed equivalent stress amplitudes with **no mean-stress, size, surface or notch credit** (generous conservatism). At 0.21 kW 2× peak wheel stress = 131.07 MPa (2×65.54); 0.25 kW 2× peak = 156.04 MPa from JSON. Worm 0.21 kW 2× peak = 68.3 MPa (2×34.15; not separately in JSON).
- First yield check: wheel rated 65.54/78.02 MPa and 2× peaks 131.07/156.04 MPa all < Rp0.2=170 MPa (peak safety factor 1.30 at 0.21 kW, 1.09 at 0.25 kW per `gearbox_calc.json`), so purely elastic S-N use is consistent with the static rating; the sharp-corner peak is local.

### 3.2 Wheel S-N results (CuSn12, 8400 cycles/h)

| Wheel root case | σ [MPa] | σ_FL=105 MPa | σ_FL=120 MPa | σ_FL=135 MPa |
|---|---:|---|---|---|
| 0.21 kW rated | 65.54 | ∞ (<105) | ∞ (<120) | ∞ (<135) |
| 0.25 kW reference rated | 78.02 | ∞ (<105) | ∞ (<120) | ∞ (<135) |
| 0.21 kW 2× peak, sharp root | 131.07 | **4.08×10⁵ cyc / 48.5 h** | **1.36×10⁶ cyc / 161 h** | ∞ (131.07<135) |
| 0.25 kW 2× peak, sharp root | 156.04 | **8.49×10⁴ cyc / 10.1 h** | **2.82×10⁵ cyc / 33.6 h** | **8.15×10⁵ cyc / 97.0 h** |

- If σ_FL were just below the peak, e.g. 130 MPa (0.433 Rm): N = 3×10⁶·(130/131.07)^9 ≈ 2.79×10⁶ cycles = **332 h**, still far short of 20,000 h. The 2× peak is therefore a sword-edge: infinite only if actual CuSn12 fatigue strength exceeds 131.07 MPa (and exceeds 156.04 MPa at 0.25 kW 2×).
- **Root fillet effect (predicted):** R0.4–0.6 mm fillet assumed to reduce the sharp-corner peak by 25–35% → 0.21 kW 2× peak **85.2–98.3 MPa**, below the lower bound σ_FL=105 MPa → **N=∞ (PASS predicted)**. At 0.25 kW 2× peak becomes 101.4–117.0 MPa; infinite for σ_FL≥120 MPa, and only finite at σ_FL=105 MPa for the 25% reduction case. Rated stresses are unaffected. This credit is conditional on actually modelling the fillet and re-running FEA.

### 3.3 Worm C45 root

σ_FL ≈ 0.40·Rm = **260 MPa** (band 0.35–0.45 Rm = 227.5–292.5 MPa), m=9, 3×10⁶ ref. Stresses: 34.15 MPa (0.21 rated), 68.3 MPa (0.21 2×), 40.65 MPa (0.25 rated), 81.31 MPa (0.25 peak) — all far below 227.5 MPa → **N=∞, PASS** with large margin.

### 3.4 Miner damage — duty cycle 90% rated + 10% at 2× peak

Rated stress is below σ_FL for all bounds (zero damage); only the 10% 2× peak contributes. Peak cycles per hour = 0.1×8400 = 840; Ḋ = 840/N_peak; life = 1/Ḋ.

| Duty | σ_FL=135 MPa | σ_FL=120 MPa (nominal) | σ_FL=105 MPa | Required for 20,000 h |
|---|---:|---:|---:|---|
| 90% @0.21 kW rated + 10% @2× (131.07 MPa) | ∞ (since 131.07<135) | **1,614 h** | **485 h** | σ_FL ≥ **158.7 MPa (0.529 Rm)**; or peak σ ≤ 111.5/99.1/86.7 MPa for σ_FL=135/120/105 MPa |
| 90% @0.25 kW rated + 10% @2× (156.04 MPa) | **970 h** | **336 h** | **101 h** | σ_FL ≥ **189.0 MPa (0.630 Rm)**; or same allowable peak stresses 111.5/99.1/86.7 MPa |

For 20,000 h and 10% peak duty the allowable peak stress is σ_allow = σ_FL·(3×10⁶/1.68×10⁷)^(1/9) = **0.826·σ_FL** = 86.7 / 99.1 / 111.5 MPa for σ_FL=105/120/135 MPa. The unfilleted 131.07 MPa peak exceeds this by 18–51%, hence **FAIL** at the sharp corner. With the R0.4–0.6 fillet (85–98 MPa) the peak falls below even the 105 MPa lower bound → infinite life, **PASS predicted**.

**Bending verdict:** Wheel **PASS** at rated stress; **FAIL** for 2× peak duty at the sharp unfilleted root (Miner life 0.5–1.6 kh at 0.21 kW for σ_FL=105–120 MPa; 0.10–0.97 kh at 0.25 kW for all bounds); **PASS predicted** once a real R0.4–0.6 root fillet + relief is modelled and FEA confirms the 25–35% reduction. Worm **PASS**. Overall cyclic bending: **WATCH-to-FAIL until root fillet is added; NOT VERIFIED BY TEST.**

---

## 4. Summary verdict table

| # | Item | Method | Result @0.21 kW | Result @0.25 kW | Criterion | Verdict |
|---|---|---|---|---|---|---|
| 1 | Contact: hand nominal | Simplified ISO/TR 14521-style S_H, σ_HP(20 kh)=407.8 MPa (335.8–479.8) | 456.2 MPa; S_H=0.89, U=1.12; life 9,120 h (8,780–9,480, p=6–8) | 497.8 MPa; S_H=0.82, U=1.22; life 4,960 h (4,370–5,620) | S_H=1.0–1.3; life ≥20,000 h | **FAIL** |
| 2 | Contact: TCA pitch point | Same | 354.2 MPa; S_H=1.15, U=0.87; life ∞ | 386.5 MPa; S_H=1.05, U=0.95; life ∞ | S_H=1.0–1.3; life ≥20,000 h | **WATCH** (meets 1.0 only) |
| 3 | Contact: TCA typical interior band / phase mean | Same | 390–580 MPa: S_H=0.70–1.05; mean phase max 531.6 MPa: S_H=0.77, life 3,130 h (2,580–3,780) | 425–633 MPa: S_H=0.64–0.96; mean 580.0 MPa: S_H=0.70, life 1,700 h (1,290–2,240) | S_H≥1.0–1.3 all phases; life ≥20,000 h | **FAIL** upper band/mean; WATCH low end |
| 4 | Contact: TCA root-end peaks | Same; warning outside ideal line-contact validity | 1022.6–1136.1 MPa: S_H=0.36–0.40, U=2.5–2.8; life 15–32 h (p7), 6–75 h (p6–8) | 1115.8–1240 MPa: S_H=0.33–0.37, U=2.7–3.0; life 8–17 h (p7), 3–44 h (p6–8) | No root-end pressure spike; S_H≥1.0 | **FAIL** unless tip/end relief + root fillet applied |
| 5 | Wear | Archard, A_nom=129.4 mm², H=1000–1200 MPa, boundary K=10⁻⁶–10⁻⁴ | K=10⁻⁶: 3.92 mm³/h, 30.3 mm/1000 h, 0.2 mm in 6.6 h; K=10⁻⁴: 0.066 h; allowable K≤3.30×10⁻¹⁰ | K=10⁻⁶: 4.66 mm³/h, 36.0 mm/1000 h, 0.2 mm in 5.55 h; K=10⁻⁴: 0.056 h; allowable K≤2.78×10⁻¹⁰ | ≤0.2 mm wear in 20,000 h (backlash 0.57→~0.78 mm single flank) | **WATCH / NOT VERIFIED BY TEST** (conditional FAIL if boundary K applies) |
| 6 | Wheel bending: rated | S-N, σ_FL=105–135 MPa, m=9, 3×10⁶ ref | 65.54 MPa <105 → N=∞ | 78.02 MPa <105 → N=∞ | N≥1.68×10⁸ cyc or σ<σ_FL | **PASS** |
| 7 | Wheel bending: 2× peak, sharp unfilleted root | S-N, σ_FL=105/120/135 MPa | 131.07 MPa: 48.5 h / 161 h / ∞ (σ_FL=105/120/135); Miner 90/10: 485 h / 1,614 h / ∞ | 156.04 MPa: 10.1 h / 33.6 h / 97.0 h; Miner: 101 h / 336 h / 970 h | Miner life ≥20,000 h; peak σ ≤86.7–111.5 MPa | **FAIL** sharp root; **PASS predicted** after R0.4–0.6 fillet (85–98 MPa at 0.21 kW) |
| 8 | Worm bending: rated & 2× peak | S-N σ_FL=260 MPa (228–293), m=9 | 34.15 / 68.3 MPa ≪228 → N=∞ | 40.65 / 81.31 MPa ≪228 → N=∞ | σ<σ_FL | **PASS** |

**Verdict codes:** PASS = meets criterion with stated assumptions; WATCH = marginal / assumption-dependent; FAIL = does not meet 20,000 h target at 0.21–0.25 kW; NOT VERIFIED BY TEST = no experimental evidence. Numerical results are in `rating_fatigue_results.json`.

---

## 5. Limitations and required actions

1. **Not certified:** Simplified ISO/TR 14521-style factor screening, not a certified ISO/TR 14521:2010 / AGMA 6016 calculation; no certified commercial software was used. σ_Hlim=400–450 MPa (sensitivity 350–500), Z_NT reference life 10⁸ cycles, Z_L/Z_v/Z_R exponents and references, σ_FL=0.35–0.45 Rm, m=9 and K range are **assumptions**, not measured material/oil data for this hardware.
2. **Geometry caveat (updated Rev C2):** TCA is for the conjugate envelope flank with uniform load sharing and zero relief; the delivered Rev C2 CAD wheel is built from this envelope (11-section loft, 0.285 mm/flank thinning, sharp unfilleted root); re-run FEA gives 104.62 MPa at 0.25 kW / 66.96 MPa at 0.16 kW. Remaining: R0.4-0.6 root fillet, tip/end relief, lead correction, re-FEA/TCA.
3. **Pitting/contact:** Peak pressures 1.0–1.24 GPa at the root end are outside ideal Hertz line-contact validity; their life numbers (3–75 h) are an order-of-magnitude warning, not a literal prediction. Running-in, plastic shakedown, EHL film, roughness and lubricant chemistry are not explicitly modelled; wear and pitting interact.
4. **Wear:** K=10⁻⁶–10⁻⁴ is a boundary-lubrication uncertainty range and is not measured. With the nominal 129.4 mm² area the result is already catastrophic; local wear in the actual 0.8–3.3 mm² Hertz strip would be far higher unless load redistributes with wear. Backlash conversion uses 1/cos20° and assumes uniform flank recession. EHD film thickness/λ, oil ageing, contamination, start-stop boundary episodes, and mixed/boundary severity are not quantified. **A rig wear test (or qualified EHD prediction + oil supplier data) is mandatory.**
5. **Bending:** FEA root stress is at the sharp unfilleted corner and generously already includes the notch; no mean stress, size, surface, temperature, residual stress, or statistical (90%/99% survival) factors are applied. 2× peak is assumed to occur for 10% of all cycles (conservative duty assumption); actual start/brake/jam event counts and load spectrum must be defined. σ_FL for CuSn12 is assumed, not measured; the 131–135 MPa threshold makes the unfilleted result extremely sensitive.
6. **Missing tests:** No pitting, wear, fatigue, or endurance test has been run; no metallography/hardness measurement on the actual CuSn12 wheel or C45 worm; no lubricant qualification for yellow-metal EP compatibility and viscosity at operating temperature. Required before release: (a) rebuild relieved/filleted conjugate geometry, (b) re-run FEA/TCA, (c) certified ISO/TR 14521:2010 or AGMA 6016 rating with supplier material/oil data, (d) instrumented rig run at 0.21 and 0.25 kW, 52 °C, ≥20,000 h equivalent (or accelerated with validated wear/pitting correlation), (e) teardown/inspection for root cracks, pitting area, flank wear and backlash at 0.1 mm and 0.2 mm wear.

---

*Reproducibility:* run `python calc_rating_fatigue.py` from `output/gearbox/06_Analysis/`. It regenerates `rating_fatigue_results.json`, `sn_curves.png` and `pitting_life.png`.
