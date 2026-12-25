# Rev C2 note: this script computes the thermal/seal/bearing/breather model on the CONSERVATIVE 42 W / 84 W loss basis
# (withdrawn 0.21 kW rating). The declared Rev C2 rating is 0.16 kW (32 W loss -> steady 45.4 degC; 2x 64 W -> 65.7 degC).
# The test protocol in Virtual_Test_Report.md §7 is rebased to 0.16 kW and the Rev C2 conjugate wheel stresses.
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
calc_virtual_tests.py - GB-100 worm gearbox (Rev C): offline analytical / virtual
validation. No Inventor, no hardware. Writes virtual_tests_results.json and
virtual_thermal.png / virtual_sensitivity.png next to this script (06_Analysis/).

Sources of input constants:
  06_Analysis/gearbox_calc.json, 06_Analysis/Lubrication_Report.md,
  06_Analysis/Stress_Report.md, work/custom_materials.json, 07_Docs/BOM.csv.
Run: python calc_virtual_tests.py
"""
import json, math, os, datetime
import numpy as np
from scipy.linalg import expm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
J = {}  # result container

# ============================================================ inputs
P_IN_W = 210.0            # rated input power, W (0.21 kW)
N_IN = 1400.0             # rpm
N_OUT = 140.0             # rpm
RATIO = 10.0
ETA = 0.80                # assumed total efficiency
P_LOSS = 42.0             # W, rated (P_in*(1-eta))
PEAK = 2.0
P_LOSS_PEAK = P_LOSS * PEAK   # 84 W
T_AMB = 25.0
T_LIMIT = 90.0
T_WARN = 80.0
V_STEADY = (25.0, 40.0, 55.0)
H = 12.0                  # W/m2K assumed
A_H = 0.131               # m2 external area
HA = H * A_H
P_RUNIN = 8.0             # W assumed no-load run-in loss (bearings+seals+churning)
T_RUNIN = 30.0 * 60.0

# heat capacity data (kg, J/kgK)
C_AL, C_ST, C_BR, C_NBR, C_OIL = 900.0, 460.0, 380.0, 1500.0, 2000.0
SEAL_MASS = 2 * 0.0103 + 2 * 0.0120
MASS_ITEMS = [
    ("Housing GB-101 AlSi7Mg0.3-T6", 3.2921, C_AL),
    ("Top cover GB-102 AlSi7Mg0.3-T6", 0.5096, C_AL),
    ("Input shaft (worm) GB-105A C45", 1.3294, C_ST),
    ("Output shaft GB-105B C45", 1.6676, C_ST),
    ("Bearings 2x6208 + 2x6209 (100Cr6)", 2 * (0.4844 + 0.5566), C_ST),
    ("Retainers 2xGB-103A + 2xGB-103B (Rev C)", 2 * 0.3108 + 2 * 0.3271, C_ST),
    ("Fasteners M8x25/M5 + washers", 4 * 0.0171 + 4 * 0.0018 + 8 * 0.0038 + 8 * 0.0044, C_ST),
    ("Key GB-114 C45", 0.0070, C_ST),
    ("Plugs GB-111 + GB-112", 0.0318 + 0.0231, C_ST),
    ("Worm wheel GB-113 CuSn12-C", 0.1041, C_BR),
    ("Oil seals 2xGB-115 + 2xGB-116 NBR", SEAL_MASS, C_NBR),
    ("Gasket GB-104 NBR", 0.0016, C_NBR),
    ("Oil ISO VG 220 (0.40 L x 0.86 kg/L)", 0.40 * 0.86, C_OIL),
]
C_TOTAL = sum(m * c for _, m, c in MASS_ITEMS)
M_DRY = sum(m for n, m, c in MASS_ITEMS if not n.startswith("Oil"))
M_OIL = 0.40 * 0.86
C_DRY = C_TOTAL - M_OIL * C_OIL
TAU = C_TOTAL / HA

# ============================================================ (a) thermal
def temp_step(t, P, tau=TAU, ha=HA, Tamb=T_AMB, C=C_TOTAL):
    """T(t) for a step from Tamb with constant loss P."""
    return Tamb + (P / ha) * (1.0 - math.exp(-t / tau))

def t_frac(f, tau=TAU):
    return -tau * math.log(1.0 - f)

def t_reach(Ttar, T0, Teq, tau=TAU):
    """time to reach Ttar from T0 towards Teq; None if never, 0 if already there."""
    if T0 >= Ttar:
        return 0.0
    if Teq <= Ttar:
        return None
    return -tau * math.log((Teq - Ttar) / (Teq - T0))

def simulate(segments, Tamb=T_AMB, tau=TAU, ha=HA, C=C_TOTAL):
    """segments: list of (name, duration_s, P_W). Returns table with end-of-step T."""
    T = Tamb
    t = 0.0
    rows = []
    for name, dur, P in segments:
        Teq = Tamb + P / ha
        Tend = Teq + (T - Teq) * math.exp(-dur / tau)
        t += dur
        rows.append({"step": name, "t_start_min": round((t - dur) / 60.0, 1),
                     "t_end_min": round(t / 60.0, 1), "P_loss_W": P,
                     "T_end_C": round(Tend, 2)})
        T = Tend
    return rows

J["inputs_thermal"] = {"P_in_W": P_IN_W, "n_in_rpm": N_IN, "n_out_rpm": N_OUT,
                       "eta_assumed": ETA, "P_loss_rated_W": P_LOSS,
                       "P_loss_2x_W": P_LOSS_PEAK, "h_W_m2K": H, "A_housing_m2": A_H,
                       "hA_W_K": HA, "T_ambient_design_C": T_AMB,
                       "T_limit_C": T_LIMIT, "T_warn_C": T_WARN,
                       "P_runin_assumed_W": P_RUNIN, "runin_duration_min": 30.0}
J["heat_capacity"] = {
    "items": [{"item": n, "mass_kg": round(m, 4), "c_J_kgK": c,
               "C_J_K": round(m * c, 1)} for n, m, c in MASS_ITEMS],
    "mass_dry_kg": round(M_DRY, 4), "mass_oil_kg": round(M_OIL, 4),
    "mass_total_kg": round(M_DRY + M_OIL, 4),
    "C_dry_J_K": round(C_DRY, 1), "C_oil_J_K": round(M_OIL * C_OIL, 1),
    "C_total_J_K": round(C_TOTAL, 1),
    "tau_s": round(TAU, 1), "tau_min": round(TAU / 60.0, 2), "tau_h": round(TAU / 3600.0, 3)}

th = {}
th["tau_min"] = round(TAU / 60.0, 2)
th["t50_from_cold_min"] = round(t_frac(0.5) / 60.0, 2)
th["t80_from_cold_min"] = round(t_frac(0.8) / 60.0, 2)
th["t95_from_cold_min"] = round(t_frac(0.95) / 60.0, 2)
th["t99_from_cold_min"] = round(t_frac(0.99) / 60.0, 2)
# run-in 30 min at 8 W then step to 42 W
T_runin_end = temp_step(T_RUNIN, P_RUNIN)
th["runin_30min_end_C"] = round(T_runin_end, 2)
th["runin_30min_rise_K"] = round(T_runin_end - T_AMB, 2)
Teq42 = T_AMB + P_LOSS / HA
f50 = 0.5 * (P_LOSS / HA)
f80 = 0.8 * (P_LOSS / HA)
th["t50_after_runin_to_rated_min"] = round(-TAU * math.log(1 - (f50 - (T_runin_end - T_AMB)) / (P_LOSS / HA - (T_runin_end - T_AMB))) / 60.0, 2)
th["t80_after_runin_to_rated_min"] = round(-TAU * math.log(1 - (f80 - (T_runin_end - T_AMB)) / (P_LOSS / HA - (T_runin_end - T_AMB))) / 60.0, 2)
# cold start at 42 W checkpoints
th["cold42_T_60min_C"] = round(temp_step(3600, P_LOSS), 2)
th["cold42_T_120min_C"] = round(temp_step(7200, P_LOSS), 2)
th["cold42_T_180min_C"] = round(temp_step(10800, P_LOSS), 2)
# 84 W cold at 25 C: steady below 80/90 -> never
Tss84_25 = T_AMB + P_LOSS_PEAK / HA
th["cold84_25C_steady_C"] = round(Tss84_25, 2)
th["cold84_25C_t_to_60_70_75_C_min"] = {
    str(T): (None if t_reach(T, T_AMB, Tss84_25) is None else round(t_reach(T, T_AMB, Tss84_25) / 60.0, 1))
    for T in (60.0, 70.0, 75.0)}
th["cold84_25C_t_to_80C"] = "never (steady 78.44 < 80)"
th["cold84_25C_t_to_90C"] = "never (steady 78.44 < 90)"
th["cold84_25C_T_30min_C"] = round(temp_step(1800, P_LOSS_PEAK), 2)
th["cold84_25C_T_60min_C"] = round(temp_step(3600, P_LOSS_PEAK), 2)
th["cold84_25C_T_120min_C"] = round(temp_step(7200, P_LOSS_PEAK), 2)
# steady table
ss = []
for P in (P_LOSS, P_LOSS_PEAK):
    for Ta in V_STEADY:
        Tss = Ta + P / HA
        ss.append({"P_loss_W": P, "T_amb_C": Ta, "dT_K": round(P / HA, 2),
                   "T_steady_C": round(Tss, 2), "below_90": Tss <= T_LIMIT,
                   "below_80": Tss <= T_WARN})
th["steady_table"] = ss
th["max_ambient_42W_C"] = round(T_LIMIT - P_LOSS / HA, 2)
th["max_ambient_84W_C"] = round(T_LIMIT - P_LOSS_PEAK / HA, 2)
th["ambient_for_80C_42W_C"] = round(T_WARN - P_LOSS / HA, 2)
# times to 80/90 from ambient and from rated steady
lim = []
for Ta in V_STEADY:
    for P in (P_LOSS, P_LOSS_PEAK):
        Tss = Ta + P / HA
        row = {"T_amb_C": Ta, "P_loss_W": P, "T_steady_C": round(Tss, 2)}
        for name, Ttar in (("80C", T_WARN), ("90C", T_LIMIT)):
            t = t_reach(Ttar, Ta, Tss)
            row["t_to_" + name + "_from_amb_min"] = None if t is None else round(t / 60.0, 1)
        # from rated steady (only meaningful if P is 84 W)
        T42 = Ta + P_LOSS / HA
        for name, Ttar in (("80C", T_WARN), ("90C", T_LIMIT)):
            t = t_reach(Ttar, T42, Tss)
            row["t_to_" + name + "_from_rated_steady_min"] = None if t is None else round(t / 60.0, 1)
        lim.append(row)
th["time_to_limits"] = lim
# 2x excursions from rated steady at 25 C
T42_25 = T_AMB + P_LOSS / HA
th["peak_excursion_from_rated_steady_25C"] = {
    ("%d_min" % m): round(Tss84_25 + (T42_25 - Tss84_25) * math.exp(-m * 60.0 / TAU), 2)
    for m in (5, 10, 30, 60)}
# h sensitivity +-30 %
sens = []
for f in (0.7, 1.0, 1.3):
    hh = H * f
    ha = hh * A_H
    tau = C_TOTAL / ha
    row = {"h_W_m2K": round(hh, 2), "hA_W_K": round(ha, 4), "tau_min": round(tau / 60.0, 2),
           "t50_min": round(t_frac(0.5, tau) / 60.0, 2),
           "t80_min": round(t_frac(0.8, tau) / 60.0, 2),
           "Tss_42W_25C": round(25 + P_LOSS / ha, 2),
           "Tss_42W_40C": round(40 + P_LOSS / ha, 2),
           "Tss_42W_55C": round(55 + P_LOSS / ha, 2),
           "Tss_84W_25C": round(25 + P_LOSS_PEAK / ha, 2),
           "Tss_84W_40C": round(40 + P_LOSS_PEAK / ha, 2),
           "Tss_84W_55C": round(55 + P_LOSS_PEAK / ha, 2),
           "max_amb_42W_C": round(T_LIMIT - P_LOSS / ha, 2),
           "max_amb_84W_C": round(T_LIMIT - P_LOSS_PEAK / ha, 2),
           "T_runin30min_8W_25C": round(25 + P_RUNIN / ha * (1 - math.exp(-T_RUNIN / tau)), 2)}
    sens.append(row)
th["h_sensitivity"] = sens
th["h_break_even_84W_25C_W_m2K"] = round(P_LOSS_PEAK / (T_LIMIT - 25.0) / A_H, 2)
th["h_break_even_42W_55C_W_m2K"] = round(P_LOSS / (T_LIMIT - 55.0) / A_H, 2)
# 2-node check: oil node vs metal node, G_om assumed
C_O = M_OIL * C_OIL
C_M = C_TOTAL - C_O
two = []
for G in (5.0, 10.0, 20.0):
    K = np.array([[G, -G], [-G, G + HA]])
    Cmat = np.diag([C_O, C_M])
    A = -np.linalg.inv(Cmat) @ K
    ev = np.linalg.eigvals(A)
    lam_s = min(abs(ev.real))
    row = {"G_om_W_K": G, "tau_slow_min": round(1.0 / lam_s / 60.0, 1),
           "tau_fast_s": round(1.0 / max(abs(ev.real)), 1),
           "T_oil_ss_42W_25C": round(np.linalg.solve(K, [P_LOSS, HA * 25.0])[0], 2),
           "T_metal_ss_42W_25C": round(np.linalg.solve(K, [P_LOSS, HA * 25.0])[1], 2),
           "T_oil_ss_84W_25C": round(np.linalg.solve(K, [P_LOSS_PEAK, HA * 25.0])[0], 2),
           "T_oil_ss_42W_55C": round(np.linalg.solve(K, [P_LOSS, HA * 55.0])[0], 2)}
    # cold-start 42 W, T_oil at 60 and 180 min
    Tss = np.linalg.solve(K, [P_LOSS, HA * 25.0])
    for tm in (60.0, 180.0):
        Tt = Tss + expm(A * tm * 60.0) @ (np.array([25.0, 25.0]) - Tss)
        row["T_oil_cold42_%dmin" % int(tm)] = round(Tt[0], 2)
    two.append(row)
th["two_node"] = {"C_oil_J_K": C_O, "C_metal_J_K": round(C_M, 1),
                  "note": "G_om assumed; 1-node is primary basis", "cases": two}
# protocol schedule prediction with part-load loss model
LOSS0 = P_RUNIN
LOSS_LOAD = P_LOSS - P_RUNIN
sched = [("No-load run-in (0%)", 1800, LOSS0),
         ("25% load", 900, LOSS0 + 0.25 * LOSS_LOAD),
         ("50% load", 900, LOSS0 + 0.50 * LOSS_LOAD),
         ("75% load", 1800, LOSS0 + 0.75 * LOSS_LOAD),
         ("100% load, 60 min", 3600, P_LOSS),
         ("100% load, +120 min (extended)", 7200, P_LOSS)]
th["protocol_schedule_prediction"] = simulate(sched)
# 8 W / 15 W / 25 W no-load 30 min rise
th["runin_rise_K_vs_Ploss"] = {"8W": round(8 / HA * (1 - math.exp(-T_RUNIN / TAU)), 2),
                               "15W": round(15 / HA * (1 - math.exp(-T_RUNIN / TAU)), 2),
                               "25W": round(25 / HA * (1 - math.exp(-T_RUNIN / TAU)), 2)}
J["thermal"] = th

# efficiency / loss budget consistency
omega_in = 2 * math.pi * N_IN / 60.0
omega_out = 2 * math.pi * N_OUT / 60.0
mu_b = 0.0012
P_bear = 2 * mu_b * 246.3 * 0.030 * omega_in + 2 * mu_b * 349.8 * 0.0325 * omega_out
gamma = math.radians(9.462)
mu_hand = 0.05
eta_mesh_hand = math.tan(gamma) / math.tan(gamma + math.atan(mu_hand))
P_mesh_hand = P_IN_W * (1 - eta_mesh_hand)
def mu_from_etamesh(eta_m):
    return math.tan(math.atan(math.tan(gamma) / eta_m) - gamma)
aux_lo, aux_nom, aux_hi = 3.2, 10.0, 22.4
lb = {"bearing_power_W": round(P_bear, 2),
      "eta_mesh_hand_mu0p05": round(eta_mesh_hand, 4),
      "P_loss_mesh_only_at_mu0p05_W": round(P_mesh_hand, 1),
      "aux_loss_range_W": [aux_lo, aux_nom, aux_hi]}
for tag, aux in (("low", aux_lo), ("nominal", aux_nom), ("high", aux_hi)):
    mesh = P_LOSS - aux
    eta_m = 1.0 - mesh / P_IN_W
    lb["mu_eff_" + tag] = round(mu_from_etamesh(eta_m), 4)
    lb["eta_total_if_mu0p05_" + tag] = round(1.0 - (P_mesh_hand + aux) / P_IN_W, 3)
    lb["Tss_25C_if_mu0p05_" + tag] = round(25 + (P_mesh_hand + aux) / HA, 1)
    lb["Tss_40C_if_mu0p05_" + tag] = round(40 + (P_mesh_hand + aux) / HA, 1)
    lb["Tss_55C_if_mu0p05_" + tag] = round(55 + (P_mesh_hand + aux) / HA, 1)
lb["min_eta_for_55C_ambient"] = round(1.0 - (T_LIMIT - 55.0) * HA / P_IN_W, 3)
J["loss_budget"] = lb

# ============================================================ (b) seals
D_IN, D_OUT = 0.036, 0.040
LIP_IN, LIP_OUT = 0.0362, 0.0402
W_IN, W_OUT = 0.007, 0.008
OD_IN, OD_OUT = 0.052, 0.055
SEAT_L = 0.006
Z_AX_IN, Z_AX_OUT, Z_OIL = 100.0, 68.0, 68.0
RHO = 860.0
G = 9.81
v_in = math.pi * D_IN * N_IN / 60.0
v_out = math.pi * D_OUT * N_OUT / 60.0
p_contact_in = 10.0 / (math.pi * D_IN * W_IN)
p_contact_out = 10.0 / (math.pi * D_OUT * W_OUT)
OD_OUT_MM = 55.0
D_OUT_MM = 40.0
head_bottom_m = (Z_OIL - (Z_AX_OUT - OD_OUT_MM / 2.0)) / 1000.0   # 0.0275 m
p_bottom = RHO * G * head_bottom_m
p_lip_centre = RHO * G * ((Z_OIL - (Z_AX_OUT - D_OUT_MM / 2.0)) / 1000.0)
def q_lip(mu, F, v):
    return mu * F * v
seal_heat = {}
for tag, v, d, w in (("input_per_seal", v_in, D_IN, W_IN), ("output_per_seal", v_out, D_OUT, W_OUT)):
    seal_heat[tag] = {
        "v_m_s": round(v, 4),
        "Q_min_W_mu0p1_F5": round(q_lip(0.1, 5, v), 3),
        "Q_nom_W_mu0p1_F10": round(q_lip(0.1, 10, v), 3),
        "Q_max_W_mu0p2_F15": round(q_lip(0.2, 15, v), 3),
        "Q_film_low_mu0p03_F5": round(q_lip(0.03, 5, v), 3),
        "Q_film_high_mu0p05_F5": round(q_lip(0.05, 5, v), 3)}
tot_in_nom = 2 * seal_heat["input_per_seal"]["Q_nom_W_mu0p1_F10"]
tot_out_nom = 2 * seal_heat["output_per_seal"]["Q_nom_W_mu0p1_F10"]
seal_totals = {
    "all4_min_boundary": round(2 * (q_lip(0.1, 5, v_in) + q_lip(0.1, 5, v_out)), 2),
    "all4_nom_boundary": round(tot_in_nom + tot_out_nom, 2),
    "all4_max_boundary": round(2 * (q_lip(0.2, 15, v_in) + q_lip(0.2, 15, v_out)), 2),
    "all4_film_0p03_0p05_F5": [round(2 * (q_lip(0.03, 5, v_in) + q_lip(0.03, 5, v_out)), 2),
                               round(2 * (q_lip(0.05, 5, v_in) + q_lip(0.05, 5, v_out)), 2)]}
alpha_if = 1000.0
A_seat_in = math.pi * OD_IN * SEAT_L
A_seat_out = math.pi * OD_OUT * SEAT_L
dT_lip_in_nom = 0.5 * seal_heat["input_per_seal"]["Q_nom_W_mu0p1_F10"] / (alpha_if * A_seat_in)
dT_lip_in_max = 0.5 * seal_heat["input_per_seal"]["Q_max_W_mu0p2_F15"] / (500.0 * A_seat_in)
dT_lip_out_nom = 0.5 * seal_heat["output_per_seal"]["Q_nom_W_mu0p1_F10"] / (alpha_if * A_seat_out)
seals = {
    "v_in_m_s": round(v_in, 4), "v_out_m_s": round(v_out, 4),
    "v_in_limit_fraction_at_12": round(v_in / 12.0, 3), "v_out_limit_fraction_at_12": round(v_out / 12.0, 3),
    "din3760_nbr_speed_limit_m_s": "10-12",
    "din3760_pressure_limit_MPa": 0.05,
    "lip_id_in_mm": 36.2, "lip_id_out_mm": 40.2,
    "radial_interference_in_mm": round((36.2 - 36.0) / 2, 3), "radial_interference_out_mm": round((40.2 - 40.0) / 2, 3),
    "rel_interference_in_pct": round((36.2 - 36.0) / 36.0 / 2 * 100, 3),
    "rel_interference_out_pct": round((40.2 - 40.0) / 40.0 / 2 * 100, 3),
    "Z_input_axis_mm": Z_AX_IN, "Z_output_axis_mm": Z_AX_OUT, "Z_oil_level_mm": Z_OIL,
    "input_lip_above_oil_mm": Z_AX_IN - Z_OIL, "input_lip_lowest_point_above_oil_mm": (Z_AX_IN - 18.0) - Z_OIL,
    "input_seal_od_bottom_above_oil_mm": (Z_AX_IN - 26.0) - Z_OIL,
    "output_lip_at_oil_level": True,
    "output_seal_od_bottom_depth_mm": round(head_bottom_m * 1000, 2),
    "p_hydro_seal_od_bottom_Pa": round(p_bottom, 1), "p_hydro_seal_od_bottom_mbar": round(p_bottom / 100, 2),
    "p_hydro_lip_centre_Pa": round(p_lip_centre, 1), "p_hydro_lip_centre_mbar": round(p_lip_centre / 100, 2),
    "p_hydro_fraction_of_0p05MPa_limit": round(p_bottom / 50000.0, 4),
    "p_contact_nom_in_MPa": round(p_contact_in / 1e6, 4), "p_contact_nom_out_MPa": round(p_contact_out / 1e6, 4),
    "p_contact_band0p25mm_in_MPa": round(10.0 / (math.pi * D_IN * 0.00025) / 1e6, 3),
    "p_contact_band0p25mm_out_MPa": round(10.0 / (math.pi * D_OUT * 0.00025) / 1e6, 3),
    "friction_heat": seal_heat, "friction_heat_totals_W": seal_totals,
    "alpha_seat_assumed_W_m2K": alpha_if,
    "dT_lip_bulk_in_nom_K": round(dT_lip_in_nom, 2), "dT_lip_bulk_in_max_K": round(dT_lip_in_max, 2),
    "dT_lip_bulk_out_nom_K": round(dT_lip_out_nom, 2),
    "note_heat_estimate": "Q=mu*F*v at F=5-15 N, mu=0.1-0.2 gives 1.3-7.9 W per input seal, not 0.05-0.1 W; lower film values only for mu_eff~0.03-0.05 with F~5 N"}
J["seals"] = seals

# ============================================================ (c) bearings / oil
def walther(nu40, nu100, T_C):
    T1, T2 = 313.15, 373.15
    y1 = math.log10(math.log10(nu40 + 0.7))
    y2 = math.log10(math.log10(nu100 + 0.7))
    B = (y1 - y2) / (math.log10(T2) - math.log10(T1))
    A = y1 + B * math.log10(T1)
    yy = A - B * math.log10(T_C + 273.15)
    return 10.0 ** (10.0 ** yy) - 0.7
NU40, NU100 = 220.0, 19.0
T_oil_ss = T_AMB + P_LOSS / HA
T_oil_ss84 = T_AMB + P_LOSS_PEAK / HA
visc_T = [0, 10, 25, 30, 40, 50, T_oil_ss, 60, T_oil_ss84, 90, 100]
visc = {("%.1f" % T): round(walther(NU40, NU100, T), 1) for T in visc_T}
nu_op = walther(NU40, NU100, T_oil_ss)
nu_peak = walther(NU40, NU100, T_oil_ss84)
nu_t1 = 13.0     # 6208 required rated viscosity, approx chart read
nu_t2 = 50.0     # 6209 required rated viscosity, approx chart read (low speed)
bear = {
    "6208": {"d_mm": 40, "D_mm": 80, "B_mm": 18, "dm_mm": 60, "qty": 2, "n_rpm": N_IN,
             "dn_mm_rpm": 40 * N_IN, "n_dm_mm_rpm": 60 * N_IN, "C_kN": 32.5, "P_eq_N": 246.3,
             "nu1_required_approx_cSt": nu_t1},
    "6209": {"d_mm": 45, "D_mm": 85, "B_mm": 19, "dm_mm": 65, "qty": 2, "n_rpm": N_OUT,
             "dn_mm_rpm": 45 * N_OUT, "n_dm_mm_rpm": 65 * N_OUT, "C_kN": 35.1, "P_eq_N": 349.8,
             "nu1_required_approx_cSt": nu_t2},
    "oil": {"grade": "ISO VG 220 EP mineral, yellow-metal safe", "nu40_cSt": NU40, "nu100_cSt": NU100,
            "rho_kg_L": 0.86, "walther_D341_cSt": visc,
            "nu_at_oil_steady_51p7C_cSt": round(nu_op, 1), "nu_at_2x_steady_78p4C_cSt": round(nu_peak, 1),
            "kappa_6208_rated": round(nu_op / nu_t1, 2), "kappa_6209_rated": round(nu_op / nu_t2, 2),
            "kappa_6208_2x": round(nu_peak / nu_t1, 2), "kappa_6209_2x": round(nu_peak / nu_t2, 2)},
    "oil_supply": {
        "input_axis_above_oil_mm": 32.0,
        "input_outer_ring_bottom_above_oil_mm": (100.0 - 40.0) - 68.0,
        "input_ball_pitch_lowest_above_oil_mm": (100.0 - 30.0) - 68.0,
        "input_inner_ring_bottom_above_oil_mm": (100.0 - 20.0) - 68.0,
        "output_axis_at_oil_level": True, "output_immersed_half": True,
        "input_supply": "splash/mist (rolling contacts at/just above oil surface; outer-ring bottom 8 mm wetted)",
        "output_supply": "direct oil bath/splash (lower half immersed)"},
    "churning": {"wheel_tip_speed_m_s": round(omega_out * 0.0212, 4), "Re_omega": round(omega_out * 0.0212 ** 2 / (nu_op * 1e-6), 1),
                 "estimate_W": "< 0.1 (basic drag calc)", "bound_W": 1.0,
                 "note": "half-immersed wheel 21.2 mm radius, 18 mm face, 140 rpm; negligible at 0.31 m/s tip speed"},
    "friction_torque_W_loaded": round(P_bear, 2),
    "verdict": "PASS analytical at rated (kappa 8.9 / 2.3); WATCH continuous 2x (6209 kappa ~0.77 at 78.4 C)"}
J["bearings"] = bear

# ============================================================ (d) breather
V_CAV, V_OIL_L = 0.62, 0.40
V_AIR = V_CAV - V_OIL_L
BETA_OIL = 0.7e-3
def breather_case(T2_C, P_W, label):
    T1 = 25.0 + 273.15
    T2 = T2_C + 273.15
    r_heat = T2 / T1
    dp_heat = 101.325 * (r_heat - 1.0)
    dV_oil = BETA_OIL * V_OIL_L * (T2_C - 25.0)
    V2 = V_AIR - dV_oil
    r_tot = r_heat * (V_AIR / V2)
    dp_tot = 101.325 * (r_tot - 1.0)
    return {"case": label, "T_oil_C": round(T2_C, 2), "dT_K": round(T2_C - 25.0, 2),
            "p_ratio_heat_only": round(r_heat, 4), "dp_heat_only_kPa": round(dp_heat, 2),
            "dp_heat_only_bar": round(dp_heat / 100.0, 3),
            "oil_expansion_mL": round(dV_oil * 1000.0, 2),
            "p_ratio_with_oil_expansion": round(r_tot, 4),
            "dp_with_oil_expansion_kPa": round(dp_tot, 2),
            "dp_with_oil_expansion_bar": round(dp_tot / 100.0, 3),
            "air_expelled_mL": round(V_AIR * (r_heat - 1.0) * 1000.0 + dV_oil * 1000.0, 2)}
T1K = 298.15
T_rated = T_oil_ss + 273.15
T_peak = T_oil_ss84 + 273.15
dVdt_rated_step = (V_AIR / T_rated + BETA_OIL * V_OIL_L) * (P_LOSS / C_TOTAL)   # L/s after 8->42 W step
dVdt_cold84 = (V_AIR / T_peak + BETA_OIL * V_OIL_L) * (P_LOSS_PEAK / C_TOTAL)
dVdt_amb_jump = (V_AIR / T_rated + BETA_OIL * V_OIL_L) * (15.0 / 300.0)        # 15 K in 5 min
mu_air, p_atm = 1.8e-5, 101325.0
def hole_d_mm(q_m3s, dp_Pa, L_m=0.010):
    return (q_m3s * 128.0 * mu_air * L_m / (math.pi * dp_Pa)) ** 0.25 * 1000.0
bre = {"V_cavity_L": V_CAV, "V_oil_L": V_OIL_L, "V_air_L": V_AIR,
       "beta_oil_per_K": BETA_OIL,
       "unvented_rated": breather_case(T_oil_ss, P_LOSS, "rated 42 W"),
       "unvented_2x": breather_case(T_oil_ss84, P_LOSS_PEAK, "2x peak 84 W"),
       "vent_flow_initial_rated_step_mL_min": round(dVdt_rated_step * 1000.0 * 60.0, 3),
       "vent_flow_cold_start_84W_mL_min": round(dVdt_cold84 * 1000.0 * 60.0, 3),
       "vent_flow_ambient_15K_in_5min_mL_min": round(dVdt_amb_jump * 1000.0 * 60.0, 2),
       "equiv_hole_d_mm_for_0p67mLmin_at_1mbar": round(hole_d_mm(dVdt_cold84, 100.0), 2),
       "standard_breather": "GB-112 M10x1.5 vented breather (DIN 3401 type); CAD solid is simplified without vent hole",
       "verdict": "PASS (vented breather required; any standard DIN 3401 M10x1.5 breather has >1000x margin)"}
J["breather"] = bre

# ============================================================ (e) oil life
R_GAS = 8.314
T_REF = 363.15
life = {"ref": "L_ref = 2500-5000 h at 90 C, Arrhenius Ea = 80-90 kJ/mol (ASSUMED)"}
for Ea in (80e3, 90e3):
    e = {}
    for Tc in (52.0, 65.0, T_oil_ss84, 90.0):
        Tk = Tc + 273.15
        fac = math.exp((Ea / R_GAS) * (1.0 / Tk - 1.0 / T_REF))
        e["%.1fC" % Tc] = {"factor_vs_90C": round(fac, 2), "life_2500h": round(2500 * fac),
                           "life_5000h": round(5000 * fac)}
    life["Ea_%dkJ" % int(Ea / 1000)] = e
# rule of thumb doubling per 10 K
life["rule10K"] = {"52C_x_vs_90C": round(2 ** 3.8, 1), "78p4C_x_vs_90C": round(2 ** ((90 - T_oil_ss84) / 10.0), 2),
                   "life_2500_5000_at_52C_h": [2500 * 2 ** 3.8, 5000 * 2 ** 3.8],
                   "life_2500_5000_at_78p4C_h": [2500 * 2 ** ((90 - T_oil_ss84) / 10.0), 5000 * 2 ** ((90 - T_oil_ss84) / 10.0)]}
# equivalent aging hours at 78.4 vs 51.7
eq = {}
for Ea in (80e3, 90e3):
    eq["Ea_%dkJ" % int(Ea / 1000)] = round(math.exp((Ea / R_GAS) * (1.0 / (T_oil_ss + 273.15) - 1.0 / (T_oil_ss84 + 273.15))), 1)
life["equiv_hours_at_78p4C_per_hour_at_51p7C"] = eq
life["recommendation"] = "first change 300 h; then 2500-5000 h or 1 year (whichever first) with oil sampling: viscosity 40 C 190-250 cSt, TAN rise <0.5-1.0 mgKOH/g, water <0.05 %, Fe/Cu by ICP trending, visual"
life["verdict"] = "WATCH (analytical estimate only; oxidation life long, contamination/additive depletion govern)"
J["oil_life"] = life

# ============================================================ (g) virtual leak
nu52 = walther(NU40, NU100, T_oil_ss)
mu52 = nu52 * 1e-6 * RHO * 1000.0 / 1000.0 * 1000.0  # cSt->m2/s * kg/m3 = Pa.s
mu52 = nu52 * 1e-6 * RHO
nu25 = walther(NU40, NU100, 25.0)
mu25 = nu25 * 1e-6 * RHO
DP = p_bottom
def q_annulus(D, c, dp, mu, L):
    return math.pi * D * c ** 3 * dp / (12.0 * mu * L)   # m3/s
def ml_h(q):
    return q * 1e6 * 3600.0
vl = {"mu_52C_Pa_s": round(mu52, 4), "mu_25C_Pa_s": round(mu25, 4),
      "dp_hydro_Pa": round(DP, 1), "D_seal_mm": 40.0, "L_full_seal_mm": 8.0, "L_lip_land_mm": 0.3,
      "gap_table": []}
for c_mm in (0.02, 0.05, 0.10):
    c = c_mm * 1e-3
    q52 = ml_h(q_annulus(0.040, c, DP, mu52, 0.008))
    q25 = ml_h(q_annulus(0.040, c, DP, mu25, 0.008))
    q52_land = ml_h(q_annulus(0.040, c, DP, mu52, 0.0003))
    vl["gap_table"].append({"gap_mm": c_mm, "q_52C_mL_h": round(q52, 3), "q_25C_mL_h": round(q25, 3),
                            "q_52C_mL_h_if_L_0p3mm": round(q52_land, 2),
                            "q_52C_mL_per_day": round(q52 * 24.0, 1)})
q_couette = 0.5 * v_out * math.pi * 0.040 * 0.05e-3
vl["couette_0p05mm_mL_h"] = round(q_couette * 3.6e9, 1)
# gasket defect channel with blocked breather
dp_block = breather_case(T_oil_ss, P_LOSS, "x")["dp_with_oil_expansion_kPa"] * 1000.0
q_g = 0.010 * (0.05e-3) ** 3 * dp_block / (12.0 * mu52 * 0.030)
vl["gasket_channel_10mm_x_0p05mm_x_30mm_blocked_breather_mL_h"] = round(q_g * 3.6e9, 2)
vl["verdict"] = "PASS analytical (lip contact essential); physical leak test NOT RUN (hardware)"
J["virtual_leak"] = vl

# ============================================================ (f) protocol
def load_row(frac, dur_min, name):
    Pin = P_IN_W * frac
    Tin = 9550.0 * (Pin / 1000.0) / N_IN
    Tout = Tin * RATIO * ETA
    return {"step": name, "load_pct": round(frac * 100), "duration_min": dur_min,
            "P_in_W": round(Pin, 1), "T_in_Nm": round(Tin, 3), "T_out_Nm": round(Tout, 2),
            "n_out_rpm": N_OUT, "P_out_W": round(Tout * omega_out, 1)}
proto = {"load_steps": [load_row(0.25, 15, "25%"), load_row(0.50, 15, "50%"),
                        load_row(0.75, 30, "75%"), load_row(1.00, 60, "100% (min; extend to 180 min)")],
         "overload_1p5x": load_row(1.50, 10, "150% (preferred overload)"),
         "overload_2p0x": load_row(2.00, 5, "200% peak (optional, low risk only)"),
         "wheel_root_MPa_rated": 65.54, "wheel_root_MPa_1p5x": round(65.54 * 1.5, 1),
         "wheel_root_MPa_2p0x": round(65.54 * 2.0, 1),
         "SF_1p5x": round(170.0 / (65.54 * 1.5), 2), "SF_2p0x": round(170.0 / (65.54 * 2.0), 2),
         "no_load_loss_estimate_W": {"seals": [0.6, 17.6], "seals_nom": 5.9, "bearings": [1.0, 4.0],
                                     "churning": [0.1, 1.0], "total_range": [2.6, 22.6], "expected": [8.0, 15.0],
                                     "acceptance_max_W": 25.0},
         "acceptance": {"static_leak": "no wet spots/drops after 30 min; level stable +/-2 mm; optional air 0.2-0.3 bar max (never >0.3 bar, do not spin)",
                        "no_load_power_W_max": 25.0, "runin_oil_rise_K_max": 20.0,
                        "oil_temp_C_max": 80.0, "oil_temp_hard_limit_C": 90.0,
                        "extrapolated_steady_oil_C_max": 80.0, "extrapolated_dT_K_max": 35.0,
                        "ratio": "n_out/n_in = 0.100 +/- 0.5 %", "efficiency_min": 0.72,
                        "vibration_mm_s_rms_max": 1.8, "vibration_alarm_mm_s_rms": 4.5,
                        "noise_dBA_max": 70.0, "leak": "no drip; no running film; slight damp film at lip = record/monitor"},
         "instrumentation": ["tachometer input+output", "torque transducer or reaction torque + speed (input), dynamometer/brake torque (output)",
                             "thermocouples: ambient, sump oil (via drain-port thermowell), housing skin (3 points), seal retainer",
                             "vibration meter (velocity RMS, housing)", "sound level meter", "stopwatch", "dipstick (94 mm from cover top)",
                             "clean tray, 10-20 um filter paper, magnet, balance, 0.40 L ISO VG 220 EP oil, new bonded seals"]}
J["protocol"] = proto

# ============================================================ verdicts
J["verdicts"] = [
    {"item": "Thermal transient, rated 42 W, 25 C ambient (1-node)", "method": "lumped C, closed-form step",
     "result": "tau 76.7 min; t50 53.2 min; t80 123.5 min; steady 51.7 C", "criterion": "<= 90 C (warn 80 C); stabilised", "verdict": "PASS analytical"},
    {"item": "Thermal steady rated at 25/40/55 C ambient", "method": "dT=P/(hA), h=12 assumed",
     "result": "51.7 / 66.7 / 81.7 C; max continuous ambient 63.3 C", "criterion": "<= 90 C", "verdict": "PASS analytical (WATCH at 55 C if h < 9.2)"},
    {"item": "Thermal 2x peak 84 W, 25 C ambient, steady", "method": "dT=P/(hA)",
     "result": "78.4 C steady (never reaches 80/90 from cold at 25 C); 2-node oil 86.8 C (G=10 W/K)", "criterion": "<= 90 C",
     "verdict": "PASS analytical (short-time only); WATCH for continuous 2x / low h"},
    {"item": "Thermal 2x peak at 40 / 55 C ambient", "method": "transient step from rated steady",
     "result": "steady 93.4 / 108.4 C; 90 C reached in 157 / 28.5 min", "criterion": "not continuous", "verdict": "WATCH (limit 2x duration)"},
    {"item": "Thermal h sensitivity +-30 %", "method": "h = 8.4 / 12 / 15.6 W/m2K",
     "result": "tau 109.6 / 76.7 / 59.0 min; 84 W at 25 C -> 101.3 / 78.4 / 66.1 C", "criterion": "<= 90 C",
     "verdict": "WATCH (h assumed; break-even h 9.9 W/m2K at 84 W/25 C; 9.2 at 42 W/55 C)"},
    {"item": "Efficiency / loss budget consistency", "method": "mesh formula + aux losses",
     "result": "eta 0.80 <=> mu_eff 0.029 (aux 10 W); mu=0.05 gives eta_mesh 0.763 -> loss 53-60 W", "criterion": "consistent with assumed eta",
     "verdict": "WATCH (measured P_in/P_out in run-in test decides)"},
    {"item": "Seal speed / pressure / interference", "method": "DIN 3760 NBR limits",
     "result": "v_in 2.64 m/s, v_out 0.29 m/s vs 10-12 m/s; p 0.0023 bar vs 0.5 bar; radial interference 0.1 mm; nominal PV 0.013/0.010 MPa",
     "criterion": "<= 10-12 m/s, <= 0.05 MPa", "verdict": "PASS analytical"},
    {"item": "Seal lubrication position / friction heat", "method": "oil level Z=68; Q=mu*F*v",
     "result": "input lip 32 mm above oil (lowest lip point 14 mm above); output lip at oil level (half immersed); input seal 1.3-7.9 W (nom 2.6 W), output 0.15-0.88 W; bulk lip rise ~1.4 K (max ~8 K)",
     "criterion": "NBR <= 100-120 C; no dry-running damage", "verdict": "WATCH (pre-lubricate lips at assembly; input seals run on splash mist)"},
    {"item": "Bearing speed / oil viscosity", "method": "dn / n.dm / Walther D341 / kappa",
     "result": "6208 dn 56k, n.dm 84k, kappa 8.9; 6209 dn 6.3k, n.dm 9.1k, kappa 2.3; VG220 at 51.7 C ~116 cSt; at 78.4 C ~38 cSt (6209 kappa ~0.77)",
     "criterion": "kappa >= 1 at rating", "verdict": "PASS analytical at rated; WATCH continuous 2x"},
    {"item": "Churning loss vs 42 W budget", "method": "drag estimate half-immersed wheel",
     "result": "tip speed 0.31 m/s; churning < 0.1 W (bound 1 W); bearings ~3 W; seals 0.6-17.6 W; mesh remaining 20-39 W",
     "criterion": "sum <= 42 W", "verdict": "PASS analytical (loss budget closed within assumption band)"},
    {"item": "Breather / overpressure", "method": "isochoric heating + oil expansion",
     "result": "unvented 9.1 kPa (0.091 bar) heating; 13.0 kPa (0.130 bar) incl. oil expansion; 2x: 18.2 / 26.9 kPa; vent flow <= 0.67 mL/min (std breather >1000x)",
     "criterion": "vented breather fitted (GB-112 DIN 3401)", "verdict": "PASS analytical (vented part required in production)"},
    {"item": "Oil oxidation life", "method": "Arrhenius Ea 80-90 kJ/mol, ref 2500-5000 h @ 90 C",
     "result": "52 C: 55,000-163,000 h; 78.4 C: 6,000-13,400 h (1 h at 78.4 C = 9-12 h at 52 C)", "criterion": ">= service interval 2500-5000 h / 1 yr",
     "verdict": "WATCH (analytical estimate only; contamination governs)"},
    {"item": "Virtual leak through 0.02-0.10 mm gap", "method": "laminar annulus q=pi D c^3 dp/(12 mu L), dp=2.32 mbar",
     "result": "c=0.05 mm: 1.37 mL/h at 52 C (0.27 mL/h at 25 C) over 8 mm; 36 mL/h if only 0.3 mm land; Couette 0.05 mm -> 3.3 L/h",
     "criterion": "zero-gap lip contact (garter spring)", "verdict": "PASS analytical (leak test NOT RUN)"},
    {"item": "Static / dynamic leak test", "method": "protocol steps 1-5 (report section 8)", "result": "not executed (no hardware)",
     "criterion": "no drops/wet spots; level stable", "verdict": "NOT RUN (hardware)"},
    {"item": "Run-in / load-step / overload functional test", "method": "protocol steps 2-5", "result": "not executed (no hardware)",
     "criterion": "no-load <=25 W; oil <=80 C; eta >=0.72; ratio 10:1 +/-0.5 %; vib <=1.8 mm/s", "verdict": "NOT RUN (hardware)"},
    {"item": "Oil life / seal life / wear / pitting", "method": "long-term test + oil sampling + teardown", "result": "not executed (no hardware)",
     "criterion": "per oil limits / tooth contact pattern / seal lip condition", "verdict": "NOT RUN (hardware)"},
]

# ============================================================ plots
try:
    t = np.linspace(0, 300, 3001)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    # left: transients at 25 C ambient
    T_cold42 = 25 + 26.72 * (1 - np.exp(-t / (TAU / 60.0)))
    T_cold84 = 25 + 53.44 * (1 - np.exp(-t / (TAU / 60.0)))
    ax[0].plot(t, T_cold42, label="cold start, 42 W (rated)")
    ax[0].plot(t, T_cold84, label="cold start, 84 W (2x peak)")
    # run-in 30 min at 8 W then 42 W
    Tr = 25 + 8 / HA * (1 - np.exp(-30 / (TAU / 60.0)))
    T2 = 25 + 42 / HA - (25 + 42 / HA - Tr) * np.exp(-(t[t >= 30] - 30) / (TAU / 60.0))
    ax[0].plot(t[t >= 30], T2, "--", label="30 min 8 W run-in, then 42 W")
    ax[0].axhline(80, color="orange", ls=":", label="80 C warning")
    ax[0].axhline(90, color="red", ls=":", label="90 C limit")
    ax[0].set_xlabel("time (min)"); ax[0].set_ylabel("oil / gearbox temperature (C)")
    ax[0].set_title("Transient (1-node, C=%.0f J/K, tau=%.1f min, ambient 25 C)" % (C_TOTAL, TAU / 60))
    ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
    # right: steady temperature vs ambient with h band
    Ta = np.linspace(20, 65, 100)
    for P, col, lab in ((P_LOSS, "tab:blue", "42 W"), (P_LOSS_PEAK, "tab:red", "84 W")):
        for f, ls in ((1.3, ":"), (1.0, "-"), (0.7, "--")):
            ax[1].plot(Ta, Ta + P / (H * f * A_H), ls, color=col, alpha=0.9 if f == 1 else 0.5)
        ax[1].plot([], [], color=col, label=lab + " (h=12 solid, +-30% dashed/dotted)")
    ax[1].axhline(90, color="red", ls=":"); ax[1].axhline(80, color="orange", ls=":")
    ax[1].set_xlabel("ambient (C)"); ax[1].set_ylabel("steady oil temperature (C)")
    ax[1].set_ylim(20, 125); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=8)
    ax[1].set_title("Steady state and h sensitivity")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "virtual_thermal.png"), dpi=120); plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
    Ts = np.linspace(10, 100, 181)
    ax[0].plot(Ts, [walther(NU40, NU100, x) for x in Ts], label="ISO VG 220 (220/19 cSt)")
    ax[0].set_yscale("log")
    ax[0].axhline(13, color="tab:blue", ls="--", label="6208 nu1 ~13 cSt")
    ax[0].axhline(50, color="tab:red", ls="--", label="6209 nu1 ~50 cSt")
    for x, lab in ((T_oil_ss, "51.7 C rated"), (T_oil_ss84, "78.4 C 2x")):
        ax[0].axvline(x, color="gray", ls=":", lw=1)
        ax[0].plot(x, walther(NU40, NU100, x), "ko", ms=4)
        ax[0].annotate("%s\n%.0f cSt" % (lab, walther(NU40, NU100, x)), (x, walther(NU40, NU100, x)),
                       textcoords="offset points", xytext=(-55, 12), fontsize=8)
    ax[0].set_xlabel("oil temperature (C)"); ax[0].set_ylabel("kinematic viscosity (cSt)")
    ax[0].set_title("Walther D341 viscosity and bearing requirement"); ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3, which="both")
    # right: h sensitivity bar of steady temps
    labels = ["42 W 25C", "42 W 40C", "42 W 55C", "84 W 25C", "84 W 40C", "84 W 55C"]
    x = np.arange(len(labels)); w = 0.26
    Pv = [42, 42, 42, 84, 84, 84]; Tv = [25, 40, 55, 25, 40, 55]
    for i, (f, lab) in enumerate(((0.7, "h-30%"), (1.0, "h=12"), (1.3, "h+30%"))):
        vals = [tb + P / (H * f * A_H) for P, tb in zip(Pv, Tv)]
        ax[1].bar(x + (i - 1) * w, vals, w, label=lab)
    ax[1].axhline(90, color="red", ls=":"); ax[1].axhline(80, color="orange", ls=":")
    ax[1].set_xticks(x); ax[1].set_xticklabels(labels, fontsize=8); ax[1].set_ylabel("steady temperature (C)")
    ax[1].set_title("Steady temperatures vs h (+-30 %)"); ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3, axis="y")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "virtual_sensitivity.png"), dpi=120); plt.close(fig)
    J["plots"] = ["virtual_thermal.png", "virtual_sensitivity.png"]
except Exception as e:
    J["plots_error"] = str(e)

J["meta"] = {"project": "GB-100 worm gearbox Rev C", "generated": datetime.datetime.now().isoformat(timespec="seconds"),
             "disclaimer": "Offline analytical/virtual validation only. Leak, run-in, life and overload tests are NOT RUN (no hardware)."}
J["inputs_seals_bearings"] = {"oil_level_Z_mm": 68.0, "oil_volume_L": 0.40, "oil_density_kg_m3": RHO,
                              "seal_GB115": "36x52x7 NBR DIN 3760 x2", "seal_GB116": "40x55x8 NBR DIN 3760 x2"}
J["protocol_schedule_prediction"] = th["protocol_schedule_prediction"]

with open(os.path.join(HERE, "virtual_tests_results.json"), "w", encoding="utf-8") as f:
    json.dump(J, f, indent=1, ensure_ascii=False)

# console summary
print("C_total=%.1f J/K (dry %.1f, oil %.1f)  tau=%.1f min" % (C_TOTAL, C_DRY, M_OIL * C_OIL, TAU / 60))
print("t50=%.1f min  t80=%.1f min  (after 30 min run-in: t50=%.1f, t80=%.1f min)" % (
    th["t50_from_cold_min"], th["t80_from_cold_min"], th["t50_after_runin_to_rated_min"], th["t80_after_runin_to_rated_min"]))
print("steady 42W:", [ (r["T_amb_C"], r["T_steady_C"]) for r in ss if r["P_loss_W"] == 42 ])
print("steady 84W:", [ (r["T_amb_C"], r["T_steady_C"]) for r in ss if r["P_loss_W"] == 84 ])
print("max amb 42W=%.1f C, 84W=%.1f C" % (th["max_ambient_42W_C"], th["max_ambient_84W_C"]))
print("seal v_in=%.3f v_out=%.3f m/s; p_bottom=%.2f mbar" % (v_in, v_out, p_bottom / 100))
print("seal heat input nom=%.2f W (range %.2f-%.2f), output nom=%.2f W" % (
    seal_heat["input_per_seal"]["Q_nom_W_mu0p1_F10"], seal_heat["input_per_seal"]["Q_min_W_mu0p1_F5"],
    seal_heat["input_per_seal"]["Q_max_W_mu0p2_F15"], seal_heat["output_per_seal"]["Q_nom_W_mu0p1_F10"]))
print("VG220: 25C=%.0f 40C=%.0f 51.7C=%.0f 78.4C=%.0f 100C=%.0f cSt" % (
    walther(220, 19, 25), walther(220, 19, 40), nu_op, nu_peak, walther(220, 19, 100)))
print("breather unvented: heat %.2f kPa, +oil %.2f kPa; 2x: %.2f / %.2f kPa" % (
    bre["unvented_rated"]["dp_heat_only_kPa"], bre["unvented_rated"]["dp_with_oil_expansion_kPa"],
    bre["unvented_2x"]["dp_heat_only_kPa"], bre["unvented_2x"]["dp_with_oil_expansion_kPa"]))
print("leak gap 0.05mm: %.3f mL/h at 52C, %.3f mL/h at 25C" % (vl["gap_table"][1]["q_52C_mL_h"], vl["gap_table"][1]["q_25C_mL_h"]))
print("oil life 52C (Ea80): %.0f-%.0f h; 78.4C: %.0f-%.0f h" % (
    life["Ea_80kJ"]["52.0C"]["life_2500h"], life["Ea_80kJ"]["52.0C"]["life_5000h"],
    life["Ea_80kJ"]["78.4C"]["life_2500h"], life["Ea_80kJ"]["78.4C"]["life_5000h"]))
print("WROTE", os.path.join(HERE, "virtual_tests_results.json"))
