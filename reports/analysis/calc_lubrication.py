#!/usr/bin/env python
"""
GB-100 worm gear pair (ZA worm 2-start LH, z2=20) - lubrication film, flash temperature
and efficiency analysis.  Offline calculation, no Inventor.

Inputs : gearbox_calc.json, TCA/tca_results.json, TCA/_stress_pts.npy, TCA/_stress_theta.npy
Outputs: lubrication_results.json, film_lambda.png, flash_temp.png
"""
import json, math, os
import numpy as np
from scipy.special import k0
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.abspath(__file__))
TCA = os.path.join(BASE, "TCA")
G0 = json.load(open(os.path.join(BASE, "gearbox_calc.json")))
TC = json.load(open(os.path.join(TCA, "tca_results.json")))
PTS = np.load(os.path.join(TCA, "_stress_pts.npy"))      # th[rad], n, m, Y, rho, s, R_eq[mm], p0[MPa], b[mm], f'[N/mm]
WTH = np.load(os.path.join(TCA, "_stress_theta.npy"))    # theta_deg, max p0, sum L, f', Mgeom, Ltot, min Rmin

GAMMA_E = 0.5772156649015329
rad = math.radians
deg = math.degrees

# ----------------------------------------------------------------------------- inputs
G = G0["gear"]
d1 = G["d1_mm"] / 1000.0; d2 = G["d2_mm"] / 1000.0
n1 = G0["duty_declared"]["n_in_rpm"]; n2 = G0["duty_declared"]["n_out_rpm"]
gamma = rad(G["lead_angle_deg"])
E_star = TC["worm_gear_data"]["E_STAR_MPa"] * 1e6          # Pa
P_in = G0["duty_declared"]["P_in_kW"] * 1000.0             # W
T2 = G0["duty_declared"]["T_out_Nm"]                       # N.m
T_oil_decl = G0["thermal_declared"]["T_oil_C_at_25C"]      # 51.7 C
P_loss_decl = G0["thermal_declared"]["P_loss_W"]           # 42 W
dT_decl = G0["thermal_declared"]["dT_K"]                   # 26.7 K
T_amb = 25.0
hA = P_loss_decl / dT_decl                                 # W/K (linear thermal conductance)
eta_assumed = G0["duty_declared"]["eta"]                   # 0.80
T_limit = G0["thermal_declared"]["limit_C"]                # 90 C
T2_ref = G0["thermal_reference_0p25kW"] if "thermal_reference_0p25kW" in G0 else None
P_025 = 0.25

# material / tribology assumptions
STEEL = dict(name="C45 worm", k=45.0, rho=7850.0, c=470.0)
BRONZE = dict(name="CuSn12 wheel", k=60.0, rho=8800.0, c=380.0)
for m in (STEEL, BRONZE):
    m["kappa"] = m["k"] / (m["rho"] * m["c"])
    m["eff"] = math.sqrt(m["k"] * m["rho"] * m["c"])

oil = dict(nu40=220.0, nu100=19.0, rho15=875.0, beta=0.00065, VI=95.0)  # ISO VG 220 EP mineral

def rho_oil(T):
    return oil["rho15"] / (1.0 + oil["beta"] * (T - 15.0))

# ----------------------------------------------------------------------------- 1 kinematics
v1 = math.pi * d1 * n1 / 60.0              # worm pitch-circle speed, m/s
v2 = math.pi * d2 * n2 / 60.0              # wheel pitch-circle speed, m/s
v2_check = v1 * math.tan(gamma)            # conjugacy at pitch: v2 = v1 tan(gamma)
vs = v1 / math.cos(gamma)                  # sliding speed at pitch, m/s  (= sqrt(v1^2+v2^2))
u_n = v1 * math.sin(gamma)                 # entrainment (rolling) normal to contact line, worm side
u_n2 = v2 * math.cos(gamma)                # same, wheel side (must equal u_n)
u_mean = 0.5 * (v1 + v2)                   # alternative gear convention (upper bound)
u_line = 0.5 * (v1 * math.cos(gamma) - v2 * math.sin(gamma))  # entrainment along contact line (not film-forming)
kin = dict(
    gamma_deg=deg(gamma), omega1_rad_s=2 * math.pi * n1 / 60.0, omega2_rad_s=2 * math.pi * n2 / 60.0,
    v1_m_s=v1, v2_m_s=v2, v2_check_v1_tan_gamma=v2_check, ratio_v2_v1=v2 / v1, tan_gamma=math.tan(gamma),
    vs_m_s=vs, vs_over_v1=vs / v1, vs_over_v2=vs / v2,
    u_entrainment_normal_m_s=u_n, u_entrainment_normal_wheel_m_s=u_n2,
    slide_to_roll_ratio_vs_over_u=vs / u_n,
    u_mean_gear_convention_m_s=u_mean, u_along_contact_line_m_s=u_line,
    contact_line_velocity_worm_along=v1 * math.cos(gamma), contact_line_velocity_wheel_along=-v2 * math.sin(gamma),
    note=("At the pitch point worm velocity v1 (along Y) and wheel velocity v2 (along X) are perpendicular. "
          "Contact line at pitch taken along the tooth helix (angle gamma to v1): sliding along the line vs = v1/cos(gamma); "
          "rolling/entrainment normal to the line u = v1 sin(gamma) = v2 cos(gamma) (identical on both bodies, conjugacy)."))

# ----------------------------------------------------------------------------- 2 viscosity (ASTM D341)
def walther_fit(nu40, nu100, T40=40.0, T100=100.0):
    z = lambda nu, T: math.log10(math.log10(nu + 0.7))
    z40 = z(nu40, T40); z100 = z(nu100, T100)
    B = (z40 - z100) / (math.log10(T100 + 273.15) - math.log10(T40 + 273.15))
    A = z40 + B * math.log10(T40 + 273.15)
    return A, B

WA, WB = walther_fit(oil["nu40"], oil["nu100"])
def nu_oil(T_C):
    z = WA - WB * math.log10(T_C + 273.15)
    return 10.0 ** (10.0 ** z) - 0.7
def eta_oil(T_C):
    return nu_oil(T_C) * 1e-6 * rho_oil(T_C)

vis_rows = []
for Tc in (25.0, 40.0, T_oil_decl, 60.0, 70.0, 80.0, 90.0, 100.0):
    vis_rows.append(dict(T_C=Tc, nu_cSt=nu_oil(Tc), rho_kg_m3=rho_oil(Tc), eta_Pas=eta_oil(Tc)))
eta0 = eta_oil(T_oil_decl)
visc = dict(oil="ISO VG 220 EP mineral (yellow-metal compatible)", nu40=oil["nu40"], nu100=oil["nu100"],
            rho15=oil["rho15"], beta_perK=oil["beta"], ASTM_D341=dict(A=WA, B=WB, formula="log10(log10(nu+0.7)) = A - B log10(T[K])"),
            table=vis_rows, eta_at_sump_Pas=eta0, nu_at_sump_cSt=nu_oil(T_oil_decl))

# ----------------------------------------------------------------------------- 3 EHL line contact (Dowson-Higginson)
def dh(R_mm, fp, eta0_, u_e, alpha_GPa, E=E_star):
    R = R_mm * 1e-3; W = (fp * 1e3) / (E * R)          # fp N/mm -> N/m
    U = eta0_ * u_e / (E * R); Gp = alpha_GPa * 1e-9 * E
    hmin = 2.65 * R * U ** 0.70 * Gp ** 0.54 * W ** -0.13
    hc = 2.69 * R * U ** 0.67 * Gp ** 0.53 * W ** -0.067
    return dict(U=U, G=Gp, W=W, hmin_um=hmin * 1e6, hc_um=hc * 1e6, hmin_m=hmin, hc_m=hc)

def rough(Ra): return 1.25 * Ra
def regime(lam):
    if lam < 1.0: return "boundary"
    if lam < 3.0: return "mixed"
    return "full-film EHL"

Rq_cases = {
    "ground_0.4_hobbed_0.8_baseline": (0.4, 0.8),
    "fine_0.4_0.4": (0.4, 0.4),
    "coarse_0.8_1.6": (0.8, 1.6),
}
Rq_vals = {k: math.sqrt(rough(a) ** 2 + rough(b) ** 2) for k, (a, b) in Rq_cases.items()}
Rq_base = Rq_vals["ground_0.4_hobbed_0.8_baseline"]

fp_pitch = 34.0; R_pitch = TC["stress"]["pitch_point"]["R_eq_mm"]; p0_pitch = TC["stress"]["pitch_point"]["p0_at_fprime_pitch_MPa"]
ehl_cases = [
    ("pitch (R=6.92, f'=34.0)", R_pitch, fp_pitch, u_n),
    ("median R (5.36, 29.2)", TC["stress"]["R_eq_median_mm"], 29.2, u_n),
    ("root-end worst (R=0.79, f'=52.0)", TC["stress"]["R_eq_range_mm"][0], 52.0, u_n),
    ("tip best (R=10.46, f'=23.6)", TC["stress"]["R_eq_range_mm"][1], 23.6, u_n),
    ("pitch, upper-bound u_mean=1.026", R_pitch, fp_pitch, u_mean),
]
ehl_table = []
for name, R, fp, ue in ehl_cases:
    row = dict(case=name, R_eq_mm=R, fprime_N_mm=fp, u_e_m_s=ue)
    for aG in (20.0, 25.0):
        r = dh(R, fp, eta0, ue, aG)
        r["lambda_baseline"] = r["hmin_um"] / Rq_base
        r["regime"] = regime(r["lambda_baseline"])
        row[f"alpha_{int(aG)}"] = r
    ehl_table.append(row)

# pitch-point full matrix: alpha x Rq x u_e
pitch_matrix = []
for ue, ulab in ((u_n, "u_n=0.289"), (u_mean, "u_mean=1.026")):
    for aG in (20.0, 25.0):
        r = dh(R_pitch, fp_pitch, eta0, ue, aG)
        for rk, rq in Rq_vals.items():
            lam = r["hmin_um"] / rq
            pitch_matrix.append(dict(u_e=ulab, alpha_GPa=aG, Rq_case=rk, Rq_um=rq,
                                     hmin_um=r["hmin_um"], hc_um=r["hc_um"], lam=lam, regime=regime(lam)))
# temperature sweep at pitch (for plot + table)
temp_sweep = []
for Tc in (30, 40, 50, T_oil_decl, 60, 70, 80, 90):
    e = eta_oil(Tc)
    r20 = dh(R_pitch, fp_pitch, e, u_n, 20.0); r25 = dh(R_pitch, fp_pitch, e, u_n, 25.0)
    ru = dh(R_pitch, fp_pitch, e, u_mean, 20.0)
    temp_sweep.append(dict(T_C=Tc, eta_Pas=e, hmin_a20_um=r20["hmin_um"], lam_a20=r20["hmin_um"] / Rq_base,
                           hmin_a25_um=r25["hmin_um"], lam_a25=r25["hmin_um"] / Rq_base,
                           hmin_umean_a20_um=ru["hmin_um"], lam_umean_a20=ru["hmin_um"] / Rq_base))

# all TCA points: film ratio distribution
pts_R = PTS[:, 6]; pts_fp = PTS[:, 9]; pts_p0 = PTS[:, 7]; pts_b = PTS[:, 8] * 1e-3; pts_th = PTS[:, 0]
pts_p0_Pa = pts_p0 * 1e6
lam_pts = np.array([dh(R, fp, eta0, u_n, 20.0)["hmin_um"] / Rq_base for R, fp in zip(pts_R, pts_fp)])
hmin_pts = lam_pts * Rq_base
# interior mask as in TCA
keys = {}
for i, row in enumerate(PTS):
    keys.setdefault((round(float(row[0]), 6), int(row[1]), int(row[2])), []).append(i)
mask_int = np.zeros(len(PTS), dtype=bool)
for k, idx in keys.items():
    a = PTS[idx]; L = float(a[:, 5].max()); frac = a[:, 5] / max(L, 1e-9)
    keep = (frac >= 0.10) & (frac <= 0.90) & (L >= 2.0)
    mask_int[np.array(idx)[keep]] = True
ehl_pts = dict(
    alpha_GPa=20.0, Rq_um=Rq_base,
    hmin_um_min=float(hmin_pts.min()), hmin_um_median=float(np.median(hmin_pts)), hmin_um_max=float(hmin_pts.max()),
    lambda_min=float(lam_pts.min()), lambda_median=float(np.median(lam_pts)), lambda_max=float(lam_pts.max()),
    lambda_interior_min=float(lam_pts[mask_int].min()), lambda_interior_median=float(np.median(lam_pts[mask_int])),
    pct_points_lambda_lt_1=float(100.0 * np.mean(lam_pts < 1.0)),
    n_points=int(len(PTS)), n_interior=int(mask_int.sum()),
    note="per-point DH film with local R_eq, f' from TCA; u_e=u_n, alpha=20, sump 51.7 C; single representative Rq baseline")

# ----------------------------------------------------------------------------- 4 flash temperature (Jaeger moving band, full solution)
def kernel_matrix(x, h, u, m):
    """A[i,j] such that T(x_i) = sum_j A[i,j] q_j for piecewise-constant flux q on panels h.
    Kernel G(s)=exp(a)K0(|a|), a = u s/(2 kappa)  (surface moves in +x through the band)."""
    s = x[:, None] - x[None, :]
    a = u * s / (2.0 * m["kappa"])
    Gm = np.exp(a) * k0(np.abs(a))
    np.fill_diagonal(Gm, 0.0)
    A = Gm * h / (math.pi * m["k"])
    c = u * h / (4.0 * m["kappa"])
    diag_int = h * (1.0 - math.log(c / 2.0) - GAMMA_E)     # integral of kernel over own panel
    np.fill_diagonal(A, diag_int / (math.pi * m["k"]))
    return A

def flash_band_unit(b, u1=u_n, u2=u_n, N=301, return_profile=False):
    """Max flash temperature per unit (mu*p0*vs): returns F [m^2 K/W] and optionally profile."""
    x = (np.arange(N) + 0.5) / N * 2 * b - b
    h = 2 * b / N
    S = np.sqrt(np.clip(1.0 - (x / b) ** 2, 0.0, None))    # parabolic Hertz pressure, unit peak
    A1 = kernel_matrix(x, h, u1, STEEL); A2 = kernel_matrix(x, h, u2, BRONZE)
    q1 = np.linalg.solve(A1 + A2, A2 @ S)                  # heat partition: T1=T2 on band
    T = A1 @ q1
    if return_profile:
        return float(T.max()), x, T, q1
    return float(T.max())

def flash_hp(p0, b, vs_, mu, u1=u_n, u2=u_n):
    """High-Peclet closed form: dT = 1.0638 * mu*p0*vs*sqrt(b)/(sqrt(k1 rho1 c1 u1)+sqrt(k2 rho2 c2 u2))."""
    den = STEEL["eff"] * math.sqrt(u1) + BRONZE["eff"] * math.sqrt(u2)   # sqrt(k rho c u)
    return 1.0638 * mu * p0 * vs_ * math.sqrt(b) / den

# unit-flash grid vs b for fast evaluation over all TCA points
b_grid = np.geomspace(12e-6, 110e-6, 36)
F_grid = np.array([flash_band_unit(b) for b in b_grid])
def F_interp(b):
    return np.exp(np.interp(np.log(b), np.log(b_grid), np.log(F_grid)))

# pitch b from TCA: b = sqrt(4 f' R / (pi E*)) with f' N/mm, R mm, E* MPa -> mm
b_pitch_mm = math.sqrt(4 * fp_pitch * R_pitch / (math.pi * TC["worm_gear_data"]["E_STAR_MPa"]))
b_pitch = b_pitch_mm * 1e-3
# convergence check of the band discretisation at the pitch case
conv = [(N, flash_band_unit(b_pitch, N=N)) for N in (101, 201, 401)]
F_pitch, x_p, T_p, q1_p = flash_band_unit(b_pitch, return_profile=True)
# root-end conservative case (f'=52 N/mm, R_eq min 0.788 mm)
R_root = TC["stress"]["R_eq_range_mm"][0]; fp_root = 52.0
b_root_mm = math.sqrt(4 * fp_root * R_root / (math.pi * TC["worm_gear_data"]["E_STAR_MPa"]))
b_root = b_root_mm * 1e-3; p0_root = 2 * fp_root / (math.pi * b_root_mm) * 1.0  # MPa (N/mm / mm = MPa)
p0_root = math.sqrt(fp_root * TC["worm_gear_data"]["E_STAR_MPa"] / (math.pi * R_root))
p0_pitch_check = math.sqrt(fp_pitch * TC["worm_gear_data"]["E_STAR_MPa"] / (math.pi * R_pitch))
F_root, x_r, T_r, q1_r = flash_band_unit(b_root, return_profile=True)

pe = dict(steel=u_n * b_pitch / STEEL["kappa"], bronze=u_n * b_pitch / BRONZE["kappa"])

flash_mu_rows = []
for mu in (0.03, 0.05, 0.07):
    settle = 0.05 * p0_pitch * 1e6 * vs * F_pitch   # K at mu=0.05
    dT_pitch = settle * mu / 0.05
    dT_root = 0.05 * p0_root * 1e6 * vs * F_root * mu / 0.05
    hp_pitch = flash_hp(p0_pitch * 1e6, b_pitch, vs, mu)
    hp_root = flash_hp(p0_root * 1e6, b_root, vs, mu)
    flash_mu_rows.append(dict(mu=mu, dT_pitch_full_K=dT_pitch, dT_root_full_K=dT_root,
                              dT_pitch_highPe_K=hp_pitch, dT_root_highPe_K=hp_root,
                              ratio_full_over_hp_pitch=dT_pitch / hp_pitch))

# per-point flash over TCA contact points
TCA_flash = {}
T_bulk_assumed = T_oil_decl + 15.0   # bulk tooth temperature = sump + 15 K (range +10..20 K)
for j, mu in enumerate((0.03, 0.05, 0.07)):
    dt_pts = F_interp(pts_b) * mu * pts_p0_Pa * vs
    # per-phase max (all points), interior subset
    ph_all = {}; ph_int = {}
    for i in range(len(PTS)):
        t = round(deg(float(pts_th[i])), 3)
        ph_all[t] = max(ph_all.get(t, 0.0), float(dt_pts[i]))
        if mask_int[i]:
            ph_int[t] = max(ph_int.get(t, 0.0), float(dt_pts[i]))
    pa = np.array(list(ph_all.values())); pi_ = np.array(list(ph_int.values()))
    kmax = int(np.argmax(dt_pts))
    TCA_flash[str(mu)] = dict(
        dT_point_max_K=float(dt_pts.max()), dT_point_max_at=dict(theta_deg=deg(float(pts_th[kmax])), R_eq_mm=float(pts_R[kmax]),
                                                                  fprime_N_mm=float(pts_fp[kmax]), p0_MPa=float(pts_p0[kmax])),
        dT_point_mean_K=float(dt_pts.mean()),
        dT_phase_max_all=dict(min=float(pa.min()), mean=float(pa.mean()), max=float(pa.max())),
        dT_phase_max_interior=dict(min=float(pi_.min()), mean=float(pi_.mean()), max=float(pi_.max())),
        T_contact_max_K_at_pitch=float(T_bulk_assumed + flash_mu_rows[j]["dT_pitch_full_K"]),
        T_contact_pitch_C=float(T_bulk_assumed + flash_mu_rows[j]["dT_pitch_full_K"]),
        T_contact_phase_peak_mean_K=float(T_bulk_assumed + pi_.mean()),
        T_contact_worst_point_K=float(T_bulk_assumed + dt_pts.max()),
        T_contact_root_end_C=float(T_bulk_assumed + flash_mu_rows[j]["dT_root_full_K"]),
    )

# friction power integral over the TCA contact lines: P_fric = mu * vs * <f' * L_tot>
fL = WTH[:, 3] * WTH[:, 2]                     # f' [N/mm] * L [mm] = N
fric_rows = []
for mu in (0.03, 0.05, 0.07):
    P_fr = float(mu * vs * fL.mean())
    P_fr_025 = P_fr * (0.25 / 0.21)
    fric_rows.append(dict(mu=mu, Fn_mean_N=float(fL.mean()), Fn_min_N=float(fL.min()), Fn_max_N=float(fL.max()),
                          P_friction_W=P_fr, P_friction_0p25kW_W=P_fr_025,
                          share_of_Pin_pct=100.0 * P_fr / P_in))

# flash profile for plot at intermediate mu
mu_plot = 0.05
prof_pitch = 0.05 * p0_pitch * 1e6 * vs * T_p
prof_root = 0.05 * p0_root * 1e6 * vs * T_r
# high-Pe profile (uniform approximation not needed; closed-form maxima only)
flash = dict(
    method=("Jaeger moving-band heat source, full Green's function G(s)=exp(a)K0(|a|), a=u_perp*s/(2*kappa); "
            "Hertz parabolic pressure p(x)=p0 sqrt(1-(x/b)^2); friction flux q=mu*p*vs; heat partition solved from T1(x)=T2(x) "
            "on the band (matrix solution); u_perp = surface velocity normal to contact line = u_n on both bodies"),
    materials=dict(steel=STEEL, bronze=BRONZE),
    u_perp_m_s=u_n, pe_pitch=pe, b_pitch_mm=b_pitch_mm, p0_pitch_MPa=p0_pitch, p0_pitch_check_MPa=p0_pitch_check,
    b_root_mm=b_root_mm, p0_root_MPa=p0_root, R_root_mm=R_root, fprime_root_N_mm=fp_root,
    F_unit_pitch_m2K_W=F_pitch, F_unit_root_m2K_W=F_root,
    highPe_coeff=1.0638,
    note_highPe=("high-Pe closed form dT = 1.0638*mu*p0*vs*sqrt(b)/(sqrt(k1 rho1 c1 u1)+sqrt(k2 rho2 c2 u2)); "
                 "the commonly quoted 0.785*mu*q*vs/denominator lacks sqrt(length) -> dimensionally incomplete; "
                 "full Jaeger solution used as primary (Pe ~ 1-1.5 here, high-Pe asymptote is not valid)"),
    convergence_N=conv, cases=flash_mu_rows,
    T_bulk_assumed_C=T_bulk_assumed, T_bulk_range_C=[T_oil_decl + 10.0, T_oil_decl + 20.0],
    T_crit_assumed_C=[250.0, 350.0], tca_points=TCA_flash, friction_integral=fric_rows,
    profile_pitch=dict(x_over_b= (x_p / b_pitch).tolist() if False else None),
)

# ----------------------------------------------------------------------------- 5 efficiency / thermal feedback
def eta_mesh(mu):
    return math.tan(gamma) / math.tan(gamma + math.atan(mu))

def mu_for_eta_mesh(target):
    # tan(g+phi)=tan(g)/target -> phi -> mu
    return math.tan(math.atan(math.tan(gamma) / target) - gamma)

from scipy.optimize import brentq
aux = 0.015   # bearing + seal losses 1.5% (range 1-2 %)
def eta_total(mu, aux_=aux):
    return eta_mesh(mu) * (1.0 - aux_)

mu_for_80 = brentq(lambda m: eta_total(m) - eta_assumed, 1e-4, 0.5)
mu_for_80_mesh = mu_for_eta_mesh(eta_assumed)
eff_rows = []
for mu in (0.03, 0.05, 0.07):
    em = eta_mesh(mu); et = em * (1 - aux); et_lo = em * 0.99; et_hi = em * 0.98
    loss_fixedPin = P_in * (1 - et)
    P_out_rated = T2 * 2 * math.pi * n2 / 60.0          # 168.0 W at rated T2
    P_in_fixedT2 = P_out_rated / et
    loss_fixedT2 = P_in_fixedT2 - P_out_rated
    Ts_fixedPin = T_amb + loss_fixedPin / hA
    Ts_fixedT2 = T_amb + loss_fixedT2 / hA
    eff_rows.append(dict(mu=mu, phi_deg=deg(math.atan(mu)), eta_mesh=em, eta_total=et,
                         eta_total_range=[et_lo, et_hi],
                         loss_fixedPin_W=loss_fixedPin, T_sump_fixedPin_C=Ts_fixedPin,
                         P_in_fixedT2_W=P_in_fixedT2, loss_fixedT2_W=loss_fixedT2, T_sump_fixedT2_C=Ts_fixedT2,
                         dT_sump_vs_decl_fixedPin_K=Ts_fixedPin - T_oil_decl,
                         dT_sump_vs_decl_fixedT2_K=Ts_fixedT2 - T_oil_decl,
                         nu_at_new_sump_cSt=nu_oil(Ts_fixedT2), eta_at_new_sump_Pas=eta_oil(Ts_fixedT2)))

# coupling: at the higher sump of the mu=0.05 fixed-T2 case, recalc film
row05 = eff_rows[1]
T_sump_05 = row05["T_sump_fixedT2_C"]
r_hot = dh(R_pitch, fp_pitch, eta_oil(T_sump_05), u_n, 20.0)
ehl_hot = dict(T_sump_C=T_sump_05, eta_Pas=eta_oil(T_sump_05), nu_cSt=nu_oil(T_sump_05),
               hmin_um=r_hot["hmin_um"], lam=r_hot["hmin_um"] / Rq_base, regime=regime(r_hot["hmin_um"] / Rq_base),
               T_bulk_C=T_sump_05 + 15.0)

# 0.25 kW friction check
P_fr_025_05 = fric_rows[1]["P_friction_0p25kW_W"]
therm_025 = dict(P_friction_W=P_fr_025_05, T_sump_C=T_amb + P_fr_025_05 / hA)

efficiency = dict(
    formula="eta_mesh = tan(gamma)/tan(gamma + atan(mu)); gamma = %.4f deg; aux (bearings+seals) = %.1f %% of output power" % (deg(gamma), aux * 100),
    aux_loss=aux, assumed_eta_total=eta_assumed, rows=eff_rows,
    mu_for_eta_total_0p80=mu_for_80, mu_for_eta_mesh_0p80=mu_for_80_mesh,
    mu_for_eta_total_0p80_without_aux=mu_for_80_mesh,
    note=("with 1.5 pct bearing/seal loss the assumed total 0.80 requires mu = %.3f; the declared design mu = 0.05 gives "
          "eta_total = %.3f, i.e. the 0.80 assumption is optimistic unless mu <= %.3f") % (mu_for_80, eta_total(0.05), mu_for_80),
    coupling_mu005=ehl_hot, thermal_0p25kW=therm_025,
)

# ----------------------------------------------------------------------------- verdicts
def vd(item, method, result, criterion, verdict):
    return dict(item=item, method=method, result=result, criterion=criterion, verdict=verdict)

v_pitch_a20 = [r for r in pitch_matrix if r["u_e"] == "u_n=0.289" and r["alpha_GPa"] == 20.0 and r["Rq_case"] == "ground_0.4_hobbed_0.8_baseline"][0]
v_pitch_a25 = [r for r in pitch_matrix if r["u_e"] == "u_n=0.289" and r["alpha_GPa"] == 25.0 and r["Rq_case"] == "ground_0.4_hobbed_0.8_baseline"][0]
v_umean = [r for r in pitch_matrix if r["u_e"] == "u_mean=1.026" and r["alpha_GPa"] == 25.0 and r["Rq_case"] == "fine_0.4_0.4"][0]
f05 = flash_mu_rows[1]
verdicts = [
    vd("Kinematics / sliding speed", "v1, v2, vs=v1/cos(gamma), contact-line decomposition",
       "v1=%.3f m/s, v2=%.3f m/s, vs=%.3f m/s, u_n=%.3f m/s, vs/u_n=%.1f" % (v1, v2, vs, u_n, vs / u_n),
       "consistent with ratio i=10, gamma=9.462 deg", "PASS (kinematic check)"),
    vd("Base-oil EHL film at pitch (sump 51.7 C)", "Dowson-Higginson line contact, alpha=20-25 GPa^-1, u_e=u_n=0.289 m/s",
       "h_min=%.3f-%.3f um, h_c=%.3f-%.3f um (alpha 20-25)" % (v_pitch_a20["hmin_um"], v_pitch_a25["hmin_um"], v_pitch_a20["hc_um"], v_pitch_a25["hc_um"]),
       "h_min > 0.1 um rough-surface indicator", "PASS (thin film predicted)"),
    vd("Film ratio lambda at pitch", "lambda = h_min/Rq, Rq=sqrt(Rq1^2+Rq2^2), Ra 0.4/0.8 um baseline",
       "lambda=%.2f (alpha 20), %.2f (alpha 25); range %.2f-%.2f over all variants" % (v_pitch_a20["lam"], v_pitch_a25["lam"], min(r["lam"] for r in pitch_matrix), max(r["lam"] for r in pitch_matrix)),
       "lambda >= 1 boundary/mixed limit; >= 3 full EHL", "FAIL for full-film EHL -> BOUNDARY/MIXED; EP oil essential"),
    vd("Film ratio at root-end / worst TCA points", "DH with local R_eq, f' from TCA (4845 pts)",
       "lambda_min=%.2f, median=%.2f, max=%.2f; %.0f%% points lambda<1" % (ehl_pts["lambda_min"], ehl_pts["lambda_median"], ehl_pts["lambda_max"], ehl_pts["pct_points_lambda_lt_1"]),
       "lambda >= 1", "FAIL (boundary) -> WATCH: root-end R_eq collapse"),
    vd("Flash temperature at pitch, mu=0.03/0.05/0.07", "Jaeger moving-band full solution (Pe~1.4), u_perp=0.289 m/s, bulk=66.7 C",
       "dT_f=%.1f/%.1f/%.1f K; T_contact=%.1f/%.1f/%.1f C" % (flash_mu_rows[0]["dT_pitch_full_K"], flash_mu_rows[1]["dT_pitch_full_K"], flash_mu_rows[2]["dT_pitch_full_K"],
           T_bulk_assumed + flash_mu_rows[0]["dT_pitch_full_K"], T_bulk_assumed + flash_mu_rows[1]["dT_pitch_full_K"], T_bulk_assumed + flash_mu_rows[2]["dT_pitch_full_K"]),
       "T_contact < 250-350 C (assumed EP scuffing limit)", "PASS (analytical)"),
    vd("Flash temperature worst point (TCA) / root-end asset, mu=0.03/0.05/0.07", "Jaeger full solution on all 4845 TCA points; conservative root-end f'=52 N/mm, R=0.788 mm",
       "TCA worst dT_f=%.1f/%.1f/%.1f K; root-end asset dT_f=%.1f/%.1f/%.1f K; T_contact max=%.0f/%.0f/%.0f C (TCA) / %.0f/%.0f/%.0f C (asset)" % (
           TCA_flash["0.03"]["dT_point_max_K"], TCA_flash["0.05"]["dT_point_max_K"], TCA_flash["0.07"]["dT_point_max_K"],
           flash_mu_rows[0]["dT_root_full_K"], flash_mu_rows[1]["dT_root_full_K"], flash_mu_rows[2]["dT_root_full_K"],
           T_bulk_assumed + TCA_flash["0.03"]["dT_point_max_K"], T_bulk_assumed + TCA_flash["0.05"]["dT_point_max_K"], T_bulk_assumed + TCA_flash["0.07"]["dT_point_max_K"],
           T_bulk_assumed + flash_mu_rows[0]["dT_root_full_K"], T_bulk_assumed + flash_mu_rows[1]["dT_root_full_K"], T_bulk_assumed + flash_mu_rows[2]["dT_root_full_K"]),
       "T_contact < 250-350 C", "PASS (analytical margin) - NOT VERIFIED BY TEST"),
    vd("Mesh + total efficiency at mu=0.05", "eta=tan(gamma)/tan(gamma+atan mu), 1.5% bearing/seal loss",
       "eta_mesh=%.3f, eta_total=%.3f (mu 0.03/0.07: eta_total %.3f/%.3f)" % (row05["eta_mesh"], row05["eta_total"], eff_rows[0]["eta_total"], eff_rows[2]["eta_total"]),
       "declared eta_total = 0.80", "WATCH: 0.80 needs mu=%.3f; at mu=0.05 eta=%.3f" % (mu_for_80, row05["eta_total"])),
    vd("Thermal balance at rated T2=11.46 N.m", "loss from efficiency, linear housing hA=1.573 W/K",
       "loss=%.1f W (fixed P_in: %.1f W) vs 42 W declared; sump=%.1f C (%.1f C at fixed P_in) vs 51.7 C" % (
           row05["loss_fixedT2_W"], row05["loss_fixedPin_W"], row05["T_sump_fixedT2_C"], row05["T_sump_fixedPin_C"]),
       "sump <= 90 C", "WATCH: +%.1f K over declared; still below 90 C" % row05["dT_sump_vs_decl_fixedT2_K"]),
    vd("Film ratio with thermal feedback (mu=0.05, T_sump=%.1f C)" % T_sump_05, "DH at corrected sump temperature",
       "h_min=%.3f um, lambda=%.2f (vs %.2f at 51.7 C)" % (ehl_hot["hmin_um"], ehl_hot["lam"], v_pitch_a20["lam"]),
       "lambda >= 1", "FAIL (more boundary) -> WATCH"),
    vd("Scuffing / wear / pitting resistance", "no FZG/FeS-MA or gear test, no wear model",
       "not tested", "ISO/TR 14521 / AGMA 6016 / FZG test", "NOT VERIFIED BY TEST"),
]

# ----------------------------------------------------------------------------- plots
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})
fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2))
Ts = np.linspace(30, 95, 66)
eta_s = np.array([eta_oil(t) for t in Ts])
hm20 = np.array([dh(R_pitch, fp_pitch, e, u_n, 20.0)["hmin_um"] for e in eta_s])
hm25 = np.array([dh(R_pitch, fp_pitch, e, u_n, 25.0)["hmin_um"] for e in eta_s])
hmu = np.array([dh(R_pitch, fp_pitch, e, u_mean, 20.0)["hmin_um"] for e in eta_s])
ax[0].plot(Ts, hm20, "b-", lw=2, label="h_min  a=20, u_n=0.289")
ax[0].plot(Ts, hm25, "b--", lw=1.5, label="h_min  a=25, u_n=0.289")
ax[0].plot(Ts, hmu, "c-.", lw=1.5, label="h_min  a=20, u_mean=1.026 (upper bound)")
hc20 = np.array([dh(R_pitch, fp_pitch, e, u_n, 20.0)["hc_um"] for e in eta_s])
ax[0].plot(Ts, hc20, "k:", lw=1.2, label="h_c  a=20, u_n=0.289")
ax[0].axvline(T_oil_decl, color="gray", ls="--", lw=1); ax[0].text(T_oil_decl + 0.6, 0.20, "sump 51.7 C", color="gray", fontsize=8)
ax[0].set_xlabel("oil temperature (C)"); ax[0].set_ylabel("film thickness (um)")
ax[0].set_title("DH film at pitch (R=6.92 mm, f'=34 N/mm, VG220)"); ax[0].legend(fontsize=7.5)
for y, c, lab in ((1.0, "orange", "lambda=1 (boundary/mixed)"), (3.0, "green", "lambda=3 (full EHL)")):
    ax[1].axhline(y, color=c, ls="--", lw=1); ax[1].text(31, y + 0.06, lab, color=c, fontsize=8)
ax[1].plot(Ts, hm20 / Rq_base, "b-", lw=2, label="Rq=1.12 um (Ra 0.4/0.8)")
ax[1].plot(Ts, hm20 / Rq_vals["fine_0.4_0.4"], "b:", lw=1.3, label="Rq=0.71 um (Ra 0.4/0.4)")
ax[1].plot(Ts, hm20 / Rq_vals["coarse_0.8_1.6"], "b-.", lw=1.3, label="Rq=2.24 um (Ra 0.8/1.6)")
ax[1].plot(Ts, hm25 / Rq_base, "r--", lw=1.2, label="a=25, Rq=1.12 um")
ax[1].axvline(T_oil_decl, color="gray", ls="--", lw=1)
ax[1].axvline(T_sump_05, color="red", ls=":", lw=1); ax[1].text(T_sump_05 - 1.0, 1.32, "sump %.1f C\n(mu=0.05)" % T_sump_05, color="red", fontsize=7.5, ha="right")
ax[1].set_xlabel("oil temperature (C)"); ax[1].set_ylabel("lambda = h_min / Rq"); ax[1].set_ylim(0, 2.2)
ax[1].set_title("Film ratio lambda at pitch (alpha=20 unless noted)"); ax[1].legend(fontsize=7.5, loc="upper right")
fig.tight_layout(); fig.savefig(os.path.join(BASE, "film_lambda.png"), dpi=150); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2))
ax[0].plot(x_p / b_pitch, prof_pitch, "b-", lw=2, label="pitch: R=6.92 mm, f'=34, p0=354 MPa")
ax[0].plot(x_r / b_root, prof_root, "r-", lw=2, label="root-end: R=0.79 mm, f'=52, p0=1300 MPa")
ax[0].set_xlabel("position across Hertz band, x/b (-)"); ax[0].set_ylabel("flash temperature rise (K)")
ax[0].set_title("Jaeger moving-band flash rise, mu=0.05"); ax[0].legend(fontsize=7.5)
locs = ["pitch\n(R=6.92, f'=34)", "TCA worst\npoint", "root-end\n(R=0.79, f'=52)"]
xb = np.arange(3); wbar = 0.25
for j, mu in enumerate((0.03, 0.05, 0.07)):
    vals = [flash_mu_rows[j]["dT_pitch_full_K"], TCA_flash[str(mu)]["dT_point_max_K"], flash_mu_rows[j]["dT_root_full_K"]]
    ax[1].bar(xb + (j - 1) * wbar, [T_bulk_assumed + v for v in vals], wbar, bottom=None,
              label="mu=%.2f (dT_f %.0f-%.0f K)" % (mu, min(vals), max(vals)), alpha=0.85)
ax[1].axhline(250, color="r", ls="--", lw=1.5); ax[1].text(2.1, 255, "assumed EP limit, low 250 C", color="r", fontsize=7.5, ha="right")
ax[1].axhline(350, color="darkred", ls=":", lw=1.2); ax[1].text(2.1, 355, "assumed EP limit, high 350 C", color="darkred", fontsize=7.5, ha="right")
ax[1].set_xticks(xb); ax[1].set_xticklabels(locs, fontsize=8); ax[1].set_ylabel("max contact temperature (C)")
ax[1].set_ylim(0, 400); ax[1].set_title("Contact temperature = bulk (%.1f C) + flash" % T_bulk_assumed); ax[1].legend(fontsize=7.5, loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(BASE, "flash_temp.png"), dpi=150); plt.close(fig)

# ----------------------------------------------------------------------------- JSON out
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)): return float(o)
    return o

RES = clean(dict(
    meta=dict(project="GB-100 worm gearbox, ZA worm 2-start LH m=2 q=12 z2=20, a=32 mm",
              script="calc_lubrication.py", revision="lub-1", date="2026-12-23",
              engine="Python/numpy/scipy offline; no Inventor",
              inputs=dict(P_in_W=P_in, n1_rpm=n1, n2_rpm=n2, T2_Nm=T2, eta_assumed=eta_assumed,
                          P_loss_decl_W=P_loss_decl, dT_decl_K=dT_decl, hA_W_perK=hA, T_oil_decl_C=T_oil_decl,
                          T_amb_C=T_amb, T_limit_C=T_limit, oil=oil),
              disclaimer=("Offline engineering estimates from assumed material/tribological data (alpha, Ra, mu, bulk-to-sump rise, "
                          "scuffing limit, housing conductance). No EHL solver, no thermal FEA, no hardware test.")),
    kinematics=kin, viscosity=visc,
    ehl=dict(equations=dict(hmin="2.65*R*U^0.70*G^0.54*W^-0.13", hc="2.69*R*U^0.67*G^0.53*W^-0.067",
                            U="eta0*u_e/(E*R)", G="alpha*E*", W="f'/(E*R)", E_star_Pa=E_star, T_oil_C=T_oil_decl,
                            eta0_Pas=eta0, u_e_primary_m_s=u_n, u_e_alt_m_s=u_mean),
             Rq_cases_um=Rq_vals, Rq_baseline_um=Rq_base, Rq_formula="Rq=1.25*Ra; Rq=sqrt(Rq1^2+Rq2^2)",
             cases=ehl_table, pitch_matrix=pitch_matrix, temperature_sweep=temp_sweep, tca_points=ehl_pts),
    flash=flash, efficiency=efficiency, verdicts=verdicts,
))
json.dump(RES, open(os.path.join(BASE, "lubrication_results.json"), "w"), indent=1)

# ----------------------------------------------------------------------------- console summary
print("kin:", {k: round(v, 4) for k, v in kin.items() if isinstance(v, float)})
print("visc at 40/51.7/70/90:", [round(nu_oil(t), 1) for t in (40, T_oil_decl, 70, 90)], "eta0", round(eta0, 4))
print("DH pitch a20: hmin %.3f hc %.3f lambda %.2f | a25: hmin %.3f lambda %.2f" % (v_pitch_a20["hmin_um"], v_pitch_a20["hc_um"], v_pitch_a20["lam"], v_pitch_a25["hmin_um"], v_pitch_a25["lam"]))
print("pitch matrix:")
for r in pitch_matrix: print("  ", r["u_e"], r["alpha_GPa"], r["Rq_case"], "Rq %.2f hmin %.3f hc %.3f lam %.2f %s" % (r["Rq_um"], r["hmin_um"], r["hc_um"], r["lam"], r["regime"]))
print("EHL cases:")
for r in ehl_table:
    a = r["alpha_20"]; b = r["alpha_25"]
    print("  %-34s hmin20 %.3f lam20 %.2f | hmin25 %.3f lam25 %.2f | hc20 %.3f" % (r["case"], a["hmin_um"], a["lambda_baseline"], b["hmin_um"], b["lambda_baseline"], a["hc_um"]))
print("TCA pts lambda: min %.2f med %.2f max %.2f pct<1 %.1f" % (ehl_pts["lambda_min"], ehl_pts["lambda_median"], ehl_pts["lambda_max"], ehl_pts["pct_points_lambda_lt_1"]))
print("flash: Pe", {k: round(v, 2) for k, v in pe.items()}, "b_pitch %.4f mm b_root %.4f mm p0_root %.1f MPa" % (b_pitch_mm, b_root_mm, p0_root))
print("  convergence N->F:", [(n, round(f, 8)) for n, f in conv])
for r in flash_mu_rows: print("  mu %.2f: pitch full %.1f K (hp %.1f), root full %.1f K (hp %.1f)" % (r["mu"], r["dT_pitch_full_K"], r["dT_pitch_highPe_K"], r["dT_root_full_K"], r["dT_root_highPe_K"]))
for mu in ("0.03", "0.05", "0.07"):
    t = TCA_flash[mu]; print("  TCA mu %s: point max %.1f K at th %.0f R %.2f f' %.1f; phase max all mean %.1f; interior max %.1f mean %.1f" % (mu, t["dT_point_max_K"], t["dT_point_max_at"]["theta_deg"], t["dT_point_max_at"]["R_eq_mm"], t["dT_point_max_at"]["fprime_N_mm"], t["dT_phase_max_all"]["mean"], t["dT_phase_max_interior"]["max"], t["dT_phase_max_interior"]["mean"]))
for r in fric_rows: print("  fric integral mu %.2f: Fn %.1f N, P %.1f W (%.1f W at 0.25 kW), %.1f%% of Pin" % (r["mu"], r["Fn_mean_N"], r["P_friction_W"], r["P_friction_0p25kW_W"], r["share_of_Pin_pct"]))
print("efficiency: mu for eta_total 0.80 = %.4f (mesh only %.4f)" % (mu_for_80, mu_for_80_mesh))
for r in eff_rows: print("  mu %.2f: eta_mesh %.4f eta_total %.4f | fixed Pin loss %.1f W Ts %.1f C | fixed T2 Pin %.1f W loss %.1f W Ts %.1f C" % (r["mu"], r["eta_mesh"], r["eta_total"], r["loss_fixedPin_W"], r["T_sump_fixedPin_C"], r["P_in_fixedT2_W"], r["loss_fixedT2_W"], r["T_sump_fixedT2_C"]))
print("hot sump mu=0.05:", {k: round(v, 3) if isinstance(v, float) else v for k, v in ehl_hot.items()})
print("0.25 kW friction thermal:", therm_025)
