# Independent 3D Linear-Elastic FEA of the Worm-Gear Pair — Wheel GB-113 (CuSn12) and Worm GB-105A (C45)

**Document:** `output/gearbox/06_Analysis/FEA_Report.md` · **Date:** 2026-12-23 · **Analysis type:** independent 3D linear-elastic static FEA (gmsh + scikit-fem + pyamg), no Inventor COM · **Units:** mm, N, MPa

---

## 1. Executive summary (read this first)

| Part / case | Design stress σ_vm,root (rated) | SF rated vs Rp0.2 (need ≥ 2.0) | σ_vm,root at 2× peak | SF at 2× peak (need ≥ 1.25) | Verdict |
|---|---|---|---|---|---|
| **Wheel GB-113, CuSn12 — AS DELIVERED** | **268.8 MPa** | **0.63 — FAIL** | **537.6 MPa** | **0.32 — FAIL** | **FAIL** |
| **Worm GB-105A, C45 — AS DELIVERED** (segment \|z\|≤8) | **135.8 MPa** | **3.17 — PASS** | **271.5 MPa** | **1.58 — PASS** | **PASS** (corner-singularity caveat, §8.4) |
| Wheel, *design-intent* tooth form (supplementary, corrected geometry) | 64.0 MPa | 2.66 — PASS | 127.9 MPa | 1.33 — PASS (marginal) | PASS |

**Two critical geometry findings in the delivered CAD were discovered while verifying the STEP files before solving** (details in §3):

1. **Wheel tooth form is inverted.** In `work/fea/wheel.step` the tooth is **1.29 mm thick at the root** (r = 17.7 mm) and **widens to 3.80 mm at the tip** — the opposite of an external gear tooth (design intent: 4.64 mm at root → 2.08 mm at tip). The root bending section is therefore far too small, and the FEA of the delivered wheel gives **268.8 MPa at the tooth root at rated load** (Rp0.2 = 170 MPa): **SF 0.63 (rated) and 0.32 (2× peak) → FAIL**. The simple hand calculation for the delivered 1.29 mm root gives 286 MPa, confirming the FEA is not an artefact.
2. **Worm thread crest is cut away.** In `work/fea/worm_full.step` the maximum radius in the threaded zone is **11.479 mm (Ø 22.96) instead of the nominal tip radius 14.0 mm (Ø 28)**: the two start grooves overlap and remove the crest lands, leaving a sharp-crested helical ridge 2.28 mm high (nominal 4.4 mm). The meshed segment bbox is X/Y ±11.478, Z ±8.000, volume 4 554 mm³. The stunted worm is nevertheless **strong enough** (C45, SF 3.17 rated / 1.58 peak) — the strength critical part is the wheel — but the worm thread must be reworked for a functional, conjugate worm-gear mesh.

**Bottom line:** the gear *concept and envelope* are adequate — a corrected wheel tooth taper (supplementary study, same load, same BCs) drops the root stress from 268.8 MPa to **64.0 MPa** (SF 2.66 rated, 1.33 at 2× peak — both PASS, the 2× margin being thin at the unfilleted root corner; p99-based SF is 4.09 / 2.05). The **as-delivered wheel FAILS** and the **as-delivered worm geometry is non-conforming**. Fix the two CAD generator formulas, re-export the STEP files and re-run `wheel_fea.py` / `worm_fea.py` (they are parameterised and take ~5 min).

---

## 2. Question and acceptance criteria

* **Question:** are the two gears of the worm-gear set (worm wheel GB-113, bronze CuSn12; worm GB-105A, C45 steel) strong enough under the rated operating mesh forces and under a 2.0× peak overload?
* **Acceptance criteria (given):**
  * rated load: SF = Rp0.2 / σ_vm(root) **≥ 2.0**;
  * 2.0× peak overload: SF = Rp0.2 / σ_vm(root, 2×) **≥ 1.25**;
  * σ_vm(root) is the maximum von Mises stress in the designated tooth-root / thread-root region, away from the local load-introduction concentration; linear static FEA.

## 3. Geometry verification of the delivered STEP files (pre-solve gate)

### 3.1 Wheel `work/fea/wheel.step`

* OCC bbox: X [-21.752, 21.741], Y [-21.752, 21.741], Z [-10.000, 10.000] mm; OCC volume **11439.0 mm³**; mesh volume 11443.3 mm³ (M1). 20 teeth, m = 2 mm, root radius 17.65 mm, tip 21.2–21.75 mm, face width 18 mm (|z| ≤ 9), hub Ø34 × 20, bore Ø26, keyway 8 × 3.3 on −Y. ✓ matches the design envelope.
* **Section at z = 0 (OCC section + probe of the top tooth, tooth centre at 89.1°):**

| radius r (mm) | 17.70 | 18.00 | 19.00 | 20.00 (pitch) | 21.00 | 21.15 |
|---|---|---|---|---|---|---|
| arc tooth thickness, delivered STEP (mm) | **1.29** | 1.52 | 2.24 | 2.96 | 3.68 | **3.80** |
| design-intent external gear (mm) | 4.64 | 4.43 | 3.69 | 2.95 | 2.24 | 2.13 |

* **Finding — non-conforming tooth form:** the delivered tooth is a wedge that is *thinnest at its root* and widest at the tip (an inverted trapezoid). External gear teeth must taper toward the tip: with `s_p = π·m/2 − backlash/2 = 2.952 mm` at the pitch circle and pressure angle 20°, the correct outline is `half_ang(r) = (s_p/2 − (r − r_p)·tan20°)/r` (half-angle 7.57° at the root → 2.81° at the tip). The delivered `scripts/ext_gear_lib.py::wheel_outline()` uses `half_ang(r) = (s_p/2 + (r − r_p)·tan20°)/r` — the sign of the taper term is flipped: the taper runs the wrong way by 2·2·(r − r_p)·tan20° (total thickness change ±0.87 mm at the tip and ∓1.71 mm at the root), turning a 4.64 mm root into 1.29 mm. Consequences: the root section modulus drops by a factor (4.64/1.29)² ≈ 12.9, and the tooth does not have conjugate involute-like flanks.

### 3.2 Worm `work/fea/worm_full.step` (cut to |z| ≤ 8 mm)

* Full shaft: bbox ±24.01 × ±86.01 mm, OCC volume 164 050.6 mm³ (stubs, Ø18 relief necks for 14 < |z| < 24, central blank Ø28 for |z| ≤ 14). ✓
* OCC intersection with the box [−30, 30] × [−30, 30] × [−8, 8] (only the small volume kept): OCC volume **4555.4 mm³**, meshed volume 4554.2 mm³ (W2), meshed bbox **X/Y ±11.479, Z ±8.000 mm**. Expected per nominal geometry: X/Y ±14.0, Z ±8.0. **The X/Y bbox fails the expected ±14 mm.**
* Radial survey of the meshed solid: in |z| ≤ 14 the radius only ranges **9.20 – 11.479 mm** (root r = 9.20, crest r = 11.479); for 14 < |z| < 24 the radius is 9.0 (Ø18 neck). The nominal worm is root Ø19.2 (r 9.6) and tip Ø28 (r 14.0).
* **Finding — non-conforming thread crest:** the two start grooves are cut with a profile whose full width at the pitch cylinder is `2·(π·m/2 + backlash/2) = 6.66 mm`, which exceeds the axial pitch `π·m = 6.283 mm`. Adjacent grooves therefore overlap at r > 11.48 mm and remove the crest lands completely: the threaded zone becomes a sharp-crested 2-start helical ridge (axial tooth width 1.65 mm at the root, → 0 at r = 11.48, height 2.28 mm instead of 4.4 mm). The cut face at z = 8 has area 284.5 mm² (√(A/π) = 9.5 mm equivalent radius). The defect is in the generated solid, not in the STEP export (the export reproduces it identically). For a correct 2-start worm the groove half-width at pitch must be `π·m/4 + backlash/2 = 1.76 mm` (tooth thickness at pitch 2.76 mm, root 4.8 mm, tip 1.3 mm).

> **Impact on this study:** the FEA below is run on the geometries exactly as delivered (as instructed: use the exported STEP files). The defects are reported, not silently corrected. The design-intent wheel study in §10 quantifies what the wheel would give with the correct tooth taper.

## 4. Load case (rated worm-gear mesh forces)

| Quantity | Value | Formula / note |
|---|---|---|
| Input power / speed | P_in = 0.25 kW, n_in = 1400 rpm | given |
| Input torque | T_in = **1.705 N·m** | 9549·P/n |
| Ratio / efficiency | i = 10, η = 0.80 | given |
| Output torque | T_out = **13.641 N·m** | T_in·i·η |
| Wheel tangential force | Ft2 = **682.1 N** | 2·T_out/d2, d2 = 40 mm |
| Radial force (both) | Fr = **248.2 N** | Ft·tan 20° |
| Axial force on wheel = tangential on worm | Fa2 = Ft1 = **142.1 N** | 2·T_in/d1, d1 = 24 mm |
| Worm axial force | Fa1 = **682.1 N** | = Ft2 |
| Resultant mesh force | **739.6 N** | √(Ft² + Fr² + Fa²), included in both models |
| Peak overload | **2.0 ×** all components | linear elasticity: peak = 2 × rated exactly (one solve per mesh, scaled) |

**Directions used (part frames of the delivered STEPs):**
* **Wheel** (axis = Z, top tooth at +Y): **Ft2 = −682 N in X**, **Fr2 = −248 N in −Y** (toward the wheel axis), **Fa2 = +142 N in Z** (axial, included as the secondary component). Applied as a uniform traction vector over the loaded flank patch: facets of the −X-facing (+θ) flank of the top tooth, r ∈ [18.30, 21.18] mm, |z| ≤ 8.98 mm, 2.1°–5.4° from the tooth centre, mean outward normal (−0.937, −0.251, +0.127); patch area **53.49 mm²**, uniform traction (−12.75, −4.64, +2.66) MPa, consistent nodal forces (area/3 per vertex).
* **Worm** (axis = Z): **Fa1 = −682 N in Z** (pressed into the +Z-facing flank), **Fr1 = −248 N in −Y** (toward the worm axis), **Ft1 = +142 N in X** (tangential; at θ = 90°, e_θ = (−1, 0, 0), so Ft = −142·e_θ). Loaded patch: +Z-facing thread flank facets within ±35° of θ = 90°, |z| ≤ 3.0 mm, r ∈ [9.3, 11.4], mean outward normal (−0.168, +0.316, +0.924), area **31.27 mm²**. Check: F·n̄ = **−732.6 N** of |F| = 739.6 N (99 % of the force presses into the flank).

## 5. Materials and assumptions

| Part | Material | E (MPa) | ν | ρ (kg/m³) | Rp0.2 (MPa) | Rm (MPa) |
|---|---|---|---|---|---|---|
| Wheel GB-113 | CuSn12 bronze (cast) | 110 000 | 0.33 | 8 800 | 170 | 300 |
| Worm GB-105A | C45 steel | 210 000 | 0.30 | 7 850 | 430 | 650 |

**Assumptions (recorded):** homogeneous, isotropic, linear-elastic material with constant E and ν up to Rp0.2 (no plasticity, no residual stress, no thermal load); ideal STEP geometry without manufacturing tolerances or fillets beyond those modelled; one tooth pair carries the full rated force in the worst-case tooth position; quasi-static load; small displacements (max |u| ≤ 35 µm, << tooth dimensions — linear kinematics valid).

## 6. Model setup

### 6.1 Wheel (whole wheel, 3D)

* **Mesh:** `wheel.step` imported in gmsh OCC; 4-node linear tetrahedra, graded size field: fine box around the loaded top tooth (x −8.5…6.5, y 15.3…25, |z| ≤ 9.6; lc = 0.42 mm in M0, 0.30 mm in M1), medium on the rest of the rim (1.00 / 0.85 mm), coarse in the hub by radial grading (1.70 / 1.50 mm). Whole wheel modelled (no sector symmetry), volume matches OCC within 0.05 %.
* **Constraints:** all translational DOFs (u = 0) fixed on the hub bore cylindrical surface **r = 13.0 mm** (all z; keyway left free): 1 698 nodes (M0) / 2 287 nodes (M1).
* **Load:** distributed uniform traction on the loaded flank patch (§4) — not a point load; 742 facets (M0) / 1 435 facets (M1), 53.50 mm².
* **Element type / solver:** scikit-fem `ElementVector(ElementTetP1())`, 1-point quadrature, `linear_elasticity` stiffness; sparse direct assembly; **pyamg smoothed-aggregation + CG**, tol 10⁻⁹.
* **Post-processing:** constant strain/stress per P1 tet; von Mises from the stress deviator; **σ_vm(root)** = maximum element von Mises among elements whose centroid lies in the **tooth-root band r ∈ [17.5, 19.0] mm, |z| ≤ 9 mm** (40 420 elements in M1); locations are element centroids; nodal-averaged field used for the contour plots.

### 6.2 Worm (central segment |z| ≤ 8 mm, 3D sub-model)

* **Mesh:** `worm_full.step` cut in gmsh OCC to |z| ≤ 8 mm (box intersection, kept the small volume only); uniform 4-node tets, lc = 0.80 / 0.60 / 0.45 mm (W0 / W1 / W2), min size 0.45·lc.
* **Constraints:** all DOFs fixed on **both cut end faces z = ±8 mm** (1 309 / 2 180 / 3 557 nodes) — sub-model with fixed ends; loaded patch shares no node with the fixed ends.
* **Load:** distributed uniform traction over the +Z-facing thread flank patch near θ = 90°, |z| ≤ 3 mm (§4); 126 / 209 / 377 facets, ≈ 31 mm².
* **σ_vm(root)** = maximum element von Mises in the **thread-root band r ∈ [9.4, 10.8] mm** (all z; 3 259 / 6 094 / 12 724 elements). Also reported: overall maximum (can sit at r just below 9.4 on the same corner) and root-band percentiles.

### 6.3 Verification checks built into every run

* **Equilibrium:** reactions R = K·u − f summed over the fixed DOFs vs applied nodal force sum and moment about the origin (§8.3).
* **Load direction:** resultant force must press into the selected flank (worm F·n̄ = −732.6 N of 739.6 N; wheel traction parallel to the applied vector).
* **Mesh volume** vs OCC volume: wheel 11 443 vs 11 439 mm³; worm 4 554 vs 4 555 mm³; intended wheel 12 545 vs 12 540 mm³.
* **Solver convergence:** true relative residual ‖K_ff·u − f‖/‖f‖ < 1.2×10⁻⁹ in all runs; CG iterations reported in §7.

## 7. Mesh and convergence

`lc_mm` for the wheel = lc_tooth / lc_rim / lc_hub; for the worm = uniform lc. `fixed nodes` = bore nodes (wheel) or end-face nodes (worm).

| Part | Mesh | lc (mm) | Nodes | Tets | DOFs | Fixed nodes | Patch facets | Patch area (mm²) | Mesh vol (mm³) | Mesh time (s) | Solve (s) | Max σ_vm (MPa) | Root σ_vm (MPa) | Max \|u\| (µm) | Δ disp | Δ root σ | Δ root p95 | Δ max σ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Wheel (delivered) | M0 | 0.42 / 1.00 / 1.70 | 30223 | 130555 | 90669 | 1698 | 742 | 53.50 | 11445.4 | 14.1 | 30.4 | 255.95 | 255.95 | 15.82 | - | - | - | - |
| Wheel (delivered) | M1 | 0.30 / 0.85 / 1.50 | 57445 | 271543 | 172335 | 2287 | 1435 | 53.49 | 11443.3 | 17.0 | 87.2 | 268.80 | 268.80 | 17.63 | +11.5% | +5.0% | +8.5% | +5.0% |
| Wheel (design-intent, suppl.) | I0 | 0.42 / 1.00 / 1.70 | 29934 | 138545 | 89802 | 1828 | 844 | 58.51 | 12546.4 | 5.1 | 8.0 | 53.94 | 53.94 | 2.51 | - | - | - | - |
| Wheel (design-intent, suppl.) | I1 | 0.30 / 0.85 / 1.50 | 59947 | 300862 | 179841 | 2505 | 1552 | 57.61 | 12544.5 | 4.6 | 28.4 | 63.96 | 63.96 | 2.60 | +3.7% | +18.6% | +2.3% | +18.6% |
| Worm (delivered) | W0 | 0.80 | 9399 | 44894 | 28197 | 1309 | 126 | 31.13 | 4551.4 | 2.6 | 3.4 | 104.48 | 101.60 | 3.26 | - | - | - | - |
| Worm (delivered) | W1 | 0.60 | 19972 | 101913 | 59916 | 2180 | 209 | 30.82 | 4553.1 | 3.4 | 9.0 | 122.85 | 116.50 | 3.60 | +10.5% | +14.7% | +6.6% | +17.6% |
| Worm (delivered) | W2 | 0.45 | 43286 | 231152 | 129858 | 3557 | 377 | 31.27 | 4554.2 | 6.5 | 27.2 | 139.08 | 135.75 | 4.00 | +11.2% | +16.5% | +2.3% | +13.2% |

* CG iterations: wheel M0 251, M1 338 (AMG setup 1.2 / 2.3 s); worm W0 81, W1 106, W2 140 (AMG setup 0.5 / 0.8 / 2.3 s); relative residuals 7×10⁻¹⁰ … 9.6×10⁻¹⁰ (target 10⁻⁹).
* **Mesh size adjustments vs the suggested recipe:** the suggested wheel sizes (1.2 → 0.8 mm uniform) and worm sizes (1.0 → 0.7 mm) were set for a nominal tooth (root thickness ≈ 2.9 mm, worm tip r = 14). Because the delivered tooth root is only **1.29 mm** thick, the wheel mesh is graded to 0.42 → 0.30 mm in a box around the loaded tooth (≈ 3.5 / 4.5 elements across the root) with 1.7–0.85 mm elsewhere; total tets 131 k → 272 k (≤ 350 k limit). The worm is very small (4 554 mm³) and its delivered thread height is only 2.28 mm, so 0.80 → 0.60 → 0.45 mm uniform (45 k → 102 k → 231 k tets) were used. **No mesh exceeded 301 k tets** (the supplementary design-intent wheel I1 has 300 862 tets, 180 k DOF).

**Interpretation of convergence:**
* Wheel delivered: M0 → M1 (+90 % DOF) max/root stress +5.0 %, p95 root band +8.5 %, displacement +11.5 %. The displacement change is typical of P1 tets in bending (too stiff on coarse meshes → M1 is the closer value); the verdict is unchanged.
* Worm delivered: W1 → W2 (+117 % DOF) root stress +16.5 %, p95 +2.3 %, p99 +4.2 %, displacement +11.2 %. The peak stress rises because it sits on a sharp re-entrant corner (flank meets the root cylinder with no fillet radius) — see §8.3. Band statistics (p95/p99) and displacement are converging; the peak element value is mesh-dependent by nature.
* Design-intent wheel: I0 → I1 root stress +18.6 % (sharp corner near the face end), p95 +2.3 %, p99 +4.3 %, displacement +3.7 %.

## 8. Results

### 8.1 Delivered wheel GB-113 (CuSn12) — rated and 2× peak

| Quantity | Rated (1.0×) | 2× peak |
|---|---|---|
| Max von Mises, whole wheel (element) | **268.8 MPa** at r = 17.83, z = 4.20, θ = 88.6° | **537.6 MPa** (same location) |
| Max von Mises in tooth-root region (r 17.5–19.0, \|z\| ≤ 9) | **268.8 MPa** at (x, y, z) = (0.441, 17.827, 4.199) mm | **537.6 MPa** |
| Nodal-averaged max (smooth) | 193.3 MPa | — |
| Root-zone statistics: p99 / p95 / median | 155.4 / 89.7 / 1.3 MPa | — |
| Max displacement \|u\| | **17.63 µm** at (x, y, z) = (-0.144, 21.199, 8.127) mm (tooth tip, z = +9) | **35.27 µm** |
| SF = Rp0.2 / σ_vm,root (Rp0.2 = 170 MPa) | **0.63** (required ≥ 2.0 → FAIL) | **0.32** (required ≥ 1.25 → FAIL) |
| SF vs Rm (300 MPa) — reference only | 1.12 | 0.56 |

* Hot spots (M1, rated): 268.8 MPa @ (0.44, 17.83, 4.20); 249.8 MPa @ (0.98, 17.81, 8.66); 240.4 MPa @ (0.68, 17.71, 6.54); 232.7 MPa @ (-1.13, 18.15, -1.33) — all on the loaded tooth root corners (r ≈ 17.7–17.9).
* The global maximum coincides with the tooth-root maximum: the whole-wheel maximum is a **root bending stress**, not a load-introduction artefact. Under 2× peak the linear-elastic stress 537.6 MPa exceeds Rm = 300 MPa (and 269 MPa already exceeds Rp0.2 = 170 MPa at rated load): in reality the tooth would yield at the root and lose its profile.
* Even the most favourable root-band measure (p95 = 89.7 MPa) gives SF rated 1.89 < 2.0 and SF peak 0.95 < 1.25. **FAIL is robust.**

![Wheel rated](Stress/wheel_rated_mises.png)

*Figure 1 — Wheel (delivered), rated load, mesh M1. Left: full wheel (boundary nodes, nodal-averaged von Mises). Right: loaded top tooth unwrapped (angle relative to tooth centre vs z); black rings = loaded flank patch, X = max root stress. The two hot strips are the tooth-root corners of the thin (1.29 mm) root.*

![Wheel peak](Stress/wheel_peak_mises.png)

*Figure 2 — Same, 2.0× peak load (stress and displacement exactly 2× rated).*

### 8.2 Delivered worm GB-105A (C45) — rated and 2× peak (segment |z| ≤ 8 mm)

| Quantity | Rated (1.0×) | 2× peak |
|---|---|---|
| Max von Mises, whole segment (element) | **139.08 MPa** at r = 9.30, z = -1.88, θ = 83.4° | **278.2 MPa** |
| Max von Mises in thread-root region (r 9.4–10.8) | **135.8 MPa** at (x, y, z) = (2.608, 9.058, -1.5) mm (r = 9.43) | **271.5 MPa** |
| Nodal-averaged max (smooth) | 105.5 MPa | — |
| Root-zone statistics: p99 / p95 / median | 97.2 / 59.3 / 0.4 MPa | — |
| Max displacement \|u\| | **4.005 µm** at (x, y, z) = (0.722, 11.455, -1.308) mm (loaded flank near r = 11.46) | **8.010 µm** |
| SF = Rp0.2 / σ_vm,root (Rp0.2 = 430 MPa) | **3.17** (required ≥ 2.0 → PASS) | **1.58** (required ≥ 1.25 → PASS) |
| SF vs Rm (650 MPa) — reference only | 4.79 | 2.39 |

* Hot spots (W2, rated): 139.1 MPa @ (1.07, 9.24, -1.88); 135.8 MPa @ (2.74, 8.90, -1.50); 135.6 MPa @ (2.28, 9.13, -0.30); 132.5 MPa @ (4.05, 8.37, -0.00) — all on the root corner of the loaded flank patch (θ ≈ 65–90°, z ≈ −2…−0.3).
* The stress is concentrated in the loaded flank patch and its root corner and decays to < 5 MPa outside the patch (both end faces z = ±8 stay at ~0–15 MPa; see the unrolled map).
* Stress state: the flank normal is (−0.17, +0.32, +0.92); the axial 682 N is ≈ 92 % aligned with the inward normal, so the loaded ridge is primarily compressed/sheared into the core rather than bent as a cantilever — hence the modest stress.

![Worm rated](Stress/worm_rated_mises.png)

*Figure 3 — Worm segment |z| ≤ 8 (delivered), rated load, mesh W2. Left: 3D segment (boundary nodes). Right: unrolled thread surface (θ vs z) with the loaded flank patch (black rings) and the root-stress hot spot (X).*

![Worm peak](Stress/worm_peak_mises.png)

*Figure 4 — Same, 2.0× peak load.*

### 8.3 Reaction / equilibrium check

| Model (finest mesh) | Applied force sum (N) | Reaction force sum (N) | Force error | Applied moment about origin (N·mm) | Reaction moment sum (N·mm) | Moment error |
|---|---|---|---|---|---|---|
| Wheel M1 | (-682.07, -248.25, 142.10) | (682.07, 248.25, -142.10) | **0.0000 %** | (2840.2, 30.3, 13685.6) | (-2840.2, -30.3, -13685.6) | **< 0.0001 %** |
| Worm W2 | (142.10, -248.25, -682.07) | (-142.10, 248.25, 682.07) | **0.0000 %** | (-6899.9, -154.9, -1381.2) | (6899.9, 154.9, 1381.2) | **< 0.0001 %** |
| Wheel intended I1 | (-682.07, -248.25, 142.10) | (682.07, 248.25, -142.10) | **0.0000 %** | (2797.5, 175.8, 13734.9) | (-2797.5, -175.8, -13734.9) | **< 0.0001 %** |

Reactions are evaluated as R = K·u − f summed over the fixed DOFs (free-DOF residuals are at solver tolerance, rel. residual < 10⁻⁹). Applied and reaction moments are equal and opposite about the origin, including the torsion moment on the wheel (applied M_z = 13 686 N·mm vs T_out = 13 641 N·mm; +0.3 % because the effective moment arm of the distributed traction is 20.07 mm instead of the 20.0 mm pitch radius — this confirms the 13.64 N·m wheel torque is actually being reacted).

### 8.4 Stress-concentration / singularity note (important for interpretation)

* **Design value = root-region value.** The peak element stress on a sharp corner is mesh-dependent (linear-elastic stress singularity at a re-entrant corner): the worm corner peak grew 101.6 → 116.5 → 135.8 MPa across W0 → W1 → W2 while the root-band p95 grew only 54.4 → 58.0 → 59.3 MPa (+2.3 % in the last step). The wheel root corner behaves the same way (p99 +13 % vs p95 +8.5 % M0→M1, corner max +5 %). For the **worm**, the criterion is evaluated with the conservative finest-mesh corner peak (135.8 MPa → SF 3.17 / 1.58) and also with the converged band values (p99 = 97.2 MPa → SF 4.42 / 2.21; p95 = 59.3 MPa → SF 7.25 / 3.62): all PASS.
* For the **delivered wheel**, the stress is not a tiny corner singularity: the whole root section is overloaded (p95 = 89.7 MPa → SF 1.89 rated, still FAIL; nominal hand calc 286 MPa). Even a perfectly filleted 1.29 mm root cannot pass.
* The peak stress at the **load-introduction** patch edge (traction boundary discontinuity) is lower than the root stress in both gears and is not used for rating.

## 9. Hand-calculation comparison

**Wheel — Lewis-type cantilever at the root section (b = 18 mm):** σ = 6·Ft·h / (b·t²).

| Case | t_root (mm) | h (mm) | W = b·t²/6 (mm³) | M = Ft·h (N·mm) | σ_nom (MPa) | FEA at root (MPa) | Comment |
|---|---|---|---|---|---|---|---|
| Delivered, h = 2.09 mm (patch centroid 19.74 − 17.65) | 1.29 | 2.09 | 4.99 | 1426 | **285.5** | **268.8** (M1 peak) | FEA 6 % below nominal — consistent |
| Delivered, h = 3.5 mm (load assumed at tip) | 1.29 | 3.50 | 4.99 | 2387 | 478.2 | — | conservative upper bound |
| Delivered with the *prompt's assumed* t = 2.9 mm, h = 3.5 mm | 2.90 | 3.50 | 25.23 | 2387 | 94.6 | — | SF rated 1.80 / peak 0.90 even then → a 2.9 mm root would not meet SF ≥ 2.0 |
| **Design intent** (corrected taper), h = 2.09 mm | 4.64 | 2.09 | 64.59 | 1426 | **22.1** | 41.5 (I1 p99); 64.0 (I1 corner peak) | nominal 22 MPa × fillet Kt ≈ 1.6 → 35 MPa ≈ p99 |

*The FEA root stress of the delivered wheel (268.8 MPa) agrees with the elementary cantilever estimate (285.5 MPa, −6 %) — the FEA is not exaggerating; the delivered wheel really is that weak at the root. The axial 142 N adds a small out-of-plane bending and the radial 248 N a small compression; both are included in the FEA and omitted in the 1-D hand estimate.*

**Worm — thread ridge under the loaded flank patch:** mean bearing pressure = |F| / A_patch = 739.6 N / 31.3 mm² = **23.7 MPa**; axial force transferred across the ridge root (width 1.65 mm × patch arc length 12.7 mm = 21.0 mm²): τ = 682 / 21.0 = **32.5 MPa**, equivalent von Mises √3·τ = **56.4 MPa**. FEA root-band p95 = 59.3 MPa, p99 = 97.2 MPa, corner peak = 135.8 MPa — the bulk stress matches the shear estimate (56 vs 59 MPa, +6 %), and the corner peak is 2.3× the bulk due to the unfilleted sharp corner.

## 10. Supplementary study — design-intent wheel tooth form (corrected taper)

To separate *"is the wheel concept/envelope adequate?"* from *"is the delivered tooth form wrong?"*, the wheel was rebuilt parametrically (`intended_wheel_geom.py` → `wheel_intended.step`) with the identical envelope (20 teeth, m = 2, rp = 20, rf = 17.65, ra = 21.2, face 18, 5-section twist, hub Ø34 × 20, bore Ø26, keyway, same tooth phase) but the **correct external-gear taper** `half_ang(r) = (s_p/2 − (r − r_p)·tan20°)/r` (root thickness 4.64 mm, pitch 2.95 mm, tip 2.13 mm; volume 12 540 mm³ vs 11 439 mm³ delivered), and analysed with the same load, BCs, mesh recipe and evaluation band (`wheel_intended_fea.py`). This is a supplementary comparison only — it is **not** the delivered CAD.

| Mesh | Nodes | Tets | DOFs | Max/root σ_vm (MPa) | Root p99 / p95 (MPa) | Max \|u\| (µm) | SF rated | SF 2× peak |
|---|---|---|---|---|---|---|---|---|
| I0 | 29934 | 138545 | 89802 | 53.9 @ (-1.96, 17.61, -1.35) | 39.8 / 25.9 | 2.506 | 3.15 | 1.58 |
| I1 | 59947 | 300862 | 179841 | 64.0 @ (-3.03, 17.48, -8.19) | 41.5 / 26.5 | 2.599 | 2.66 | 1.33 |

* **Result:** design-intent wheel: σ_root = **64.0 MPa** (I1 corner peak), p99 = 41.5 MPa, max |u| = 2.60 µm → **SF rated 2.66 (PASS ≥ 2.0)**, **SF 2× peak 1.33 (PASS ≥ 1.25)**, with SF 4.09 / 2.05 using p99. Stiffness improves 6.8× (2.60 µm vs 17.63 µm).
* **Caveat:** the 2× peak margin is thin on the sharp-corner peak (1.33 vs 1.25) because the unfilleted root corner stress rose 18.6 % from I0 to I1 while p95/p99/disp converged within 4 %. A root fillet (R 0.3–0.6 mm, standard for a 20° tooth) removes most of the corner concentration; after the CAD fix add the fillet and re-run `wheel_fea.py`; with the converged p99 the margins are 4.1 (rated) / 2.05 (peak).

![Wheel intended rated](Stress/wheel_intended_rated_mises.png)

*Figure 5 — Supplementary design-intent wheel (corrected tooth taper), rated load, mesh I1 — compare with Figure 1: the tooth now tapers toward the tip (footprint ±7.5° at root → ±2.9° at tip) and the root stress is 64 MPa instead of 269 MPa.*

## 11. Limitations — what this study does NOT prove

* **No plasticity / no failure simulation.** Linear-elastic stresses above Rp0.2 (the delivered wheel at rated and both gears at 2× peak in the singular corner elements) indicate local yielding, not a computed collapse load. The verdicts use the linear criterion as requested.
* **No fatigue assessment.** One static load application at rated and 2× is checked. Tooth-root bending fatigue (CuSn12 bronze, C45), load-cycle count, mean-stress correction and endurance limits are not covered. The delivered wheel would fail low-cycle fatigue immediately; the design-intent wheel at SF ≈ 2.7 static should be checked for finite-life fatigue separately.
* **No contact mechanics / pitting / wear.** The real tooth contact is a small Hertzian patch (pitting, scuffing, wear, lubrication film) — the mesh force here is smeared over a 53.5 mm² patch (wheel) / 31 mm² patch (worm); mean pressures 13–24 MPa are far below real peak contact pressures. Bronze wheel against steel worm requires adequate oil (EP additised gear oil, viscosity per AGMA/ISO for worm gears) and running-in; sliding at 1400 rpm input is the life-limiting mechanism, not static root strength.
* **No thermal, dynamic, misalignment, bearing or shaft compliance effects.** The wheel bore is fully fixed (rigid support, no keyway load sharing, no shaft deflection); the worm is a fixed-end sub-model (|z| ≤ 8) with the load applied as one smeared patch at one angular position — Saint-Venant end restraint and the chosen patch size affect local values but not the equilibrium or the verdict.
* **Geometry is the delivered (defective) geometry.** Both non-conformities (§3) are captured, not corrected, in the primary results. The design-intent study is a generated approximation without root fillets and without the worm tooth-form correction.
* **Material data** are single-value handbook properties (E, ν, Rp0.2) — no scatter, no cast-bronze porosity/knock-down, no surface finish or case-hardening effects.

## 12. Verdicts

| Gear / case | σ_vm,root rated (MPa) | SF rated (≥ 2.0) | σ_vm,root 2× (MPa) | SF 2× (≥ 1.25) | Verdict |
|---|---|---|---|---|---|
| **Wheel GB-113, as delivered** (M1, r 17.5–19.0) | 268.8 | 0.63 | 537.6 | 0.32 | **FAIL** |
| **Worm GB-105A, as delivered** (W2, r 9.4–10.8) | 135.8 | 3.17 | 271.5 | 1.58 | **PASS** |
| Wheel, design-intent tooth form (supplementary) | 64.0 | 2.66 | 127.9 | 1.33 | PASS (marginal at 2×) |

**Recommendations:**

1. **Fix `wheel_outline()`** in `scripts/ext_gear_lib.py`: change `(r - rp)*tan_a` to `-(r - rp)*tan_a` in `half_ang(r)` (tooth 4.64 mm at root → 2.08 mm at tip) and add a root fillet (R 0.3–0.6 mm) in the wheel sketch/loft. Rebuild GB-113.
2. **Fix the worm groove** in `scripts/ext_build_gears.py`: cutter half-width at pitch `π·m/4 + backlash/2 = 1.76 mm` (current `π·m/2 + backlash/2 = 3.33 mm` overlaps the adjacent start and removes the crest). Rebuild GB-105A; re-verify the worm/wheel assembly mesh phase and interference.
3. Re-export `work/fea/wheel.step` and `work/fea/worm_full.step`, then re-run `python wheel_fea.py` and `python worm_fea.py` (and `python build_fea_report.py`) — the design-intent estimate predicts PASS (SF ≈ 2.7 rated, ≈ 1.3–2.0 at 2× peak).
4. Do not put the as-delivered GB-113 into service: at rated load the root stress is already 1.6× Rp0.2.

## 13. Artifacts

| Path (relative to `output/gearbox/06_Analysis/`) | Content |
|---|---|
| `FEA_Report.md` | this report |
| `Stress/fea_results.json` | all numbers: meshes, convergence, stresses, displacements, SF, reactions, loads, verdicts, hand calcs, CSV log |
| `Stress/fea_common.py` | shared mesh / boundary-facet / solver / stress helpers |
| `Stress/wheel_fea.py` | wheel (delivered STEP) FEA — parameters at top, 2 mesh levels, plots, `wheel_results.json` |
| `Stress/worm_fea.py` | worm (delivered STEP cut to \|z\| ≤ 8) FEA — 3 mesh levels, plots, `worm_results.json` |
| `Stress/wheel_results.json`, `Stress/worm_results.json` | per-part raw results (written by the scripts above) |
| `Stress/wheel_rated_mises.png`, `Stress/wheel_peak_mises.png` | wheel contour plots (Fig. 1, 2) |
| `Stress/worm_rated_mises.png`, `Stress/worm_peak_mises.png` | worm contour plots (Fig. 3, 4) |
| `Stress/intended_wheel_geom.py`, `Stress/wheel_intended.step` | supplementary design-intent wheel geometry generator + STEP |
| `Stress/wheel_intended_fea.py`, `Stress/wheel_intended_results.json` | supplementary FEA of the design-intent wheel (Fig. 5, 6) |
| `Stress/wheel_intended_rated_mises.png`, `Stress/wheel_intended_peak_mises.png` | supplementary contour plots |
| `Stress/build_fea_report.py` | builds `fea_results.json` and this report from the result JSONs |

Run: `python Stress/wheel_fea.py`, `python Stress/worm_fea.py` (each ~3–5 min on the analysis machine; `--plots-only` regenerates PNGs from the cached state; `--quick` runs the coarsest mesh only).

## Appendix A — Compact CSV convergence log

```csv
part,mesh,lc_mm,nodes,tets,ndof,fixed_nodes,patch_facets,patch_area_mm2,mesh_volume_mm3,cg_iters,rel_residual,solve_s,max_vm_overall_MPa,root_vm_MPa,root_p99_MPa,root_p95_MPa,max_disp_um,SF_root_rated,SF_root_peak2x,d_max_disp_pct_vs_prev,d_root_vm_pct_vs_prev,d_max_vm_pct_vs_prev,d_root_p95_pct_vs_prev
wheel_delivered,M0,0.42/1.00/1.70,30223,130555,90669,1698,742,53.5,11445.4,251,9.23e-10,30.35,255.95,255.95,137.07,82.72,15.819,0.664,0.332,,,,
wheel_delivered,M1,0.30/0.85/1.50,57445,271543,172335,2287,1435,53.49,11443.3,338,8.76e-10,87.17,268.8,268.8,155.37,89.74,17.634,0.632,0.316,+11.47,+5.02,+5.02,+8.49
wheel_intended,I0,0.42/1.00/1.70,29934,138545,89802,1828,844,58.51,12546.4,152,9.64e-10,8.01,53.94,53.94,39.8,25.87,2.506,3.152,1.576,,,,
wheel_intended,I1,0.30/0.85/1.50,59947,300862,179841,2505,1552,57.61,12544.5,210,8.99e-10,28.35,63.96,63.96,41.53,26.46,2.599,2.658,1.329,+3.69,+18.58,+18.58,+2.28
worm_delivered,W0,0.80,9399,44894,28197,1309,126,31.13,4551.4,81,6.98e-10,3.36,104.48,101.6,76.01,54.43,3.258,4.232,2.116,,,,
worm_delivered,W1,0.60,19972,101913,59916,2180,209,30.82,4553.1,106,7.85e-10,9.0,122.85,116.5,93.3,58.01,3.6,3.691,1.845,+10.51,+14.66,+17.58,+6.57
worm_delivered,W2,0.45,43286,231152,129858,3557,377,31.27,4554.2,140,8.65e-10,27.2,139.08,135.75,97.24,59.33,4.005,3.168,1.584,+11.24,+16.53,+13.21,+2.28
```

*Columns: `lc_mm` = characteristic mesh size (wheel: tooth/rim/hub); `fixed_nodes` = fixed bore nodes (wheel) or fixed end-face nodes (worm); `root_p99/p95` = percentiles of element von Mises in the root band; `d_*_pct_vs_prev` = change relative to the previous mesh level of the same part; `SF_root_rated` = Rp0.2/σ_root, `SF_root_peak2x` = Rp0.2/(2σ_root).*

---

# 13. POST-FIX VERIFICATION — Rev B2 corrected gear geometry (appended 2026-12-23)

The defects reported in §1/§3 (inverted wheel tooth taper; overlapping worm grooves cutting the thread crest) were corrected in the CAD generators and the parts were rebuilt in Autodesk Inventor:
- `scripts/ext_gear_lib.py::wheel_outline()` — taper sign corrected (external gear: tooth narrows toward tip) and radial flank used below the base circle r_b = 18.79 mm; root tooth thickness 4.66 mm → tip 2.08 mm.
- `scripts/ext_build_gears.py` (worm groove) — half-width at pitch corrected to π·m/4 + B/2 = 1.76 mm; worm crest restored to r = 14.00 mm (segment volume 6 867 mm³ vs 4 555 mm³ before).
- STEP files re-exported from the delivered parts: `work/fea/wheel.step` (vol 11 833 mm³) and `work/fea/worm_full.step` (vol 169 349 mm³); mesh sweep after rebuild: worm 0…179° step 1° vs wheel +θ/10 → worst interference **1×10⁻⁵ cm³**, 0/180 poses over 1e-4 cm³.

The same FEA scripts (`Stress/wheel_fea.py`, `Stress/worm_fea.py`; identical loads, BCs, materials, convergence protocol) were re-run on the corrected STEP files. Raw data: `Stress/wheel_results.json`, `Stress/worm_results.json`, summary `Stress/fea_results_revB2.json`; updated plots `wheel_rated_mises.png`, `wheel_peak_mises.png`, `worm_rated_mises.png`, `worm_peak_mises.png`.

## 13.1 Convergence (corrected geometry)
| Gear / mesh | tets | DOFs | disp rated (µm) | σ_vm root rated (MPa) | root p95 (MPa) | root 2× peak (MPa) | change vs prev |
|---|---|---|---|---|---|---|---|
| Wheel M0 (0.42/1.0/1.7 mm) | 132 416 | 87 723 | 3.49 | 69.14 | 32.71 | 138.27 | — |
| Wheel M1 (0.30/0.85/1.5 mm) | 280 176 | 170 199 | 3.58 | **78.02** | 34.06 | **156.04** | disp +2.4 %, p95 +4.1 %, corner peak +12.9 % |
| Worm W0 (0.80 mm) | 65 886 | 41 925 | 0.69 | 31.23 (max 33.74) | 12.54 | 62.45 | — |
| Worm W1 (0.60 mm) | 151 170 | 90 144 | 0.74 | 46.30 (max 46.30) | 13.30 | 92.60 | disp +7.2 %, p95 +6.1 % |
| Worm W2 (0.45 mm) | 349 438 | 197 613 | 0.75 | **40.65** (max 47.47) | 13.70 | **81.31** | disp +1.7 %, p95 +3.0 %, max +2.5 % |

Equilibrium: force and moment balance error 0.0000 % at all meshes. Root peaks remain at the sharp unfilleted tooth-root corners (mesh-sensitive); displacements and root-band p95 values are converged within ~2–4 %.

## 13.2 Updated verdicts
| Part / case | σ_vm root rated | SF rated (≥2.0) | σ_vm root 2× peak | SF 2× (≥1.25) | Verdict at 0.25 kW reference |
|---|---|---|---|---|---|
| **Worm GB-105A, C45** (W2) | **40.65 MPa** | **10.58 → PASS** | 81.31 MPa | **5.29 → PASS** | **PASS** |
| **Wheel GB-113, CuSn12** (M1) | **78.02 MPa** (p95 34.1) | **2.18 → PASS** | 156.04 MPa | **1.09 → FAIL (marginal)** | rated PASS; 2× peak fails by 13 % |

**Declared continuous rating for the as-built Rev B2 gear set** (governed by wheel 2× peak criterion, linear scaling): **P_in ≤ 0.21 kW @ 1400 rpm → T_out ≤ 11.8 N·m, n_out = 140 rpm** (2× short-time peak ≤ 0.43 kW / 23.6 N·m). At this rating: wheel root 67.5 MPa → SF **2.52 rated / 1.26 at 2× peak**; worm root 35.2 MPa → SF **12.2 / 6.1**; wheel displacement ≈ 3.1 µm → **all criteria PASS**. Adding tooth-root fillets R0.4–0.6 mm (not yet implemented) is expected to remove the sharp-corner peak and restore ≥0.25 kW with 2× peak; requires new CAD + re-FEA. See `Stress_Report.md` and `Torque_Report.md` for full verdict tables and limitations (contact fatigue/wear/fatigue NOT CHECKED).


---

**Rev C rating note (2026-12-23):** the 11.8 N.m figure quoted above corresponds to 0.218 kW. The declared rating was made exact and consistent in Rev C: **P_in = 0.21 kW @ 1400 rpm -> T_in = 1.433 N.m, T_out = 11.46 N.m** (n_out = 140 rpm) = 96.4 % of the FEA capacity T2 <= 11.89 N.m. At 0.21 kW: wheel root 65.54 MPa (SF 2.59 rated / 1.30 at 2x peak), worm root 34.15 MPa (SF 12.6 / 6.33), wheel displacement ~3.0 um, Hertz 456 MPa, oil loss 42 W -> dT 26.7 K (51.7 degC at 25 degC ambient), bearing L10 2.73e7 h (6208). FEA geometry is unchanged (the gear parts are identical to Rev B2). See Torque_Report.md and Stress_Report.md.


---

**Rev C2 note (2026-12-23, supersedes the Rev C rating note above for the gear rating):** the wheel `08_Worm_Wheel.ipt` was rebuilt with the true conjugate tooth flank (TCA envelope of the ZA worm; 11-section loft, 0.285 mm/flank thinning, sharp unfilleted root; V = 12.714 cm3, mass 0.1119 kg) and the wheel FEA was re-run on the new STEP (`work/fea/wheel.step`, `06_Analysis/Stress/wheel_results.json`, `work/conj_wheel_fea_summary.json`). New wheel at 0.25 kW reference (M1, 328 670 tets / 205 014 DOF): root **104.62 MPa** (p95 31.49, disp 3.736 um) -> SF 1.625 rated / 0.812 at 2x peak (old straight-flank wheel 78.02 MPa, SF 2.18 / 1.09; +34.1 % because the conjugate root is thinner: half-angle 5.03 deg vs 5.84 deg). Mesh M0->M1: root +31.6 % (sharp-corner mesh sensitivity), p95 +2.85 %, disp +3.53 %. Worm unchanged: 40.65 MPa (SF 10.58 / 5.29). **Declared continuous rating for the Rev C2 conjugate sharp-root wheel: P_in = 0.16 kW @ 1400 rpm -> T_in 1.091 N.m, T_out 8.73 N.m (140 rpm)** = 98.5 % of the governing capacity 0.1625 kW (T2 <= 8.87 N.m; rated-only limit 0.203 kW). At 0.16 kW: wheel 66.96 MPa (SF 2.54 rated / 1.27 at 2x peak), worm 26.02 MPa (SF 16.5 / 8.3), disp 2.39 um, Hertz hand 398 MPa, loss 32 W -> dT 20.4 K (45.4 degC). At 0.21 kW: wheel 87.88 MPa -> SF 1.93 / 0.97 FAIL -> the 0.21 kW rating is withdrawn for the conjugate wheel. Root fillet R0.4-0.6 + tip/end relief recommended to restore >= 0.21 kW (re-FEA). See `Stress_Report.md`, `Torque_Report.md`, `Durability_Rating_Report.md`.
