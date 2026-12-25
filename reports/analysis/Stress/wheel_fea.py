# -*- coding: utf-8 -*-
"""wheel_fea.py - independent 3D linear-elastic FEA of the delivered worm wheel (08_Worm_Wheel, CuSn12 bronze).

Pipeline: gmsh OCC import of work/fea/wheel.step -> graded 10-node? no, 4-node tet mesh ->
scikit-fem P1 vector elements -> pyamg smoothed-aggregation + CG -> element von Mises ->
ratings, equilibrium check, convergence table and contour PNGs.

Run:  python wheel_fea.py            (both mesh levels, rated + 2x peak, writes plots + JSON)
      python wheel_fea.py --quick    (coarse level only, no PNGs)
No Inventor COM.  Units: mm, N, MPa.
"""
import os
import sys
import json
import time

import numpy as np
import gmsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fea_common as fc  # noqa: E402

GEARBOX_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
TAG = "wheel"                       # output prefix (wheel_results.json, wheel_rated_mises.png ...)
TITLE = "Worm wheel GB-113 (CuSn12 bronze, E=110 GPa)"
WHEEL_STEP = os.path.join(GEARBOX_DIR, "work", "fea", "wheel.step")
OUT_JSON = os.path.join(HERE, TAG + "_results.json")

# ============================================================================ PARAMETERS
MATERIAL = {
    "part": "Worm wheel GB-113 (08_Worm_Wheel, delivered STEP work/fea/wheel.step)",
    "material": "CuSn12 bronze (homogeneous, isotropic, linear-elastic)",
    "E_MPa": 110000.0, "nu": 0.33, "density_kg_m3": 8800.0,
    "Rp0_2_MPa": 170.0, "Rm_MPa": 300.0,
}

# Rated operating point (given load case)
P_IN_KW = 0.25
N_IN_RPM = 1400.0
RATIO = 10.0
ETA = 0.80
T_IN_Nm = 2.0 * P_IN_KW * 1000.0 / (2.0 * np.pi * N_IN_RPM / 60.0) / 1000.0 * 1000.0  # = 1.705 N.m
T_IN_Nm = 9549.0 * P_IN_KW / N_IN_RPM  # 1.705 N.m
T_OUT_Nm = T_IN_Nm * RATIO * ETA       # 13.64 N.m
D2_MM = 40.0
D1_MM = 24.0
ALPHA_DEG = 20.0
FT2_N = 2.0 * (T_OUT_Nm * 1000.0) / D2_MM          # 682 N  tangential on wheel
FR2_N = FT2_N * np.tan(np.radians(ALPHA_DEG))       # 248 N  radial on wheel (toward axis)
FA2_N = 2.0 * (T_IN_Nm * 1000.0) / D1_MM            # 142 N  axial on wheel (= Ft1)
LOAD_FACTOR_PEAK = 2.0

LOAD = {
    "point": "rated worm-wheel mesh, single tooth pair at the top of the wheel (+Y direction of the PART frame)",
    "P_in_kW": P_IN_KW, "n_in_rpm": N_IN_RPM, "ratio": RATIO, "eta": ETA,
    "T_in_Nm": round(float(T_IN_Nm), 4), "T_out_Nm": round(float(T_OUT_Nm), 4),
    "Ft2_N": round(float(FT2_N), 2), "Fr2_N": round(float(FR2_N), 2), "Fa2_N": round(float(FA2_N), 2),
    # wheel part frame: axis = Z, top tooth at +Y; tangential = -X, radial toward centre = -Y, axial = +Z
    "F_vector_rated_N": [round(float(-FT2_N), 2), round(float(-FR2_N), 2), round(float(FA2_N), 2)],
    "peak_factor": LOAD_FACTOR_PEAK,
}

# Wheel geometry constants (mm / deg) - verified from the STEP section
BORE_R = 13.0                 # bore D26 -> fixed nodes = all nodes with r <= 13.02
ROOT_R = 17.65                # tooth root radius in the delivered STEP
TIP_R = 21.2                  # nominal tip radius (actual 21.2..21.75 due to loft twist)
FACE_Z = 9.0                  # teeth zone |z| <= 9; hub |z| <= 10
TOOTH_PITCH_DEG = 18.0        # z2 = 20
# tooth centre angle at z = 0: conjugate wheel tooth centres a_c(z) = -90 - K*z + k*18 deg, so the
# top tooth (k = 10) is at +90.0 deg (the old Rev C straight-flank wheel was at 89.1 deg).
TOP_TOOTH_DEG_Z0 = 90.0
TWIST_DEG_PER_MM = -0.477465  # d(theta)/dz = -HELIX_K, HELIX_K = tan(9.4623 deg)/20 rad/mm
ROOT_ZONE_R = (17.5, 19.0)    # tooth-root evaluation band

# Loaded-flank patch selection (the -X facing flank of the top tooth = +theta flank of tooth at 89.1 deg)
PATCH = {
    "r_min": 18.30, "r_max": 21.18, "z_abs_max": 8.98,
    "rel_deg_min": 1.0, "rel_deg_max": 7.6,     # angle relative to tooth centre (flank half-angle: tip 2.8, pitch 4.2, root 5.0..6.5 deg)
    "n_theta_min": 0.5, "n_z_abs_max": 0.5,
}

# Mesh levels: graded - fine in a box around the loaded top tooth, medium on the rest of the rim, coarse hub
TOOTH_BOX = {"XMin": -8.5, "XMax": 6.5, "YMin": 15.3, "YMax": 25.0, "ZMin": -9.6, "ZMax": 9.6, "Thickness": 1.2}
MESH_LEVELS = [
    {"name": "M0", "lc_tooth": 0.42, "lc_rim": 1.00, "lc_hub": 1.70},
    {"name": "M1", "lc_tooth": 0.30, "lc_rim": 0.85, "lc_hub": 1.50},
]


# ============================================================================ MESH
def build_mesh(level):
    t0 = time.time()
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("wheel_" + level["name"])
    gmsh.model.occ.importShapes(WHEEL_STEP)
    gmsh.model.occ.synchronize()
    vols = gmsh.model.getEntities(3)
    occ_vol = float(sum(gmsh.model.occ.getMass(d, t) for d, t in vols))
    bb = gmsh.model.getBoundingBox(*vols[0])
    fb = gmsh.model.mesh.field.add("Box")
    for k, v in TOOTH_BOX.items():
        gmsh.model.mesh.field.setNumber(fb, k, v)
    gmsh.model.mesh.field.setNumber(fb, "VIn", level["lc_tooth"])
    gmsh.model.mesh.field.setNumber(fb, "VOut", level["lc_rim"])
    fr = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(fr, "F", "%.4f + (%.4f-%.4f)*(1-0.5*(1+tanh((sqrt(x^2+y^2)-16.6)/0.6)))" % (
        level["lc_rim"], level["lc_hub"], level["lc_rim"]))
    fm = gmsh.model.mesh.field.add("Min")
    gmsh.model.mesh.field.setNumbers(fm, "FieldsList", [fb, fr])
    gmsh.model.mesh.field.setAsBackgroundMesh(fm)
    gmsh.option.setNumber("Mesh.CharacteristicLengthExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.CharacteristicLengthFromPoints", 0)
    gmsh.option.setNumber("Mesh.CharacteristicLengthFromCurvature", 0)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMin", 0.05)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", level["lc_hub"])
    gmsh.option.setNumber("Mesh.Algorithm3D", 1)
    gmsh.model.mesh.generate(3)
    pts, tets = fc.gmsh_extract_tets()
    gmsh.finalize()
    return pts, tets, {"occ_volume_mm3": round(occ_vol, 1),
                       "occ_bbox_mm": [round(x, 3) for x in bb],
                       "meshing_time_s": round(time.time() - t0, 1)}


# ============================================================================ SELECTION
def select_bcs_and_load(pts, tets):
    """Select fixed bore nodes, loaded flank facets, and tooth-root elements."""
    b = fc.boundary_facets(pts, tets)
    tri, area, n, c = b["tri"], b["area"], b["normal"], b["cent"]
    r = np.hypot(c[:, 0], c[:, 1])
    th = np.degrees(np.arctan2(c[:, 1], c[:, 0]))
    z = c[:, 2]
    th_c = TOP_TOOTH_DEG_Z0 + TWIST_DEG_PER_MM * z
    # angular offset from the centre of the TOP tooth only (no modulo -> other 19 teeth excluded)
    rel = ((th - th_c + 180.0) % 360.0) - 180.0
    etheta = np.stack([-np.sin(np.radians(th)), np.cos(np.radians(th)), np.zeros_like(th)], axis=1)
    n_th = np.einsum("ij,ij->i", n, etheta)
    p = PATCH
    loaded = ((r >= p["r_min"]) & (r <= p["r_max"]) & (np.abs(z) <= p["z_abs_max"]) &
              (rel >= p["rel_deg_min"]) & (rel <= p["rel_deg_max"]) &
              (n_th > p["n_theta_min"]) & (np.abs(n[:, 2]) < p["n_z_abs_max"]))
    loaded_idx = np.nonzero(loaded)[0]
    # bore: cylindrical surface r = 13 mm over the full hub width (all z)
    rp = np.hypot(pts[:, 0], pts[:, 1])
    bore_nodes = np.nonzero(rp < BORE_R + 0.02)[0]
    # tooth-root band from element centroids
    ce = pts[tets].mean(axis=1)
    re = np.hypot(ce[:, 0], ce[:, 1])
    root_elem = (re >= ROOT_ZONE_R[0]) & (re <= ROOT_ZONE_R[1]) & (np.abs(ce[:, 2]) <= FACE_Z + 0.02)
    info = {
        "loaded_patch": {
            "facets": int(len(loaded_idx)), "area_mm2": round(float(area[loaded_idx].sum()), 3),
            "r_range_mm": [round(float(r[loaded_idx].min()), 2), round(float(r[loaded_idx].max()), 2)],
            "z_range_mm": [round(float(z[loaded_idx].min()), 2), round(float(z[loaded_idx].max()), 2)],
            "rel_angle_range_deg": [round(float(rel[loaded_idx].min()), 2), round(float(rel[loaded_idx].max()), 2)],
            "mean_outward_normal": [round(float(x), 3) for x in np.average(n[loaded_idx], axis=0, weights=area[loaded_idx])],
        },
        "bore_fixed_nodes": int(len(bore_nodes)),
        "bore_z_range_mm": [round(float(pts[bore_nodes, 2].min()), 2), round(float(pts[bore_nodes, 2].max()), 2)],
        "root_zone_elements": int(root_elem.sum()),
    }
    return b, loaded_idx, bore_nodes, root_elem, info


# ============================================================================ CHECK + SOLVE one mesh
def run_level(level, peak_factor):
    print("=== wheel mesh %s: lc_tooth=%.2f lc_rim=%.2f lc_hub=%.2f" % (
        level["name"], level["lc_tooth"], level["lc_rim"], level["lc_hub"]), flush=True)
    pts, tets, minfo = build_mesh(level)
    tv = fc.tet_volumes(pts, tets)
    mesh_vol = float(tv.sum())
    b, loaded_idx, bore_nodes, root_elem, sel = select_bcs_and_load(pts, tets)
    tri, area = b["tri"], b["area"]
    E, nu = MATERIAL["E_MPa"], MATERIAL["nu"]
    print("  nodes=%d tets=%d vol=%.1f mm3 | patch: %d facets, %.1f mm2 | bore nodes=%d | root elems=%d" % (
        len(pts), len(tets), mesh_vol, sel["loaded_patch"]["facets"], sel["loaded_patch"]["area_mm2"],
        sel["bore_fixed_nodes"], sel["root_zone_elements"]), flush=True)
    print("  patch r=%s z=%s rel=%s n_mean=%s" % (sel["loaded_patch"]["r_range_mm"], sel["loaded_patch"]["z_range_mm"],
                                                 sel["loaded_patch"]["rel_angle_range_deg"], sel["loaded_patch"]["mean_outward_normal"]), flush=True)
    t0 = time.time()
    K, nd = fc.assemble_stiffness(pts, tets, E, nu)
    t_asm = time.time() - t0
    ndof = K.shape[0]
    F_rated = np.array(LOAD["F_vector_rated_N"], dtype=float)
    f, finfo = fc.traction_nodal_forces(nd, tri, area, loaded_idx, F_rated, ndof)
    fixed_dofs = nd[:, bore_nodes].reshape(-1)
    print("  K assembled ndof=%d nnz=%d in %.1fs; traction=%s MPa" % (ndof, K.nnz, t_asm, [round(x, 3) for x in finfo["traction_MPa"]]), flush=True)

    U_rated, sinfo = fc.solve_amg(K, f, fixed_dofs, tol=1e-9, maxiter=800, label="wheel " + level["name"])

    # ---- displacement
    U = np.zeros((len(pts), 3))
    for c_ in range(3):
        U[:, c_] = U_rated[nd[c_, :]]
    disp = np.linalg.norm(U, axis=1)
    imax_d = int(np.argmax(disp))

    # ---- equilibrium: reactions at fixed DOFs = K u - f
    R = K @ U_rated - f
    F_app = np.array([f[nd[c_, :]].sum() for c_ in range(3)])
    R_fix = np.array([R[nd[c_, bore_nodes]].sum() for c_ in range(3)])
    M_app = np.zeros(3)
    for c_ in range(3):
        pass
    # moments about the origin: sum r x f_node
    fn = np.stack([f[nd[c_, :]] for c_ in range(3)], axis=1)
    rn = np.stack([R[nd[c_, :]] for c_ in range(3)], axis=1)
    M_app = np.cross(pts, fn).sum(axis=0)
    M_reac = np.cross(pts[bore_nodes], rn[bore_nodes]).sum(axis=0)
    eq_force_err = float(np.linalg.norm(F_app + R_fix) / np.linalg.norm(F_app))
    eq_moment_err = float(np.linalg.norm(M_app + M_reac) / np.linalg.norm(M_app))

    # ---- stress (rated)
    sig, vm = fc.element_stress(pts, tets, U, E, nu)
    ce = pts[tets].mean(axis=1)
    re = np.hypot(ce[:, 0], ce[:, 1])
    ie = int(np.argmax(vm))
    vm_max = float(vm[ie])
    loc_max = ce[ie]
    vm_root = float(vm[root_elem].max())
    ir = np.nonzero(root_elem)[0][int(np.argmax(vm[root_elem]))]
    loc_root = ce[ir]
    # robust root-band statistics (element vm inside root band)
    rv = vm[root_elem]
    nodal_vm = fc.nodal_average(pts, tets, vm, weights=tv)

    # hotspots (top 5 elements, distinct)
    order = np.argsort(vm)[::-1][:400]
    hotspots = []
    for i in order:
        if all(np.linalg.norm(ce[i] - np.array(h["loc"])) > 2.0 for h in hotspots):
            hotspots.append({"vm_MPa": round(float(vm[i]), 2), "loc": [round(float(x), 2) for x in ce[i]]})
        if len(hotspots) >= 5:
            break

    n_extra = int(round(level.get("_extra", 0)))
    res = {
        "mesh_level": level["name"], "mesh_params": {k: level[k] for k in ("lc_tooth", "lc_rim", "lc_hub")},
        "nodes": int(len(pts)), "tets": int(len(tets)), "ndof": int(ndof),
        "mesh_volume_mm3": round(mesh_vol, 1), "occ_volume_mm3": minfo["occ_volume_mm3"],
        "min_tet_volume_mm3": float("%.3e" % tv.min()),
        "meshing_time_s": minfo["meshing_time_s"], "assembly_time_s": round(t_asm, 1),
        **{k: v for k, v in sinfo.items()},
        "selection": sel,
        "traction_MPa": [round(float(x), 4) for x in finfo["traction_MPa"]],
        "applied_force_N": [round(float(x), 3) for x in F_app],
        "reaction_force_N": [round(float(x), 3) for x in R_fix],
        "force_balance_error_pct": round(eq_force_err * 100.0, 5),
        "applied_moment_Nmm": [round(float(x), 2) for x in M_app],
        "reaction_moment_Nmm": [round(float(x), 2) for x in M_reac],
        "moment_balance_error_pct": round(eq_moment_err * 100.0, 4),
        # rated (1.0x)
        "rated": {
            "max_vm_MPa": round(vm_max, 3), "max_vm_loc_mm": fc.format_loc(loc_max),
            "root_vm_MPa": round(vm_root, 3), "root_vm_loc_mm": fc.format_loc(loc_root),
            "root_zone_vm_p99_MPa": round(float(np.percentile(rv, 99)), 3),
            "root_zone_vm_p95_MPa": round(float(np.percentile(rv, 95)), 3),
            "root_zone_vm_median_MPa": round(float(np.median(rv)), 3),
            "nodal_max_vm_MPa": round(float(nodal_vm.max()), 3),
            "max_disp_um": round(float(disp.max() * 1000.0), 4),
            "max_disp_loc_mm": fc.format_loc(pts[imax_d]),
            "SF_root_vs_Rp0_2": round(MATERIAL["Rp0_2_MPa"] / vm_root, 3),
            "SF_max_vs_Rp0_2": round(MATERIAL["Rp0_2_MPa"] / vm_max, 3),
            "SF_root_vs_Rm": round(MATERIAL["Rm_MPa"] / vm_root, 3),
        },
        "hotspots_rated": hotspots,
        "total_time_s": round(minfo["meshing_time_s"] + t_asm + sinfo["amg_setup_s"] + sinfo["solve_s"], 1),
    }
    # peak (linear scaling is exact for linear elasticity with fixed BCs; stresses scaled by factor)
    k = peak_factor
    r = res["rated"]
    res["peak"] = {
        "load_factor": k,
        "max_vm_MPa": round(r["max_vm_MPa"] * k, 3), "max_vm_loc_mm": r["max_vm_loc_mm"],
        "root_vm_MPa": round(r["root_vm_MPa"] * k, 3), "root_vm_loc_mm": r["root_vm_loc_mm"],
        "max_disp_um": round(r["max_disp_um"] * k, 4),
        "SF_root_vs_Rp0_2": round(MATERIAL["Rp0_2_MPa"] / (r["root_vm_MPa"] * k), 3),
        "SF_max_vs_Rp0_2": round(MATERIAL["Rp0_2_MPa"] / (r["max_vm_MPa"] * k), 3),
        "SF_root_vs_Rm": round(MATERIAL["Rm_MPa"] / (r["root_vm_MPa"] * k), 3),
        "elastic_linearity_note": "peak results = %.1f x rated (exact for linear elasticity)" % k,
    }
    print("  RESULT %s: max_vm=%.2f MPa @%s | root_vm=%.2f MPa @%s | max|u|=%.3f um | SF_root rated=%.3f peak=%.3f | eq f=%.4f%% m=%.4f%%" % (
        level["name"], vm_max, res["rated"]["max_vm_loc_mm"], vm_root, res["rated"]["root_vm_loc_mm"],
        res["rated"]["max_disp_um"], res["rated"]["SF_root_vs_Rp0_2"], res["peak"]["SF_root_vs_Rp0_2"],
        res["force_balance_error_pct"], res["moment_balance_error_pct"]), flush=True)
    state = {"pts": pts, "tets": tets, "U_rated": U, "vm": vm, "nodal_vm": nodal_vm, "tri": tri, "b": b,
             "loaded_idx": loaded_idx, "bore_nodes": bore_nodes, "root_elem": root_elem, "level": level}
    return res, state


# ============================================================================ PLOTS
def make_plots(state, res, peak_factor=2.0):
    pts, vm, nodal_vm = state["pts"], state["vm"], state["nodal_vm"]
    tri, b = state["tri"], state["b"]
    loaded_idx = state["loaded_idx"]
    r = res["rated"]
    bnodes = np.unique(tri.reshape(-1))
    # boundary nodes on the rim/top region
    bp = pts[bnodes]
    # fixed-camera scatter plots (deterministic matplotlib 3D)
    for mode, scale in (("rated", 1.0), ("peak", peak_factor)):
        fig = plt.figure(figsize=(13.6, 6.2), dpi=140)
        vmax = r["max_vm_MPa"] * scale
        vm_s = np.minimum(nodal_vm * scale, vmax)
        # ---- full wheel
        ax = fig.add_axes([0.00, 0.02, 0.45, 0.84], projection="3d")
        m = (np.abs(bp[:, 0]) <= 30) & (np.abs(bp[:, 1]) <= 30)
        sc = ax.scatter(bp[m, 0], bp[m, 1], bp[m, 2], c=vm_s[bnodes][m], s=3.5, cmap="turbo", vmin=0, vmax=vmax,
                        linewidths=0, depthshade=False)
        ax.set_xlim(-23, 23); ax.set_ylim(-23, 23); ax.set_zlim(-23, 23)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=30, azim=-62)
        ax.set_xlabel("X (mm)"); ax.set_ylabel("Y (mm)"); ax.set_zlabel("Z (mm)")
        ax.set_title("Full wheel (boundary nodes, nodal-averaged von Mises)\nmax overall %.1f MPa, max |u| %.2f um" % (
            r["max_vm_MPa"] * scale, r["max_disp_um"] * scale), fontsize=9)
        # ---- 2D unwrapped top-tooth map: relative angle to tooth centre vs z
        ax2 = fig.add_axes([0.455, 0.09, 0.445, 0.78])
        bx = bp[m]
        thn = np.degrees(np.arctan2(bx[:, 1], bx[:, 0]))
        reln = ((thn - (TOP_TOOTH_DEG_Z0 + TWIST_DEG_PER_MM * bx[:, 2]) + 180.0) % 360.0) - 180.0
        rn = np.hypot(bx[:, 0], bx[:, 1])
        zm = (np.abs(reln) <= 11.5) & (rn >= 17.05) & (np.abs(bx[:, 2]) <= 9.3)
        sc2 = ax2.scatter(reln[zm], bx[zm, 2], c=vm_s[bnodes][m][zm], s=13.0, cmap="turbo", vmin=0, vmax=vmax, linewidths=0)
        lp = b["cent"][loaded_idx]
        lth = np.degrees(np.arctan2(lp[:, 1], lp[:, 0]))
        lrel = ((lth - (TOP_TOOTH_DEG_Z0 + TWIST_DEG_PER_MM * lp[:, 2]) + 180.0) % 360.0) - 180.0
        ax2.scatter(lrel, lp[:, 2], facecolors="none", edgecolors="k", s=16, linewidths=0.55, alpha=0.75, zorder=10)
        lr = r["root_vm_loc_mm"]
        lth_r = np.degrees(np.arctan2(lr[1], lr[0]))
        lrel_r = ((lth_r - (TOP_TOOTH_DEG_Z0 + TWIST_DEG_PER_MM * lr[2]) + 180.0) % 360.0) - 180.0
        ax2.scatter([lrel_r], [lr[2]], marker="X", c="white", edgecolors="k", s=110, linewidths=1.5)
        ax2.set_xlim(-11.5, 11.5); ax2.set_ylim(-9.5, 9.5)
        ax2.set_xlabel("angle relative to top-tooth centre (deg)   [-X facing loaded flank: +2..+5.4 deg]")
        ax2.set_ylabel("z (mm, wheel axis)")
        ax2.set_title("Loaded top tooth unwrapped (black rings = loaded flank patch,\nX = max tooth-root von Mises %.1f MPa)" % (
            r["root_vm_MPa"] * scale), fontsize=9)
        ax2.grid(alpha=0.25)
        cax = fig.add_axes([0.925, 0.20, 0.015, 0.60])
        cb = fig.colorbar(sc2, cax=cax)
        cb.set_label("von Mises stress (MPa)  [%s: %.2fx rated]" % (mode.upper(), scale))
        fig.suptitle("%s - 3D linear-elastic FEA, %s load (%.1fx rated mesh forces)\n"
                     "mesh %s: %d nodes, %d tets | max overall %.1f MPa | tooth-root max %.1f MPa | max |u| %.2f um | SF(root, Rp0.2) = %.2f" % (
                         TITLE, mode.upper(), scale, res["mesh_level"], res["nodes"], res["tets"],
                         r["max_vm_MPa"] * scale, r["root_vm_MPa"] * scale, r["max_disp_um"] * scale,
                         res["rated"]["SF_root_vs_Rp0_2"] / scale), fontsize=10)
        out = os.path.join(HERE, "%s_%s_mises.png" % (TAG, mode))
        fig.savefig(out)
        plt.close(fig)
        print("  wrote", out, flush=True)


# ============================================================================ MAIN
CACHE_DIR = os.path.join(os.environ.get("TEMP", r"<USERPROFILE>\AppData\Local\Temp"), "opencode", "gb_fea")


def main():
    quick = "--quick" in sys.argv
    plots_only = "--plots-only" in sys.argv
    levels = MESH_LEVELS[:1] if quick else MESH_LEVELS
    out = {
        "study": TITLE + " - independent 3D linear-elastic FEA",
        "geometry": {"step": WHEEL_STEP, "axis": "Z (part frame)", "teeth_zone_z_mm": [-FACE_Z, FACE_Z],
                     "hub_z_mm": [-10, 10], "bore_D_mm": 26.0, "keyway": "8 x 3.3 on -Y side of hub",
                     "root_radius_mm": ROOT_R, "tip_radius_mm": "21.2 (conjugate envelope loft, 20 teeth)"},
        "material": MATERIAL, "load": LOAD,
        "constraints": "all translational DOFs fixed on bore cylindrical surface r = 13.0 mm (all z)",
        "root_zone_definition_mm": {"r_min": ROOT_ZONE_R[0], "r_max": ROOT_ZONE_R[1], "z_abs_max": FACE_Z},
        "acceptance": {"rated": "SF = Rp0.2 / sigma_vm(root) >= 2.0", "peak": "SF >= 1.25 at 2.0x rated forces"},
        "levels": [],
    }
    if plots_only:
        out = json.load(open(OUT_JSON, encoding="utf-8"))
        finest = out["levels"][-1]
        st = fc.load_state(os.path.join(CACHE_DIR, "%s_state_%s.npz" % (TAG, finest["mesh_level"])), "bore_nodes")
        make_plots(st, finest, LOAD_FACTOR_PEAK)
        print("WHEEL FEA PLOTS DONE (from cache)", flush=True)
        return
    states = {}
    for lv in levels:
        res, st = run_level(lv, LOAD_FACTOR_PEAK)
        out["levels"].append(res)
        states[lv["name"]] = st
        fc.save_state(os.path.join(CACHE_DIR, "%s_state_%s.npz" % (TAG, lv["name"])), st, "bore_nodes")
    # convergence table (last vs previous)
    if len(out["levels"]) >= 2:
        a, b_ = out["levels"][-2], out["levels"][-1]
        out["convergence"] = {
            "from": a["mesh_level"], "to": b_["mesh_level"],
            "dof_ratio": round(b_["ndof"] / a["ndof"], 2),
            "max_disp_change_pct": round((b_["rated"]["max_disp_um"] - a["rated"]["max_disp_um"]) / a["rated"]["max_disp_um"] * 100.0, 2),
            "root_vm_change_pct": round((b_["rated"]["root_vm_MPa"] - a["rated"]["root_vm_MPa"]) / a["rated"]["root_vm_MPa"] * 100.0, 2),
            "max_vm_change_pct": round((b_["rated"]["max_vm_MPa"] - a["rated"]["max_vm_MPa"]) / a["rated"]["max_vm_MPa"] * 100.0, 2),
            "root_zone_vm_p95_change_pct": round((b_["rated"]["root_zone_vm_p95_MPa"] - a["rated"]["root_zone_vm_p95_MPa"]) / a["rated"]["root_zone_vm_p95_MPa"] * 100.0, 2),
        }
        print("CONVERGENCE", out["convergence"], flush=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fo:
        json.dump(out, fo, indent=2)
    print("wrote", OUT_JSON, flush=True)
    if not quick:
        finest = out["levels"][-1]
        make_plots(states[finest["mesh_level"]], finest, LOAD_FACTOR_PEAK)
    print("WHEEL FEA DONE", flush=True)


if __name__ == "__main__":
    main()
