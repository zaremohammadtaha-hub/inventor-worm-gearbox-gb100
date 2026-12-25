# -*- coding: utf-8 -*-
"""calc_gearbox.py - hand calculations, Rev C2 (conjugate worm-wheel flank rebuilt + re-FEA):
torque/power, gear forces, tooth & shaft/key/bearing checks, thermal, FEA-based declared rating.
Writes 06_Analysis/gearbox_calc.json.
Run: python output/gearbox/scripts/calc_gearbox.py
"""
import os, sys, math, json

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
OUT = os.path.join(GB, "06_Analysis")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
import ext_gear_lib as X

R = {}
m = X.M_X; q = X.Q; z1 = X.Z1; z2 = X.Z2
d1 = X.D1; d2 = X.D2; a = X.A; i_ratio = X.RATIO
gamma = math.atan(z1 / q)
R["gear"] = {"type": "2-start LH cylindrical worm gear set (ZA worm) - Rev C2 conjugate wheel", "m_x": m, "q": q, "z1": z1, "z2": z2,
             "d1_mm": d1, "d2_mm": d2, "a_mm": a, "ratio": i_ratio, "lead_angle_deg": round(math.degrees(gamma), 3),
             "lead_mm": X.LEAD, "da1": X.DA1, "df1": X.DF1, "da2_used_radius": X.RA2, "df2_used_radius": X.RF2,
             "face_b2": X.B2, "backlash_mm": X.BACKLASH, "hand": "LH pair",
             "tooth_form": "Rev C2: conjugate wheel flank = TCA envelope of the ZA worm ridge flank (11-section loft, 20x pattern) thinned 0.285 mm/flank (0.57 mm total backlash), radial extension to root r=17.65, radial tip trim r=21.2, sharp unfilleted root corner; wheel volume 12.714 cm3, mass 0.1119 kg"}

# ---------------- reference FEA load case (0.25 kW) & declared continuous rating
P_ref = 0.25; n1 = 1400.0; eta = 0.80
T1_ref = 9550.0 * P_ref / n1
T2_ref = T1_ref * i_ratio * eta
# FEA results (Rev C2 conjugate wheel, finest mesh M1; 06_Analysis/Stress/wheel_results.json + work/conj_wheel_fea_summary.json)
FEA = {"wheel_root_rated_MPa": 104.62, "wheel_root_peak_MPa": 209.24, "wheel_p95_rated_MPa": 31.49,
       "wheel_p99_rated_MPa": 54.01, "wheel_disp_rated_um": 3.736,
       "wheel_FEA_case": "Rev C2 CONJUGATE wheel (08_Worm_Wheel.ipt), 20 teeth, sharp unfilleted root; mesh M1 328,670 tets / 205,014 DOF; M0->M1 root +31.6 % (mesh-sensitive corner), p95 +2.85 %, disp +3.5 %",
       "worm_root_rated_MPa": 40.65, "worm_max_rated_MPa": 47.47, "worm_root_peak_MPa": 81.31, "worm_p95_rated_MPa": 13.70, "worm_disp_rated_um": 0.75,
       "Rp_wheel": 170.0, "Rp_worm": 430.0}
FEA["wheel_SF_rated"] = round(FEA["Rp_wheel"] / FEA["wheel_root_rated_MPa"], 3)
FEA["wheel_SF_peak"] = round(FEA["Rp_wheel"] / FEA["wheel_root_peak_MPa"], 3)
FEA["worm_SF_rated"] = round(FEA["Rp_worm"] / FEA["worm_root_rated_MPa"], 2)
FEA["worm_SF_peak"] = round(FEA["Rp_worm"] / FEA["worm_root_peak_MPa"], 2)
R["fea_reference_0p25kW"] = FEA
# historical case: Rev B2/C straight-flank simplified wheel (superseded by the conjugate wheel)
R["fea_reference_0p25kW_straight_wheel_superseded"] = {"wheel_root_rated_MPa": 78.02, "wheel_root_peak_MPa": 156.04,
    "wheel_p95_rated_MPa": 34.06, "wheel_disp_rated_um": 3.576, "wheel_SF_rated": 2.179, "wheel_SF_peak": 1.089,
    "note": "simplified straight-flank wheel (old 08_Worm_Wheel.ipt, not conjugate); allowed 0.21 kW but does not represent the true conjugate tooth load"}

# Declared continuous rating for the AS-BUILT Rev C2 conjugate wheel (sharp unfilleted root):
# governed by the 2x peak criterion SF >= 1.25 on the wheel root FEA.
T2_max_peak = T2_ref * (FEA["Rp_wheel"] / 1.25) / (2.0 * FEA["wheel_root_rated_MPa"])
T2_max_rated = T2_ref * (FEA["Rp_wheel"] / 2.0) / FEA["wheel_root_rated_MPa"]
P_max_peak = T2_max_peak * (i_ratio * eta) / 9550.0 / (n1 / 1000.0) * 0.0 + T2_max_peak * n1 / (9550.0 * i_ratio * eta) * 1.0
# (T2 = 9550 * P * eta / n2 with n2 = n1/i -> P = T2 * n1 / (9550 * i * eta))
P_max_peak = T2_max_peak * n1 / (9550.0 * i_ratio * eta)
P_max_rated = T2_max_rated * n1 / (9550.0 * i_ratio * eta)
P_decl_kW = 0.16
T1_decl = 9550.0 * P_decl_kW / n1
T2_decl = T1_decl * i_ratio * eta
scale = P_decl_kW / P_ref
R["declared_rating"] = {"P_in_kW": P_decl_kW, "T_in_Nm": round(T1_decl, 3), "T_out_Nm": round(T2_decl, 2), "n_out_rpm": n1 / i_ratio,
                        "T2_max_by_peak_criterion": round(T2_max_peak, 2), "T2_max_by_rated_criterion": round(T2_max_rated, 2),
                        "P_max_by_peak_criterion_kW": round(P_max_peak, 4), "P_max_by_rated_criterion_kW": round(P_max_rated, 4),
                        "wheel_root_rated_MPa": round(FEA["wheel_root_rated_MPa"] * scale, 2),
                        "wheel_root_peak2x_MPa": round(2 * FEA["wheel_root_rated_MPa"] * scale, 2),
                        "wheel_SF_rated": round(FEA["Rp_wheel"] / (FEA["wheel_root_rated_MPa"] * scale), 2),
                        "wheel_SF_peak2x": round(FEA["Rp_wheel"] / (2 * FEA["wheel_root_rated_MPa"] * scale), 2),
                        "worm_root_rated_MPa": round(FEA["worm_root_rated_MPa"] * scale, 2),
                        "worm_root_peak2x_MPa": round(2 * FEA["worm_root_rated_MPa"] * scale, 2),
                        "worm_SF_rated": round(FEA["Rp_worm"] / (FEA["worm_root_rated_MPa"] * scale), 1),
                        "worm_SF_peak2x": round(FEA["Rp_worm"] / (2 * FEA["worm_root_rated_MPa"] * scale), 1),
                        "wheel_disp_rated_um": round(FEA["wheel_disp_rated_um"] * scale, 2),
                        "consistent_percent_of_governing_capacity": round(100.0 * P_decl_kW / P_max_peak, 1),
                        "note": "Rev C2 declared continuous rating for the conjugate sharp-root wheel = 0.16 kW exactly (T_in 1.091 N.m, T_out 8.73 N.m, 140 rpm); governing limit = 2x peak criterion T2 <= 8.87 N.m (P_in <= 0.1625 kW); rated-only limit P_in <= 0.203 kW. The 0.21 kW of the old straight-flank wheel is NOT supported by the conjugate-wheel FEA (wheel root at 0.21 kW = 87.9 MPa -> SF 1.93 rated, 0.97 at 2x peak); add a root fillet R0.4-0.6 (expected 20-35 % peak reduction) and re-FEA to recover >= 0.21 kW."}

P_decl = P_decl_kW
T1_Nmm = (T2_decl / (i_ratio * eta)) * 1000.0; T2_Nmm = T2_decl * 1000.0
R["duty_declared"] = {"P_in_kW": round(P_decl, 3), "n_in_rpm": n1, "eta": eta, "T_in_Nm": round(T2_decl / (i_ratio * eta), 3),
                      "n_out_rpm": n1 / i_ratio, "T_out_Nm": round(T2_decl, 2), "peak_factor": 2.0}

# ---------------- forces at declared rating
Ft2 = 2.0 * T2_Nmm / d2
Fr2 = Ft2 * math.tan(math.radians(20.0))
Fa2 = 2.0 * T1_Nmm / d1
R["forces_declared_N"] = {"Ft_wheel": round(Ft2, 1), "Fr": round(Fr2, 1), "Fa_wheel=Ft_worm": round(Fa2, 1)}
# ---------------- efficiency (mesh, mu=0.05) & thermal
mu = 0.05
phi = math.atan(mu)
eta_mesh = math.tan(gamma) / math.tan(gamma + phi)
R["efficiency"] = {"mu_assumed": mu, "eta_mesh_formula": round(eta_mesh, 3), "eta_total_assumed": eta,
                   "note": "see Lubrication_Thermal_Film_Report.md: mu=0.05 gives eta_mesh 0.763 / eta_total ~0.751; eta 0.80 requires mu~0.037"}
A_housing = 0.131; h_conv = 12.0
P_loss = P_decl_kW * 1000.0 * (1.0 - eta)
dT = P_loss / (h_conv * A_housing)
R["thermal_declared"] = {"P_loss_W": round(P_loss, 1), "dT_K": round(dT, 1), "T_oil_C_at_25C": round(25 + dT, 1), "limit_C": 90,
                         "watch_note": "with mu=0.05 friction integral (Lubrication_Thermal_Film_Report) loss is ~55 W at 0.21 kW -> ~42 W at 0.16 kW -> sump ~52 degC; still < 90 degC"}
R["thermal_reference_0p25kW"] = {"P_loss_W": 50.0, "dT_K": 31.8, "T_oil_C_at_25C": 56.8}

# ---------------- wheel tooth hand bending at declared rating (old straight-flank approximation; kept for reference)
b_w = X.B2
h_tooth = X.RA2 - X.RF2
sp = math.pi * m / 2.0 - X.BACKLASH / 2.0
s_root = sp + 2.0 * (d2 / 2.0 - X.RF2) * math.tan(math.radians(20.0))
M_w = Ft2 * h_tooth
sig_w_b = 6.0 * M_w / (b_w * s_root ** 2)
sig_w_c = Fr2 / (b_w * s_root)
sig_w = sig_w_b + sig_w_c
R["wheel_tooth_hand_declared"] = {"b_mm": b_w, "h_mm": round(h_tooth, 3), "s_root_mm": round(s_root, 3),
                                  "M_Nmm": round(M_w, 1), "sigma_bending_MPa": round(sig_w_b, 2),
                                  "sigma_compression_MPa": round(sig_w_c, 2), "sigma_total_MPa": round(sig_w, 2),
                                  "SF_vs_Rp02": round(170.0 / sig_w, 2),
                                  "note": "Lewis cantilever on the old straight-flank root thickness; the conjugate tooth root is thinner (5.03 deg half-angle vs 5.84 deg) - FEA governs"}

# ---------------- Hertz contact at declared rating (simplified line contact, 10 mm line)
E1, nu1 = 210000.0, 0.30; E2, nu2 = 110000.0, 0.33
Estar = 1.0 / ((1 - nu1 ** 2) / E1 + (1 - nu2 ** 2) / E2)
Rcurv = 1.0 / (1.0 / (d1 / 2.0) + 1.0 / (d2 / 2.0))
Fn = Ft2 / math.cos(math.radians(20.0))
sig_H = math.sqrt((Fn / 10.0) * Estar / (math.pi * Rcurv))
R["hertz_contact_declared"] = {"E_star_MPa": round(Estar, 0), "R_eq_mm": round(Rcurv, 2), "Fn_N": round(Fn, 1),
                               "contact_len_assumed_mm": 10.0, "sigma_H_MPa": round(sig_H, 1),
                               "TCA_pitch_MPa": round(354.2 * math.sqrt(P_decl_kW / 0.21), 1),
                               "TCA_interior_mean_phase_max_MPa": round(531.6 * math.sqrt(P_decl_kW / 0.21), 1),
                               "TCA_interior_max_MPa": round(1022.6 * math.sqrt(P_decl_kW / 0.21), 1),
                               "note": "simplified + TCA (see TCA_Report, Durability_Rating_Report, Lubrication_Thermal_Film_Report): boundary lubrication lambda~0.2; surface durability WATCH/NOT VERIFIED BY TEST"}
# ---------------- shafts & key
tau_in_neck = 16.0 * T1_Nmm / (math.pi * 18.0 ** 3)
tau_out_neck = 16.0 * T2_Nmm / (math.pi * 26.0 ** 3)
tau_key = 2.0 * T2_Nmm / (26.0 * 8.0 * 16.0)
sigma_key_brg = 2.0 * T2_Nmm / (26.0 * 3.5 * 16.0)
R["shafts_key_declared"] = {"tau_input_neck_D18_MPa": round(tau_in_neck, 2), "tau_output_neck_D26_MPa": round(tau_out_neck, 2),
                            "key_shear_MPa": round(tau_key, 2), "key_bearing_MPa": round(sigma_key_brg, 2),
                            "FOS_key_shear": round(0.58 * 300 / tau_key, 1)}

# ---------------- bearings L10h at declared rating
def l10h(C_kN, P_N, n_rpm):
    return (10.0 ** 6 / (60.0 * n_rpm)) * (C_kN / (P_N / 1000.0)) ** 3
Fr_in_each = math.sqrt((Fa2) ** 2 + (Fr2) ** 2) / 2.0
P_6208 = 0.56 * Fr_in_each + 1.5 * Fa2
L10_6208 = l10h(32.5, P_6208, n1)
Fr_out_each = math.sqrt(Ft2 ** 2 + Fr2 ** 2) / 2.0
P_6209 = 0.56 * Fr_out_each + 1.5 * Fa2
L10_6209 = l10h(35.1, P_6209, n1 / i_ratio)
R["bearings_declared"] = {"6208_C_kN": 32.5, "Fr_each_N": round(Fr_in_each, 1), "P_eq_N": round(P_6208, 1), "L10h_input": round(L10_6208, 0),
                          "6209_C_kN": 35.1, "Fr_each_out_N": round(Fr_out_each, 1), "P_eq_out_N": round(P_6209, 1), "L10h_output": round(L10_6209, 0)}
# ---------------- cover bolts guidance
As = 36.6
R["cover_bolts"] = {"M8_8_8_As_mm2": As, "F_preload_N": round(0.65 * 600 * As, 0), "T_tight_Nm_K020": round(0.20 * 8 * 0.65 * 600 * As / 1000.0, 1),
                    "note": "ASSUMED guidance; confirm vs company standard; Al tap engagement 14 mm"}
# ---------------- companion analysis references (Rev C2)
R["companion_analyses"] = {
    "TCA": "06_Analysis/TCA/TCA_Report.md + tca_results.json (conjugate envelope flank, contact ratio 1.58, Hertz, CAD rebuilt Rev C2)",
    "durability_rating": "06_Analysis/Durability_Rating_Report.md (ISO/TR 14521-style contact, wear, bending fatigue)",
    "lubrication_film_flash": "06_Analysis/Lubrication_Thermal_Film_Report.md (EHL lambda, flash temperature, efficiency)",
    "virtual_tests": "06_Analysis/Virtual_Test_Report.md (thermal transient, seals, bearings, breather, oil life, test protocol)",
}

with open(os.path.join(OUT, "gearbox_calc.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, indent=1, ensure_ascii=False)
print(json.dumps({k: R[k] for k in ("fea_reference_0p25kW", "declared_rating", "forces_declared_N", "wheel_tooth_hand_declared", "hertz_contact_declared", "thermal_declared")}, indent=1, ensure_ascii=False))
