"""Shared helpers for the independent 3D linear-elastic gear FEA (gmsh + scikit-fem + pyamg).

Units: mm, N, MPa (N/mm^2), tonne/mm^3 not needed (static).
All routines are pure Python / numpy / scipy / scikit-fem / pyamg (no Inventor COM).
"""
import os
import time
import numpy as np


# ----------------------------------------------------------------------------- mesh extraction
def gmsh_extract_tets():
    """Extract nodes and 4-node tets from the current gmsh model (call after generate(3))."""
    import gmsh
    node_tags, coords, _ = gmsh.model.mesh.getNodes()
    pts = np.asarray(coords, dtype=np.float64).reshape(-1, 3)
    tag_to_idx = {int(t): i for i, t in enumerate(node_tags)}
    etypes, etags, enodes = gmsh.model.mesh.getElements(3)
    tets = None
    for et, en in zip(etypes, enodes):
        if int(et) == 4:
            arr = np.asarray(en, dtype=np.int64).reshape(-1, 4)
            tets = np.vectorize(tag_to_idx.get)(arr)
            break
    if tets is None:
        raise RuntimeError("no 4-node tetrahedra in gmsh model")
    return pts, tets.astype(np.int64)


def tet_volumes(pts, tets):
    P = pts[tets]
    D = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]], axis=1)
    return np.abs(np.linalg.det(D)) / 6.0


def boundary_facets(pts, tets):
    """Return boundary triangles with outward unit normals.

    Returns dict with:
      tri    (nb,3) node indices
      area   (nb,)  mm^2
      normal (nb,3) outward unit normal (verified against the owning tet)
      cent   (nb,3) centroid mm
      owner  (nb,)  owning tet index
    """
    nt = len(tets)
    loc = np.array([[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2]])
    fkeys = np.sort(tets[:, loc].reshape(-1, 3), axis=1)
    tet_of = np.repeat(np.arange(nt), 4)
    locf = np.tile(np.arange(4), nt)
    oppv = tets[tet_of, locf]  # vertex opposite to each face
    srt = np.lexsort((fkeys[:, 2], fkeys[:, 1], fkeys[:, 0]))
    ks = fkeys[srt]
    same = np.all(ks[1:] == ks[:-1], axis=1)
    uniq = np.ones(len(ks), dtype=bool)
    uniq[:-1][same] = False
    uniq[1:][same] = False
    b = srt[uniq]
    tri = np.take_along_axis(tets[tet_of[b]], loc[locf[b]], axis=1)
    v = pts[tri]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    n = n / np.maximum(2.0 * area, 1e-30)[:, None]
    flip = np.einsum("ij,ij->i", n, pts[oppv[b]] - v[:, 0]) > 0.0
    n[flip] *= -1.0
    return {"tri": tri, "area": area, "normal": n, "cent": v.mean(axis=1), "owner": tet_of[b]}


# ----------------------------------------------------------------------------- elasticity
def lame(E, nu):
    lam = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
    mu = E / (2.0 * (1.0 + nu))
    return lam, mu


def assemble_stiffness(pts, tets, E, nu):
    """Assemble the global stiffness matrix with scikit-fem P1 vector elements."""
    from skfem import MeshTet, Basis, ElementTetP1, ElementVector, asm
    from skfem.models.elasticity import linear_elasticity
    lam, mu = lame(E, nu)
    mesh = MeshTet(pts.T.copy(), tets.T.copy())
    basis = Basis(mesh, ElementVector(ElementTetP1()), intorder=1)
    K = asm(linear_elasticity(lam, mu), basis).tocsr()
    nd = basis.nodal_dofs
    return K, nd


def traction_nodal_forces(nd, tri, area, facet_idx, total_force, ndof):
    """Consistent nodal forces for a uniform traction vector over the selected facets.

    total_force is the resultant (N) to be distributed; traction t = total_force / A_total.
    Each facet contributes area*phi_i (P1) = A/3 per vertex.  Sum of nodal forces == total_force.
    Returns (f, info dict).
    """
    facet_idx = np.asarray(facet_idx, dtype=np.int64)
    F = np.asarray(total_force, dtype=np.float64)
    A = float(area[facet_idx].sum())
    t = F / A
    nodes = tri[facet_idx]  # (nf,3)
    share = (area[facet_idx] / 3.0)[:, None] * t[None, :]  # (nf,3 components)
    f = np.zeros(ndof)
    for c in range(3):
        for k in range(3):
            np.add.at(f, nd[c, nodes[:, k]], share[:, c])
    return f, {"area_mm2": A, "traction_MPa": t.tolist(), "facets": int(len(facet_idx))}


def solve_amg(K, f, fixed_dofs, tol=1e-9, maxiter=800, verbose=True, label=""):
    """Solve K u = f with u=0 on fixed_dofs using pyamg smoothed aggregation + CG."""
    import pyamg
    ndof = K.shape[0]
    fixed_dofs = np.unique(np.asarray(fixed_dofs, dtype=np.int64))
    mask = np.ones(ndof, dtype=bool)
    mask[fixed_dofs] = False
    free = np.nonzero(mask)[0]
    t0 = time.time()
    Kff = K[free][:, free].tocsr()
    ff = f[free]
    t_cut = time.time() - t0
    t0 = time.time()
    ml = pyamg.smoothed_aggregation_solver(Kff, max_coarse=500)
    t_setup = time.time() - t0
    res = []
    t0 = time.time()
    sol = ml.solve(ff, tol=tol, accel="cg", maxiter=maxiter, residuals=res)
    t_solve = time.time() - t0
    u = np.zeros(ndof)
    u[free] = sol
    rel = float(np.linalg.norm(Kff @ sol - ff) / max(np.linalg.norm(ff), 1e-300))
    info = {
        "solver": "pyamg smoothed-aggregation + CG (tol=%.0e)" % tol,
        "ndof": int(ndof), "fixed_dofs": int(len(fixed_dofs)), "free_dofs": int(len(free)),
        "amg_setup_s": round(t_setup, 2), "solve_s": round(t_solve, 2),
        "cg_iterations": int(len(res)), "relative_residual": rel,
        "converged": bool(rel < max(tol * 100.0, 1e-7)),
    }
    if verbose:
        print("  [%s] ndof=%d free=%d  AMG setup %.1fs  solve %.1fs  iters=%d  relres=%.2e" % (
            label, ndof, len(free), t_setup, t_solve, len(res), rel), flush=True)
    return u, info


def element_stress(pts, tets, U, E, nu):
    """P1 tetrahedron: constant strain/stress per element. Returns (sigma (ne,3,3), vm (ne,))."""
    lam, mu = lame(E, nu)
    P = pts[tets]
    D = np.stack([P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]], axis=1)
    G = np.linalg.inv(D)
    grads = np.zeros((len(tets), 4, 3))
    grads[:, 1:, :] = np.transpose(G, (0, 2, 1))
    grads[:, 0, :] = -grads[:, 1:, :].sum(axis=1)
    Ue = U[tets]
    grad_u = np.einsum("eic,eid->ecd", Ue, grads)
    eps = 0.5 * (grad_u + np.transpose(grad_u, (0, 2, 1)))
    tr = np.trace(eps, axis1=1, axis2=2)
    eye = np.eye(3)[None, :, :]
    sig = lam * tr[:, None, None] * eye + 2.0 * mu * eps
    s_dev = sig - (np.trace(sig, axis1=1, axis2=2) / 3.0)[:, None, None] * eye
    vm = np.sqrt(1.5 * np.sum(s_dev * s_dev, axis=(1, 2)))
    return sig, vm


def nodal_average(pts, tets, val, weights=None):
    if weights is None:
        weights = tet_volumes(pts, tets)
    num = np.zeros(len(pts))
    den = np.zeros(len(pts))
    for k in range(4):
        np.add.at(num, tets[:, k], val * weights)
        np.add.at(den, tets[:, k], weights)
    return num / np.maximum(den, 1e-300)


def format_loc(v):
    return [round(float(x), 3) for x in v]


def save_state(path, state, fixed_key):
    b = state["b"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(
        path, pts=state["pts"], tets=state["tets"], U=state["U_rated"], vm=state["vm"], nodal_vm=state["nodal_vm"],
        tri=b["tri"], area=b["area"], normal=b["normal"], cent=b["cent"],
        loaded_idx=state["loaded_idx"], root_elem=state["root_elem"], fixed=state[fixed_key])


def load_state(path, fixed_key):
    d = np.load(path)
    st = {"pts": d["pts"], "tets": d["tets"], "U_rated": d["U"], "vm": d["vm"], "nodal_vm": d["nodal_vm"],
          "tri": d["tri"], "b": {"tri": d["tri"], "area": d["area"], "normal": d["normal"], "cent": d["cent"]},
          "loaded_idx": d["loaded_idx"], "root_elem": d["root_elem"]}
    st[fixed_key] = d["fixed"]
    return st
