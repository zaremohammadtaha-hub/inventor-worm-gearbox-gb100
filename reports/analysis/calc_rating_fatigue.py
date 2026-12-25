#!/usr/bin/env python3
"""
Simplified durability rating of the GB-100 worm gear pair (CuSn12 wheel / C45 worm).

Three independent, explicitly approximate checks:
  1) Contact / pitting rating in the spirit of ISO/TR 14521:2010 (NOT a certified calculation)
  2) Archard-type wear rating (boundary-lubrication K range + allowable-K back-calculation)
  3) Cyclic bending fatigue (S-N curves + Miner damage for a 90/10 duty cycle)

Reads : 06_Analysis/gearbox_calc.json, 06_Analysis/TCA/tca_results.json
Writes: 06_Analysis/rating_fatigue_results.json, sn_curves.png, pitting_life.png

All assumptions are stated in the source and repeated in Durability_Rating_Report.md.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
GEARBOX_DIR = HERE.parent
TCA_DIR = HERE / "TCA"
CALC_JSON = HERE / "gearbox_calc.json"
TCA_JSON = TCA_DIR / "tca_results.json"
OUT_JSON = HERE / "rating_fatigue_results.json"
SN_PNG = HERE / "sn_curves.png"
PIT_PNG = HERE / "pitting_life.png"

# ----------------------------------------------------------------------------- inputs
calc = json.loads(CALC_JSON.read_text(encoding="utf-8"))
tca = json.loads(TCA_JSON.read_text(encoding="utf-8"))
gear = calc["gear"]
duty = calc["duty_declared"]
force = calc["forces_declared_N"]
hertz = calc["hertz_contact_declared"]
fea21 = calc["declared_rating"]
fea25 = calc["fea_reference_0p25kW"]
st = tca["stress"]
g = tca["geometry"]

P21 = float(duty["P_in_kW"])                 # 0.21 kW
P25 = 0.25                                   # reference overload / rating check
n1 = float(duty["n_in_rpm"])                 # 1400 rpm
n2 = float(duty["n_out_rpm"])                # 140 rpm
z2 = int(gear["z2"])                         # 20
cph = n2 * 60.0                              # wheel cycles per hour = 8400
p_scale_25 = P25 / P21                       # 1.190476...
stress_scale_25 = math.sqrt(p_scale_25)      # 1.091089... (Hertz p0 ~ sqrt(load))
life_target_h = 20000.0
life_check_h = 50000.0

# sliding velocity from geometry (pitch point) and cross-check with TCA value
d1 = float(gear["d1_mm"])
gamma_deg = float(gear["lead_angle_deg"])
v1 = math.pi * d1 * n1 / 60000.0             # m/s
vs = v1 / math.cos(math.radians(gamma_deg))  # m/s, pitch-point sliding velocity
vs_tca = 1.78                                # stated in TCA input brief

# normal tooth load (declared 609.8 N at 0.21 kW; scales with torque)
Fn21 = float(hertz["Fn_N"])                  # 609.8 N
Fn25 = Fn21 * p_scale_25

# ----------------------------------------------------------------------------- helpers
def safe(x):
    """JSON-safe number: non-finite -> None."""
    if x is None:
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def walther_viscosity(nu40, nu100, T_C):
    """ASTM D341 / Walther viscosity-temperature interpolation (mm2/s)."""
    T = np.array([40.0, 100.0]) + 273.15
    y = np.log10(np.log10(np.array([nu40, nu100]) + 0.7))
    B = -(y[1] - y[0]) / (math.log10(T[1]) - math.log10(T[0]))
    A = y[0] + B * math.log10(T[0])
    Tk = T_C + 273.15
    return 10.0 ** (10.0 ** (A - B * math.log10(Tk))) - 0.7


# =============================================================================
# 1) CONTACT / PITTING RATING (simplified ISO/TR 14521-style)
# =============================================================================
SIGMA_HLIM = 425.0           # MPa nominal, CuSn12 assumed band 400-450
SIGMA_HLIM_LOW_SENS = 350.0  # MPa = 400 - 50
SIGMA_HLIM_HIGH_SENS = 500.0 # MPa = 450 + 50
Z_W = 1.00                   # bronze wheel material factor
P_LIFE = 7.0                 # S-N exponent nominal (6..8 sensitivity)
N_REF_CONTACT = 1.0e8        # wheel cycles reference for Z_NT (11,905 h at 8400 cph)
Z_NT_EXP = 7.0
RA_NOM = 1.2                 # um, flank roughness nominal (band 0.8..1.6)
RA_REF = 0.8                 # um reference
RA_EXP = 0.10
NU_REF = 100.0               # mm2/s assumed operating reference at vs~1.8 m/s
ZL_EXP = 0.10
VS_REF = 1.0                 # m/s reference
ZV_EXP = 0.10

# lubricant: ISO VG 220 EP mineral, nu40=220, nu100~19 mm2/s (Lubrication_Report)
nu40 = 220.0
nu100 = 19.0
T_oil_C = 51.7               # thermal_declared T_oil_C_at_25C
nu_op = walther_viscosity(nu40, nu100, T_oil_C)
Z_L = clamp((nu_op / NU_REF) ** ZL_EXP, 0.80, 1.10)
Z_v = clamp((vs / VS_REF) ** ZV_EXP, 0.85, 1.10)
Z_R = clamp((RA_REF / RA_NOM) ** RA_EXP, 0.80, 1.05)
Z_R_range = {
    "Ra_0.8_um": clamp((RA_REF / 0.8) ** RA_EXP, 0.80, 1.05),
    "Ra_1.6_um": clamp((RA_REF / 1.6) ** RA_EXP, 0.80, 1.05),
}
Z_BASE = Z_L * Z_v * Z_R * Z_W
Z_NO_LIFE = Z_BASE
sigma_HP_eff = SIGMA_HLIM * Z_NO_LIFE
sigma_HP_eff_low = SIGMA_HLIM_LOW_SENS * Z_NO_LIFE
sigma_HP_eff_high = SIGMA_HLIM_HIGH_SENS * Z_NO_LIFE


def z_nt(life_h, p=Z_NT_EXP, n_ref=N_REF_CONTACT):
    """Life factor: 1 at N<=N_ref, (N_ref/N)^(1/p) above; N = cph*life_h."""
    N = life_h * cph
    if N <= n_ref:
        return 1.0, N
    return (n_ref / N) ** (1.0 / p), N


Z_NT_20k, N_20k = z_nt(life_target_h)
Z_NT_50k, N_50k = z_nt(life_check_h)
sigma_HP_20k = SIGMA_HLIM * Z_NT_20k * Z_NO_LIFE
sigma_HP_20k_low = SIGMA_HLIM_LOW_SENS * Z_NT_20k * Z_NO_LIFE
sigma_HP_20k_high = SIGMA_HLIM_HIGH_SENS * Z_NT_20k * Z_NO_LIFE
sigma_HP_50k = SIGMA_HLIM * Z_NT_50k * Z_NO_LIFE

# prompt-cited cycle range for check (2.52e8..6.3e8 cycles)
prompt_N_range = (2.52e8, 6.3e8)
z_nt_prompt_range = [(N_REF_CONTACT / N) ** (1.0 / Z_NT_EXP) for N in prompt_N_range]
prompt_equiv_h = [N / cph for N in prompt_N_range]

# sigma_H cases (MPa at 0.21 kW; 0.25 kW = x1.091089)
cases = [
    ("hand_nominal", "Hand Hertzian estimate (L=10 mm)", float(hertz["sigma_H_MPa"])),
    ("tca_pitch", "TCA pitch point (r=12, rho=20, R_eq=6.92 mm)", float(st["pitch_point"]["p0_at_fprime_pitch_MPa"])),
    ("tca_band_low", "TCA typical interior band, low (390 MPa)", 390.0),
    ("tca_band_high", "TCA typical interior band, high (580 MPa)", 580.0),
    ("tca_phase_mean", "TCA interior per-phase max, mean", float(st["p0_phase_max_interior"]["mean"])),
    ("tca_interior_max", "TCA interior maximum (root end, R_eq=0.876 mm)", float(st["p0_max_interior_MPa"])),
    ("tca_all_max", "TCA all-points maximum (root end, R_eq=0.788 mm)", float(st["p0_max_all_MPa"])),
]


def contact_life(sigma_H, sigma_eff, p, n_ref=N_REF_CONTACT, cycles_per_h=cph):
    """N = N_ref*(sigma_H/sigma_HP_eff)^-p if sigma_H > sigma_HP_eff else infinite."""
    if sigma_H <= sigma_eff:
        return {"N_cycles": None, "hours": None, "infinite": True}
    N = n_ref * (sigma_H / sigma_eff) ** (-p)
    return {"N_cycles": N, "hours": N / cycles_per_h, "infinite": False}


contact_cases = []
for key, label, s21 in cases:
    s25 = s21 * stress_scale_25
    row = {"key": key, "label": label, "sigma_H_0p21_MPa": s21, "sigma_H_0p25_MPa": s25}
    for tag, s in (("0p21", s21), ("0p25", s25)):
        SH = sigma_HP_20k / s
        row[f"S_H_0p21_20k"] = None  # placeholder to keep key ordering readable
        row[f"{tag}_S_H_20k"] = SH
        row[f"{tag}_utilization"] = 1.0 / SH
        row[f"{tag}_S_H_20k_range_sigmaHlim_350_500"] = [
            sigma_HP_20k_low / s, sigma_HP_20k_high / s
        ]
        row[f"{tag}_life"] = {
            f"p{int(p)}": contact_life(s, sigma_HP_eff, p) for p in (6, 7, 8)
        }
        finite_h = [row[f"{tag}_life"][f"p{int(p)}"]["hours"] for p in (6, 7, 8)
                    if row[f"{tag}_life"][f"p{int(p)}"]["hours"] is not None]
        row[f"{tag}_life_hours_p7"] = row[f"{tag}_life"]["p7"]["hours"]
        row[f"{tag}_life_hours_p6_p8_range"] = [min(finite_h), max(finite_h)] if finite_h else None
        # criterion vs S_Hmin 1.0 and 1.3
        if SH >= 1.3:
            verdict = "PASS"
        elif SH >= 1.0:
            verdict = "WATCH (meets S_H>=1.0 only; below 1.3)"
        else:
            verdict = "FAIL"
        row[f"{tag}_verdict_20k"] = verdict
    row.pop("S_H_0p21_20k", None)
    contact_cases.append(row)

contact_sensitivity = {
    "sigma_Hlim_MPa": [350.0, 375.0, 400.0, 425.0, 450.0, 475.0, 500.0],
    "note": "S_H scales linearly with sigma_Hlim (all other factors fixed, p=7, 20,000 h)",
    "S_H_20k_by_sigmaHlim": {
        case["key"]: {
            "0p21": [sigma_HP_20k * (sh / SIGMA_HLIM) / case["sigma_H_0p21_MPa"] for sh in [350.0, 375.0, 400.0, 425.0, 450.0, 475.0, 500.0]],
            "0p25": [sigma_HP_20k * (sh / SIGMA_HLIM) / case["sigma_H_0p25_MPa"] for sh in [350.0, 375.0, 400.0, 425.0, 450.0, 475.0, 500.0]],
        } for case in contact_cases
    },
}

contact = {
    "disclaimer": "Simplified ISO/TR 14521-style rating for screening only; NOT a certified ISO/TR 14521 or AGMA 6016 calculation.",
    "formula": "sigma_HP = sigma_Hlim * Z_NT * Z_L * Z_v * Z_R * Z_W; S_H = sigma_HP/sigma_H; N = N_ref*(sigma_H/sigma_HP_eff)^-p",
    "assumptions": {
        "sigma_Hlim_MPa_nominal": SIGMA_HLIM,
        "sigma_Hlim_MPa_assumed_band": [400.0, 450.0],
        "sigma_Hlim_MPa_sensitivity_envelope": [SIGMA_HLIM_LOW_SENS, SIGMA_HLIM_HIGH_SENS],
        "Z_W": Z_W,
        "Z_NT": {
            "formula": "Z_NT = 1 for N<=N_ref; (N_ref/N)^(1/p) for N>N_ref",
            "N_ref_cycles": N_REF_CONTACT,
            "p_nominal": Z_NT_EXP,
            "N_life_target_20k_cycles": N_20k,
            "Z_NT_20k": Z_NT_20k,
            "N_life_50k_cycles": N_50k,
            "Z_NT_50k": Z_NT_50k,
            "prompt_cycle_range_2.52e8_6.3e8": {
                "cycles": list(prompt_N_range),
                "Z_NT": z_nt_prompt_range,
                "equivalent_hours_at_140rpm": prompt_equiv_h,
                "note": "2.52e8-6.3e8 wheel cycles correspond to 30,000-75,000 h, NOT 20,000-50,000 h. Correct 20k-50k h = 1.68e8-4.2e8 cycles.",
            },
            "equivalent_hours_at_N_ref": N_REF_CONTACT / cph,
        },
        "Z_L": {
            "formula": "clamp((nu_op/nu_ref)^0.10, 0.80, 1.10)",
            "oil": "ISO VG 220 EP mineral worm-gear oil, nu40=220 mm2/s, nu100=19 mm2/s (assumed)",
            "T_oil_C": T_oil_C,
            "nu_op_mm2_s_ASTM_D341": nu_op,
            "nu_ref_mm2_s_assumed": NU_REF,
            "Z_L": Z_L,
        },
        "Z_v": {
            "formula": "clamp((vs/vs_ref)^0.10, 0.85, 1.10)",
            "vs_m_s_geometry": vs,
            "vs_m_s_tca": vs_tca,
            "vs_ref_m_s_assumed": VS_REF,
            "Z_v": Z_v,
        },
        "Z_R": {
            "formula": "clamp((Ra_ref/Ra)^0.10, 0.80, 1.05)",
            "Ra_nom_um": RA_NOM, "Ra_ref_um": RA_REF,
            "Z_R_nominal": Z_R, "Z_R_range": Z_R_range,
        },
        "Z_W": {"value": Z_W, "basis": "bronze wheel CuSn12; no material credit/penalty"},
    },
    "factors": {
        "Z_L": Z_L, "Z_v": Z_v, "Z_R": Z_R, "Z_W": Z_W,
        "product_Z_no_life": Z_NO_LIFE,
        "Z_NT_20k": Z_NT_20k, "product_Z_20k": Z_NT_20k * Z_NO_LIFE,
        "Z_NT_50k": Z_NT_50k, "product_Z_50k": Z_NT_50k * Z_NO_LIFE,
    },
    "sigma_HP_MPa": {
        "eff_no_life_factor_nominal": sigma_HP_eff,
        "eff_sensitivity_350_500": [sigma_HP_eff_low, sigma_HP_eff_high],
        "20k_h_nominal": sigma_HP_20k,
        "20k_h_sensitivity_350_500": [sigma_HP_20k_low, sigma_HP_20k_high],
        "20k_h_range_Z_R_Ra_0.8_1.6": [SIGMA_HLIM * Z_NT_20k * Z_L * Z_v * Z_R_range["Ra_1.6_um"] * Z_W,
                                        SIGMA_HLIM * Z_NT_20k * Z_L * Z_v * Z_R_range["Ra_0.8_um"] * Z_W],
        "50k_h_nominal": sigma_HP_50k,
    },
    "S_Hmin_assumed": [1.0, 1.3],
    "stress_scale_0p25_over_0p21": stress_scale_25,
    "load_scale_0p25_over_0p21": p_scale_25,
    "cases": contact_cases,
    "sensitivity": contact_sensitivity,
    "verdict": "FAIL at nominal hand stress and TCA interior mean/peak stresses for 20,000 h (S_H<1.0); TCA pitch point WATCH (1.05-1.15, below 1.3); root-end pressure peaks (1.0-1.2 GPa) FAIL any pitting criterion unless end/tip relief + root fillet are applied. Overall: WATCH-to-FAIL (NOT verified by test).",
}

# =============================================================================
# 2) WEAR (Archard-type)
# =============================================================================
H_bronze_nom = 1000.0     # MPa = N/mm2 (HB~100)
H_bronze_hi = 1200.0      # MPa (HB~120)
H_HEIGHT_NOM = H_bronze_nom
K_values = [1e-6, 1e-5, 1e-4]     # dimensionless Archard K (boundary EP range given)
working_depth = 4.4               # mm (nominal tooth working depth)
L_mean = float(g["L_mean_mm"])    # 18.605 mm
contact_ratio = float(g["contact_ratio_mean"])  # 1.5806
A_nom = L_mean * working_depth * contact_ratio  # mm2
wear_limit_mm = 0.2
backlash_initial = 0.57            # mm total pitch backlash per TCA report
alpha_n_deg = 20.0

# sliding distance per hour in mm
s_mm_h = vs * 3600.0 * 1000.0
bhalf_min = float(st["bhalf_range_mm"][0])
bhalf_max = float(st["bhalf_range_mm"][1])
A_hertz_strip = [L_mean * 2.0 * bhalf_min, L_mean * 2.0 * bhalf_max]


def wear_row(K, Fn, H):
    k_specific = K / H                         # mm3/(N*mm)
    k_specific_per_m = k_specific * 1000.0     # mm3/(N*m)
    Vdot = K * Fn * s_mm_h / H                 # mm3/h
    depth_rate = Vdot / A_nom                  # mm/h (area-averaged)
    depth_per_1000h = depth_rate * 1000.0      # mm
    t_limit = wear_limit_mm / depth_rate       # h
    depth_per_mm_slide = K * Fn / (A_nom * H)  # mm/mm (specific wear depth per unit sliding distance)
    return {
        "K": K, "Fn_N": Fn, "H_MPa": H,
        "k_specific_mm3_per_Nmm": k_specific,
        "k_specific_mm3_per_Nm": k_specific_per_m,
        "sliding_m_per_h": vs * 3600.0,
        "volume_rate_mm3_per_h": Vdot,
        "depth_rate_mm_per_h": depth_rate,
        "depth_per_1000h_mm": depth_per_1000h,
        "depth_per_km_sliding_mm": depth_per_mm_slide * 1.0e6,
        "time_to_0.2mm_hours": t_limit,
    }


wear = {
    "disclaimer": "Archard-type screening only. K range 1e-6..1e-4 is a boundary-lubricated EP bronze/steel assumption; EHD/mixed film effective K is expected far lower and is NOT measured here.",
    "formula": "Vdot = K * Fn * vs * 3600 / H  [mm3/h with Fn in N, vs in m/s, H in N/mm2, sliding distance in mm/h]; depth_rate = Vdot / A_nom; k_specific = K/H",
    "assumptions": {
        "vs_m_s": vs, "sliding_m_per_h": vs * 3600.0,
        "Fn_0p21_N": Fn21, "Fn_0p25_N": Fn25,
        "H_bronze_MPa": [H_bronze_nom, H_bronze_hi], "H_bronze_basis": "HB 100-120 assumed",
        "K_range": K_values, "K_basis": "boundary EP-lubricated bronze/steel, unverified",
        "L_mean_mm": L_mean, "working_depth_mm": working_depth, "contact_ratio": contact_ratio,
        "A_nom_mm2": A_nom,
        "A_nom_basis": "L_mean 18.605 mm * working depth 4.4 mm * contact ratio 1.581; assumed nominal working flank area swept per active contact line (generous vs local Hertz strip)",
        "A_hertz_strip_18.6x2b_mm2": A_hertz_strip,
        "A_hertz_note": "actual instantaneous Hertz strip 18.6 mm * 2b (b=0.022-0.088 mm) = 0.82-3.26 mm2; local depth if no load redistribution would be ~40-160x higher",
        "wear_limit_mm": wear_limit_mm,
        "backlash_initial_mm": backlash_initial,
        "backlash_note": "TCA report total pitch backlash 0.57 mm (0.38 mm worm groove widening + 0.19 mm wheel thinning = 0.57 mm total; gearbox_calc.json backlash_mm=0.38 is the groove widening only).",
    },
    "results": {
        "0p21kW": [wear_row(K, Fn21, H_bronze_nom) for K in K_values],
        "0p25kW": [wear_row(K, Fn25, H_bronze_nom) for K in K_values],
        "H_1200_sensitivity_0p21kW": [wear_row(K, Fn21, H_bronze_hi) for K in K_values],
    },
}

# allowable K for 0.2 mm in 20,000 h (H=1000 and 1200)
V_allow_h = wear_limit_mm * A_nom / life_target_h  # mm3/h
K_allow = {}
for tag, Fn in (("0p21kW", Fn21), ("0p25kW", Fn25)):
    K_allow[tag] = {}
    for H in (H_bronze_nom, H_bronze_hi):
        K_allow[tag][f"H_{int(H)}"] = V_allow_h * H / (Fn * s_mm_h)
wear["allowable_K_for_0.2mm_in_20000h"] = {
    "V_allow_mm3_per_h": V_allow_h,
    "K_allow": K_allow,
    "depth_rate_allow_mm_per_h": wear_limit_mm / life_target_h,
    "depth_per_1000h_allow_mm": wear_limit_mm / (life_target_h / 1000.0),
}

# backlash evolution estimate (single loaded flank; both flanks = 2x increase)
backlash = {
    "initial_mm": backlash_initial,
    "wear_limit_mm": wear_limit_mm,
    "delta_backlash_single_flank_mm": wear_limit_mm / math.cos(math.radians(alpha_n_deg)),
    "backlash_at_limit_single_flank_mm": backlash_initial + wear_limit_mm / math.cos(math.radians(alpha_n_deg)),
    "backlash_at_limit_both_flanks_mm": backlash_initial + 2.0 * wear_limit_mm / math.cos(math.radians(alpha_n_deg)),
    "note": "Normal wear depth converted to circumferential backlash via 1/cos(20 deg) (~+0.213 mm per 0.2 mm on one flank); both flanks wearing doubles the opening.",
    "maintenance_interval_note": "If effective K <= K_allow, 0.2 mm is reached at ~20,000 h; inspect backlash/oil at ~10,000 h (0.1 mm wear, backlash ~0.68 mm) and change oil at 300 h run-in then 2500-5000 h / 1 year. If boundary K (1e-6..1e-4) applies, 0.2 mm is reached in 6.6-0.07 h at 0.21 kW -> immediate failure; rig wear test is mandatory.",
}
wear["backlash"] = backlash
wear["verdict"] = "WATCH (NOT VERIFIED BY TEST): with boundary K=1e-6..1e-4 the wear limit is exceeded in <7 h (conditional FAIL); 20,000 h life at 0.2 mm requires effective K <= 2.8e-10..3.3e-10 (EHD/mixed regime), which cannot be credited without oil-film/rig wear test."
wear["verdict"] = wear["verdict"].replace("WATCH (NOT VERIFIED BY TEST)", "WATCH / NOT VERIFIED BY TEST")

# =============================================================================
# 3) CYCLIC BENDING FATIGUE
# =============================================================================
Rm_wheel = 300.0
sigma_FL_factors = [0.35, 0.40, 0.45]
sigma_FL_wheel = [f * Rm_wheel for f in sigma_FL_factors]  # 105, 120, 135 MPa
m_sn = 9.0
N_ref_sn = 3.0e6
sigma_FL_wheel_nom = 0.40 * Rm_wheel

Rm_worm = 650.0
sigma_FL_worm_nom = 0.40 * Rm_worm   # 260 MPa
sigma_FL_worm_band = [0.35 * Rm_worm, 0.45 * Rm_worm]


def sn_life(stress, sigma_fl, m=m_sn, n_ref=N_ref_sn, cycles_per_h=cph):
    if stress <= sigma_fl:
        return {"N_cycles": None, "hours": None, "infinite": True}
    N = n_ref * (sigma_fl / stress) ** m
    return {"N_cycles": N, "hours": N / cycles_per_h, "infinite": False}


wheel_stresses = [
    ("rated_0p21kW", "Wheel root, 0.21 kW rated", float(fea21["wheel_root_rated_MPa"])),
    ("rated_0p25kW", "Wheel root, 0.25 kW reference", float(fea25["wheel_root_rated_MPa"])),
    ("peak2x_0p21kW", "Wheel root, 0.21 kW 2x peak", float(fea21["wheel_root_peak2x_MPa"])),
    ("peak2x_0p25kW", "Wheel root, 0.25 kW 2x peak", float(fea25["wheel_root_peak_MPa"])),
]
wheel_rows = []
for key, label, sig in wheel_stresses:
    row = {"key": key, "label": label, "stress_MPa": sig, "life": {}}
    for fl in sigma_FL_wheel:
        row["life"][f"sigmaFL_{fl:g}"] = sn_life(sig, fl)
    wheel_rows.append(row)

worm_stresses = [
    ("rated_0p21kW", "Worm root, 0.21 kW rated", float(fea21["worm_root_rated_MPa"])),
    ("rated_0p25kW", "Worm root, 0.25 kW reference", float(fea25["worm_root_rated_MPa"])),
    ("peak2x_0p21kW", "Worm root, 0.21 kW 2x peak", 2.0 * float(fea21["worm_root_rated_MPa"])),
    ("peak2x_0p25kW", "Worm root, 0.25 kW 2x peak", float(fea25["worm_root_peak_MPa"])),
]
worm_rows = []
for key, label, sig in worm_stresses:
    row = {"key": key, "label": label, "stress_MPa": sig,
           "life_at_sigmaFL_260": sn_life(sig, sigma_FL_worm_nom),
           "infinite_over_band_227.5_292.5": bool(sig <= sigma_FL_worm_band[0])}
    worm_rows.append(row)

# Miner damage for 90% rated + 10% 2x peak
duty_cases = [
    ("0p21kW_90rated_10peak2x", "90% at 0.21 kW rated + 10% at 2x peak (0.21 kW)", fea21["wheel_root_rated_MPa"], fea21["wheel_root_peak2x_MPa"]),
    ("0p25kW_90rated_10peak2x", "90% at 0.25 kW reference + 10% at 2x peak (0.25 kW)", fea25["wheel_root_rated_MPa"], fea25["wheel_root_peak_MPa"]),
]
miner = []
for key, label, s_rated, s_peak in duty_cases:
    row = {"key": key, "label": label, "sigma_rated_MPa": s_rated, "sigma_peak_MPa": s_peak,
           "duty_fraction_rated": 0.9, "duty_fraction_peak": 0.1, "by_sigmaFL": {}}
    for fl in sigma_FL_wheel:
        lr = sn_life(s_rated, fl)
        lp = sn_life(s_peak, fl)
        D_h = 0.0
        if lr["N_cycles"] is not None:
            D_h += 0.9 * cph / lr["N_cycles"]
        if lp["N_cycles"] is not None:
            D_h += 0.1 * cph / lp["N_cycles"]
        if D_h > 0:
            life_h = 1.0 / D_h
            N_allow_equiv = 1.0 / (D_h / cph)
        else:
            life_h = None
            N_allow_equiv = None
        row["by_sigmaFL"][f"sigmaFL_{fl:g}"] = {
            "peak_life_cycles": lp["N_cycles"],
            "damage_per_hour": D_h if D_h > 0 else 0.0,
            "life_hours": life_h,
            "life_at_20k_damage_used": (life_h is not None and life_h <= life_target_h),
            "infinite": D_h == 0.0,
            "allowable_cycles_in_20k_h": life_target_h * cph,
            "required_peak_life_for_20k": 0.1 * cph * life_target_h,
            "equivalent_allowable_peak_stress_20k_MPa": (fl * (N_ref_sn / (0.1 * cph * life_target_h)) ** (1.0 / m_sn)) if s_peak > fl else None,
        }
    miner.append(row)

# allowable peak stress for 20k h at 10% duty and required sigma_FL
N_peak_20k = 0.1 * cph * life_target_h  # 1.68e7 cycles
allowable_peak_stress_20k = {f"sigmaFL_{fl:g}": fl * (N_ref_sn / N_peak_20k) ** (1.0 / m_sn) for fl in sigma_FL_wheel}
peak_stress_0p21 = float(fea21["wheel_root_peak2x_MPa"])
required_sigmaFL_for_peak_20k = peak_stress_0p21 * (N_peak_20k / N_ref_sn) ** (1.0 / m_sn)
peak_stress_0p25 = float(fea25["wheel_root_peak_MPa"])
required_sigmaFL_for_peak_20k_0p25 = peak_stress_0p25 * (N_peak_20k / N_ref_sn) ** (1.0 / m_sn)

fillet_reduction = [0.25, 0.35]  # 25-35 % reduction of peak stress
fillet_peak_0p21 = [peak_stress_0p21 * (1.0 - r) for r in fillet_reduction]  # 98.30, 85.20
fillet_peak_0p25 = [peak_stress_0p25 * (1.0 - r) for r in fillet_reduction]  # 117.03, 101.43

bending = {
    "disclaimer": "S-N curves and Miner damage are simplified assumptions for screening; FEA root stress at the sharp unfilleted corner already includes the notch; no mean-stress or size correction credited.",
    "wheel_material": {
        "material": "CuSn12", "Rm_MPa": Rm_wheel,
        "sigma_FL_MPa_band": sigma_FL_wheel, "sigma_FL_MPa_nominal": sigma_FL_wheel_nom,
        "sigma_FL_basis": "0.35-0.45 Rm assumed; nominal 0.40 Rm",
        "m": m_sn, "N_ref_cycles": N_ref_sn, "cycles_per_hour": cph,
        "S_N": "N = 3e6*(sigma_FL/sigma)^m for sigma>sigma_FL; N=infinite otherwise",
    },
    "worm_material": {
        "material": "C45", "Rm_MPa": Rm_worm, "sigma_FL_MPa_nominal": sigma_FL_worm_nom,
        "sigma_FL_MPa_band_0.35_0.45Rm": sigma_FL_worm_band, "m": m_sn, "N_ref_cycles": N_ref_sn,
    },
    "cycles_target_20k_h": life_target_h * cph,
    "wheel_results": wheel_rows,
    "worm_results": worm_rows,
    "miner_90_10": miner,
    "allowable_peak_at_10pct_duty_20k_h": {
        "N_peak_allow_cycles": N_peak_20k,
        "sigma_allow_MPa_by_sigmaFL": allowable_peak_stress_20k,
        "note": "Allowable peak stress = sigma_FL*(3e6/1.68e7)^(1/9) = 0.826*sigma_FL; compare with 131.07 MPa (0.21 kW 2x) and 156.04 MPa (0.25 kW 2x).",
    },
    "required_sigmaFL_for_2x_peak_20k_h_MPa": {
        "at_0p21kW_peak_131.07": required_sigmaFL_for_peak_20k,
        "at_0p25kW_peak_156.04": required_sigmaFL_for_peak_20k_0p25,
        "ratio_to_Rm_at_0p21": required_sigmaFL_for_peak_20k / Rm_wheel,
        "ratio_to_Rm_at_0p25": required_sigmaFL_for_peak_20k_0p25 / Rm_wheel,
    },
    "fillet_effect_R0.4_0.6_25_35pct_reduction": {
        "peak_0p21kW_filleted_MPa": fillet_peak_0p21,
        "peak_0p25kW_filleted_MPa": fillet_peak_0p25,
        "note": "Filleted 0.21 kW 2x peak (85-98 MPa) < 105 MPa lower sigma_FL -> infinite in this S-N model; 0.25 kW 2x peak (101-117 MPa) is infinite for sigma_FL>=120 MPa but 101.4-117 MPa straddles 105 MPa (at 105 MPa finite only at the 75% residual case).",
    },
    "verdict": "Wheel: PASS at 0.21 and 0.25 kW rated stresses (65.5/78.0 MPa < 105 MPa -> infinite), FAIL for 2x peak at sharp unfilleted root in 90/10 duty at 0.21 kW (life ~50-160 h for sigma_FL=105-120 MPa; infinite only if sigma_FL>131.07 MPa); 0.25 kW 2x peak fails all bounds (10-97 h). R0.4-0.6 root fillet reducing peak 25-35% -> ~85-98 MPa at 0.21 kW, infinite life -> PASS predicted. Worm C45: PASS/infinite at all stresses (34-81 MPa << 228-293 MPa). Overall cyclic bending: WATCH-to-FAIL until root fillet is added.",
}

# =============================================================================
# 4) SUMMARY VERDICTS
# =============================================================================
cc = {c["key"]: c for c in contact_cases}
hand = cc["hand_nominal"]
pitch = cc["tca_pitch"]
band_lo = cc["tca_band_low"]
band_hi = cc["tca_band_high"]
phase_mean = cc["tca_phase_mean"]
imax = cc["tca_interior_max"]
amax = cc["tca_all_max"]
k1_21 = wear["results"]["0p21kW"][0]
k1_25 = wear["results"]["0p25kW"][0]
k_allow_21 = wear["allowable_K_for_0.2mm_in_20000h"]["K_allow"]["0p21kW"]["H_1000"]
k_allow_25 = wear["allowable_K_for_0.2mm_in_20000h"]["K_allow"]["0p25kW"]["H_1000"]
wheel_map = {r["key"]: r for r in wheel_rows}
miner_map = {r["key"]: r for r in miner}


def env_range(c1, c2, tag):
    vals = []
    for c in (c1, c2):
        r = c[f"{tag}_life_hours_p6_p8_range"]
        if r:
            vals.extend(r)
    return min(vals), max(vals)


peak21_range = env_range(imax, amax, "0p21")
peak25_range = env_range(imax, amax, "0p25")


summary = [
    {
        "item": "Contact: hand nominal (456/498 MPa)",
        "method": "Simplified ISO/TR 14521-style S_H (sigma_HP 20k h ~407 MPa, band 336-481)",
        "result_0p21": f"sigma_H={hand['sigma_H_0p21_MPa']:.1f} MPa, S_H={hand['0p21_S_H_20k']:.2f}, U={hand['0p21_utilization']:.2f}, life p7={hand['0p21_life_hours_p7']:.0f} h (p6-8: {hand['0p21_life_hours_p6_p8_range'][0]:.0f}-{hand['0p21_life_hours_p6_p8_range'][1]:.0f} h)",
        "result_0p25": f"sigma_H={hand['sigma_H_0p25_MPa']:.1f} MPa, S_H={hand['0p25_S_H_20k']:.2f}, U={hand['0p25_utilization']:.2f}, life p7={hand['0p25_life_hours_p7']:.0f} h (p6-8: {hand['0p25_life_hours_p6_p8_range'][0]:.0f}-{hand['0p25_life_hours_p6_p8_range'][1]:.0f} h)",
        "criterion": "S_H>=1.0-1.3 at 20,000 h; life>=20,000 h",
        "verdict": "FAIL",
    },
    {
        "item": "Contact: TCA pitch point (354/386 MPa)",
        "method": "same",
        "result_0p21": f"sigma_H={pitch['sigma_H_0p21_MPa']:.1f} MPa, S_H={pitch['0p21_S_H_20k']:.2f}, U={pitch['0p21_utilization']:.2f}, life=infinite (below sigma_HP_eff={sigma_HP_eff:.1f} MPa)",
        "result_0p25": f"sigma_H={pitch['sigma_H_0p25_MPa']:.1f} MPa, S_H={pitch['0p25_S_H_20k']:.2f}, U={pitch['0p25_utilization']:.2f}, life=infinite",
        "criterion": "S_H>=1.0-1.3 at 20,000 h",
        "verdict": "WATCH (S_H 1.05-1.15; meets 1.0, below 1.3)",
    },
    {
        "item": "Contact: TCA typical interior band (390-580 / 426-633 MPa)",
        "method": "same",
        "result_0p21": f"S_H={band_hi['0p21_S_H_20k']:.2f}-{band_lo['0p21_S_H_20k']:.2f} (U={band_hi['0p21_utilization']:.2f}-{band_lo['0p21_utilization']:.2f}); life at high end {band_hi['0p21_life_hours_p7']:.0f} h (p6-8 {band_hi['0p21_life_hours_p6_p8_range'][0]:.0f}-{band_hi['0p21_life_hours_p6_p8_range'][1]:.0f} h), low end infinite",
        "result_0p25": f"S_H={band_hi['0p25_S_H_20k']:.2f}-{band_lo['0p25_S_H_20k']:.2f} (U={band_hi['0p25_utilization']:.2f}-{band_lo['0p25_utilization']:.2f}); life at high end {band_hi['0p25_life_hours_p7']:.0f} h",
        "criterion": "S_H>=1.0-1.3 at 20,000 h (every phase)",
        "verdict": "FAIL (upper part of band; WATCH at low end)",
    },
    {
        "item": "Contact: TCA interior per-phase mean max (532/580 MPa)",
        "method": "same",
        "result_0p21": f"S_H={phase_mean['0p21_S_H_20k']:.2f}, U={phase_mean['0p21_utilization']:.2f}, life p7={phase_mean['0p21_life_hours_p7']:.0f} h (p6-8: {phase_mean['0p21_life_hours_p6_p8_range'][0]:.0f}-{phase_mean['0p21_life_hours_p6_p8_range'][1]:.0f} h)",
        "result_0p25": f"S_H={phase_mean['0p25_S_H_20k']:.2f}, U={phase_mean['0p25_utilization']:.2f}, life p7={phase_mean['0p25_life_hours_p7']:.0f} h (p6-8: {phase_mean['0p25_life_hours_p6_p8_range'][0]:.0f}-{phase_mean['0p25_life_hours_p6_p8_range'][1]:.0f} h)",
        "criterion": "S_H>=1.0-1.3 at 20,000 h; life>=20,000 h",
        "verdict": "FAIL",
    },
    {
        "item": "Contact: TCA root-end peaks (interior max 1023/1116; all-points max 1136/1240 MPa)",
        "method": "same; peaks outside ideal line-contact validity, shown as design warning",
        "result_0p21": f"S_H={amax['0p21_S_H_20k']:.2f}-{imax['0p21_S_H_20k']:.2f}, U={imax['0p21_utilization']:.1f}-{amax['0p21_utilization']:.1f}, life ({peak21_range[0]:.1f}-{peak21_range[1]:.0f}) h across 1023-1136 MPa and p=6-8",
        "result_0p25": f"S_H={amax['0p25_S_H_20k']:.2f}-{imax['0p25_S_H_20k']:.2f}, U={imax['0p25_utilization']:.1f}-{amax['0p25_utilization']:.1f}, life ({peak25_range[0]:.1f}-{peak25_range[1]:.0f}) h across 1116-1240 MPa and p=6-8",
        "criterion": "no root-end pressure spike; S_H>=1.0-1.3 everywhere",
        "verdict": "FAIL unless tip/end relief + root fillet applied",
    },
    {
        "item": "Wear: Archard-type, boundary K=1e-6..1e-4",
        "method": "Archard V=K*Fn*s/H, nominal flank area 129.4 mm2, H=1000-1200 MPa",
        "result_0p21": f"K=1e-6: 3.9 mm3/h, 30.3 mm/1000 h, 0.2 mm in {k1_21['time_to_0.2mm_hours']:.2f} h; K=1e-4: 0.2 mm in {wear['results']['0p21kW'][-1]['time_to_0.2mm_hours']:.3f} h; allowable K<={k_allow_21:.2e} for 20k h",
        "result_0p25": f"K=1e-6: 4.7 mm3/h, 36.0 mm/1000 h, 0.2 mm in {k1_25['time_to_0.2mm_hours']:.2f} h; K=1e-4: 0.2 mm in {wear['results']['0p25kW'][-1]['time_to_0.2mm_hours']:.3f} h; allowable K<={k_allow_25:.2e}",
        "criterion": "<=0.2 mm flank wear in 20,000 h (backlash 0.57 -> ~0.78 mm)",
        "verdict": "WATCH / NOT VERIFIED BY TEST (conditional FAIL if boundary K applies; needs rig wear test)",
    },
    {
        "item": "Bending: wheel root rated (65.5/78.0 MPa)",
        "method": "S-N, sigma_FL=105-135 MPa, m=9, 3e6 ref",
        "result_0p21": f"{wheel_map['rated_0p21kW']['stress_MPa']:.2f} MPa < 105 MPa -> N=infinite (all sigma_FL)",
        "result_0p25": f"{wheel_map['rated_0p25kW']['stress_MPa']:.2f} MPa < 105 MPa -> N=infinite (all sigma_FL)",
        "criterion": "N>=1.68e8 cycles (20,000 h) or sigma<sigma_FL",
        "verdict": "PASS",
    },
    {
        "item": "Bending: wheel root 2x peak (131.1/156.0 MPa), sharp unfilleted root",
        "method": "S-N, sigma_FL=105/120/135 MPa, m=9; FEA corner stress includes notch",
        "result_0p21": f"131.07 MPa: life sigma_FL120={wheel_map['peak2x_0p21kW']['life']['sigmaFL_120']['hours']:.0f} h ({wheel_map['peak2x_0p21kW']['life']['sigmaFL_120']['N_cycles']:.2e} cyc), sigma_FL105={wheel_map['peak2x_0p21kW']['life']['sigmaFL_105']['hours']:.0f} h, sigma_FL135=infinite",
        "result_0p25": f"156.04 MPa: life {wheel_map['peak2x_0p25kW']['life']['sigmaFL_135']['hours']:.0f}-{wheel_map['peak2x_0p25kW']['life']['sigmaFL_105']['hours']:.0f} h (sigma_FL=135-105 MPa); all finite",
        "criterion": "20,000 h at 10% peak duty: allowable peak 87-112 MPa (sigma_FL 105-135)",
        "verdict": "FAIL (sharp corner); PASS predicted with R0.4-0.6 fillet reducing peak 25-35%",
    },
    {
        "item": "Bending: Miner damage, 90% rated + 10% 2x peak",
        "method": "Palmgren-Miner, wheel, 8400 cycles/h; rated damage zero",
        "result_0p21": f"life ~{'infinite' if miner_map['0p21kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_135']['life_hours'] is None else format(miner_map['0p21kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_135']['life_hours'], '.0f')} / {miner_map['0p21kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_120']['life_hours']:.0f} / {miner_map['0p21kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_105']['life_hours']:.0f} h for sigma_FL=135/120/105 MPa",
        "result_0p25": f"life ~{miner_map['0p25kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_135']['life_hours']:.0f} / {miner_map['0p25kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_120']['life_hours']:.0f} / {miner_map['0p25kW_90rated_10peak2x']['by_sigmaFL']['sigmaFL_105']['life_hours']:.0f} h for sigma_FL=135/120/105 MPa",
        "criterion": "Miner life >=20,000 h (target damage rate <=5e-5 /h)",
        "verdict": "FAIL unfilleted; PASS predicted only with root fillet (for sigma_FL>=120 MPa at 0.21 kW)",
    },
    {
        "item": "Bending: worm C45 root (34.2/40.7 MPa rated; 68.3/81.3 MPa 2x peak)",
        "method": "S-N sigma_FL=260 MPa nominal (band 228-293 MPa), m=9",
        "result_0p21": "34.15 MPa rated, 68.3 MPa peak -> infinite (<<228 MPa lowest band)",
        "result_0p25": "40.65 MPa rated, 81.31 MPa peak -> infinite (<<228 MPa lowest band)",
        "criterion": "sigma<sigma_FL",
        "verdict": "PASS",
    },
]

summary_out = {
    "generated": datetime.now().astimezone().isoformat(timespec="seconds"),
    "script": "calc_rating_fatigue.py",
    "inputs": {
        "P_in_kW": [P21, P25], "n1_rpm": n1, "n2_rpm": n2, "ratio": n1 / n2,
        "cycles_per_hour_wheel": cph, "life_target_h": life_target_h,
        "vs_m_s_geometry": vs, "vs_m_s_tca_brief": vs_tca,
        "Fn_0p21_N": Fn21, "Fn_0p25_N": Fn25,
        "sigma_scale_0p25_over_0p21": stress_scale_25,
        "TCA_L_mean_mm": L_mean, "TCA_contact_ratio": contact_ratio,
        "TCA_R_eq_median_mm": st["R_eq_median_mm"], "TCA_pitch_R_eq_mm": st["pitch_point"]["R_eq_mm"],
        "TCA_bhalf_range_mm": [bhalf_min, bhalf_max],
        "TCA_p0_pitch_0p21_MPa": st["pitch_point"]["p0_at_fprime_pitch_MPa"],
        "TCA_p0_interior_phase_max_MPa": st["p0_phase_max_interior"],
        "TCA_p0_max_interior_MPa": st["p0_max_interior_MPa"],
        "TCA_p0_max_all_MPa": st["p0_max_all_MPa"],
        "TCA_p0_pitch_0p25_MPa": st["pitch_point"]["p0_at_fprime_pitch_MPa"] * stress_scale_25,
        "TCA_p0_phase_mean_0p25_MPa": st["p0_phase_max_interior_mean_0p25kW_MPa"],
        "TCA_p0_interior_max_0p25_MPa": st["p0_max_interior_0p25kW_MPa"],
        "TCA_p0_all_max_0p25_MPa": st["p0_phase_max_all_max_0p25kW_MPa"],
        "FEA_wheel_root_rated_MPa": [fea21["wheel_root_rated_MPa"], fea25["wheel_root_rated_MPa"]],
        "FEA_wheel_root_peak2x_MPa": [fea21["wheel_root_peak2x_MPa"], fea25["wheel_root_peak_MPa"]],
        "FEA_worm_root_rated_MPa": [fea21["worm_root_rated_MPa"], fea25["worm_root_rated_MPa"]],
        "FEA_worm_root_peak2x_MPa": [2.0 * fea21["worm_root_rated_MPa"], fea25["worm_root_peak_MPa"]],
        "materials": {
            "wheel_CuSn12": {"Rp0p2_MPa": 170.0, "Rm_MPa": 300.0, "E_GPa": 110.0, "density_g_cm3": 8.8, "hardness_HB_assumed": [100, 120], "H_MPa_assumed": [1000, 1200]},
            "worm_C45": {"Rp0p2_MPa": 430.0, "Rm_MPa": 650.0},
        },
    },
    "contact_pitting": contact,
    "wear": wear,
    "bending_fatigue": bending,
    "summary_verdicts": summary,
    "overall_verdict": "NOT READY for 20,000 h/0.25 kW service on analysis alone: contact/pitting FAIL at hand nominal/interior mean/peaks (WATCH at pitch point); wear WATCH / NOT VERIFIED (conditional FAIL if boundary K applies); wheel bending PASS for rated load, FAIL for 2x peak at sharp unfilleted root, PASS predicted after R0.4-0.6 root fillet + tip/end relief; worm bending PASS. Mandatory: relieve/fillet CAD, re-run FEA/TCA, and run rig pitting/wear/endurance test (ISO/TR 14521 or AGMA 6016 software + test).",
    "artifacts": {
        "results_json": "rating_fatigue_results.json",
        "script": "calc_rating_fatigue.py",
        "sn_curves_png": "sn_curves.png",
        "pitting_life_png": "pitting_life.png",
        "report_md": "Durability_Rating_Report.md",
    },
}

OUT_JSON.write_text(json.dumps(summary_out, indent=2, ensure_ascii=False), encoding="utf-8")

# =============================================================================
# PLOTS
# =============================================================================
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})

# ---- sn_curves.png
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.4))

colors = {105.0: "#d62728", 120.0: "#1f77b4", 135.0: "#2ca02c"}
N_grid_hi = np.logspace(6, 10, 200)
for fl in sigma_FL_wheel:
    # finite branch: N from 3e6 down to 3e4; stress = fl*(N/3e6)^(1/9)
    N_fin = np.logspace(4.5, 6.0, 200)
    sig_fin = fl * (N_fin / N_ref_sn) ** (1.0 / m_sn)
    ax1.plot(N_fin, sig_fin, color=colors[fl], lw=2.0, label=f"$\\sigma_{{FL}}$={fl:g} MPa (0.35-0.45Rm)")
    ax1.plot(N_grid_hi, np.full_like(N_grid_hi, fl), color=colors[fl], lw=2.0)
    ax1.plot([N_ref_sn], [fl], "o", color=colors[fl], ms=5)
# markers: wheel stresses (labels placed in free regions, white boxes avoid line overlap)
for key, sig, mk, col, lx, ly in [
    ("rated 0.21 kW", 65.54, "s", "#555555", 2.2e5, 68.5),
    ("rated 0.25 kW", 78.02, "D", "#888888", 2.2e5, 81.0),
    ("2x peak 0.25 kW", 156.04, "P", "#ff7f0e", 3.6e4, 158.5),
    ("2x peak 0.21 kW", 131.07, "*", "#000000", 3.6e4, 133.5),
]:
    ax1.axhline(sig, color=col, ls=":", lw=1.2)
    ax1.text(lx, ly, f"{key}: {sig:.1f} MPa", fontsize=7.5, color=col,
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    if sig > min(sigma_FL_wheel):
        for fl in sigma_FL_wheel:
            if sig > fl:
                N = N_ref_sn * (fl / sig) ** m_sn
                if N >= 3e4:
                    ax1.plot([N], [sig], marker="o", ms=5.5, color=col, mec="k", mew=0.5, zorder=6)
ax1.axvline(N_ref_sn, color="gray", ls="--", lw=1.0)
ax1.text(N_ref_sn * 1.08, 48, "N_ref=3e6", fontsize=7.5, color="gray")
ax1.axvline(20 * cph, color="#9467bd", ls="-.", lw=1.2)
ax1.text(20 * cph * 1.12, 145, "20,000 h\n(1.68e8 cyc)", fontsize=7.5, color="#9467bd")
ax1.set_xscale("log")
ax1.set_xlim(3e4, 1.0e10)
ax1.set_ylim(45, 175)
ax1.set_xlabel("Cycles to failure N (wheel, 140 rpm = 8400 cycles/h)")
ax1.set_ylabel("Root bending stress amplitude (MPa)")
ax1.set_title("(a) Wheel CuSn12 - assumed S-N (m=9, 3e6 ref)")
ax1.legend(fontsize=6.8, loc="upper right", bbox_to_anchor=(0.995, 0.86))
ax1.text(0.985, 0.025, "Rated 65.5/78.0 MPa < 105 MPa -> N = infinite\n2x peak 131.1/156.0 MPa -> finite (see report table)",
         transform=ax1.transAxes, fontsize=7, ha="right", va="bottom",
         bbox=dict(boxstyle="round", fc="white", ec="#cccccc", alpha=0.92))

# worm panel
N_worm = np.logspace(5, 6.0, 200)
for fl, c, ls in [(sigma_FL_worm_nom, "#1f77b4", "-"), (sigma_FL_worm_band[0], "#1f77b4", "--"), (sigma_FL_worm_band[1], "#1f77b4", "--")]:
    sig = fl * (N_worm / N_ref_sn) ** (1.0 / m_sn)
    ax2.plot(N_worm, sig, color=c, ls=ls, lw=1.8, label=("$\\sigma_{FL}$=260 MPa (0.40Rm)" if ls == "-" else None))
ax2.plot([N_ref_sn, N_ref_sn], [sigma_FL_worm_band[0], sigma_FL_worm_band[1]], color="#1f77b4", lw=1.2)
ax2.plot(N_grid_hi, np.full_like(N_grid_hi, sigma_FL_worm_nom), color="#1f77b4", lw=2.0)
ax2.axhspan(sigma_FL_worm_band[0], sigma_FL_worm_band[1], color="#1f77b4", alpha=0.08)
for sig, lab in [(34.15, "0.21 kW rated 34.2"), (40.65, "0.25 kW rated 40.7"), (68.3, "0.21 kW 2x 68.3"), (81.31, "0.25 kW 2x 81.3")]:
    ax2.axhline(sig, color="#666666", ls=":", lw=1.0)
    ax2.text(1.1e5, sig + 5, lab + " MPa", fontsize=7.5, color="#444444")
ax2.axvline(20 * cph, color="#9467bd", ls="-.", lw=1.2)
ax2.text(20 * cph * 1.35, 190, "20,000 h\n(1.68e8 cyc)", fontsize=7.5, color="#9467bd")
ax2.set_xscale("log")
ax2.set_xlim(1e5, 1.0e10)
ax2.set_ylim(0, 320)
ax2.set_xlabel("Cycles to failure N (worm, 8400 cycles/h)")
ax2.set_ylabel("Root bending stress amplitude (MPa)")
ax2.set_title("(b) Worm C45 - assumed S-N (m=9, 3e6 ref)")
ax2.legend(fontsize=7, loc="upper right")
ax2.text(0.985, 0.03, "All worm stresses 34-81 MPa << 228-293 MPa band\n-> N = infinite (PASS)", transform=ax2.transAxes,
         fontsize=7.5, ha="right", va="bottom", bbox=dict(boxstyle="round", fc="white", ec="#cccccc", alpha=0.92))
fig.suptitle("GB-100 simplified cyclic bending S-N rating - CuSn12 wheel / C45 worm (assumed curves, not test data)", fontsize=11)
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(SN_PNG, dpi=160)
plt.close(fig)

# ---- pitting_life.png
fig, ax = plt.subplots(figsize=(11.6, 6.2))
p_colors = {6: "#ff7f0e", 7: "#1f77b4", 8: "#d62728"}
life_grid = np.logspace(-1, 6.2, 500)   # hours
for p in (6, 7, 8):
    sig = sigma_HP_eff * (life_grid * cph / N_REF_CONTACT) ** (-1.0 / p)
    mask = sig >= sigma_HP_eff
    ax.plot(life_grid[mask], sig[mask], color=p_colors[p], lw=2.1,
            label=f"p={p}" + (" (nominal)" if p == 7 else "") + ":  N=N_ref*(sigma_H/sigma_HP,eff)^-p")
ax.axhline(sigma_HP_eff, color="k", ls="--", lw=1.1)
ax.text(1.25, sigma_HP_eff - 25, f"sigma_HP,eff = {sigma_HP_eff:.1f} MPa (no life factor; N_ref=1e8 cyc = 11,905 h)",
        fontsize=7.6, va="top", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.88))
ax.axhline(sigma_HP_20k, color="#2ca02c", ls=":", lw=1.4)
ax.text(1.25, sigma_HP_20k - 23, f"sigma_HP(20,000 h) = {sigma_HP_20k:.1f} MPa (Z_NT={Z_NT_20k:.3f})",
        fontsize=7.6, color="#1a7a1a", va="top", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.88))
ax.axvline(life_target_h, color="#9467bd", ls="-.", lw=1.4)
ax.text(life_target_h * 1.12, 1255, "design target\n20,000 h", fontsize=8, color="#9467bd", va="top")

stress_cases_plot = [
    ("hand nominal", hand["sigma_H_0p21_MPa"], hand["sigma_H_0p25_MPa"], "#1f77b4"),
    ("pitch point", pitch["sigma_H_0p21_MPa"], pitch["sigma_H_0p25_MPa"], "#2ca02c"),
    ("interior phase-mean max", phase_mean["sigma_H_0p21_MPa"], phase_mean["sigma_H_0p25_MPa"], "#ff7f0e"),
    ("interior max (root end)", imax["sigma_H_0p21_MPa"], imax["sigma_H_0p25_MPa"], "#d62728"),
    ("all-points max", amax["sigma_H_0p21_MPa"], amax["sigma_H_0p25_MPa"], "#7f0000"),
]
for name, s21, s25, col in stress_cases_plot:
    ax.axhline(s21, color=col, ls="-", lw=1.0, alpha=0.9)
    ax.axhline(s25, color=col, ls=":", lw=1.0, alpha=0.7)
    ax.text(1.25, s21 + 9, f"{name}  0.21 kW: {s21:.0f} MPa  |  0.25 kW: {s25:.0f} MPa",
            fontsize=7.5, color=col, ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.82))
    for s, mk, fc in ((s21, "o", col), (s25, "o", "white")):
        if s > sigma_HP_eff:
            life_p7 = (N_REF_CONTACT / cph) * (s / sigma_HP_eff) ** (-7)
            ax.plot([life_p7], [s], marker=mk, ms=6.5, mfc=fc, mec=col, mew=1.2, zorder=6)
ax.set_xscale("log")
ax.set_xlim(1.0, 1.3e6)
ax.set_ylim(300, 1300)
ax.set_xlabel("Pitting life (hours at 140 rpm = 8400 wheel cycles/h)")
ax.set_ylabel("Contact stress sigma_H (Hertzian p0, MPa)")
ax.set_title("GB-100 simplified pitting life - ISO/TR 14521-style screening, NOT a certified calculation\n"
             f"sigma_Hlim=425 MPa (assumed); Z_L*Z_v*Z_R*Z_W={Z_NO_LIFE:.3f}; p=6-8; filled markers=0.21 kW, open=0.25 kW",
             fontsize=10)
ax.legend(fontsize=7.6, loc="upper right", framealpha=0.95)
ax.text(0.985, 0.47,
        "Screening only. sigma_HP = sigma_Hlim*Z_NT*Z_L*Z_v*Z_R*Z_W.\n"
        "Peak stresses 1.0-1.2 GPa are outside ideal line-contact validity -> life 3-75 h; relief + fillet mandatory.",
        transform=ax.transAxes, fontsize=7.4, ha="right", va="center",
        bbox=dict(boxstyle="round", fc="white", ec="#cccccc", alpha=0.94))
fig.tight_layout()
fig.savefig(PIT_PNG, dpi=160)
plt.close(fig)

# console summary for the report writer
print("=== GB-100 durability rating summary ===")
print(f"vs={vs:.4f} m/s, cph={cph:.0f}, stress_scale_25={stress_scale_25:.6f}, Fn25={Fn25:.1f} N")
print(f"nu_op={nu_op:.2f} mm2/s, Z_L={Z_L:.4f}, Z_v={Z_v:.4f}, Z_R={Z_R:.4f}, ZW={Z_W}")
print(f"Z_no_life={Z_NO_LIFE:.4f}, sigma_HP_eff={sigma_HP_eff:.2f} MPa, ZNT20k={Z_NT_20k:.4f}, sigma_HP20k={sigma_HP_20k:.2f} MPa, ZNT50k={Z_NT_50k:.4f}, sigma_HP50k={sigma_HP_50k:.2f} MPa")
print(f"sigma_HP20k sens 350-500: {sigma_HP_20k_low:.1f}-{sigma_HP_20k_high:.1f} MPa")
print("Contact cases:")
for r in contact_cases:
    print(f"  {r['key']:18s} s21={r['sigma_H_0p21_MPa']:7.1f} SH21={r['0p21_S_H_20k']:.3f} life21 p7={r['0p21_life_hours_p7']} range={r['0p21_life_hours_p6_p8_range']} | s25={r['sigma_H_0p25_MPa']:7.1f} SH25={r['0p25_S_H_20k']:.3f} life25 p7={r['0p25_life_hours_p7']} range={r['0p25_life_hours_p6_p8_range']}")
print(f"A_nom={A_nom:.2f} mm2, s_mm_h={s_mm_h:.4e}, A_hertz={A_hertz_strip}")
for tag in ("0p21kW", "0p25kW"):
    for wr in wear["results"][tag]:
        print(f"Wear {tag} K={wr['K']:.0e}: Vdot={wr['volume_rate_mm3_per_h']:.3f} mm3/h, depth={wr['depth_rate_mm_per_h']:.4f} mm/h, {wr['depth_per_1000h_mm']:.1f} mm/1000h, t0.2={wr['time_to_0.2mm_hours']:.3f} h")
print("K_allow:", K_allow, "V_allow_mm3_h=", V_allow_h)
print("Backlash:", backlash)
print("Wheel S-N:")
for r in wheel_rows:
    print(" ", r["key"], r["stress_MPa"], {k: (None if v["infinite"] else (round(v["N_cycles"]), round(v["hours"], 1))) for k, v in r["life"].items()})
print("Worm:", [(r["key"], r["stress_MPa"], r["infinite_over_band_227.5_292.5"]) for r in worm_rows])
print("Miner:")
for r in miner:
    print(" ", r["key"], {k: (None if v["infinite"] else round(v["life_hours"], 1)) for k, v in r["by_sigmaFL"].items()})
print("allowable peak stress 20k:", allowable_peak_stress_20k)
print("required sigmaFL:", required_sigmaFL_for_peak_20k, required_sigmaFL_for_peak_20k_0p25, "ratios:", required_sigmaFL_for_peak_20k / 300, required_sigmaFL_for_peak_20k_0p25 / 300)
print("filleted peaks:", fillet_peak_0p21, fillet_peak_0p25)
print("prompt cycle equiv hours:", prompt_equiv_h, "Z_NT prompt range:", z_nt_prompt_range)
print("wrote", OUT_JSON.name, SN_PNG.name, PIT_PNG.name)
