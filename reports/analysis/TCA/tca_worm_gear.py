# -*- coding: utf-8 -*-
"""
tca_worm_gear.py - Conjugate worm/wheel profile & tooth contact analysis (TCA), GB-100 Rev C (priority 2).

Engine: _core.py (ZA worm flank envelope in the wheel body frame under the meshing condition n . v_rel = 0;
worm geometry AS BUILT in 05a_Input_Shaft.ipt: 2-start LH ZA worm, m_ax = 2 mm, q = 12, d1 = 24, da1 = 28,
df1 = 19.2, axial profile angle 20 deg, groove half-width at pitch pi*m/4 + B/2 = 1.7608 mm, threaded length 28).
Contact points at worm phase theta are the envelope points satisfying n . v_rel = 0 (_core.segments_at).
Stress samples (180 phases x 17 curvature stations at P = 0.21 kW) were pre-computed by _explore32.py and
saved in _stress_pts.npy / _stress_theta.npy; this script post-processes them and regenerates the geometry
scan, the CAD comparison, the JSON results and the 4 figures. Run:  python tca_worm_gear.py
"""
import os, sys, math, json, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TCA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TCA)
from _core import *   # noqa

T0 = time.time()
RES = {}

# ---------------------------------------------------------------- delivered CAD wheel flank (ext_gear_lib.wheel_outline)
TAN20 = math.tan(math.radians(20.0))
RB = R2 * math.cos(math.radians(20.0))
SP = math.pi * M_AX / 2.0 - BACKLASH / 2.0     # CAD tooth thickness at pitch = pi*m/2 - B/2 = 2.9516 mm
PITCH = 2.0 * math.pi / Z2


def half_tooth_cad(rho):
    rho = np.asarray(rho, float)
    hi = (SP / 2.0 - (rho - R2) * TAN20) / rho
    lo = (SP / 2.0 - (RB - R2) * TAN20) / RB
    return np.where(rho >= RB, hi, lo)


def space_half_cad(rho):
    """Half angle of the CAD tooth SPACE (pitch/2 - half tooth angle), rad."""
    return PITCH / 2.0 - half_tooth_cad(rho)


def cad_margin(rho, beta_rel):
    """CAD tooth half-angle minus envelope flank half-angle (rad).
    The envelope centre in _core is a TOOTH centre: the envelope contact points lie on the conjugate tooth
    flank at half-angle |beta_rel| (zero backlash; tooth thickness = worm groove width including B).
    > 0 : delivered CAD tooth is thinner than the envelope tooth -> extra backlash clearance
    < 0 : envelope tooth is thinner than the CAD tooth (would overlap CAD tooth in the normalized frame)."""
    return half_tooth_cad(rho) - np.abs(wrap_pi(beta_rel))


# ---------------------------------------------------------------- 1) geometry / contact scan
def geometry_scan(n_theta=360, n_psi=2881, n_range=range(-5, 4), min_len=0.05):
    rows = []
    pts_plot = []
    for it in range(n_theta):
        th = math.pi * it / n_theta
        segs = segments_at(th, 1.0, n_range, npsi=n_psi)
        Ltot = sum(sg["length"] for sg in segs)
        ms = set(sg["m"] for sg in segs if sg["length"] >= min_len)
        ms2 = set(sg["m"] for sg in segs if sg["length"] >= 2.0)
        Lbig = sum(sg["length"] for sg in segs if sg["length"] >= 2.0)
        margins = []
        for sg in segs:
            if sg["length"] < min_len:
                continue
            mg = cad_margin(sg["rho"], sg["beta_rel"])
            margins.append(mg)
            if it % 15 == 0:
                step = max(1, len(sg["r"]) // 25)
                for k in range(0, len(sg["r"]), step):
                    pts_plot.append((math.degrees(th), float(sg["Y"][k]), float(sg["rho"][k]),
                                     math.degrees(float(sg["beta_rel"][k])), float(mg[k] * sg["rho"][k]),
                                     float(sg["length"]), float(math.degrees(mg[k]))))
        mg = np.concatenate(margins) if margins else np.array([np.nan])
        rows.append(dict(theta_deg=math.degrees(th), Ltot=Ltot, Lbig=Lbig, nseg=len(segs),
                         nspaces=len(ms), nspaces_big=len(ms2),
                         margin_min_deg=float(math.degrees(np.nanmin(mg))),
                         margin_max_deg=float(math.degrees(np.nanmax(mg))),
                         margin_mean_deg=float(math.degrees(np.nanmean(mg)))))
    return rows, pts_plot


print("geometry scan ...")
rows, pts_plot = geometry_scan()
AR = {k: np.array([r[k] for r in rows]) for k in rows[0]}
geo = dict(
    n_theta=len(rows), theta_step_deg=180.0 / len(rows),
    L_mean_mm=float(AR["Ltot"].mean()), L_min_mm=float(AR["Ltot"].min()), L_max_mm=float(AR["Ltot"].max()),
    Lbig_mean_mm=float(AR["Lbig"].mean()),
    nspaces_mean=float(AR["nspaces"].mean()), nspaces_min=int(AR["nspaces"].min()), nspaces_max=int(AR["nspaces"].max()),
    nspaces_big_mean=float(AR["nspaces_big"].mean()),
    nspaces_hist={str(int(k)): int(v) for k, v in zip(*np.unique(AR["nspaces"], return_counts=True))},
    contact_ratio_mean=float(AR["nspaces"].mean()),
    nseg_mean=float(AR["nseg"].mean()),
    cad_min_margin_deg=float(AR["margin_min_deg"].min()), cad_margin_deg_min_per_phase=float(AR["margin_min_deg"].mean()),
    cad_max_margin_deg=float(AR["margin_max_deg"].max()),
)
RES["geometry"] = geo
print(json.dumps(geo, indent=1))

PP = np.array(pts_plot)   # [theta_deg, Y, rho, beta_rel_deg, margin_mm, seg_len, margin_deg]
RES["cad_margin"] = dict(
    n_points=int(len(PP)),
    margin_mm_min=float(PP[:, 4].min()), margin_mm_max=float(PP[:, 4].max()), margin_mm_mean=float(PP[:, 4].mean()),
    margin_mm_min_abs_neg=float(PP[PP[:, 4] < 0][:, 4].min()) if (PP[:, 4] < 0).any() else 0.0,
    neg_points=int((PP[:, 4] < 0).sum()), pos_points=int((PP[:, 4] > 0).sum()),
    margin_deg_min=float(PP[:, 6].min()), margin_deg_max=float(PP[:, 6].max()),
)
print("CAD margin:", RES["cad_margin"])

# pitch point CAD comparison (r=12, psi=-90 deg -> rho=20, brel=5.044 deg)
th_p = float(theta_envelope(np.array([12.0]), np.array([-math.pi / 2]), 1.0, 0.0)[0])
rp_ = curvature_point(12.0, -math.pi / 2, th_p, 1.0, 0.0)
E_pitch = envelope_map(np.array([12.0]), np.array([-math.pi / 2]), 1.0, 0.0)
_beta = float(E_pitch["beta"][0]); _Y = float(E_pitch["Y"][0]); _rho = float(E_pitch["rho"][0])
_m_rel = round((_beta - (SPACE_CENTER_TOP + HELIX_K_WHEEL * _Y)) / PITCH_ANG)
_brel = _beta - (SPACE_CENTER_TOP + HELIX_K_WHEEL * _Y + _m_rel * PITCH_ANG)
_pm = float(cad_margin(np.array([_rho]), np.array([_brel]))[0])
RES["pitch_point_cad"] = dict(rho_mm=_rho, beta_rel_deg=math.degrees(_brel), cad_tooth_half_deg=math.degrees(float(half_tooth_cad(_rho))),
                              margin_deg=math.degrees(_pm), margin_mm=_pm * _rho)
print("pitch CAD:", RES["pitch_point_cad"])

# ---------------------------------------------------------------- 2) stress post-processing (arrays from _explore32)
pts = np.load(os.path.join(TCA, "_stress_pts.npy"))
W = np.load(os.path.join(TCA, "_stress_theta.npy"))
th_deg = W[:, 0]
p0_all_phase = W[:, 1]
segs = {}
for row in pts:
    key = (round(float(row[0]), 6), int(row[1]), int(row[2]))
    segs.setdefault(key, []).append(row)
interior = []
seg_len = {}
for key, lst in segs.items():
    a = np.array(lst)
    L = float(a[:, 5].max())
    seg_len[key] = L
    frac = a[:, 5] / max(L, 1e-9)
    keep = (frac >= 0.10) & (frac <= 0.90) & (L >= 2.0)
    for r in a[keep]:
        interior.append(r)
IN = np.array(interior)
p_all = pts[:, 7]
p_int = IN[:, 7]
ph_int = {}
for row in IN:
    t = round(math.degrees(float(row[0])), 3)
    ph_int.setdefault(t, []).append(float(row[7]))
pi_vals = np.array([max(v) for v in ph_int.values()])
big_seg_mask = np.array([seg_len[(round(float(r[0]), 6), int(r[1]), int(r[2]))] >= 2.0 for r in pts])
scale25 = math.sqrt(0.25 / 0.21)
kmax = int(np.argmax(p_all))
kr = int(np.argmax(p_int))
f_pitch = float(np.median(pts[:, 9]))
stress = dict(
    P_kW=0.21, T2_Nm=11.46, n_phases=int(len(th_deg)), n_points=int(len(pts)), n_interior_points=int(len(pts[big_seg_mask])),
    p0_max_all_MPa=float(p_all.max()),
    p0_max_all_at=dict(theta_deg=math.degrees(float(pts[kmax, 0])), Y_mm=float(pts[kmax, 3]), rho_mm=float(pts[kmax, 4]),
                       R_eq_mm=float(pts[kmax, 6]), seg_len_mm=float(seg_len[(round(float(pts[kmax, 0]), 6), int(pts[kmax, 1]), int(pts[kmax, 2]))])),
    p0_mean_all_MPa=float(p_all.mean()),
    p0_max_seg_ge2mm_MPa=float(p_all[big_seg_mask].max()),
    p0_max_interior_MPa=float(p_int.max()),
    p0_max_interior_at=dict(theta_deg=math.degrees(float(IN[kr, 0])), Y_mm=float(IN[kr, 3]), rho_mm=float(IN[kr, 4]),
                            R_eq_mm=float(IN[kr, 6]), fprime_N_mm=float(IN[kr, 9]), bhalf_mm=float(IN[kr, 8])),
    p0_mean_interior_MPa=float(p_int.mean()),
    p0_phase_max_all=dict(max=float(p0_all_phase.max()), mean=float(p0_all_phase.mean()), min=float(p0_all_phase.min())),
    p0_phase_max_interior=dict(max=float(pi_vals.max()), mean=float(pi_vals.mean()), min=float(pi_vals.min()), n_phases=int(len(pi_vals))),
    R_eq_range_mm=[float(pts[:, 6].min()), float(pts[:, 6].max())], R_eq_median_mm=float(np.median(pts[:, 6])),
    R_eq_interior_range_mm=[float(IN[:, 6].min()), float(IN[:, 6].max())],
    fprime_range_N_mm=[float(pts[:, 9].min()), float(pts[:, 9].max())],
    bhalf_range_mm=[float(pts[:, 8].min()), float(pts[:, 8].max())],
    scale_to_0p25kW=scale25,
    p0_max_interior_0p25kW_MPa=float(p_int.max() * scale25),
    p0_phase_max_interior_mean_0p25kW_MPa=float(pi_vals.mean() * scale25),
    p0_phase_max_all_max_0p25kW_MPa=float(p0_all_phase.max() * scale25),
    pitch_point=dict(R_eq_mm=float(rp_["R_eq"]), krel=float(rp_["krel"]), brel_deg=math.degrees(_brel),
                     p0_at_median_fprime_MPa=float(math.sqrt(f_pitch * E_STAR / (math.pi * rp_["R_eq"]))),
                     p0_at_fprime_pitch_MPa=float(math.sqrt(float(pts[np.argmin(np.abs(pts[:, 0] - (th_p % math.pi))), 9]) * E_STAR / (math.pi * rp_["R_eq"]))),
                     fprime_median_N_mm=f_pitch),
)
RES["stress"] = stress
print(json.dumps(stress, indent=1))

# ---------------------------------------------------------------- 3) plots
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})
col = plt.cm.viridis(np.linspace(0, 1, 6))

# fig1: contact lines in (beta_rel, rho) + across face (Y, rho) vs CAD space flank
fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
for i, thd in enumerate([0, 30, 60, 90, 120, 150]):
    th = math.radians(thd)
    for sg in segments_at(th, 1.0, range(-5, 4), npsi=2881):
        if sg["length"] < 0.05:
            continue
        axs[0].plot(np.degrees(sg["beta_rel"]), sg["rho"], color=col[i], lw=1.8)
        axs[1].plot(sg["Y"], sg["rho"], color=col[i], lw=1.8)
    axs[0].plot([], [], color=col[i], lw=1.8, label="theta=%d deg" % thd)
    axs[1].plot([], [], color=col[i], lw=1.8, label="theta=%d deg" % thd)
rr = np.linspace(float(RF2), float(RA2), 80)
hs_deg = np.degrees(space_half_cad(rr))
ha_deg_plot = np.degrees(half_tooth_cad(rr))
axs[0].plot(ha_deg_plot, rr, "r--", lw=1.6, label="CAD tooth flank +/- (delivered)")
axs[0].plot(-ha_deg_plot, rr, "r--", lw=1.6)
axs[0].set_xlabel("flank angle relative to tooth-space centre beta_rel (deg)")
axs[0].set_ylabel("wheel radius rho (mm)")
axs[0].set_title("Conjugate tooth flank lines vs delivered CAD tooth flank")
axs[0].legend(fontsize=7, ncol=2, loc="lower right")
axs[0].set_ylim(17.4, 21.4)
axs[1].set_xlabel("wheel face coordinate Y (mm)")
axs[1].set_ylabel("wheel radius rho (mm)")
axs[1].set_title("Contact lines across wheel face width (b2 = 18 mm)")
axs[1].legend(fontsize=7, ncol=2, loc="lower right")
axs[1].set_ylim(17.4, 21.4)
axs[1].set_xlim(-10, 10)
fig.tight_layout()
fig.savefig(os.path.join(TCA, "fig1_contact_lines.png"), dpi=130)
plt.close(fig)

# fig2: contact line length & active tooth spaces
fig, ax1 = plt.subplots(figsize=(10, 4.0))
ax1.plot(AR["theta_deg"], AR["Ltot"], "b-", lw=1.6, label="total contact line length (mm)")
ax1.plot(AR["theta_deg"], AR["Lbig"], "c--", lw=1.2, label="length of lines >= 2 mm")
ax1.set_xlabel("worm phase theta (deg) over one wheel tooth pitch (180 deg)")
ax1.set_ylabel("contact line length (mm)", color="b")
ax1.set_xlim(0, 180)
ax2 = ax1.twinx()
ax2.plot(AR["theta_deg"], AR["nspaces"], "r-", lw=1.0, alpha=0.8, label="active tooth spaces N")
ax2.set_ylabel("simultaneously contacting tooth spaces", color="r")
ax2.set_ylim(0.5, 2.5)
ax2.grid(False)
h1, l1 = ax1.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax1.legend(h1 + h2, l1 + l2, loc="lower center", fontsize=8, ncol=3)
ax1.set_title("Contact ratio: mean active tooth spaces %.2f (min %d, max %d); mean line length %.1f mm" % (
    geo["nspaces_mean"], geo["nspaces_min"], geo["nspaces_max"], geo["L_mean_mm"]))
fig.tight_layout()
fig.savefig(os.path.join(TCA, "fig2_contact_ratio.png"), dpi=130)
plt.close(fig)

# fig3: Hertz stress
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
axs[0].plot(th_deg, p0_all_phase, color="0.55", lw=1.2, label="per-phase max, all sampled points (incl. line ends)")
xk = sorted(ph_int.keys())
axs[0].plot(xk, [max(ph_int[k]) for k in xk], "r-", lw=1.5, label="per-phase max, interior (len>=2 mm, 10-90% of line)")
axs[0].axhline(stress["p0_max_interior_MPa"] * scale25, color="r", ls=":", lw=1.0,
               label="interior max at 0.25 kW ref = %.0f MPa" % (stress["p0_max_interior_MPa"] * scale25))
axs[0].set_xlabel("worm phase theta (deg)")
axs[0].set_ylabel("max Hertzian pressure p0 (MPa) at 0.21 kW")
axs[0].set_title("Hertzian line-contact pressure, P=0.21 kW\n(over one wheel tooth pitch)", fontsize=9)
axs[0].set_xlim(0, 180)
axs[0].legend(fontsize=7.5)
sc = axs[1].scatter(pts[:, 3], pts[:, 7], c=np.degrees(pts[:, 0]), s=4, cmap="viridis", alpha=0.6)
axs[1].set_xlabel("wheel face coordinate Y (mm)")
axs[1].set_ylabel("p0 (MPa) at sampled points")
axs[1].set_title("Hertz pressure along contact lines (colour = theta)", fontsize=9)
cb = fig.colorbar(sc, ax=axs[1]); cb.set_label("theta (deg)")
axs[1].set_xlim(-10, 10)
fig.tight_layout()
fig.savefig(os.path.join(TCA, "fig3_hertz_stress.png"), dpi=130)
plt.close(fig)

# fig4: CAD margin
fig, axs = plt.subplots(1, 2, figsize=(11, 4.0))
sc = axs[0].scatter(PP[:, 2], PP[:, 4], c=PP[:, 1], s=6, cmap="plasma", alpha=0.7)
axs[0].axhline(0.0, color="k", lw=1.0)
axs[0].set_xlabel("wheel radius rho (mm)")
axs[0].set_ylabel("CAD tooth half-angle - envelope flank (mm)")
axs[0].set_title("Delivered CAD straight-flank wheel vs conjugate envelope")
cb = fig.colorbar(sc, ax=axs[0]); cb.set_label("wheel face Y (mm)")
axs[1].hist(PP[:, 4], bins=40, color="steelblue")
axs[1].axvline(0.0, color="k", lw=1.0)
axs[1].set_xlabel("CAD tooth flank - envelope flank (mm)")
axs[1].set_ylabel("sampled contact points")
axs[1].set_title("CAD-vs-envelope flank offset (min %.3f, max %.3f mm)" % (PP[:, 4].min(), PP[:, 4].max()))
fig.tight_layout()
fig.savefig(os.path.join(TCA, "fig4_cad_vs_conjugate.png"), dpi=130)
plt.close(fig)

# ---------------------------------------------------------------- 4) json
RES["worm_gear_data"] = dict(M_AX=M_AX, Q=Q_D, Z1=Z1, Z2=Z2, RATIO=RATIO, A_C=A_C, D1=D1, RA1=RA1, RF1=RF1,
                             D2=D2, RA2=RA2, RF2=RF2, B1=B1, B2=B2, LEAD=LEAD, GAMMA_DEG=math.degrees(GAMMA),
                             BACKLASH=BACKLASH, GROOVE_HALF_PITCH=GROOVE_HALF_PITCH, ALPHA_X_DEG=ALPHA_X_DEG,
                             E_STAR_MPa=E_STAR)
RES["loads"] = {"0.21kW": dict(zip(("T1_Nmm", "T2_Nmm", "Ft2_N"), load_torque_kW(0.21))),
                "0.25kW": dict(zip(("T1_Nmm", "T2_Nmm", "Ft2_N"), load_torque_kW(0.25)))}
with open(os.path.join(TCA, "tca_results.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, indent=2, default=float)
# optional flank coordinate table (all contact points at 12 sampled phases)
rows_csv = ["theta_deg,Y_mm,rho_mm,r_x_mm,beta_rel_deg,cad_margin_mm"]
for thd in range(0, 180, 15):
    for sg in segments_at(math.radians(thd), 1.0, range(-5, 4), npsi=2881):
        if sg["length"] < 0.05:
            continue
        mg = cad_margin(sg["rho"], sg["beta_rel"])
        for k in range(0, len(sg["r"]), max(1, len(sg["r"]) // 20)):
            rows_csv.append("%.1f,%.4f,%.4f,%.4f,%.4f,%.5f" % (thd, sg["Y"][k], sg["rho"][k], sg["x"][k],
                                                               math.degrees(float(sg["beta_rel"][k])), float(mg[k] * sg["rho"][k])))
with open(os.path.join(TCA, "flank_coordinates.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(rows_csv) + "\n")
print("WROTE tca_results.json, flank_coordinates.csv, 4 figures; elapsed %.1f s" % (time.time() - T0))
