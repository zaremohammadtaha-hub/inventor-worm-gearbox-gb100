# Virtual Test Report — GB-100 Worm Gearbox (Rev C2)

**Scope:** offline analytical / virtual validation of the GB-100 worm gearbox (Rev C2 declared rating **P_in 0.16 kW, 1400 rpm, T_in 1.091 N·m, T_out 8.73 N·m**, n_out 140 rpm, η = 0.80, ratio 10:1). **Basis note:** the thermal tables in §1–§5 use the conservative loss basis of the withdrawn 0.21 kW rating (42 W rated, 84 W at 2×; steady 51.7 / 78.4 °C at 25 °C ambient, τ 76.7 min). For the 0.16 kW declared rating the declared loss is **32 W** (steady **45.4 °C** at 25 °C) and 2× = **64 W** (steady **65.7 °C**) — the same τ applies; all thermal conclusions (well below the 90 °C limit at 25 °C ambient; max continuous ambient 72.9 °C at 32 W, 49.3 °C at 64 W) are therefore conservative. The on-disk `virtual_tests_results.json` records the 42/84 W screening basis. **No hardware and no Inventor were used.** The physical tests *leak / run-in / life / overload* are **NOT RUN**; they are replaced here by the strongest possible calculations plus a complete executable test protocol (§8) for the first built unit.

**Reproduce:** `python 06_Analysis/calc_virtual_tests.py` → `virtual_tests_results.json`, `virtual_thermal.png`, `virtual_sensitivity.png` (all numbers below come from that script; constants are named at the top of the file).
**Inputs:** `gearbox_calc.json` (duty, 42 W loss, h = 12 W/m²K, A = 0.131 m², 90 °C limit), `Lubrication_Report.md` (ISO VG 220 EP ≈ 0.40 L, level Z = 68, seals GB-115 36×52×7 ×2, GB-116 40×55×8 ×2, seats Ø52/Ø55 H8 ×6, dipstick 94 mm, drain GB-111, breather GB-112), `Stress_Report.md` (Rev C2 conjugate wheel root 66.96 MPa at 0.16 kW, SF 2.54 rated / 1.27 at 2× peak; 104.62 MPa at 0.25 kW), `work/custom_materials.json`, `07_Docs/BOM.csv`, assembly mass 10.51 kg.

**Verdict legend:** PASS analytical = calculation meets the criterion with stated assumptions; WATCH = acceptable only under stated conditions / assumption must be verified on the first unit; FAIL = criterion not met; NOT RUN (hardware) = physical test not executed.

---

## 1. Transient thermal model (a)

### 1.1 Model and assumptions
- **1-node lumped capacitance:** C·dT/dt = P_loss(t) − h·A·(T − T_amb); closed form for a step from T₀: **T(t) = T_amb + P/(hA) + (T₀ − T_amb − P/(hA))·exp(−t/τ)**, **τ = C/(hA)**.
- h·A = 12 × 0.131 = **1.572 W/K** (h assumed, natural convection; base underside excluded).
- P_loss(t): 0 before start → **8 W for 30 min** no-load run-in (ASSUMED bearings + seal drag + churning; §4 shows the seal contribution may be higher, sensitivity 8/15/25 W below) → step to **42 W** at rated 0.21 kW (η = 0.80) → step to **84 W** at 2× peak. The 42 W / 84 W are the only heat inputs to the housing (motor/load losses excluded).
- Heat capacity C = Σ mᵢ·cᵢ; c: Al 900, steel 460 (C45, S235, 100Cr6, 8.8), bronze 380, NBR 1500, oil 2000 J/(kg·K); oil 0.40 L × 0.86 kg/L = 0.344 kg.

| Group | Mass (kg) | c (J/kg·K) | C (J/K) |
|---|---|---|---|
| Aluminium: housing 3.2921 + cover 0.5096 | 3.8017 | 900 | 3421.5 |
| Steel: shafts 1.3294 + 1.6676; bearings 2×0.4844 + 2×0.5566 = 2.0820; retainers 2×0.3108 + 2×0.3271 = 1.2758; fasteners 0.1412; key 0.0070; plugs 0.0549 | 6.5581 | 460 | 3016.7 |
| Bronze wheel GB-113 | 0.1041 | 380 | 39.6 |
| NBR: seals 2×0.0103 + 2×0.0120 + gasket 0.0016 | 0.0462 | 1500 | 69.3 |
| **Dry gearbox** | **10.510** | — | **6547.1** |
| Oil ISO VG 220 (0.344 kg) | 0.344 | 2000 | 688.0 |
| **Total (built, oil-filled)** | **10.854** | — | **7235.1** |

**τ = 7235.1 / 1.572 = 4602 s = 76.7 min (1.28 h).** Dry-only sensitivity: τ = 69.4 min (oil adds 10.5 %).

### 1.2 Closed-form response times (1-node, h = 12 W/m²K)

| Quantity | Value |
|---|---|
| τ = C/(hA) | **76.71 min** (4602 s) |
| t to 50 % of final rise (t = 0.693τ), cold start at 42 W | **53.2 min** |
| t to 80 % of final rise (t = 1.609τ), cold start at 42 W | **123.5 min** (2.06 h) |
| t to 95 % / 99 % | 229.8 min (3.83 h) / 353.3 min (5.89 h) |
| 30 min no-load run-in at 8 W: T_oil (25 °C ambient) | **26.65 °C** (rise 1.65 K) |
| Step to 42 W after that run-in: t to 50 % / 80 % of final rise | **48.3 min / 118.6 min** after load application |
| Cold start 42 W, T at 60 / 120 / 180 min | 39.5 / 46.1 / 49.2 °C (steady 51.7 °C) |
| 30 min no-load rise if loss is 8 / 15 / 25 W | 1.65 / 3.09 / 5.15 K (all far below the 20 K run-in criterion) |

### 1.3 Steady temperatures and duty limits

ΔT = P_loss/(hA): 42 W → 26.72 K; 84 W → 53.44 K.

| P_loss | T_amb = 25 °C | T_amb = 40 °C | T_amb = 55 °C |
|---|---|---|---|
| **42 W (rated)** | **51.72 °C** (PASS, 38.3 K margin) | **66.72 °C** (PASS) | **81.72 °C** (PASS vs 90 °C, but above 80 °C warning; margin 8.3 K) |
| **84 W (2× peak)** | **78.44 °C** (PASS, 11.6 K margin) | **93.44 °C** (FAIL — limit exceeded) | **108.44 °C** (FAIL) |

**Maximum continuous ambient for 90 °C limit:** at 42 W = 90 − 26.72 = **63.3 °C**; at 84 W = 90 − 53.44 = **36.6 °C**.
**Maximum ambient for 80 °C warning level:** at 42 W = 53.3 °C.

### 1.4 Time to warning/limit (h = 12 W/m²K; "never" = steady below the threshold)

| T_amb | P_loss | T_steady | from ambient: t to 80 °C / 90 °C | from rated steady (51.72+ΔT_amb): t to 80 °C / 90 °C |
|---|---|---|---|---|
| 25 °C | 42 W | 51.72 °C | never / never | — |
| 25 °C | 84 W | 78.44 °C | never / never | never / never |
| 40 °C | 42 W | 66.72 °C | never / never | — |
| 40 °C | 84 W | 93.44 °C | 105.9 min / 210.5 min | 52.7 min / **157.3 min** |
| 55 °C | 42 W | 81.72 °C | 210.5 min / never | — (already 81.7 °C) |
| 55 °C | 84 W | 108.44 °C | 48.4 min / 81.6 min | 0 min / **28.5 min** |

**Starting cold at 25 °C and 84 W:** steady 78.44 °C < 80 °C < 90 °C → **never reaches 80 °C or 90 °C**; milestones: 60 °C at 81.6 min, 70 °C at 141.6 min, 75 °C at 210.5 min; T(30/60/120 min) = 42.3 / 54.0 / 67.3 °C.

**2x peak excursions from rated steady at 25 degC (84 W = 2x withdrawn 0.21 kW screening basis; 0.16 kW declared 2x = 64 W -> steady 65.7 degC):** T after 5 / 10 / 30 / 60 min = **53.4 / 55.0 / 60.4 / 66.2 °C** — the 77 min time constant means short 2× peaks raise the oil only a few K; the *structural* 2× short-time limit (FEA wheel SF 1.27 of the Rev C2 conjugate wheel), not bulk oil temperature, governs peak duration at 25 °C ambient.

**Duty-cycle guidance (1-node, h = 12):**
- Rated 42 W continuous: safe up to 63.3 °C ambient; at 55 °C ambient oil is 81.7 °C (> 80 °C warning) — monitor.
- 2× (84 W): at 25 °C ambient thermally permissible even continuously (78.4 °C) but **structurally short-time only** → limit peaks to ≤ 5–10 min, low duty cycle; at 40 °C ambient limit to < ~30 min per excursion (reaches 90 °C after 157 min from rated steady; 10 min from 66.7 °C → 68.6 °C); at 55 °C ambient continuous 2× reaches 90 °C in 28.5 min → **not allowed**; rated load at 55 °C ambient leaves only 8.3 K margin.
- Below ~10 °C ambient: oil is very viscous (VG 220 at 10 °C ≈ 1978 cSt, at 0 °C ≈ 5287 cSt) → run 5–10 min no-load before full load; do not start under full load cold.

### 1.5 Sensitivity to h ± 30 % (h = 8.4 / 12.0 / 15.6 W/m²K; C fixed)

| h (W/m²K) | τ (min) | t50 / t80 (min) | 42 W: 25 / 40 / 55 °C | 84 W: 25 / 40 / 55 °C | max amb 42 W / 84 W (°C) |
|---|---|---|---|---|---|
| 8.4 (−30 %) | 109.6 | 76.0 / 176.4 | 63.2 / 78.2 / **93.2** | **101.3** / 116.3 / 131.3 | 51.8 / 13.7 |
| 12.0 (base) | 76.7 | 53.2 / 123.5 | 51.7 / 66.7 / 81.7 | 78.4 / 93.4 / 108.4 | 63.3 / 36.6 |
| 15.6 (+30 %) | 59.0 | 40.9 / 95.0 | 45.6 / 60.6 / 75.6 | 66.1 / 81.1 / 96.1 | 69.5 / 48.9 |

**Break-even h:** continuous 84 W at 25 °C ambient stays ≤ 90 °C only if **h ≥ 9.86 W/m²K**; rated 42 W at 55 °C ambient needs **h ≥ 9.16 W/m²K**. With h − 30 % (8.4), rated at 55 °C ambient reaches 93.2 °C and continuous 2× at 25 °C reaches 101.3 °C → h must be confirmed by measurement (housing skin vs oil temperature) on the first unit.

### 1.6 Optional 2-node check (oil node vs metal node)
Oil node C_o = 688 J/K (0.344 kg oil); metal node C_m = 6547 J/K; heat P into oil/mesh node; oil→metal conductance G_om assumed 5 / 10 / 20 W/K; metal→ambient hA = 1.572 W/K.

| G_om (W/K) | τ_slow (min) | τ_fast (s) | T_oil,ss 42 W, 25 °C | T_oil,ss 84 W, 25 °C | T_oil,ss 42 W, 55 °C | T_oil cold 42 W @ 60 / 180 min |
|---|---|---|---|---|---|---|
| 5 | 76.9 | 124 | 60.1 °C | **95.2 °C** | **90.1 °C** | 47.1 / 57.4 °C |
| 10 (reference) | 76.8 | 62 | 55.9 °C | 86.8 °C | 85.9 °C | 43.3 / 53.3 °C |
| 20 | 76.8 | 31 | 53.8 °C | 82.6 °C | 83.8 °C | 41.4 / 51.2 °C |

The slow time constant is insensitive to the split (76.8 vs 76.7 min). The measured oil temperature can be **2–8 K above the 1-node mean** if the oil-to-wall conductance is low (G_om 5–10 W/K); for G_om = 5 continuous 2× at 25 °C would exceed 90 °C. The 1-node result (51.7 °C rated) is the declared design basis; the 2-node check is a WATCH item to be calibrated by the measured oil-vs-housing difference.

### 1.7 Thermal / efficiency consistency check (see also §4.3)
At rated: P_loss = 210 × (1 − 0.80) = 42 W. Hand mesh formula with μ = 0.05: η_mesh = tan γ / tan(γ + atan μ) = 0.7628 → mesh loss alone 49.8 W (> 42 W). Bearing friction ≈ 3.0 W (μ_b = 0.0012, P_eq 246/350 N, dm 60/65 mm); seals 0.6–17.6 W (nominal 5.9 W, §2.3); churning < 0.1 W (bound 1 W). With aux losses 3.2 / 10 / 22.4 W, 42 W total loss implies **μ_eff = 0.037 / 0.029 / 0.017** (η_mesh 0.815 / 0.848 / 0.907). Conversely, if μ = 0.05 holds in service, total loss = 53.0 / 59.8 / 72.2 W → η_total = 0.748 / 0.715 / 0.656 and T_oil,ss at 25 / 40 / 55 °C ambient = 58.7/73.7/88.7 (low aux), 63.0/78.0/93.0 (nominal aux), 70.9/85.9/100.9 °C (high aux). For 55 °C ambient the minimum efficiency to stay ≤ 90 °C is **η ≥ 0.738** (55.0 W at h = 12). ⇒ η = 0.80 is self-consistent with a well-lubricated EP film (μ_eff ≈ 0.03), but the μ = 0.05 formula is conservative → **WATCH**: measure P_in, T_out, n_out in the run-in test; the thermal margin is sensitive to η and h together.

**§1 verdict:** **PASS analytical** at rated load and at 2× peak at 25 °C ambient for the 1-node model (51.7 °C / 78.4 °C); **WATCH** for: h assumed (break-even 9.9 W/m²K), 55 °C ambient (81.7 °C rated, 2× not allowed), continuous 2× at ≥ 40 °C ambient, 2-node oil lag, and efficiency/loss real value.

---

## 2. Seal operating checks (b)

### 2.1 Speed, pressure, interference, geometry

| Check | Input seals 2× GB-115 36×52×7 | Output seals 2× GB-116 40×55×8 | Limit / criterion | Verdict |
|---|---|---|---|---|
| Shaft surface speed v = π·d·n/60 | π·0.036·1400/60 = **2.639 m/s** | π·0.040·140/60 = **0.293 m/s** | DIN 3760 NBR ≈ 10–12 m/s | **PASS** (22 % / 2.4 % of 12 m/s) |
| Static pressure at seal | ≈ 0 (lip above oil, mist only) | ≤ 2.32 mbar = 0.000232 MPa | 0.05 MPa (0.5 bar) for standard DIN 3760 B | **PASS** (0.46 % of limit) |
| Lip interference (free lip ID − shaft)/2 | (36.2 − 36)/2 = **0.100 mm radial** (0.278 % of d) | (40.2 − 40)/2 = **0.100 mm radial** (0.250 % of d) | typical radial preload ≈ 0.1–0.25 mm, garter spring ensures follow | **PASS** (modest preload; verify feel/leak on assembly) |
| Seal seat / body | Ø52 H8 × 6 in retainer GB-103A; 1 mm body projects into Ø64 bore | Ø55 H8 × 6 in retainer GB-103B; 2 mm body projects into Ø70 bore | no rubbing on rotating parts | **PASS** (CAD, Lubrication_Report §6) |
| Shaft journal | Ø36 h11, Ra 0.4 plunge ground | Ø40 h11, Ra 0.4 plunge ground | Ra ≤ 0.5 µm, no lead spiral | PASS by drawing (inspect on part) |

### 2.2 Oil level vs seal axis and hydrostatic pressure
- **Input:** axis Z = 100 mm, oil level Z = 68 mm → axis **32 mm above oil**; lowest point of lip (radius 18 mm) at Z = 82 → **14 mm above oil surface**; seal OD bottom Z = 74 → 6 mm above oil. The lip runs on **splash mist / oil flung from the wheel** (not immersed).
- **Output:** axis Z = 68 mm = **oil level** → lip centre at the oil surface, **lower half of the lip immersed**; seal OD bottom at Z = 68 − 27.5 = 40.5 mm → depth below oil surface h = **27.5 mm**.
- Hydrostatic pressure p = ρ·g·h (ρ = 860 kg/m³, g = 9.81): at seal OD bottom h = 0.0275 m → **p = 232 Pa = 2.32 mbar (≈ 2.4 mbar)**; at lip centreline (h = 20 mm) → 169 Pa = 1.69 mbar. Compare DIN 3760 limit 0.05 MPa (0.5 bar): 2.32 mbar = **0.46 %** of the limit.
- **Static leak risk:** oil level at the output seal axis gives only 1.7–2.3 mbar head on the lip and **zero** static head on the input seals and on the cover gasket (joint at Z = 150.9, 83 mm above oil). With an elastomer lip in contact (zero gap) and garter spring, static weepage is not expected provided the lip is wetted at assembly; if the lip is damaged or the garter spring is missing, the head is still small but oil will migrate along the shaft by capillary action/wetting → inspect at assembly.

### 2.3 PV estimate, friction heat, lip temperature
- Nominal contact pressure over the full seal width w (7 / 8 mm): p = F/(π·d·w) with F = 10 N → input **0.0126 MPa**, output **0.0099 MPa** (≈ 0.01 MPa as expected). This is a nominal PV figure only: over a real lip contact band of b ≈ 0.25 mm the same 10 N gives ≈ **0.35 MPa (input) / 0.32 MPa (output)**.
- Friction heat per seal **Q = μ_lip·F·v** (F = 5–15 N, μ_lip = 0.1–0.2; nominal F = 10 N, μ = 0.1):

| Seal | v (m/s) | Q min (μ 0.1, F 5 N) | **Q nominal (μ 0.1, F 10 N)** | Q max (μ 0.2, F 15 N) | Q with oil film (μ 0.03–0.05, F 5 N) |
|---|---|---|---|---|---|
| Input (per seal) | 2.639 | 1.32 W | **2.64 W** | 7.92 W | 0.40–0.66 W |
| Output (per seal) | 0.293 | 0.15 W | **0.29 W** | 0.88 W | 0.04–0.07 W |
| **All 4 seals** | — | **2.93 W** | **5.86 W** | **17.59 W** | **0.88–1.47 W** |

**Honest correction of the task hint:** Q = μ·F·v with F = 5–15 N and μ = 0.1–0.2 evaluates to **1.3–7.9 W per input seal**, not 0.05–0.1 W (0.05–0.1 W would need F ≈ 0.2–0.4 N at μ = 0.1). Only a developed hydrodynamic oil film with μ_eff ≈ 0.03–0.05 and reduced effective radial force (≈ 5 N) gives the lower ~0.4–0.7 W. Seal friction is therefore **not negligible** in the no-load budget: 0.9–1.5 W (film) up to 5.9 W nominal / 17.6 W worst case for the four seals. The 8 W no-load assumption in §1 is at the low end; the run-in temperature prediction is insensitive (30 min rise 1.65 K at 8 W, 5.15 K at 25 W, both < 20 K).
- **Lip bulk temperature rise:** half the heat goes into the seal body / retainer; seat contact area A = π·D_od·6 mm (9.80×10⁻⁴ m² input, 1.037×10⁻³ m² output), α = 1000 W/m²K (500–1500): ΔT = 0.5·Q/(α·A) → **input nominal 1.35 K (max 8.1 K at Q = 7.9 W, α = 500)**; output nominal 0.14 K (max 0.85 K). Local flash temperature in the contact band is higher (estimated +10–30 K) but the lip bulk stays < 60 °C at rated sump 52 °C (NBR continuous limit ≈ 100–120 °C); at 2× steady 78.4 °C sump the input lip approaches ~80–90 °C → another reason to keep 2× short-time.
- **Assembly / running requirements:** clean shaft (no axial score marks), oil or grease the lips and journals at assembly (mandatory, especially for the input seals 32 mm above oil), press square with lip toward oil, outer face flush; protective sleeve over shaft keyway during assembly. After 30 min run-in check the input retainer for weepage/mist.

**§2 verdict:** **PASS analytical** (speeds, p·v, interference, hydrostatic head far inside DIN 3760 NBR limits); **WATCH** for input seals running on splash mist only (pre-lubricate; monitor weepage during run-in) and for seal friction contributing up to several W; **physical leak test NOT RUN (hardware)**.

---

## 3. Bearing speed / lubrication / oil (c)

### 3.1 Speed and oil supply

| Bearing (qty) | d×D×B (mm) | n (rpm) | d·n (mm·rpm) | n·dm (dm = 60/65 mm) | Supply | Verdict |
|---|---|---|---|---|---|---|
| 6208 ×2 (input) | 40×80×18 | 1400 | **56 000** | **84 000** | axis 32 mm above oil level; outer-ring bottom 8 mm below oil surface, ball-pitch lowest point 2 mm above oil, inner-ring bottom 12 mm above → splash/mist, lower outer ring wetted | PASS |
| 6209 ×2 (output) | 45×85×19 | 140 | **6 300** | **9 100** | axis at oil level, lower half immersed → direct oil bath/splash | PASS |

Both are far below oil-lubricated deep-groove ball bearing limits (d·n ≈ 0.5×10⁶ for oil; 56 000 = 11 %). Input bearings are not in an oil bath but receive oil mist/fling from the worm and partially wetted outer ring; with only 120 N radial load each and L10 ≈ 2.7×10⁷ h, lubrication regime is non-critical for fatigue life but matters for friction/noise.

### 3.2 Oil viscosity (Walther D341, ν40 = 220 cSt, ν100 = 19 cSt) vs required viscosity
log₁₀(log₁₀(ν + 0.7)) = A − B·log₁₀(T_K); A = 8.8205, B = 3.386 (from 40 °C and 100 °C points).

| T_oil (°C) | 0 | 10 | 25 | 30 | 40 | 50 | **51.7 (rated)** | 60 | **78.4 (2×)** | 90 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ν (cSt) | 5287 | 1978 | 585 | 412 | 220 | 127 | **117** | 79 | **37.6** | 25.6 | 19.0 |

- Required rated viscosity ν₁ (SKF rated-viscosity chart, approximate read; operating temperature): 6208 (n·dm 84 000, dm 60) ≈ **13 mm²/s**; 6209 (n·dm 9 100, dm 65, low speed) ≈ **50 mm²/s** (±15 % chart reading). The task's "~13 mm²/s for dn 56 000" agrees for the input bearing; note VG 220 at 52 °C is **~117 mm²/s** by D341 (not 60–70; 60–70 cSt corresponds to ~63–66 °C).
- Viscosity ratio κ = ν/ν₁ at rated (51.7 °C, 117 cSt): **6208 κ = 8.98; 6209 κ = 2.33** → both > 1 → **PASS at rated**.
- At 2× steady oil 78.4 °C (37.6 cSt): 6208 κ = 2.90; **6209 κ = 0.75** (< 1) → slightly starved viscosity for the slow output bearing under continuous 2×; with L10 = 1.2×10⁸ h this is practically harmless but confirms 2× should be short-time. At 90 °C (25.6 cSt) 6209 κ = 0.51 — still far above EP failure threshold, but do not run continuously above 80–85 °C.
- Cold oil: at 10 °C ≈ 1978 cSt, at 0 °C ≈ 5287 cSt → run 5–10 min no-load before full load below ~10 °C.

### 3.3 Churning loss and loss-budget consistency
- **Churning (half-immersed wheel):** wheel tip radius 21.2 mm, 140 rpm → tip speed ω·R = 14.66 × 0.0212 = **0.311 m/s**; Re_ω = ωR²/ν ≈ 57 (laminar). Viscous + tooth form-drag estimate gives **< 0.1 W**; generous bound **≤ 1 W**. At this low wheel speed churning is negligible.
- **Budget at 210 W input / 42 W total loss (withdrawn 0.21 kW screening basis; at the 0.16 kW declared rating: 160 W input, 32 W loss):** bearings ≈ **3.0 W** (μ_b 0.0012, P_eq 246.3 N / 349.8 N, dm 60/65 mm, ω 146.6 / 14.66 rad/s); seals 0.9–1.5 W (film) up to 5.9 W nominal boundary (17.6 W worst); churning ≤ 1 W; windage ≈ 0.2 W → **auxiliary ≈ 4–10 W**; mesh loss ≈ **32–38 W** (μ_eff ≈ 0.029–0.037, η_mesh ≈ 0.82–0.85). The hand formula with μ = 0.05 gives η_mesh = 0.763 → 49.8 W mesh loss alone, i.e. total 53–60 W, η_total 0.72–0.74 (still below 90 °C at 25/40 °C ambient; at 55 °C borderline, see §1.7). **Consistency note:** η = 0.80 and P_loss = 42 W are consistent with a well-lubricated EP oil film; the μ = 0.05 formula is conservative. The run-in test must measure P_in and P_out to fix the real loss.

**§3 verdict:** **PASS analytical** at rated duty (speeds, oil supply, κ = 9.0 / 2.3, churning ≤ 1 W); **WATCH** for continuous 2× (6209 κ ≈ 0.75) and for the efficiency assumption (measured efficiency ≥ 0.72 required, target 0.80).

---

## 4. Breather / pressure equalisation (d)

Air volume V_air = cavity 0.62 L − oil 0.40 L = **0.22 L**; oil expansion coefficient β = 0.7×10⁻³ /K; p₁ = 101.325 kPa, T₁ = 298.15 K (25 °C). Unvented: p₂/p₁ = (T₂/T₁)·V_air/(V_air − ΔV_oil), ΔV_oil = β·V_oil·ΔT.

| Case | T_oil | Heating only: p₂/p₁ / Δp | Oil expansion ΔV_oil | With oil expansion: p₂/p₁ / **Δp** |
|---|---|---|---|---|
| Rated 42 W, 25 °C ambient | 51.72 °C | 1.0896 / **9.08 kPa (0.091 bar)** | 7.48 mL | 1.1280 / **12.97 kPa (0.130 bar)** |
| 2× peak 84 W, 25 °C ambient | 78.44 °C | 1.1792 / 18.16 kPa (0.182 bar) | 14.96 mL | 1.2653 / **26.88 kPa (0.269 bar)** |

- Air expelled on heating to rated: 0.22 L × 0.0896 = 19.7 mL + oil 7.5 mL = **27.2 mL**.
- **Vent flow requirement:** worst-case initial rate after a cold start to 84 W: dV/dt = (V_air/T + β·V_oil)·(P/C) = (6.8×10⁻⁴ + 2.8×10⁻⁴ L/K) × (84/7235 K/s) = 1.12×10⁻⁵ L/s = **0.63 mL/min**; rated step after run-in 0.33 mL/min; a rapid 15 K ambient rise in 5 min → 2.9 mL/min. A 0.94 mm equivalent hole would pass 0.63 mL/min at only 1 mbar; any standard vented breather (GB-112, M10×1.5, DIN 3401 type) flows litres/min → **margin > 1000×**. Do not paint or block the vent; keep dust/water protection (sintered filter / cap).
- Without a vent: 0.09–0.13 bar gauge at rated, 0.18–0.27 bar at 2×; this exceeds what the lip seals should see continuously (lip seals are designed for ≤ 0.5 bar but pressure pushes oil past the lips, causes weepage and stresses the cover gasket; cooling then creates vacuum and draws water/dust in). **GB-112 must be a vented breather in production** — the CAD solid is a simplified plug without a vent hole (noted in Lubrication_Report).

**§4 verdict:** **PASS analytical** — vented breather GB-112 (DIN 3401) is required and any standard M10×1.5 breather is hydraulically adequate; if an unvented plug were fitted, 0.09–0.27 bar would develop → **FAIL (not allowed)**.

---

## 5. Oil oxidation life estimate (e)

Arrhenius: L(T) = L_ref·exp[(E_a/R)·(1/T − 1/T_ref)], R = 8.314 J/mol·K, T_ref = 363.15 K (90 °C), L_ref = 2500–5000 h at 90 °C (ASSUMED reference for a good ISO VG 220 EP mineral oil; E_a = 80–90 kJ/mol ASSUMED). Rule-of-thumb check: life doubles per 10 K lower.

| Oil temp | E_a = 80 kJ/mol: factor / life (h) | E_a = 90 kJ/mol: factor / life (h) | Rule of 10 K: factor / life (h) |
|---|---|---|---|
| **52 °C (rated sump, 51.7 °C)** | 22.1× → **55 300–110 600 h** | 32.6× → **81 500–162 900 h** | 13.9× → 34 800–69 600 h |
| 65 °C | 7.09× → 17 700–35 500 h | 9.06× → 22 600–45 300 h | 5.7× → 14 200–28 500 h |
| **78.4 °C (continuous 2×)** | 2.39× → **5 980–11 950 h** | 2.67× → **6 670–13 330 h** | 2.23× → 5 570–11 150 h |
| 90 °C (reference/limit) | 1.00× → 2 500–5 000 h | 1.00× → 2 500–5 000 h | 1.00× → 2 500–5 000 h |

- Oxidation rate at 52 °C is only **3–5 %** of the rate at 90 °C (factor 22–33); at 78.4 °C it is **37–42 %** of the 90 °C rate. **1 h at 78.4 °C ages the oil like 9.5 h (Ea 80) to 12.6 h (Ea 90) at 51.7 °C** → continuous 2× operation or sustained oil > 80 °C consumes oil life ~10× faster.
- At rated duty the calculated oxidation life (≥ 55 000 h ≈ 6 years continuous) is far longer than any realistic maintenance interval; real life will be governed by **contamination (water, dust, bronze/steel wear particles — Cu is catalytically active), additive depletion, thermal cycling and aeration**, not by base-oil oxidation. Hence the short 300 h first change (flush run-in debris) and 2500–5000 h / 1 year interval are appropriate and conservative.
- **Oil condition limits for sampling** (recommendations, to be agreed with oil supplier): viscosity at 40 °C 190–250 cSt (±10–15 % of 220); TAN increase < 0.5–1.0 mg KOH/g (or < 2× fresh oil value); water < 0.05 % (500 ppm); ICP wear metals trended — Fe < 100–150 ppm, Cu < 30–50 ppm (bronze wheel), alert on sudden rise; ISO 4406 cleanliness trend; visual: no milky emulsion, no heavy sludge, no metallic glitter.

**§5 verdict:** **WATCH (analytical estimate only)** — oxidation life at rated sump 52 °C is long (55 000–163 000 h by Arrhenius; 35 000–70 000 h by 10 K rule); continuous 2× at 78.4 °C drops it to 6 000–13 400 h. Confirm by oil sampling on the first unit (300 h first change, then 2500–5000 h / 1 year).

---

## 6. Virtual leak calculation (g)

Laminar annular (Poiseuille) flow through a circumferential gap c between shaft Ø40 and the seal bore, axial length L, driven by the static oil head Δp = ρgh = 232 Pa (output seal, bottom, 27.5 mm depth):
**q = π·D·c³·Δp / (12·μ·L)**. Oil dynamic viscosity: μ(52 °C) = 117 cSt × 0.86 = **0.1004 Pa·s**; μ(25 °C) = 585 cSt × 0.86 = **0.503 Pa·s**. Using the full seal width L = 8 mm (optimistic — the actual sealing path is only the lip land ≈ 0.2–0.5 mm).

| Gap c (mm) | q at 52 °C, L = 8 mm | q at 25 °C, L = 8 mm | q per day at 52 °C | q at 52 °C if L = 0.3 mm lip land |
|---|---|---|---|---|
| 0.02 | **0.087 mL/h** | 0.017 mL/h | 2.1 mL/day | 2.3 mL/h |
| **0.05** | **1.36 mL/h** | 0.27 mL/h | **32.7 mL/day** | **36.3 mL/h** |
| 0.10 | **10.9 mL/h** | 2.17 mL/h | 261 mL/day | 290 mL/h |

- Under only **2.3 mbar**, a 0.05 mm circumferential clearance would pass **≈ 1.4 mL/h (≈ 33 mL/day)** of warm oil through the full 8 mm width, and ≈ 36 mL/h through a realistic 0.3 mm lip land; a 0.1 mm gap passes 10.9 mL/h. **Couette drag** of the rotating shaft (140 rpm, v = 0.293 m/s, zero pressure gradient) through a 0.05 mm annulus is q = (v/2)·π·D·c = **3.3 L/h** — an open clearance cannot act as a seal at all.
- This demonstrates quantitatively why the **lip seal contact (zero gap, garter spring, radial preload 0.1 mm)** is essential: the elastomer lip closes the gap and its residual film (µm-scale, hydrodynamic) plus reverse-pumping lip geometry keeps leakage at the "no drop" level. The calculation is conservative in the direction that any lip damage/missing garter spring (gap ≥ 0.02–0.05 mm) or scored shaft (axial scratch = local gap) produces measurable leakage.
- Cover gasket (Z = 150.9, above oil, no static head): only relevant if the breather is blocked (Δp = 12.97 kPa at rated). A hypothetical defect channel 10 mm wide × 0.05 mm gap × 30 mm long would pass ≈ **1.62 mL/h** at 52 °C → clean faces, correct 26.7 % squeeze in the groove, and a vented breather are the controls.
- Input seals sit above oil (no hydrostatic Δp); leakage there would be splash/mist wetting only, addressed by the dynamic leak inspection.

**§6 verdict:** **PASS analytical** (0.02–0.05 mm clearance gives 0.09–1.4 mL/h at 2.3 mbar → lip contact required and specified); actual leak tightness **NOT RUN (hardware)**.

---

## 7. Run-in / leak / functional test protocol (f) — executable on the first built unit

*All leak, run-in, life and overload tests are NOT RUN (no hardware). This procedure + acceptance criteria + data sheet is the replacement.*

### 7.1 Prerequisites, safety, instrumentation
- Unit built per drawings: seals pressed square lip-inward (GB-115 ×2 input, GB-116 ×2 output), gasket in groove, bearings seated, cover screws M8 tightened (guidance 22.8 N·m, confirm company standard), drain plug GB-111 with new bonded seal, **vented** breather GB-112.
- **Oil:** 0.40 L ISO VG 220 EP worm-gear oil (yellow-metal compatible, AGMA 5 EP / CLP 220 / CKD 220), filtered; fill through GB-112; level via dipstick = **94 mm wet length from cover top face (Z = 68 ± 2 mm)**.
- **Safety:** guard the rotating shafts/coupling; emergency stop; lock-out before any tool contact; oil at ≤ 90 °C; no air pressure above 0.3 bar; do not spin under air pressure; clean oil spills.
- **Rig:** variable-speed drive (motor 0.37–0.55 kW, 1400 rpm at 50 Hz) with torque/speed measurement on input (torque transducer or reaction torque + speed), output loaded by adjustable brake/dynamometer (rated 8.73 N·m at 140 rpm, 2× peak 17.46 N·m, power 0.16–0.32 kW; up to 0.21 kW / 11.46 N·m only as an accelerated screening case) or calibrated generator + load bank; ambient 15–30 °C, still air, no direct sunlight/forced draft (record ambient).
- **Instrumentation:** tachometer input & output; torque/power input & output; thermocouples: ambient, **sump oil** (sheathed probe through a modified drain plug or quick stop-and-dip through filler), housing skin at 3 points (near input retainer +X, output retainer +Y, cover top); vibration meter (velocity RMS at housing, 10–1000 Hz); sound level meter; stopwatch; dipstick; graduated tray; 10–20 µm filter paper; magnet; balance; torque wrench; fresh oil + bonded seals; ISO VG 220 grease/oil for seal pre-lube.

### 7.2 Test sequence

| Step | Operation | Duration | Measurements | Acceptance criteria | Predicted (1-node, 25 °C ambient) |
|---|---|---|---|---|---|
| 0. Pre-check | Rotate by hand (smooth, backlash present); check seal lips oiled; record output angular backlash; fill 0.40 L / level 94 mm ± 2 mm | — | backlash at output (nominal ≈ 1.1° ≈ 0.95 mm at R 50 mm), dipstick, mass of oil filled | free rotation, no rubbing | — |
| **1. Static leak check** | Level unit on level surface, stand | **30 min** | visual at 4 seals, gasket joint, GB-111, GB-112; level re-check | **no wet spots, no drops, no seep** at any seal/gasket/plug; level stable ± 2 mm | no static head on gasket/input seals; 2.3 mbar at output seal |
| 1b. Optional air test | Dry air at **0.2–0.3 bar max** (never > 0.3 bar) through breather port with drain plug fitted; soap solution at joints/seals; hold | 5 min | bubble check | no continuous bubbles at gasket/plugs; a few bubbles at lip seals are **not** a rejection (air test indicative only; oil test governs); **do not spin** shafts; vent before opening | lip seals designed for oil, not air |
| **2. No-load run-in** | 1400 rpm input, no load; check for abnormal noise immediately; after 5 min stop, wait 5 min, re-check level & top up (per Lubrication_Report) | **30 min** | P_in (after warm-up, last 10 min average), T_oil, T_housing, vibration, noise, leak inspection with white tissue at 10/20/30 min | **P_in ≤ 25 W** (estimate 2.6–22.6 W; expected 8–15 W; investigate if > 20 W); **oil temp rise < 20 K** (predicted 1.65 K at 8 W, 5.15 K at 25 W); no drip; vibration ≤ 1.8 mm/s RMS; noise ≤ 70 dB(A) at 1 m; smooth running | T_oil 26.7 °C after 30 min (8 W); with 15 W 28.1 °C |
| **3a. 25 % load** | P_in 40 W, T_in 0.273 N·m, T_out 2.18 N·m, 140 rpm out | **15 min** | T_oil, T_housing, P_in, T_out, n_out, vibration, noise, leaks | no leaks; T_oil ≤ 80 °C; vibration ≤ 1.8 mm/s; ratio 10:1 ± 0.5 % | 28.2 °C (loss 16.5 W) |
| **3b. 50 % load** | P_in 80 W, T_in 0.545 N·m, T_out 4.37 N·m | **15 min** | same | same | 30.5 °C (loss 25 W) |
| **3c. 75 % load** | P_in 120 W, T_in 0.818 N·m, T_out 6.55 N·m | **30 min** | same + oil sample (5 mL) for baseline | same | 35.6 °C (loss 33.5 W) |
| **3d. 100 % load (Rev C2 declared)** | P_in 160 W, T_in 1.091 N·m, T_out 8.73 N·m | **60 min minimum; extend to 180 min** (or until rise ≤ 0.5 K/10 min) | every 5 min: T_oil, T_amb, T_housing; at end: P_in, T_out, n_in, n_out, vibration, noise, full leak inspection; exponential fit of T_oil(t) → T_oil,ss | **T_oil ≤ 80 °C always (hard stop at 90 °C)**; at 25 °C ambient T_oil(60 min) ≤ 50 °C; **extrapolated steady T_oil ≤ 80 °C and ΔT_ss = T_oil,ss − T_amb ≤ 35 K**; **η = P_out/P_in ≥ 0.72** (target 0.80); ratio n_out/n_in = 0.100 ± 0.5 %; vibration ≤ 1.8 mm/s RMS (alarm 4.5); noise ≤ 70 dB(A); **no drips / no running film at any seal, gasket or plug** (a slight damp film at a lip with no drop formation in 15 min = record "weep — monitor") | **44.3 °C at 60 min**, 50.2 °C at 180 min (step schedule, loss model 8 + 34·load); steady 51.7 °C; T_oil,ss 51.7 ± 5 K above ambient expected; note 60 min is only ~54 % of the final rise (τ = 77 min) |
| **4. Overload (optional)** | **Preferred: 150 %** (P_in 240 W, T_in 1.637 N·m, T_out 13.10 N·m) for **10 min**; then **200 %** (P_in 320 W, T_in 2.183 N·m, T_out 17.46 N·m) for **5 min only if 150 % passed** (do NOT exceed 200 % = 2× declared; 420 W would give 175.8 MPa > Rp0.2 170 MPa on the conjugate wheel) and rig has torque/power protection; apply load gradually (no shock) | 10 min (+5 min) | T_oil before/after, vibration, noise, leaks, P_in, T_out; after overload return to 100 % for 10 min and re-check | no abnormal noise, no vibration jump > 1.0 mm/s, no leak, T_oil < 80 °C; no tooth/impact damage; 150 %: wheel root 100.4 MPa, FEA SF 1.69; 200 %: 133.9 MPa, SF 1.27 (Rev C2 conjugate wheel) (static, no shock) — **2× overload is at risk; skip on the first unit if any doubt, or do only 150 %** | oil temp rises only ~2–4 K during 5–10 min overload (τ = 77 min); local tooth flash not modelled |
| **5. Shut-down, drain, inspect oil** | Stop, cool, drain warm oil through GB-111 into clean tray; measure volume; filter through 10–20 µm paper; weigh/dry residue; pass magnet through oil and tray; inspect oil colour | — | drained volume, residue mass, magnet catch, oil appearance | drained volume **0.35–0.42 L**; no metallic glitter / bronze flakes; residue on filter small (no free bronze particles); oil not milky/black; **note: GB-111 has no magnetic insert in BOM — use external magnet or retrofit magnetic plug** | — |
| **6. Refill & records** | New bonded seal on GB-111; refill fresh ISO VG 220 to 94 mm; complete data sheet; sign | — | — | all steps recorded, acceptance signed | — |

### 7.3 Failure / stop criteria (any one → stop, investigate, record non-conformance)
- Oil temperature > 80 °C at ambient ≤ 30 °C, or > 90 °C absolute at any time/any ambient (hard limit).
- Oil temperature still rising with extrapolated steady > 80 °C or ΔT_ss > 35 K, or rise > 10 K in any 10 min at constant load after 60 min.
- Any dripping leak (drop formation) at seals, gasket joint, drain plug, breather; level drop > 2 mm in 30 min.
- No-load input power > 25 W after 20 min warm-up; rated efficiency < 0.72; ratio outside 10:1 ± 0.5 %.
- Vibration > 4.5 mm/s RMS or sudden increase > 1.0 mm/s; abnormal noise (knocking, squeal, bronze grinding); smell of overheating.
- Oil: metallic glitter, bronze flakes, milky emulsion, charring; drained volume outside 0.35–0.42 L.
- Overload step: any of the above, or sustained shock/impact (not permitted: 2× is short-time static rating SF 1.27 of the Rev C2 conjugate wheel).

### 7.4 Post-test teardown inspection (first article / after acceptance run)
- **No inspection cover exists** on the housing (top cover GB-102 only) → tooth-flank contact pattern cannot be observed running; inspect after removing the cover / teardown: wheel loaded-flank contact patch should be centred on the face width (18 mm), cover ≥ 50–60 % of face width and ≥ 40–50 % of tooth depth, not at tooth tip or edges; look for scoring/galling/pitting/bronze transfer on the worm; backlash re-measure (nominal 0.57 mm total at pitch = 0.285 mm/flank thinning of the envelope tooth).
- **Seals:** lip direction toward oil, garter springs present, even wear band on lip, no cuts/nicks/heat hardening, shaft journal free of axial score marks; retainer seats intact; replace seals on reassembly.
- **Bearings:** axial/radial play vs new; smooth rotation, no discoloration or brinelling; grease/oil condition.
- **Gasket:** permanent set/cracks, groove imprint continuous; replace if damaged. **Key/keyway:** no fretting/loose fit. **Gearbox internals:** clean, no loose debris; record photo evidence.

### 7.5 Acceptance record / data sheet (copy for the test log)

Unit S/N: ________  Date: ________  Tester: ________  Ambient: ______ °C  Oil: ISO VG 220 EP, batch ________  Oil filled: ______ L (dipstick ______ mm)

| Step | t_start | t_end | n_in (rpm) | n_out (rpm) | P_in (W) | T_in (N·m) | T_out (N·m) | P_out (W) | η | T_oil (°C) | T_housing (°C) | T_amb (°C) | Vib (mm/s RMS) | Noise dB(A) | Leak? (none/film/drip) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 Pre-check | | | | | | | | | | | | | | | | |
| 1 Static 30 min | | | | | | | | | | | | | | | | |
| 2 No-load 30 min | | | | | | | | | | | | | | | | |
| 3a 25 % 15 min | | | | | | | | | | | | | | | | |
| 3b 50 % 15 min | | | | | | | | | | | | | | | | |
| 3c 75 % 30 min | | | | | | | | | | | | | | | | |
| 3d 100 % 60 min | | | | | | | | | | | | | | | | |
| 3d 100 % 180 min (if run) | | | | | | | | | | | | | | | | |
| 4 Overload 150 % 10 min | | | | | | | | | | | | | | | | |
| 4 Overload 200 % 5 min (opt.) | | | | | | | | | | | | | | | | |
| 5 Drain/oil inspect | | | | | | | | | | | | | | | | |

Oil drained: ______ L  Residue: ______ mg  Magnet catch: ______  Colour: __________  Backlash: ______°  Notes: ______________________
Overall verdict: ☐ PASS all steps  ☐ PASS with observations  ☐ FAIL (step ____)   Signature: ______________

---

## 8. Honest verdict table (h)

| Item | Method | Result | Criterion | Verdict |
|---|---|---|---|---|
| Thermal transient, rated 42 W, 25 °C (1-node) | C = 7235 J/K, τ = 76.7 min, closed form | t50 53.2 min, t80 123.5 min, steady 51.72 °C | ≤ 90 °C | **PASS analytical** |
| Thermal steady rated at 25/40/55 °C ambient | ΔT = P/(hA), h = 12 assumed | 51.7 / 66.7 / 81.7 °C; max continuous ambient 63.3 °C | ≤ 90 °C | **PASS analytical** (WATCH at 55 °C if h < 9.2) |
| Thermal 2× peak 84 W at 25 °C ambient | ΔT = P/(hA); 2-node check | 78.44 °C steady, never reaches 80/90 °C from cold; 2-node oil 86.8 °C (G 10) / 95.2 °C (G 5) | ≤ 90 °C | **PASS analytical** (short-time only); **WATCH** continuous 2× / low G_om |
| Thermal 2× peak at 40 / 55 °C ambient | transient step from rated steady | steady 93.4 / 108.4 °C; 90 °C reached in 157 / 28.5 min | not continuous | **WATCH** (limit 2× duration; not allowed at 55 °C) |
| Thermal h sensitivity ±30 % | h = 8.4 / 12 / 15.6 W/m²K | τ = 109.6 / 76.7 / 59.0 min; 84 W at 25 °C → 101.3 / 78.4 / 66.1 °C | ≤ 90 °C | **WATCH** (h assumed; break-even 9.9 W/m²K at 84 W/25 °C, 9.2 at 42 W/55 °C) |
| Efficiency / loss budget consistency | η_mesh formula + aux losses | η = 0.80 ⇔ μ_eff 0.029 (aux 10 W); μ = 0.05 → η_mesh 0.763 → loss 53–60 W | consistent with assumed η | **WATCH** (measured P_in/P_out in run-in test decides) |
| Seal speed / pressure / interference | DIN 3760 NBR limits; CAD | v_in 2.64 m/s, v_out 0.29 m/s vs 10–12 m/s; 2.3 mbar vs 0.5 bar; radial interference 0.1 mm; nominal PV 0.013/0.010 MPa | ≤ 10–12 m/s, ≤ 0.05 MPa | **PASS analytical** |
| Seal lubrication position / friction heat | oil level Z = 68; Q = μ·F·v; seat ΔT | input lip 32 mm above oil (lowest point 14 mm); output lip at oil level (half immersed); input seal 1.3–7.9 W (nom 2.6 W), output 0.15–0.88 W; bulk lip rise 1.4 K nom (max 8.1 K) | NBR ≤ 100–120 °C; no dry running | **WATCH** (pre-lubricate lips; input seals run on splash mist) |
| Bearing speed / oil viscosity | d·n, n·dm, Walther D341, κ = ν/ν₁ | 6208: 56 000 / 84 000, κ 9.0; 6209: 6 300 / 9 100, κ 2.3 (rated 51.7 °C, 117 cSt); at 78.4 °C 37.6 cSt → 6209 κ 0.75 | κ ≥ 1 at rating | **PASS analytical** at rated; **WATCH** continuous 2× |
| Churning vs 42 W budget | drag estimate half-immersed wheel | tip speed 0.31 m/s; churning < 0.1 W (bound 1 W); bearings ~3 W; seals 0.9–17.6 W; mesh remaining 20–39 W | sum within 42 W | **PASS analytical** (budget closes: μ_eff 0.017–0.037) |
| Breather / overpressure | isochoric heating + oil expansion | unvented 9.1 kPa heat only, 13.0 kPa incl. oil expansion; 2× 18.2 / 26.9 kPa; vent flow ≤ 0.63 mL/min (std breather > 1000×) | vented breather GB-112 (DIN 3401) | **PASS analytical** (vented part mandatory in production) |
| Oil oxidation life | Arrhenius E_a 80–90 kJ/mol, ref 2500–5000 h @ 90 °C | 52 °C: 55 300–162 900 h; 78.4 °C: 5 980–13 330 h; 1 h at 78.4 °C = 9.5–12.6 h at 51.7 °C | ≥ 2500–5000 h / 1 yr | **WATCH** (estimate only; contamination governs) |
| Virtual leak through 0.02–0.10 mm gap | laminar annulus, Δp = 232 Pa | 0.05 mm: 1.36 mL/h at 52 °C (0.27 at 25 °C) over 8 mm; 36.3 mL/h over 0.3 mm land; Couette 0.05 mm → 3.3 L/h | zero-gap lip contact (garter spring) | **PASS analytical** (leak test NOT RUN) |
| Static / dynamic leak test | protocol steps 1–3 | not executed (no hardware) | no drops/wet spots; level stable | **NOT RUN (hardware)** |
| Run-in / load-step / overload functional test | protocol steps 2–4 | not executed (no hardware) | no-load ≤ 25 W; oil ≤ 80 °C; η ≥ 0.72; ratio 10:1 ± 0.5 %; vibration ≤ 1.8 mm/s | **NOT RUN (hardware)** |
| Oil life / seal life / wear / pitting / teardown | long-term test + oil sampling + teardown | not executed (no hardware) | per oil limits, contact pattern, seal lip, bearing play | **NOT RUN (hardware)** |

**Mandatory statement:** This report is an **analytical / virtual validation only**. The physical tests for **leakage, run-in, functional load steps, overload, oil life / wear / pitting and seal life have NOT been run** because no hardware exists yet. They **must be confirmed on the first built unit** using the protocol in §7 (acceptance criteria, stop criteria and data sheet included), together with measurement of the heat-transfer coefficient h (housing skin vs oil temperature) and the actual efficiency/loss at rated load. Until then, thermal/h and efficiency margins, continuous 2× operation, input-seal mist lubrication, oil life and all leakage results remain **WATCH / NOT RUN (hardware)**. Structural limits remain as in `Stress_Report.md` (wheel root SF 2.59 rated / 1.30 at 2× peak; contact fatigue & wear not checked; no root fillets).

---

## 9. Files
- `06_Analysis/calc_virtual_tests.py` — reproducible calculation (named constants, no Inventor/hardware).
- `06_Analysis/virtual_tests_results.json` — full numerical results.
- `06_Analysis/virtual_thermal.png` — transient curves and steady-state vs ambient with h band.
- `06_Analysis/virtual_sensitivity.png` — Walther D341 viscosity and steady temperatures vs h ± 30 %.
- `06_Analysis/Virtual_Test_Report.md` — this report.
