# -*- coding: utf-8 -*-
"""worm_fea.py - independent 3D linear-elastic FEA of the delivered worm (05a_Input_Shaft, C45 steel).

Sub-model: the full worm shaft STEP (work/fea/worm_full.step) is cut with gmsh OCC to the central
segment |z| <= 8 mm; cut end faces z = +-8 are fully fixed; the rated mesh force is applied as a
uniform traction over the loaded +Z-facing thread-flank patch near theta = 90 deg (central region).

Pipeline: gmsh OCC import/intersect -> 4-node tet mesh -> scikit-fem P1 vector elements ->
pyamg smoothed-aggregation + CG -> element von Mises -> ratings, equilibrium, convergence, PNGs.

Run:  python worm_fea.py           (all mesh levels, rated + 2x peak, plots + JSON)
      python worm_fea.py --quick   (coarsest level only)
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
WORM_STEP = os.path.join(GEARBOX_DIR, "work", "fea", "worm_full.step")
OUT_JSON = os.path.join(HERE, "worm_results.json")

# ============================================================================ PARAMETERS
MATERIAL = {
    "part": "Worm shaft GB-105A / 05a_Input_Shaft (delivered STEP work/fea/worm_full.step, cut |z|<=8)",
    "material": "C45 steel (homogeneous, isotropic, linear-elastic)",
    "E_MPa": 210000.0, "nu": 0.30, "density_kg_m3": 7850.0,
    "Rp0_2_MPa": 430.0, "Rm_MPa": 650.0,
}

# Rated operating point (same load case as the wheel)
P_IN_KW = 0.25
N_IN_RPM = 1400.0
RATIO = 10.0
ETA = 0.80
T_IN_Nm = 9549.0 * P_IN_KW / N_IN_RPM        # 1.705 N.m
D1_MM = 24.0
D2_MM = 40.0
ALPHA_DEG = 20.0
FT2_N = 2.0 * (T_IN_Nm * RATIO * ETA * 1000.0) / D2_MM   # 682 N wheel tangential = worm axial Fa1
FR_N = FT2_N * np.tan(np.radians(ALPHA_DEG))             # 248 N radial
FT1_N = 2.0 * (T_IN_Nm * 1000.0) / D1_MM                  # 142 N worm tangential (= wheel axial)
FA1_N = FT2_N
LOAD_FACTOR_PEAK = 2.0

# contact at theta = +90 deg (+Y side of the worm part frame):
#   Fa  = -682 N along Z (pressed into the +Z-facing flank)
#   Fr  = -248 N toward the worm axis = (0, -248, 0)
#   Ft  = -142 N * e_theta(90 deg) = (+142, 0, 0)  (e_theta = (-1,0,0) at 90 deg)
LOAD = {
    "point": "rated worm-wheel mesh, worm thread flank patch near theta = +90 deg (part frame, worm axis = Z)",
    "P_in_kW": P_IN_KW, "n_in_rpm": N_IN_RPM, "T_in_Nm": round(float(T_IN_Nm), 4),
    "Fa1_N": round(float(FA1_N), 2), "Fr1_N": round(float(FR_N), 2), "Ft1_N": round(float(FT1_N), 2),
    "F_vector_rated_N": [round(float(FT1_N), 2), round(float(-FR_N), 2), round(float(-FA1_N), 2)],
    "peak_factor": LOAD_FACTOR_PEAK,
}

# Geometry (verified from the delivered STEP; nominal design values in comments)
SEG_Z = 8.0                    # cut planes z = +-8 -> fixed end faces
NOMINAL = {"pitch_radius_mm": 12.0, "tip_radius_mm": 14.0, "root_radius_mm": 9.6, "lead_mm": 12.5664}
ROOT_ZONE_R = (9.4, 10.8)      # thread-root evaluation band (as requested)
PATCH = {
    "theta_center_deg": 90.0, "theta_half_deg": 35.0,
    "z_abs_max": 3.0, "r_min": 9.15, "r_max": 11.5,
    "n_z_min": 0.5, "n_z_max": 0.99, "n_r_min": 0.1,
}
MESH_LEVELS = [
    {"name": "W0", "lc": 0.80},
    {"name": "W1", "lc": 0.60},
    {"name": "W2", "lc": 0.45},
]


# ============================================================================ MESH
def build_mesh(level):
    t0 = time.time()
    lc = level["lc"]
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("worm_" + level["name"])
    gmsh.model.occ.importShapes(WORM_STEP)
    gmsh.model.occ.synchronize()
    vfull = gmsh.model.getEntities(3)
    bb_full = gmsh.model.getBoundingBox(*vfull[0])
    vol_full = float(gmsh.model.occ.getMass(*vfull[0]))
    box = gmsh.model.occ.addBox(-30, -30, -SEG_Z, 60, 60, 2 * SEG_Z)
    gmsh.model.occ.synchronize()
    gmsh.model.occ.intersect(vfull, [(3, box)], removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
    keep = None
    for e in gmsh.model.getEntities(3):
        if gmsh.model.occ.getMass(*e) < 0.25 * vol_full:
            keep = e
    for e in gmsh.model.getEntities(3):
        if e != keep:
            gmsh.model.occ.remove([e], recursive=True)
    gmsh.model.occ.synchronize()
    occ_seg_vol = float(gmsh.model.occ.getMass(*keep))
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", lc)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMin", lc * 0.45)
    gmsh.option.setNumber("Mesh.Algorithm3D", 1)
    gmsh.option.setNumber("Mesh.Optimize", 1)
    gmsh.option.setNumber("Mesh.Smoothing", 5)
    gmsh.model.mesh.generate(3)
    pts, tets = fc.gmsh_extract_tets()
    gmsh.finalize()
    return pts, tets, {"full_bbox_mm": [round(x, 3) for x in bb_full], "full_volume_mm3": round(vol_full, 1),
                       "segment_occ_volume_mm3": round(occ_seg_vol, 1), "meshing_time_s": round(time.time() - t0, 1)}


# ============================================================================ SELECTION
def select_bcs_and_load(pts, tets):
    b = fc.boundary_facets(pts, tets)
    tri, area, n, c = b["tri"], b["area"], b["normal"], b["cent"]
    r = np.hypot(c[:, 0], c[:, 1])
    th = np.degrees(np.arctan2(c[:, 1], c[:, 0]))
    z = c[:, 2]
    er = np.stack([c[:, 0], c[:, 1], np.zeros_like(z)], axis=1) / np.maximum(r, 1e-9)[:, None]
    n_r = np.einsum("ij,ij->i", n, er)
    p = PATCH
    dth = ((th - p["theta_center_deg"] + 180.0) % 360.0) - 180.0
    loaded = ((n[:, 2] > p["n_z_min"]) & (n[:, 2] < p["n_z_max"]) & (n_r > p["n_r_min"]) &
              (r >= p["r_min"]) & (r <= p["r_max"]) & (np.abs(z) <= p["z_abs_max"]) & (np.abs(dth) <= p["theta_half_deg"]))
    loaded_idx = np.nonzero(loaded)[0]
    # fixed end faces z = +-8
    rp = np.hypot(pts[:, 0], pts[:, 1])
    fixed_nodes = np.nonzero(np.abs(np.abs(pts[:, 2]) - SEG_Z) < 1e-4)[0]
    # root-band elements (element centroid radius)
    ce = pts[tets].mean(axis=1)
    re = np.hypot(ce[:, 0], ce[:, 1])
    root_elem = (re >= ROOT_ZONE_R[0]) & (re <= ROOT_ZONE_R[1])
    # geometry actually meshed
    rmax = float(rp.max())
    zmin, zmax = float(pts[:, 2].min()), float(pts[:, 2].max())
    geom = {
        "meshed_bbox_mm": [[round(float(pts[:, 0].min()), 3), round(float(pts[:, 1].min()), 3), round(zmin, 3)],
                           [round(float(pts[:, 0].max()), 3), round(float(pts[:, 1].max()), 3), round(zmax, 3)]],
        "max_radius_mm": round(rmax, 3),
        "expected_bbox_xy_mm": [-14.0, 14.0], "expected_max_radius_mm": NOMINAL["tip_radius_mm"],
        "geometry_deviation": ("delivered STEP thread crest radius = %.3f mm (D %.2f mm) instead of nominal tip "
                               "radius 14.0 mm (D 28 mm): the two start grooves overlap and remove the crest lands"
                               % (rmax, 2 * rmax)) if rmax < 13.8 else "none",
    }
    nn = np.average(n[loaded_idx], axis=0, weights=area[loaded_idx]) if len(loaded_idx) else np.zeros(3)
    info = {
        "loaded_patch": {
            "facets": int(len(loaded_idx)), "area_mm2": round(float(area[loaded_idx].sum()), 3),
            "r_range_mm": [round(float(r[loaded_idx].min()), 2), round(float(r[loaded_idx].max()), 2)],
            "z_range_mm": [round(float(z[loaded_idx].min()), 2), round(float(z[loaded_idx].max()), 2)],
            "theta_range_deg": [round(float(th[loaded_idx].min()), 1), round(float(th[loaded_idx].max()), 1)],
            "mean_outward_normal": [round(float(x), 3) for x in nn],
        },
        "fixed_end_face_nodes": int(len(fixed_nodes)),
        "fixed_z_planes_mm": [round(float(pts[fixed_nodes, 2].min()), 3), round(float(pts[fixed_nodes, 2].max()), 3)],
        "loaded_patch_nodes_shared_with_fix": int(len(np.intersect1d(np.unique(tri[loaded_idx]), fixed_nodes))),
        "root_zone_elements": int(root_elem.sum()),
        "geometry": geom,
    }
    return b, loaded_idx, fixed_nodes, root_elem, info


# ============================================================================ SOLVE one mesh level
def run_level(level, peak_factor):
    print("=== worm mesh %s: lc=%.2f mm (segment |z|<=%.0f)" % (level["name"], level["lc"], SEG_Z), flush=True)
    pts, tets, minfo = build_mesh(level)
    tv = fc.tet_volumes(pts, tets)
    mesh_vol = float(tv.sum())
    b, loaded_idx, fixed_nodes, root_elem, sel = select_bcs_and_load(pts, tets)
    tri, area = b["tri"], b["area"]
    E, nu = MATERIAL["E_MPa"], MATERIAL["nu"]
    print("  nodes=%d tets=%d vol=%.1f mm3 (OCC %.1f) | bbox %s rmax=%.3f" % (
        len(pts), len(tets), mesh_vol, minfo["segment_occ_volume_mm3"], sel["geometry"]["meshed_bbox_mm"], sel["geometry"]["max_radius_mm"]), flush=True)
    print("  patch: %d facets %.2f mm2 r=%s z=%s theta=%s n_mean=%s | fixed nodes=%d | root elems=%d" % (
        sel["loaded_patch"]["facets"], sel["loaded_patch"]["area_mm2"], sel["loaded_patch"]["r_range_mm"],
        sel["loaded_patch"]["z_range_mm"], sel["loaded_patch"]["theta_range_deg"], sel["loaded_patch"]["mean_outward_normal"],
        sel["fixed_end_face_nodes"], sel["root_zone_elements"]), flush=True)
    t0 = time.time()
    K, nd = fc.assemble_stiffness(pts, tets, E, nu)
    t_asm = time.time() - t0
    ndof = K.shape[0]
    F_rated = np.array(LOAD["F_vector_rated_N"], dtype=float)
    # sanity: the resultant must press INTO the loaded flank
    nn = np.array(sel["loaded_patch"]["mean_outward_normal"])
    print("  F.n_mean = %.1f N of |F| = %.1f N (negative => compressive into flank)" % (F_rated @ nn, np.linalg.norm(F_rated)), flush=True)
    f, finfo = fc.traction_nodal_forces(nd, tri, area, loaded_idx, F_rated, ndof)
    fixed_dofs = nd[:, fixed_nodes].reshape(-1)
    print("  K assembled ndof=%d nnz=%d in %.1fs; traction=%s MPa" % (ndof, K.nnz, t_asm, [round(x, 3) for x in finfo["traction_MPa"]]), flush=True)

    U_rated, sinfo = fc.solve_amg(K, f, fixed_dofs, tol=1e-9, maxiter=800, label="worm " + level["name"])

    U = np.zeros((len(pts), 3))
    for c_ in range(3):
        U[:, c_] = U_rated[nd[c_, :]]
    disp = np.linalg.norm(U, axis=1)
    imax_d = int(np.argmax(disp))

    R = K @ U_rated - f
    F_app = np.array([f[nd[c_, :]].sum() for c_ in range(3)])
    R_fix = np.array([R[nd[c_, fixed_nodes]].sum() for c_ in range(3)])
    fn = np.stack([f[nd[c_, :]] for c_ in range(3)], axis=1)
    rn = np.stack([R[nd[c_, :]] for c_ in range(3)], axis=1)
    M_app = np.cross(pts, fn).sum(axis=0)
    M_reac = np.cross(pts[fixed_nodes], rn[fixed_nodes]).sum(axis=0)
    eq_force_err = float(np.linalg.norm(F_app + R_fix) / np.linalg.norm(F_app))
    eq_moment_err = float(np.linalg.norm(M_app + M_reac) / np.linalg.norm(M_app))

    sig, vm = fc.element_stress(pts, tets, U, E, nu)
    ce = pts[tets].mean(axis=1)
    re = np.hypot(ce[:, 0], ce[:, 1])
    ie = int(np.argmax(vm))
    vm_max = float(vm[ie])
    loc_max = ce[ie]
    vm_root = float(vm[root_elem].max())
    ir = np.nonzero(root_elem)[0][int(np.argmax(vm[root_elem]))]
    loc_root = ce[ir]
    rv = vm[root_elem]
    nodal_vm = fc.nodal_average(pts, tets, vm, weights=tv)
    order = np.argsort(vm)[::-1][:400]
    hotspots = []
    for i in order:
        if all(np.linalg.norm(ce[i] - np.array(h["loc"])) > 1.2 for h in hotspots):
            hotspots.append({"vm_MPa": round(float(vm[i]), 2), "loc": [round(float(x), 2) for x in ce[i]]})
        if len(hotspots) >= 5:
            break

    res = {
        "mesh_level": level["name"], "mesh_params": {"lc_mm": level["lc"]},
        "nodes": int(len(pts)), "tets": int(len(tets)), "ndof": int(ndof),
        "mesh_volume_mm3": round(mesh_vol, 1), "occ_segment_volume_mm3": minfo["segment_occ_volume_mm3"],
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
    print("  RESULT %s: max_vm=%.2f MPa @%s | root_vm=%.2f MPa @%s | max|u|=%.3f um @%s | SF_root rated=%.3f peak=%.3f | eq f=%.4f%% m=%.4f%%" % (
        level["name"], vm_max, res["rated"]["max_vm_loc_mm"], vm_root, res["rated"]["root_vm_loc_mm"],
        res["rated"]["max_disp_um"], res["rated"]["max_disp_loc_mm"], res["rated"]["SF_root_vs_Rp0_2"],
        res["peak"]["SF_root_vs_Rp0_2"], res["force_balance_error_pct"], res["moment_balance_error_pct"]), flush=True)
    state = {"pts": pts, "tets": tets, "U_rated": U, "vm": vm, "nodal_vm": nodal_vm, "tri": tri, "b": b,
             "loaded_idx": loaded_idx, "fixed_nodes": fixed_nodes, "root_elem": root_elem}
    return res, state


# ============================================================================ PLOTS
def make_plots(state, res, peak_factor=2.0):
    pts, nodal_vm, tri, b = state["pts"], state["nodal_vm"], state["tri"], state["b"]
    loaded_idx = state["loaded_idx"]
    r = res["rated"]
    bnodes = np.unique(tri.reshape(-1))
    bp = pts[bnodes]
    for mode, scale in (("rated", 1.0), ("peak", peak_factor)):
        fig = plt.figure(figsize=(13.6, 6.2), dpi=140)
        vmax = r["max_vm_MPa"] * scale
        vm_s = np.minimum(nodal_vm * scale, vmax)
        # ---- full segment 3D
        ax = fig.add_axes([-0.01, 0.03, 0.43, 0.82], projection="3d")
        m = (np.abs(bp[:, 2]) <= 8.001) & (np.hypot(bp[:, 0], bp[:, 1]) < 12.5)
        sc = ax.scatter(bp[m, 0], bp[m, 1], bp[m, 2], c=vm_s[bnodes][m], s=5.0, cmap="turbo", vmin=0, vmax=vmax,
                        linewidths=0, depthshade=False)
        ax.set_xlim(-12, 12); ax.set_ylim(-12, 12); ax.set_zlim(-9, 9)
        ax.set_box_aspect((24, 24, 16))
        ax.view_init(elev=22, azim=-58)
        ax.set_xlabel("X (mm)"); ax.set_ylabel("Y (mm)"); ax.set_zlabel("Z (mm, worm axis)")
        ax.set_title("Worm segment |z|<=8 (boundary nodes, nodal-avg von Mises)\ncut end faces z=+-8 fixed; max |u| %.3f um" % (
            r["max_disp_um"] * scale), fontsize=9)
        # ---- unrolled cylindrical map (theta vs z)
        ax2 = fig.add_axes([0.495, 0.09, 0.405, 0.78])
        th = np.degrees(np.arctan2(bp[:, 1], bp[:, 0]))
        m2 = (np.abs(bp[:, 2]) <= 8.001) & (np.hypot(bp[:, 0], bp[:, 1]) < 12.5)
        sc2 = ax2.scatter(th[m2], bp[m2, 2], c=vm_s[bnodes][m2], s=11.0, cmap="turbo", vmin=0, vmax=vmax, linewidths=0)
        lp = b["cent"][loaded_idx]
        lth = np.degrees(np.arctan2(lp[:, 1], lp[:, 0]))
        ax2.scatter(lth, lp[:, 2], facecolors="none", edgecolors="k", s=14, linewidths=0.5, alpha=0.7, zorder=10)
        lr = r["root_vm_loc_mm"]
        ax2.scatter([np.degrees(np.arctan2(lr[1], lr[0]))], [lr[2]], marker="X", c="white", edgecolors="k", s=110, linewidths=1.5)
        ax2.set_xlim(-185, 185); ax2.set_ylim(-8.3, 8.3)
        ax2.set_xlabel("theta (deg, around worm axis)"); ax2.set_ylabel("z (mm, worm axis)")
        ax2.set_title("Unrolled thread surface (black rings = loaded flank patch,\nX = max thread-root von Mises %.1f MPa)" % (
            r["root_vm_MPa"] * scale), fontsize=9)
        ax2.grid(alpha=0.25)
        cax = fig.add_axes([0.925, 0.20, 0.015, 0.60])
        cb = fig.colorbar(sc2, cax=cax)
        cb.set_label("von Mises stress (MPa)  [%s: %.2fx rated]" % (mode.upper(), scale))
        fig.suptitle("Worm GB-105A (C45 steel, E=210 GPa) - 3D linear-elastic FEA, segment |z|<=8, %s load (%.1fx rated mesh forces)\n"
                     "mesh %s (lc %.2f mm): %d nodes, %d tets | max overall %.1f MPa | thread-root max %.1f MPa | max |u| %.3f um | SF(root, Rp0.2) = %.2f" % (
                         mode.upper(), scale, res["mesh_level"], res["mesh_params"]["lc_mm"], res["nodes"], res["tets"],
                         r["max_vm_MPa"] * scale, r["root_vm_MPa"] * scale, r["max_disp_um"] * scale,
                         res["rated"]["SF_root_vs_Rp0_2"] / scale), fontsize=10)
        out = os.path.join(HERE, "worm_%s_mises.png" % mode)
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
        "study": "Worm GB-105A (C45 steel) - independent 3D linear-elastic FEA of the central segment |z| <= 8 mm",
        "geometry": {"step": WORM_STEP, "cut": "OCC intersect with box [-30,30] x [-30,30] x [-8,8]",
                     "axis": "Z (part frame)", "nominal": NOMINAL},
        "material": MATERIAL, "load": LOAD,
        "constraints": "all DOFs fixed on both cut end faces z = +-8 mm (sub-model with fixed ends)",
        "root_zone_definition_mm": {"r_min": ROOT_ZONE_R[0], "r_max": ROOT_ZONE_R[1]},
        "acceptance": {"rated": "SF = Rp0.2 / sigma_vm(root) >= 2.0", "peak": "SF >= 1.25 at 2.0x rated forces"},
        "levels": [],
    }
    if plots_only:
        out = json.load(open(OUT_JSON, encoding="utf-8"))
        finest = out["levels"][-1]
        st = fc.load_state(os.path.join(CACHE_DIR, "worm_state_%s.npz" % finest["mesh_level"]), "fixed_nodes")
        make_plots(st, finest, LOAD_FACTOR_PEAK)
        print("WORM FEA PLOTS DONE (from cache)", flush=True)
        return
    states = {}
    for lv in levels:
        res, st = run_level(lv, LOAD_FACTOR_PEAK)
        out["levels"].append(res)
        states[lv["name"]] = st
        fc.save_state(os.path.join(CACHE_DIR, "worm_state_%s.npz" % lv["name"]), st, "fixed_nodes")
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
    print("WORM FEA DONE", flush=True)


if __name__ == "__main__":
    main()
