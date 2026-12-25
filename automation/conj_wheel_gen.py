# -*- coding: utf-8 -*-
"""conj_wheel_gen.py - TRUE CONJUGATE worm-wheel tooth outline from the TCA envelope.

Pure numpy (no Inventor COM).  Uses the TCA engine 06_Analysis/TCA/_core.py:
  E = envelope_map(r, psi, s, 0.0),  psi = -arccos(Y/r),  r in [max(|Y|, 11), 14]
  beta_local = -beta_core ; point = (rho cos(beta_local), rho sin(beta_local), Y)
Tooth centre in the wheel part frame:  a_c(z) = -90 deg - HELIX_K*z + phase_b (+ k*pitch).

Backlash: each wheel tooth flank is thinned by 0.285 mm arc (0.57 mm total circumferential
clearance against the CAD worm groove which is already widened by 0.38 mm at pitch):
  f_tooth(rho) = f_env(rho) - 0.285 / rho   [rad]
For rho below the smallest envelope rho the flank continues radially at f_tooth(rho_min) down
to RF2; above the largest envelope rho (or if the envelope stops short of RA2) it continues
radially at the top angle out to RA2.  Tip land at RA2, root arc at RF2, 20 identical teeth.

Outputs:
  work/conj_wheel_sections.json  - sections (z, points in mm, stats) for the Inventor builder
  work/conj_wheel_outline.png    - debug plot old CAD straight-flank vs new conjugate outline

Run:  python output/gearbox/scripts/conj_wheel_gen.py [--phase=<deg>]
"""
import os, sys, json, math

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
TCA = os.path.join(GB, "06_Analysis", "TCA")
WORK = os.path.join(GB, "work")
sys.path.insert(0, TCA)
sys.path.insert(0, HERE)
import _core as core
import ext_gear_lib as X

# ------------------------------------------------------------------ design constants
# Baked mesh phase of the tooth pattern.  Found empirically in the assembly (conj_phase_scan.py /
# conj_fine_scan.py against the as-built worm shaft placement PHI_W = 131 deg): with phase_b = 0 the
# zero-interference window is delta in [-0.81, +0.81] deg, centred at -0.003 deg -> phase_b = 0.000.
PHASE_B_DEG = 0.0
RA2 = 21.2                 # tooth tip radius (da2 = 42.4)
RF2 = 17.65                # tooth root radius (df2 = 35.3)
BACKLASH_HALF_ARC = 0.285  # mm arc removed from EACH flank (0.57 mm total circumferential)
N_TEETH = 20
PITCH_DEG = 360.0 / N_TEETH
N_ENV = 8                  # envelope sample points per flank (incl. both ends)
# (z_actual, Y_source): outermost 0.6 mm copied from the nearest valid section +-8.4
Z_SECTIONS = [(-9.0, -8.4), (-8.4, -8.4), (-6.3, -6.3), (-4.2, -4.2), (-2.1, -2.1),
              (0.0, 0.0), (2.1, 2.1), (4.2, 4.2), (6.3, 6.3), (8.4, 8.4), (9.0, 8.4)]
K_RAD = core.HELIX_K_WHEEL                      # rad / mm
K_DEG = math.degrees(K_RAD)                     # 0.477465 deg / mm


def wrap_pitch(x):
    """Wrap angle (rad) to nearest tooth-centre period [-pitch/2, +pitch/2]."""
    p = core.PITCH_ANG
    return (x + 0.5 * p) % p - 0.5 * p


def envelope_flank(Y, s, r_min=11.0, r_max=14.0, n_dense=4000):
    """Envelope flank curve at section Y for worm branch s (+1 = tooth -flank, -1 = +flank).
    Returns dict with dense rho / f_env(deg) and the valid flank (rho <= RA2) endpoints."""
    r = np.linspace(max(abs(Y), r_min), r_max, n_dense)
    psi = -np.arccos(np.clip(Y / r, -1.0, 1.0))
    E = core.envelope_map(r, psi, float(s), 0.0)
    rho = E["rho"]
    beta = E["beta"]
    # offset of this envelope point from the nominal tooth centre (core frame):
    # core tooth centre = SPACE_CENTER_TOP + K*Y + m*pitch ; local offset = -(beta_core - centre)
    d = wrap_pitch(beta - (core.SPACE_CENTER_TOP + K_RAD * Y))
    off_deg = -np.degrees(d)                    # local angle relative to tooth centre
    f_env = np.abs(off_deg)                     # half-thickness angle (deg)
    sign_ok = (off_deg < 0) if s > 0 else (off_deg > 0)
    valid = sign_ok & (rho >= RF2 - 1e-9) & (rho <= RA2 + 1e-9)
    if valid.sum() < 2:
        raise RuntimeError("no valid envelope flank at Y=%s s=%s (rho range %.3f..%.3f)" % (
            Y, s, rho.min(), rho.max()))
    rv, rhov, fv = r[valid], rho[valid], f_env[valid]
    # rho decreases monotonically with r -> sort by rho ascending for interpolation
    order = np.argsort(rhov)
    rho_s, f_s = rhov[order], fv[order]
    # drop duplicate rhos if any
    keep = np.concatenate([[True], np.diff(rho_s) > 1e-9])
    rho_s, f_s = rho_s[keep], f_s[keep]
    return {
        "s": int(s), "Y": float(Y),
        "r_valid": [float(rv.min()), float(rv.max())],
        "rho_valid": [float(rhov.min()), float(rhov.max())],
        "f_env_valid_deg": [float(fv.min()), float(fv.max())],
        "rho_s": rho_s, "f_s": f_s,
    }


def flank_profile(Y, s):
    """Sampled tooth flank polyline (root -> tip) for branch s, after backlash thinning.
    Returns list of (rho_mm, f_tooth_deg) from (RF2, f_root) up to (RA2, f_tip)."""
    env = envelope_flank(Y, s)
    rho_s, f_s = env["rho_s"], env["f_s"]
    rho_min = float(rho_s[0])
    rho_max = float(rho_s[-1])
    rho_hi = min(RA2, rho_max)

    def f_env(rho):
        rho_c = np.clip(rho, rho_s[0], rho_s[-1])
        return np.interp(rho_c, rho_s, f_s)

    def f_tooth(rho):
        return f_env(rho) - np.degrees(BACKLASH_HALF_ARC / rho)

    # sample the envelope in uniform rho from rho_min to rho_hi (adaptive count: avoid micro-segments
    # where the valid envelope range collapses to a sliver near the face edges, e.g. Y=+-8.4)
    span = rho_hi - rho_min
    f_root = float(f_tooth(rho_min))
    if span < 0.08:
        # envelope sliver negligible -> straight radial flank at the root angle
        return {"pts": [(RF2, f_root), (RA2, f_root)], "f_root": f_root, "f_tip": f_root,
                "rho_min": rho_min, "rho_max": rho_max, "env": env}
    # The flank ends at RA2: if the valid envelope stops at rho_hi < RA2 the flank continues radially
    # at constant angle f_tooth(rho_hi) out to RA2 -> fold that radial extension into the last
    # sample (at RA2, same angle) to avoid sub-micron sketch segments.
    n_env = N_ENV if span >= 0.5 else 4
    rho_pts = np.linspace(rho_min, rho_hi, n_env)
    f_pts = f_tooth(rho_pts)
    pts = [(RF2, f_root)]
    for rh, ff in zip(rho_pts[:-1], f_pts[:-1]):
        pts.append((float(rh), float(ff)))
    pts.append((RA2, float(f_pts[-1])))
    f_tip = float(f_pts[-1])
    if min(p[1] for p in pts) <= 0.0:
        raise RuntimeError("non-positive tooth half-angle at Y=%s s=%s" % (Y, s))
    # segment-length sanity (avoid degenerate sketch lines)
    for i in range(1, len(pts)):
        dl = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        if dl < 1e-4:
            raise RuntimeError("degenerate flank segment %.6f at Y=%s s=%s idx %d" % (dl, Y, s, i))
    return {"pts": pts, "f_root": f_root, "f_tip": float(f_tip), "rho_min": rho_min,
            "rho_max": rho_max, "env": env}


def section_outline(Y, phase_b_deg):
    """Closed 2D polygon (mm) for one wheel section at axial position Y (source geometry Y)."""
    minus = flank_profile(Y, +1.0)   # s=+1 : tooth -flank (angle a_c - f)
    plus = flank_profile(Y, -1.0)    # s=-1 : tooth +flank (angle a_c + f)
    ac0 = -90.0 + phase_b_deg - K_DEG * Y
    pts = []
    for k in range(N_TEETH):
        ac = ac0 + k * PITCH_DEG
        # -flank root -> tip (angle ac - f, increasing angle)
        for rh, ff in minus["pts"]:
            a = math.radians(ac - ff)
            pts.append((rh * math.cos(a), rh * math.sin(a)))
        # tip arc at RA2: from (ac - f_tip_minus) to (ac + f_tip_plus)
        a0 = ac - minus["f_tip"]
        a1 = ac + plus["f_tip"]
        for t in (1.0 / 3.0, 2.0 / 3.0, 1.0):
            a = math.radians(a0 + (a1 - a0) * t)
            pts.append((RA2 * math.cos(a), RA2 * math.sin(a)))
        # +flank tip -> root (angle ac + f, decreasing) : skip the first (tip) point = tip arc endpoint
        for rh, ff in reversed(plus["pts"][:-1]):
            a = math.radians(ac + ff)
            pts.append((rh * math.cos(a), rh * math.sin(a)))
        # root arc at RF2 to the next tooth's -flank root (interior points only)
        b0 = ac + plus["f_root"]
        b1 = ac + PITCH_DEG - minus["f_root"]
        if b1 <= b0:
            raise RuntimeError("root arc negative at Y=%s k=%d: %.3f -> %.3f" % (Y, k, b0, b1))
        for t in (1.0 / 3.0, 2.0 / 3.0):
            a = math.radians(b0 + (b1 - b0) * t)
            pts.append((RF2 * math.cos(a), RF2 * math.sin(a)))
    # reject degenerate consecutive points (Inventor sketch lines must have real length)
    for i in range(len(pts)):
        q0 = pts[i]; q1 = pts[(i + 1) % len(pts)]
        dl = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        if dl < 1e-3:
            raise RuntimeError("degenerate outline segment %.6f mm at Y=%s idx %d" % (dl, Y, i))
    return pts, {"minus": minus, "plus": plus, "ac0": ac0}


def shoelace_area(pts):
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts])
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def tooth_profile(Y, phase_b_deg, r_in=16.5):
    """Single-tooth closed polygon at section Y (tooth k=0, centre at a_c = -90 + phase - K*Y).
    The profile carries a foot down to r_in < hub radius 17 so the lofted tooth unions cleanly
    with the rim cylinder (r = RF2, z -9..+9) when circular-patterned 20x."""
    minus = flank_profile(Y, +1.0)   # s=+1 : tooth -flank (angle a_c - f)
    plus = flank_profile(Y, -1.0)    # s=-1 : tooth +flank (angle a_c + f)
    ac = -90.0 + phase_b_deg - K_DEG * Y
    pts = []

    def pol(r, a_deg):
        a = math.radians(a_deg)
        return (r * math.cos(a), r * math.sin(a))

    pts.append(pol(r_in, ac - minus["f_root"]))
    for rh, ff in minus["pts"]:
        pts.append(pol(rh, ac - ff))
    a0 = ac - minus["f_tip"]; a1 = ac + plus["f_tip"]
    for t in (1.0 / 3.0, 2.0 / 3.0, 1.0):
        pts.append(pol(RA2, a0 + (a1 - a0) * t))
    for rh, ff in reversed(plus["pts"][:-1]):
        pts.append(pol(rh, ac + ff))
    pts.append(pol(r_in, ac + plus["f_root"]))
    for i in range(len(pts)):
        q0 = pts[i]; q1 = pts[(i + 1) % len(pts)]
        dl = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        if dl < 1e-3:
            raise RuntimeError("degenerate tooth segment %.6f mm at Y=%s idx %d" % (dl, Y, i))
    return pts, minus, plus, ac


def main():
    phase = PHASE_B_DEG
    for a in sys.argv[1:]:
        if a.startswith("--phase="):
            phase = float(a.split("=", 1)[1])

    sections = []
    print("CONJUGATE WHEEL GENERATOR  phase_b=%.4f deg  RA2=%.2f RF2=%.2f backlash_half=%.3f mm arc" % (
        phase, RA2, RF2, BACKLASH_HALF_ARC))
    for z_act, Y in Z_SECTIONS:
        pts, meta = section_outline(Y, phase)
        area = shoelace_area(pts)
        rmin = min(math.hypot(*p) for p in pts)
        rmax = max(math.hypot(*p) for p in pts)
        tpts, tminus, tplus, tac = tooth_profile(Y, phase)
        sections.append({
            "z_mm": z_act, "y_source_mm": Y, "n_points": len(pts),
            "area_mm2": round(area, 4), "r_min_mm": round(rmin, 4), "r_max_mm": round(rmax, 4),
            "points": [[round(p[0], 6), round(p[1], 6)] for p in pts],
            "tooth_points": [[round(p[0], 6), round(p[1], 6)] for p in tpts],
            "tooth_center_deg": round(tac, 5),
        })
        m, p = meta["minus"], meta["plus"]
        print("  z=%+5.1f (Ysrc=%+5.1f) pts=%d area=%.2f mm2 | -flank f %.3f..%.3f deg rho %.3f..%.3f | "
              "+flank f %.3f..%.3f deg rho %.3f..%.3f" % (
                  z_act, Y, len(pts), area,
                  m["f_root"], m["f_tip"], m["rho_min"], m["rho_max"],
                  p["f_root"], p["f_tip"], p["rho_min"], p["rho_max"]))
        if z_act == 0.0:
            # pitch-radius thickness check
            def f_at(prof, rho):
                xs = [q[0] for q in prof["pts"]]; ys = [q[1] for q in prof["pts"]]
                return float(np.interp(rho, xs, ys))
            fm = f_at(m, 20.0); fp = f_at(p, 20.0)
            thr = 20.0 * math.radians(fm + fp)
            print("    z=0 pitch rho=20: f- = %.4f deg, f+ = %.4f deg -> tooth thickness %.4f mm (target 2.9516)" % (
                fm, fp, thr))
            pitch_thickness_mm = thr
            f_root0 = (m["f_root"], p["f_root"])

    # volume / mass estimate by trapezoidal integration of section areas over z (solid rim part only,
    # bore/hub/keyway not subtracted -> just a sanity estimate of the toothed blank)
    zs = [s["z_mm"] for s in sections]; ar = [s["area_mm2"] for s in sections]
    vol_teeth_est = float(np.trapezoid(ar, zs))
    print("  toothed blank volume (trapezoid over sections) = %.1f mm3" % vol_teeth_est)

    # stats: max radial extent / point count
    all_pts = [p for s in sections for p in s["points"]]
    xs = [p[0] for p in all_pts]; ys = [p[1] for p in all_pts]
    stats = {
        "phase_b_deg": phase, "RA2_mm": RA2, "RF2_mm": RF2, "backlash_half_arc_mm": BACKLASH_HALF_ARC,
        "n_teeth": N_TEETH, "pitch_deg": PITCH_DEG, "n_env_per_flank": N_ENV,
        "n_sections": len(sections), "points_per_section": len(sections[0]["points"]),
        "tooth_points_per_section": [len(s["tooth_points"]) for s in sections],
        "build_method": "single-tooth loft (11 sections) + 20x circular pattern on RF2 rim cylinder",
        "section_area_mm2": {("%+.1f" % s["z_mm"]): s["area_mm2"] for s in sections},
        "blank_volume_est_mm3": round(vol_teeth_est, 1),
        "bbox_mm": {"x": [round(min(xs), 3), round(max(xs), 3)], "y": [round(min(ys), 3), round(max(ys), 3)],
                    "z": [min(zs), max(zs)]},
        "pitch_tooth_thickness_mm_z0": round(pitch_thickness_mm, 4),
        "K_deg_per_mm": K_DEG,
    }
    out_json = os.path.join(WORK, "conj_wheel_sections.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"stats": stats, "sections": sections}, f)
    print("  wrote", out_json, "(%.1f KB)" % (os.path.getsize(out_json) / 1024.0))

    # ------------------------------------------------------------------ debug plot
    # old CAD straight-flank outline at z=0 (ext_gear_lib.wheel_outline, PHASE_G = 8.1 deg)
    zrot_old = math.radians(X.PHASE_G_DEG)
    old = X.wheel_outline(zrot_old, r_tip=RA2, r_root=RF2)
    new0 = [tuple(p) for p in sections[Z_SECTIONS.index((0.0, 0.0))]["points"]]
    old_c = old + [old[0]]; new_c = new0 + [new0[0]]
    fig, axes = plt.subplots(1, 3, figsize=(18.0, 6.0), dpi=130)
    # 1) full wheel
    ax = axes[0]
    ax.plot([p[0] for p in old_c], [p[1] for p in old_c], color="tab:orange", lw=1.2, label="old CAD straight-flank (z=0)")
    ax.plot([p[0] for p in new_c], [p[1] for p in new_c], color="tab:blue", lw=0.9, label="new conjugate (z=0)")
    ax.set_aspect("equal"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("Wheel outline z=0 (phase_b=%.2f deg; old tooth centre -72.9 deg)\nfull section" % phase)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    # 2) zoom on top teeth
    ax = axes[1]
    ax.plot([p[0] for p in old_c], [p[1] for p in old_c], color="tab:orange", lw=1.4, label="old straight-flank")
    ax.plot([p[0] for p in new_c], [p[1] for p in new_c], color="tab:blue", lw=1.2, label="new conjugate")
    ax.set_xlim(-11, 11); ax.set_ylim(16.0, 22.2); ax.set_aspect("equal"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("Zoom: top teeth (old tooth thickness at pitch == new 2.9516 mm)")
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
    # 3) polar tooth-space half-angle vs rho for both flanks at several Y (tooth centre removed)
    ax = axes[2]
    for Y in (-6.3, -2.1, 0.0, 2.1, 6.3):
        for s, ls in ((1.0, "-"), (-1.0, "--")):
            env = envelope_flank(Y, s)
            f_tooth = env["f_s"] - np.degrees(BACKLASH_HALF_ARC / env["rho_s"])
            ax.plot(env["rho_s"], f_tooth, ls, lw=1.0, label="Y=%+.1f %s" % (Y, "-flank (s=+1)" if s > 0 else "+flank (s=-1)"))
    ax.set_xlabel("wheel radius rho (mm)"); ax.set_ylabel("tooth half-angle f_tooth (deg)")
    ax.set_title("Conjugate flank half-angle (after 0.285 mm arc thinning)")
    ax.grid(alpha=0.3); ax.legend(fontsize=6, ncol=2)
    fig.tight_layout()
    out_png = os.path.join(WORK, "conj_wheel_outline.png")
    fig.savefig(out_png)
    plt.close(fig)
    print("  wrote", out_png)
    print("CONJ WHEEL GEN DONE")


if __name__ == "__main__":
    main()
