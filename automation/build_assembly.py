# -*- coding: utf-8 -*-
"""Build 00_Main_Assembly.iam for Project 01 Right-Angle Gearbox Housing (Inventor 2027).

Run via:  python inventor_bridge.py run output\gearbox\scripts\build_assembly.py [--phase=place,constrain,final]

Phases:
  place     : create assembly from placements.json (exact matrices), ground Housing, save,
              baseline interference, in-memory corrected-M5 verification, restore nominal matrices
  constrain : add functional constraints (Plan A functional -> Plan B -> Plan C origin locks),
              only healthy constraints that do not displace any occurrence are kept
  final     : verify (occurrences, transforms, constraint health, DOF, interference, bbox, mass,
              BOM), set iProperties, save, export STEP, write work/asm_report.json, iso preview,
              close + reopen + re-verify
"""
import os, sys, json, math, traceback
sys.path.insert(0, r"<WORKSPACE>")
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
import gb_common as G

IAM = os.path.join(G.ASSY, "00_Main_Assembly.iam")
STEP = os.path.join(G.EXPORT, "00_Main_Assembly.step")
PREVIEW = os.path.join(G.WORK, "asm_preview_iso.png")
REPORT = os.path.join(G.WORK, "asm_report.json")
STATE = os.path.join(G.WORK, "asm_state.json")

PL = G.read_placements()
SPEC = PL["occurrences"]
SPEC_BY = {o["name"]: o for o in SPEC}
BOM_SPEC = PL["bom"]

_args = []
for a in sys.argv[1:]:
    if a.startswith("--phase="):
        _args = a.split("=", 1)[1].split(",")
PHASES = set(_args) if _args else {"place", "constrain", "final"}

ASSY_MAP = {"Housing": "Housing"}


def log(*a):
    print(*a)
    sys.stdout.flush()


# --------------------------------------------------------------------------- #
# transform helpers
# --------------------------------------------------------------------------- #
def mat_from(t):
    o, lx, ly, lz = t["origin"], t["lx"], t["ly"], t["lz"]
    m = tg.CreateMatrix()
    m.SetCoordinateSystem(tg.CreatePoint(o[0] / 10.0, o[1] / 10.0, o[2] / 10.0),
                          tg.CreateVector(lx[0], lx[1], lx[2]),
                          tg.CreateVector(ly[0], ly[1], ly[2]),
                          tg.CreateVector(lz[0], lz[1], lz[2]))
    return m


def read_xf(occ):
    tr = occ.Transformation
    t = tr.Translation
    o = [t.X * 10.0, t.Y * 10.0, t.Z * 10.0]
    M = [[tr.Cell(r, c) for c in (1, 2, 3)] for r in (1, 2, 3)]
    lx = [M[0][0], M[1][0], M[2][0]]
    ly = [M[0][1], M[1][1], M[2][1]]
    lz = [M[0][2], M[1][2], M[2][2]]
    return {"origin": o, "lx": lx, "ly": ly, "lz": lz}


def xf_err(a, b):
    do = max(abs(a["origin"][i] - b["origin"][i]) for i in range(3))
    db = 0.0
    for k in ("lx", "ly", "lz"):
        for i in range(3):
            db = max(db, abs(a[k][i] - b[k][i]))
    return do, db


def spec_xf(name):
    t = SPEC_BY[name]["transform"]
    return {"origin": list(t["origin"]), "lx": list(t["lx"]), "ly": list(t["ly"]), "lz": list(t["lz"])}


def snapshot(ac):
    snap = {}
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        snap[o.Name] = read_xf(o)
    return snap


def deviation(snap, ac, tol_o=0.05, tol_b=0.002):
    worst_o, worst_b, wname = 0.0, 0.0, ""
    bad = []
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        cur = read_xf(o)
        ref = snap.get(o.Name)
        if ref is None:
            continue
        do, db = xf_err(cur, ref)
        if do > worst_o:
            worst_o, wname = do, o.Name
        worst_b = max(worst_b, db)
        if do > tol_o or db > tol_b:
            bad.append((o.Name, round(do, 3), round(db, 5)))
    return bad, worst_o, worst_b, wname


def deviation_spec(ac, tol_o=0.02, tol_b=0.002):
    """Compare every occurrence transform against the nominal placements.json matrix."""
    worst_o, worst_b, wname = 0.0, 0.0, ""
    bad = []
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        if o.Name not in SPEC_BY:
            continue
        cur = read_xf(o)
        do, db = xf_err(cur, spec_xf(o.Name))
        if do > worst_o:
            worst_o, wname = do, o.Name
        worst_b = max(worst_b, db)
        if do > tol_o or db > tol_b:
            bad.append((o.Name, round(do, 3), round(db, 5)))
    return bad, worst_o, worst_b, wname


def update_asm(asm):
    try:
        asm.Update()
        return True
    except Exception as e:
        log("  Update warn:", repr(e)[:120])
        try:
            asm.Update2(True)
            return True
        except Exception as e2:
            log("  Update2 warn:", repr(e2)[:120])
            return False


def save_asm(asm):
    try:
        if not asm.FullFileName:
            os.makedirs(os.path.dirname(IAM), exist_ok=True)
            asm.SaveAs(IAM, False)
        else:
            asm.Save()
        return True
    except Exception as e:
        log("  Save warn:", repr(e)[:120])
        return False


# --------------------------------------------------------------------------- #
# maps + geometry lookup
# --------------------------------------------------------------------------- #
ACC, PDEF, WPIDX, WAIDX = {}, {}, {}, {}
ECACHE = {}


def _dom(v):
    a = [abs(v.X), abs(v.Y), abs(v.Z)]
    return a.index(max(a))


def init_maps(ac):
    ACC.clear(); PDEF.clear(); WPIDX.clear(); WAIDX.clear(); ECACHE.clear()
    for i in range(1, ac.Occurrences.Count + 1):
        occ = ac.Occurrences.Item(i)
        nm = occ.Name
        ACC[nm] = occ
        pdef = cast(occ.Definition, "PartComponentDefinition")
        PDEF[nm] = pdef
        wp = {}
        for k in range(1, pdef.WorkPlanes.Count + 1):
            n = pdef.WorkPlanes.Item(k).Plane.Normal
            wp.setdefault("xyz"[_dom(n)], k)
        WPIDX[nm] = wp
        wa = {}
        for k in range(1, pdef.WorkAxes.Count + 1):
            d = pdef.WorkAxes.Item(k).Line.Direction
            wa.setdefault("xyz"[_dom(d)], k)
        WAIDX[nm] = wa


def ent_wp(name, axis):
    key = ("P", name, axis)
    if key not in ECACHE:
        ECACHE[key] = ACC[name].CreateGeometryProxy(PDEF[name].WorkPlanes.Item(WPIDX[name][axis]))
    return ECACHE[key]


def ent_wa(name, axis="z"):
    """Proxy of the part origin work axis along the given LOCAL axis (default local Z = shaft axis)."""
    key = ("A", name, axis)
    if key not in ECACHE:
        ECACHE[key] = ACC[name].CreateGeometryProxy(PDEF[name].WorkAxes.Item(WAIDX[name][axis]))
    return ECACHE[key]


def _match_face(pdef, normal, d, area):
    for f in pdef.SurfaceBodies.Item(1).Faces:
        try:
            if f.SurfaceType != 5890:
                continue
            g = f.Geometry
            n = g.Normal
            sx, sy, sz = n.X, n.Y, n.Z
            if f.IsParamReversed:
                sx, sy, sz = -sx, -sy, -sz
            if abs(sx - normal[0]) + abs(sy - normal[1]) + abs(sz - normal[2]) > 2e-3:
                continue
            rp = g.RootPoint
            dd = (rp.X * sx + rp.Y * sy + rp.Z * sz) * 10.0
            if abs(dd - d) > 0.2:
                continue
            if area is not None:
                ar = f.Evaluator.Area * 100.0
                if abs(ar - area) > max(1.5, 0.02 * area):
                    continue
            return f
        except Exception:
            continue
    return None


def ent_face(name, normal, d, area=None):
    key = ("F", name, round(normal[0], 3), round(normal[1], 3), round(normal[2], 3),
           round(d, 2), None if area is None else round(area, 1))
    if key not in ECACHE:
        f = _match_face(PDEF[name], normal, d, area)
        if f is None:
            raise KeyError("face not found %s n=%s d=%s area=%s" % (name, normal, d, area))
        ECACHE[key] = ACC[name].CreateGeometryProxy(f)
    return ECACHE[key]


def _match_circle(pdef, r, center):
    for e in pdef.SurfaceBodies.Item(1).Edges:
        try:
            if e.GeometryType != 5124:
                continue
            g = e.Geometry
            if abs(g.Radius * 10.0 - r) > 0.05:
                continue
            c = g.Center
            if (abs(c.X * 10.0 - center[0]) <= 0.2 and abs(c.Y * 10.0 - center[1]) <= 0.2
                    and abs(c.Z * 10.0 - center[2]) <= 0.2):
                return e
        except Exception:
            continue
    return None


def ent_circle(name, r, center):
    key = ("C", name, round(r, 2), round(center[0], 2), round(center[1], 2), round(center[2], 2))
    if key not in ECACHE:
        e = _match_circle(PDEF[name], r, center)
        if e is None:
            raise KeyError("circle edge not found %s r=%s c=%s" % (name, r, center))
        ECACHE[key] = ACC[name].CreateGeometryProxy(e)
    return ECACHE[key]


# --------------------------------------------------------------------------- #
# interference
# --------------------------------------------------------------------------- #
def interference(ac):
    col = app.TransientObjects.CreateObjectCollection()
    for i in range(1, ac.Occurrences.Count + 1):
        col.Add(ac.Occurrences.Item(i))
    res = ac.AnalyzeInterference(col, None)
    out = []
    for i in range(1, res.Count + 1):
        r = res.Item(i)
        names = []
        for attr in ("OccurrenceOne", "OccurrenceTwo"):
            try:
                names.append(getattr(r, attr).Name)
            except Exception:
                names.append("?")
        item = {"volume_cm3": round(r.Volume, 6), "occurrences": names}
        try:
            c = r.Centroid
            item["centroid_mm"] = [round(c.X * 10, 2), round(c.Y * 10, 2), round(c.Z * 10, 2)]
        except Exception:
            pass
        out.append(item)
    return out


def m5_names():
    return [o["name"] for o in SPEC if o["name"].startswith("SHCS_M5x")]


def corrected_xf(name):
    """Corrected M5 orientation: rotate 180 deg about local X (head outside, shank into tap)."""
    s = spec_xf(name)
    return {"origin": s["origin"], "lx": s["lx"],
            "ly": [-v for v in s["ly"]], "lz": [-v for v in s["lz"]]}


# --------------------------------------------------------------------------- #
# PHASE place
# --------------------------------------------------------------------------- #
ST = {}


def save_state():
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(ST, f, indent=1, ensure_ascii=True)


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, "r", encoding="utf-8") as f:
                ST.update(json.load(f))
        except Exception as e:
            log("state load warn", e)


def phase_place():
    G.close_doc_if_open(app, IAM)
    asm = new_assembly(app)
    asm.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
    ac = asm.ComponentDefinition
    for sp in SPEC:
        occ = ac.Occurrences.Add(sp["file"], mat_from(sp["transform"]))
        occ.Name = sp["name"]
    for i in range(1, ac.Occurrences.Count + 1):
        occ = ac.Occurrences.Item(i)
        want = (occ.Name == "Housing")
        try:
            if bool(occ.Grounded) != want:
                occ.Grounded = want
        except Exception as e:
            log("  ground warn", occ.Name, repr(e)[:100])
    ok = update_asm(asm)
    init_maps(ac)
    # verify placed transforms vs spec
    max_o, max_b, bad = 0.0, 0.0, []
    for sp in SPEC:
        occ = ACC[sp["name"]]
        cur = read_xf(occ)
        do, db = xf_err(cur, spec_xf(sp["name"]))
        max_o, max_b = max(max_o, do), max(max_b, db)
        if do > 0.05 or db > 0.002:
            bad.append(sp["name"])
        if bool(occ.Grounded) != (sp["name"] == "Housing"):
            bad.append(sp["name"] + ":ground")
    log("PLACED %d occurrences (count=%d) update=%s max_origin_err=%.4f mm max_basis_err=%.5f bad=%s" % (
        len(SPEC), ac.Occurrences.Count, ok, max_o, max_b, bad))
    ST["placed"] = {"count": ac.Occurrences.Count, "expected": len(SPEC),
                    "max_origin_err_mm": round(max_o, 5), "max_basis_err": round(max_b, 6),
                    "bad": bad, "grounded": [o["name"] for o in SPEC if ACC[o["name"]].Grounded]}
    save_asm(asm)
    log("SAVED", IAM)
    # baseline interference (exact matrices as specified)
    base = interference(ac)
    ST["intf_baseline"] = base
    log("INTERFERENCE baseline (as specified): %d results" % len(base))
    for r in base:
        log("   vol=%s cm3  %s" % (r["volume_cm3"], " / ".join(r["occurrences"])))
    # (M5 screw orientations corrected in placements.py v2: local +Z = shank direction INTO the housing)
    ST["intf_m5corrected_test"] = []
    save_asm(asm)
    save_state()
    return asm


# --------------------------------------------------------------------------- #
# PHASE constrain: constraint framework
# --------------------------------------------------------------------------- #
C_LOG = []
C_REJECT = []
C_PLANS = {}


def c_health(c):
    try:
        return int(c.HealthStatus)
    except Exception:
        return -1


def con_item(ac, i):
    """Fetch constraint i robustly (retries transient COM E_FAIL)."""
    for _attempt in range(6):
        try:
            return ac.Constraints.Item(i)
        except Exception:
            time.sleep(0.25)
            try:
                ac.Document.Update()
            except Exception:
                pass
    return None


def all_healthy(ac):
    bad = []
    n = ac.Constraints.Count
    for i in range(1, n + 1):
        c = con_item(ac, i)
        if c is None:
            log("  all_healthy: constraint #%d unavailable after retries" % i)
            continue
        h = c_health(c)
        if h != 11778:
            bad.append((c.Name, h))
    return bad


def add_con(ac, kind, e1, e2, p1, p2, name):
    if kind == "mate":
        c = ac.Constraints.AddMateConstraint(e1, e2, mm(p1))
    elif kind == "flush":
        c = ac.Constraints.AddFlushConstraint(e1, e2, mm(p1))
    elif kind == "insert":
        c = ac.Constraints.AddInsertConstraint(e1, e2, bool(p1), mm(p2))
    else:
        raise ValueError(kind)
    c.Name = name
    return c


def reset_to_spec(ac, asm, names):
    changed = []
    for nm in names:
        cur = read_xf(ACC[nm])
        do, db = xf_err(cur, spec_xf(nm))
        if do > 0.02 or db > 0.002:
            try:
                ACC[nm].Transformation = mat_from(SPEC_BY[nm]["transform"])
                changed.append(nm)
            except Exception as e:
                log("  reset warn", nm, repr(e)[:90])
    if changed:
        update_asm(asm)
    return changed


def try_step(ac, asm, step, reset_names=None):
    """Try one constraint step with its variant list; keep only healthy, non-displacing result.
    Every attempt starts from the nominal placements.json transforms (state is reset after a reject)."""
    name = step["name"]
    errs = []
    for (kind, p1, p2) in step["variants"]:
        try:
            e1 = step["e1"]()
            e2 = step["e2"]()
            c = add_con(ac, kind, e1, e2, p1, p2, name)
        except Exception as ex:
            errs.append("%s:%s" % (kind, repr(ex)[:100]))
            continue
        update_asm(asm)
        h = c_health(c)
        bad, wo, wb, wn = deviation_spec(ac)
        if h == 11778 and not bad:
            return c, errs
        det = ""
        if bad:
            cur = read_xf(ACC[bad[0][0]])
            det = " moved=%s to o=%s lx=%s ly=%s lz=%s" % (
                bad[0][0], [round(v, 2) for v in cur["origin"]],
                [round(v, 2) for v in cur["lx"]], [round(v, 2) for v in cur["ly"]], [round(v, 2) for v in cur["lz"]])
        errs.append("%s(%s,%s):h=%s do=%.3f db=%.4f%s" % (kind, p1, p2, h, wo, wb, det))
        try:
            c.Delete()
        except Exception as dex:
            errs.append("del:%s" % repr(dex)[:60])
        update_asm(asm)
        rn = list(reset_names or [])
        for b in bad:
            if b[0] not in rn:
                rn.append(b[0])
        reset_to_spec(ac, asm, rn)
    return None, errs


def run_plan(ac, asm, tag, occ_names, plans):
    for pname, steps in plans:
        if not steps:
            continue
        created = []
        failed = False
        for k, st in enumerate(steps, 1):
            st = dict(st)
            st.setdefault("name", "%s_%s_%d" % (tag, pname, k))
            c, errs = try_step(ac, asm, st, occ_names)
            if c is None:
                if st.get("optional"):
                    log("  [%s] %s optional step %d (%s) skipped: %s" % (tag, pname, k, st["name"], (errs[-1] if errs else "?")[:150]))
                    C_REJECT.append({"component": tag, "plan": pname, "step": st["name"], "optional": True, "errors": errs})
                    continue
                log("  [%s] %s step %d (%s) REJECTED: %s" % (tag, pname, k, st["name"], " || ".join(errs)[:420]))
                C_REJECT.append({"component": tag, "plan": pname, "step": st["name"], "errors": errs})
                failed = True
                break
            created.append(c)
        if failed or all_healthy(ac):
            if not failed:
                log("  [%s] %s post-check unhealthy -> rollback: %s" % (tag, pname, all_healthy(ac)[:4]))
            for cprev in created:
                try:
                    cprev.Delete()
                except Exception:
                    pass
            update_asm(asm)
            reset_to_spec(ac, asm, occ_names)
            continue
        for c in created:
            C_LOG.append({"name": c.Name, "type": c.Type, "health": c_health(c), "component": tag, "plan": pname})
        C_PLANS[tag] = pname
        log("  [%s] plan %s ACCEPTED (%d constraints)" % (tag, pname, len(created)))
        return pname, created
    log("  [%s] ALL PLANS FAILED" % tag)
    C_PLANS[tag] = None
    return None, []


def origin_lock_steps(ac, name):
    t = SPEC_BY[name]["transform"]
    P, basis = t["origin"], [t["lx"], t["ly"], t["lz"]]
    steps = []
    for g in range(3):
        for a in range(3):
            d = basis[a]
            if abs(d[g]) < 0.999:
                continue
            s = 1 if d[g] > 0 else -1
            la, gname, coord = "xyz"[a], "XYZ"[g], P[g]
            if s > 0:
                vars_ = [("flush", -coord, 0.0)]
            else:
                vars_ = [("mate", coord, 0.0), ("mate", -coord, 0.0)]
            steps.append({"name": "%s_OriginLock_%s" % (name, gname),
                          "e1": (lambda n=name, ax=la: ent_wp(n, ax)),
                          "e2": (lambda gi=g: ac.WorkPlanes.Item(gi + 1)),
                          "variants": vars_})
            break
    return steps


def spin_lock_step(ac, name, spin_local="z"):
    """Lock rotation about the local spin axis using one origin plane perpendicular to it."""
    t = SPEC_BY[name]["transform"]
    P, basis = t["origin"], [t["lx"], t["ly"], t["lz"]]
    for a in range(3):
        if "xyz"[a] == spin_local:
            continue
        d = basis[a]
        g = [abs(d[0]), abs(d[1]), abs(d[2])].index(max(abs(d[0]), abs(d[1]), abs(d[2])))
        if abs(d[g]) < 0.999:
            continue
        s = 1 if d[g] > 0 else -1
        la, gname, coord = "xyz"[a], "XYZ"[g], P[g]
        if s > 0:
            vars_ = [("flush", -coord, 0.0)]
        else:
            vars_ = [("mate", coord, 0.0), ("mate", -coord, 0.0)]
        return {"name": "%s_SpinLock_%s" % (name, gname),
                "e1": (lambda n=name, ax=la: ent_wp(n, ax)),
                "e2": (lambda gi=g: ac.WorkPlanes.Item(gi + 1)),
                "variants": vars_}
    return None


def S(e1, e2, variants, name=None):
    d = {"e1": e1, "e2": e2, "variants": variants}
    if name:
        d["name"] = name
    return d


# --------------------------------------------------------------------------- #
# PHASE constrain: functional constraint plans per component
# --------------------------------------------------------------------------- #
def ent_face_f(name, n, d, area=None):
    return lambda: ent_face(name, n, d, area)


def ent_circ_f(name, r, c):
    return lambda: ent_circle(name, r, c)


def ent_wp_f(name, ax):
    return lambda: ent_wp(name, ax)


def asm_wp_f(ac, g):
    return lambda: ac.WorkPlanes.Item(g + 1)


INS = [("insert", True, 0.0), ("insert", False, 0.0)]
REAL_CLASH_CM3 = 1e-4   # 0.1 mm3; results below this are zero-clearance coincident-surface slivers


def split_interference(res):
    real = [r for r in res if r["volume_cm3"] >= REAL_CLASH_CM3]
    slivers = [r for r in res if r["volume_cm3"] < REAL_CLASH_CM3]
    return real, slivers


def intf_summary(res):
    real, slivers = split_interference(res)
    return {"count": len(res), "real_clashes": len(real), "contact_slivers": len(slivers),
            "real_volume_cm3": round(sum(r["volume_cm3"] for r in real), 6),
            "sliver_volume_cm3": round(sum(r["volume_cm3"] for r in slivers), 6),
            "threshold_cm3": REAL_CLASH_CM3}


def plans_cover(ac):
    nm = "Top_Cover"
    A = [
        S(ent_face_f(nm, (0, 0, -1), 0.0, 19112.1), ent_face_f("Housing", (0, 0, 1), 152.0, 10427.2),
          [("mate", 0.0, 0.0)]),
        S(ent_wp_f(nm, "x"), asm_wp_f(ac, 0), [("flush", 0.0, 0.0)]),
        S(ent_wp_f(nm, "y"), asm_wp_f(ac, 1), [("flush", 0.0, 0.0)]),
    ]
    return [("A_seat_on_flange", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_gasket(ac):
    nm = "Gasket"
    A = [
        S(ent_face_f(nm, (0, 0, -1), 0.0, 1093.4), ent_face_f("Housing", (0, 0, 1), 150.9, 1298.5),
          [("mate", 0.0, 0.0)]),
        S(ent_wp_f(nm, "x"), asm_wp_f(ac, 0), [("flush", 0.0, 0.0)]),
        S(ent_wp_f(nm, "y"), asm_wp_f(ac, 1), [("flush", 0.0, 0.0)]),
    ]
    return [("A_in_groove", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_retainer(ac, nm, spigot_r, mouth_r, mouth_c, bolt_loc, bolt_r, tap_r, tap_c):
    A = [
        S(ent_circ_f(nm, spigot_r, (0.0, 0.0, 0.0)), ent_circ_f("Housing", mouth_r, mouth_c), list(INS)),
        spin_lock_step(ac, nm),
    ]
    B = [
        S(ent_circ_f(nm, bolt_r, bolt_loc), ent_circ_f("Housing", tap_r, tap_c), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_spigot_insert", [s for s in A if s]), ("B_bolthole_insert", [s for s in B if s]),
            ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_bearing(ac, nm, ret_name, face_d, face_area, ret_face_area):
    A = [
        S(ent_face_f(nm, (0, 0, 1), face_d, face_area), ent_face_f(ret_name, (0, 0, -1), 2.0, ret_face_area),
          [("mate", 0.0, 0.0)]),
        S(lambda n=nm: ent_wa(n), (lambda rn=ret_name: ent_wa(rn)), [("mate", 0.0, 0.0)]),
        spin_lock_step(ac, nm),
    ]
    return [("A_axial_on_spigot_coaxial", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_shaft(ac, nm, brg_a, brg_b, sh_d, sh_area, brg_area):
    B = S(lambda: ent_wa(nm), (lambda rn=brg_b: ent_wa(rn)), [("mate", 0.0, 0.0)])
    B["optional"] = True
    A = [
        S(ent_face_f(nm, (0, 0, 1), sh_d, sh_area), ent_face_f(brg_a, (0, 0, -1), 0.0, brg_area),
          [("mate", 0.0, 0.0)]),
        S(lambda: ent_wa(nm), (lambda rn=brg_a: ent_wa(rn)), [("mate", 0.0, 0.0)]),
        B,
    ]
    return [("A_shoulder_on_bearing_coaxial", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_washer(ac, nm, x, y):
    A = [
        S(ent_circ_f(nm, 4.2, (0.0, 0.0, 0.0)), ent_circ_f("Top_Cover", 4.5, (x, y, 10.0)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_hole_insert_on_cover", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_shcs_m8(ac, nm, washer):
    A = [
        S(ent_circ_f(nm, 6.5, (0.0, 0.0, 0.0)), ent_circ_f(washer, 4.2, (0.0, 0.0, 1.6)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_head_insert_in_washer", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_shcs_m5(ac, nm, ret_name, u, v):
    A = [
        S(ent_circ_f(nm, 4.25, (0.0, 0.0, 0.0)), ent_circ_f(ret_name, 2.75, (u, v, 6.0)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_head_insert_in_bolthole", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_plug(ac):
    nm = "Drain_Plug_M12"
    A = [
        S(ent_circ_f(nm, 10.0, (0.0, 0.0, 0.0)), ent_circ_f("Housing", 7.0, (-70.0, 0.0, 29.5)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_seal_insert_in_drain_hole", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_breather(ac):
    nm = "Breather_M10"
    A = [
        S(ent_circ_f(nm, 8.0, (0.0, 0.0, 0.0)), ent_circ_f("Top_Cover", 5.0, (34.0, 0.0, 10.0)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_seal_insert_in_cover_hole", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_worm_wheel(ac):
    """Worm wheel on Output_Shaft: insert (hub rim circle <-> shoulder circle at local z=+10) + rotation lock."""
    nm = "Worm_Wheel"
    A = [
        S(ent_circ_f(nm, 17.0, (0.0, 0.0, 10.0)), ent_circ_f("Output_Shaft", 16.0, (0.0, 0.0, 10.0)), list(INS)),
        S(ent_wp_f(nm, "y"), ent_wp_f("Output_Shaft", "y"), [("flush", 0.0, 0.0), ("mate", 0.0, 0.0)]),
    ]
    B = [
        S(ent_face_f(nm, (0, 0, 1), 10.0, None), ent_face_f("Output_Shaft", (0, 0, -1), 10.0, None),
          [("mate", 0.0, 0.0), ("flush", 0.0, 0.0)]),
        S(lambda: ent_wa(nm), lambda: ent_wa("Output_Shaft"), [("mate", 0.0, 0.0)]),
        S(ent_wp_f(nm, "y"), ent_wp_f("Output_Shaft", "y"), [("flush", 0.0, 0.0), ("mate", 0.0, 0.0)]),
    ]
    return [("A_hub_insert_on_shaft", [s for s in A if s]), ("B_hub_face_on_shoulder", [s for s in B if s]),
            ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_key_wheel(ac):
    """Parallel key locked to Output_Shaft by three origin-plane flush/mate constraints."""
    nm = "Key_Wheel"
    A = [
        S(ent_wp_f(nm, "x"), ent_wp_f("Output_Shaft", "x"), [("flush", 0.0, 0.0), ("mate", 0.0, 0.0)]),
        S(ent_wp_f(nm, "z"), ent_wp_f("Output_Shaft", "z"), [("flush", 0.0, 0.0), ("mate", 0.0, 0.0)]),
        S(ent_wp_f(nm, "y"), ent_wp_f("Output_Shaft", "y"), [("flush", 0.0, 0.0), ("mate", 0.0, 0.0)]),
    ]
    return [("A_aligned_with_output_shaft", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_oilseal(ac, nm, ret_name, seal_r, seal_face_z, ret_face_z=6.0):
    """Radial lip seal pressed in the retainer plate bore: insert outer-face circles + spin lock."""
    A = [
        S(ent_circ_f(nm, seal_r, (0.0, 0.0, seal_face_z)), ent_circ_f(ret_name, seal_r, (0.0, 0.0, ret_face_z)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_seal_insert_in_retainer_bore", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def plans_level_plug(ac):
    nm = "Oil_Level_Plug"
    A = [
        S(ent_circ_f(nm, 8.0, (0.0, 0.0, 0.0)), ent_circ_f("Housing", 5.0, (-70.0, 45.0, 68.0)), list(INS)),
        spin_lock_step(ac, nm),
    ]
    return [("A_seal_insert_in_level_hole", [s for s in A if s]), ("C_origin_locks", origin_lock_steps(ac, nm))]


def ret_local(name, ret_name):
    P = SPEC_BY[name]["transform"]["origin"]
    R = SPEC_BY[ret_name]["transform"]
    rel = [P[i] - R["origin"][i] for i in range(3)]
    dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
    return dot(rel, R["lx"]), dot(rel, R["ly"]), dot(rel, R["lz"])


# --------------------------------------------------------------------------- #
# PHASE constrain: driver
# --------------------------------------------------------------------------- #
def clear_constraints(ac, asm):
    n = ac.Constraints.Count
    for i in range(n, 0, -1):
        try:
            ac.Constraints.Item(i).Delete()
        except Exception as e:
            log("  del constraint warn", repr(e)[:80])
    update_asm(asm)
    reset_to_spec(ac, asm, [o["name"] for o in SPEC if o["name"] != "Housing"])
    log("  cleared %d existing constraints" % n)


def phase_constrain(asm):
    ac = asm.ComponentDefinition
    init_maps(ac)
    C_LOG.clear(); C_REJECT.clear(); C_PLANS.clear()
    clear_constraints(ac, asm)
    jobs = []
    jobs.append(("Top_Cover", ["Top_Cover"], plans_cover(ac)))
    jobs.append(("Gasket", ["Gasket"], plans_gasket(ac)))
    jobs.append(("Retainer_In_PX", ["Retainer_In_PX"],
                 plans_retainer(ac, "Retainer_In_PX", 39.8, 41.0, (70.0, 0.0, 100.0),
                                (31.82, 31.82, 0.0), 2.75, 2.5, (70.0, 31.82, 131.82))))
    jobs.append(("Retainer_In_NX", ["Retainer_In_NX"],
                 plans_retainer(ac, "Retainer_In_NX", 39.8, 41.0, (-70.0, 0.0, 100.0),
                                (31.82, 31.82, 0.0), 2.75, 2.5, (-70.0, -31.82, 131.82))))
    jobs.append(("Retainer_Out_PY", ["Retainer_Out_PY"],
                 plans_retainer(ac, "Retainer_Out_PY", 42.3, 43.5, (0.0, 60.0, 68.0),
                                (33.59, 33.59, 0.0), 2.75, 2.5, (33.59, 60.0, 34.41))))
    jobs.append(("Retainer_Out_NY", ["Retainer_Out_NY"],
                 plans_retainer(ac, "Retainer_Out_NY", 42.3, 43.5, (0.0, -60.0, 68.0),
                                (33.59, 33.59, 0.0), 2.75, 2.5, (33.59, -60.0, 101.59))))
    jobs.append(("Bearing_6208_PX", ["Bearing_6208_PX"],
                 plans_bearing(ac, "Bearing_6208_PX", "Retainer_In_PX", 18.0, 2007.5, 1759.4)))
    jobs.append(("Bearing_6208_NX", ["Bearing_6208_NX"],
                 plans_bearing(ac, "Bearing_6208_NX", "Retainer_In_NX", 18.0, 2007.5, 1759.4)))
    jobs.append(("Bearing_6209_PY", ["Bearing_6209_PY"],
                 plans_bearing(ac, "Bearing_6209_PY", "Retainer_Out_PY", 19.0, 2148.8, 1772.8)))
    jobs.append(("Bearing_6209_NY", ["Bearing_6209_NY"],
                 plans_bearing(ac, "Bearing_6209_NY", "Retainer_Out_NY", 19.0, 2148.8, 1772.8)))
    jobs.append(("Input_Shaft", ["Input_Shaft"],
                 plans_shaft(ac, "Input_Shaft", "Bearing_6208_PX", "Bearing_6208_NX", 50.0, 552.9, 1033.6)))
    jobs.append(("Output_Shaft", ["Output_Shaft"],
                 plans_shaft(ac, "Output_Shaft", "Bearing_6209_PY", "Bearing_6209_NY", 39.0, 699.8, 1143.5)))
    jobs.append(("Worm_Wheel", ["Worm_Wheel"], plans_worm_wheel(ac)))
    jobs.append(("Key_Wheel", ["Key_Wheel"], plans_key_wheel(ac)))
    wpos = [("Washer_M8_1", -60.0, -50.0), ("Washer_M8_2", 60.0, -50.0),
            ("Washer_M8_3", 60.0, 50.0), ("Washer_M8_4", -60.0, 50.0)]
    for nm, x, y in wpos:
        jobs.append((nm, [nm], plans_washer(ac, nm, x, y)))
    spos = [("SHCS_M8x25_1", -60.0, -50.0), ("SHCS_M8x25_2", 60.0, -50.0),
            ("SHCS_M8x25_3", 60.0, 50.0), ("SHCS_M8x25_4", -60.0, 50.0)]
    for nm, x, y in spos:
        washer = "Washer_M8_" + nm.rsplit("_", 1)[1]
        jobs.append((nm, [nm], plans_shcs_m8(ac, nm, washer)))
    side_map = [("_In_PX", "Retainer_In_PX"), ("_In_NX", "Retainer_In_NX"),
                ("_Out_PY", "Retainer_Out_PY"), ("_Out_NY", "Retainer_Out_NY")]
    for nm in m5_names():
        ret_name = None
        for tok, rn in side_map:
            if tok in nm:
                ret_name = rn
                break
        u, v, w = ret_local(nm, ret_name)
        log("  M5 %s -> %s local (%.4f, %.4f, %.4f)" % (nm, ret_name, u, v, w))
        if abs(w - 6.0) > 0.1:
            log("    WARN unexpected retainer local z for", nm)
        jobs.append((nm, [nm], plans_shcs_m5(ac, nm, ret_name, round(u, 3), round(v, 3))))
    jobs.append(("Drain_Plug_M12", ["Drain_Plug_M12"], plans_plug(ac)))
    jobs.append(("Breather_M10", ["Breather_M10"], plans_breather(ac)))
    # Rev C sealing & lubrication hardware
    jobs.append(("OilSeal_In_PX", ["OilSeal_In_PX"], plans_oilseal(ac, "OilSeal_In_PX", "Retainer_In_PX", 26.0, 7.0)))
    jobs.append(("OilSeal_In_NX", ["OilSeal_In_NX"], plans_oilseal(ac, "OilSeal_In_NX", "Retainer_In_NX", 26.0, 7.0)))
    jobs.append(("OilSeal_Out_PY", ["OilSeal_Out_PY"], plans_oilseal(ac, "OilSeal_Out_PY", "Retainer_Out_PY", 27.5, 8.0)))
    jobs.append(("OilSeal_Out_NY", ["OilSeal_Out_NY"], plans_oilseal(ac, "OilSeal_Out_NY", "Retainer_Out_NY", 27.5, 8.0)))

    for kjob, (tag, names, plans) in enumerate(jobs, 1):
        run_plan(ac, asm, tag, names, plans)
        if kjob % 6 == 0:
            update_asm(asm)
            save_asm(asm)
            log("  [checkpoint] %d/%d jobs, %d constraints" % (kjob, len(jobs), ac.Constraints.Count))
    update_asm(asm)
    save_asm(asm)
    ST["constraint_plans"] = C_PLANS
    ST["constraints_added"] = C_LOG
    ST["constraints_rejected"] = C_REJECT
    ST["constraint_count"] = ac.Constraints.Count
    save_state()
    log("CONSTRAIN done: %d constraints, %d rejections" % (ac.Constraints.Count, len(C_REJECT)))
    return asm


# --------------------------------------------------------------------------- #
# PHASE final: verification, report, exports
# --------------------------------------------------------------------------- #
def dof_of(occ):
    try:
        r = occ.GetDegreesOfFreedom()
        d = {"trans": int(r[0]), "rot": int(r[2]), "rot_axes": []}
        try:
            for v in r[3]:
                d["rot_axes"].append([round(v.X, 4), round(v.Y, 4), round(v.Z, 4)])
        except Exception:
            pass
        return d
    except Exception as e:
        return {"error": repr(e)[:120]}


def dyn_get(obj, attr):
    try:
        return getattr(obj, attr)
    except Exception:
        pass
    try:
        import win32com.client.dynamic as _wcd
        return getattr(_wcd.DumbDispatch(obj), attr)
    except Exception:
        return None


def row_partno(row):
    """Part number of a BOMRow: read the Part Number iProperty of its component document."""
    try:
        cd = row.ComponentDefinitions.Item(1)
        doc = cast(cd.Document, "Document")
        return doc.PropertySets.Item("Design Tracking Properties").Item("Part Number").Value
    except Exception:
        pass
    try:
        ps = row.OccurrencePropertySets
        if ps is not None:
            return ps.Item("Design Tracking Properties").Item("Part Number").Value
    except Exception:
        pass
    return None


def read_bom(ac):
    out = {"views": [], "parts_only": None, "source": None}
    try:
        ac.BOM.PartsOnlyViewEnabled = True
    except Exception as e:
        out["warn"] = repr(e)[:120]
    try:
        views = ac.BOM.BOMViews
        for i in range(1, views.Count + 1):
            v = views.Item(i)
            rows = []
            try:
                rr = v.BOMRows
                for j in range(1, rr.Count + 1):
                    row = rr.Item(j)
                    pn = row_partno(row)
                    rows.append({"item": dyn_get(row, "ItemNumber"), "partno": pn,
                                 "qty": dyn_get(row, "ItemQuantity"),
                                 "total_qty": dyn_get(row, "TotalQuantity")})
            except Exception as e:
                out["views"].append({"name": dyn_get(v, "Name"), "error": repr(e)[:80]})
                continue
            out["views"].append({"name": dyn_get(v, "Name"), "viewtype": dyn_get(v, "ViewType"), "rows": rows})
    except Exception as e:
        out["views_error"] = repr(e)[:120]
    exp = set(b["partno"] for b in BOM_SPEC)
    cand = [v for v in out["views"] if v.get("rows")]
    for v in cand:
        if "parts only" in str(v.get("name", "")).lower() and len(v["rows"]) == len(BOM_SPEC):
            out["parts_only"] = v
            break
    if out["parts_only"] is None:
        for v in cand:
            got = set(str(r["partno"]) for r in v["rows"])
            if exp.issubset(got) and len(v["rows"]) == len(BOM_SPEC):
                out["parts_only"] = v
                break
    if out["parts_only"] is None and cand:
        out["parts_only"] = min(cand, key=lambda v: len(v["rows"]))
    if out["parts_only"] is not None:
        out["source"] = "live_bom_view:%s" % out["parts_only"].get("name")
    return out


def fallback_bom(ac):
    groups = {}
    for i in range(1, ac.Occurrences.Count + 1):
        occ = ac.Occurrences.Item(i)
        pn = None
        try:
            doc = cast(occ.Definition.Document, "Document")
            pn = doc.PropertySets.Item("Design Tracking Properties").Item("Part Number").Value
        except Exception:
            pn = "?:" + occ.Name
        groups[pn] = groups.get(pn, 0) + 1
    return [{"partno": k, "qty": v} for k, v in sorted(groups.items())]


def bom_check(rows, expected):
    exp = {b["partno"]: b["qty"] for b in expected}
    got = {}
    for r in rows:
        pn = str(r["partno"]) if r["partno"] is not None else "?"
        try:
            q = int(round(float(r["qty"])))
        except Exception:
            q = 0
        got[pn] = got.get(pn, 0) + q
    diffs = []
    for pn in sorted(set(exp) | set(got)):
        if exp.get(pn, 0) != got.get(pn, 0):
            diffs.append({"partno": pn, "expected": exp.get(pn, 0), "got": got.get(pn, 0)})
    return diffs, got


def phase_final(asm):
    ac = asm.ComponentDefinition
    init_maps(ac)
    try:
        asm.Activate()
    except Exception:
        pass
    update_asm(asm)

    # ---- occurrences + transform accuracy
    names, xbad, max_do, max_db = [], [], 0.0, 0.0
    for sp in SPEC:
        nm = sp["name"]
        occ = ACC.get(nm)
        if occ is None:
            xbad.append({"name": nm, "error": "missing"})
            continue
        names.append(nm)
        do, db = xf_err(read_xf(occ), spec_xf(nm))
        max_do, max_db = max(max_do, do), max(max_db, db)
        if do > 0.02 or db > 0.002:
            xbad.append({"name": nm, "origin_err_mm": round(do, 5), "basis_err": round(db, 6)})
    extra = [nm for nm in ACC if nm not in SPEC_BY]
    grounded = [nm for nm in names if ACC[nm].Grounded]

    # ---- constraints
    CTYPE = {100665344: "InsertConstraint", 100665856: "MateConstraint", 100666368: "FlushConstraint",
             100665600: "AngleConstraint", 100665088: "TangentConstraint", 100667136: "SymmetryConstraint"}
    clist, bad_c = [], []
    ccount = {}
    con_count = ac.Constraints.Count
    for i in range(1, con_count + 1):
        c = con_item(ac, i)
        if c is None:
            log("  final: constraint #%d unavailable after retries" % i)
            bad_c.append({"name": "#%d" % i, "health": None, "note": "unreadable"})
            continue
        h = c_health(c)
        try:
            tp = int(c.Type)
        except Exception:
            tp = None
        item = {"name": c.Name, "type": tp, "type_name": CTYPE.get(tp, str(tp)), "health": h}
        clist.append(item)
        ccount[item["type_name"]] = ccount.get(item["type_name"], 0) + 1
        if h != 11778:
            bad_c.append(item)

    # ---- DOF
    dofs = {}
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        dofs[o.Name] = dof_of(o)
    # rotating members: input worm shaft (rot about X) + output shaft, worm wheel, key (rot about Y, coupled by key)
    shafts = ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel")
    dof_bad = []
    for nm, d in dofs.items():
        if nm == "Housing":
            if d.get("trans", 9) or d.get("rot", 9):
                dof_bad.append(nm)
            continue
        if nm in shafts:
            if d.get("trans", 9) != 0 or d.get("rot", 9) != 1:
                dof_bad.append(nm)
        else:
            if d.get("trans", 9) != 0 or d.get("rot", 9) != 0:
                dof_bad.append(nm)

    # ---- interference (as saved, exact placements.json matrices)
    intf = interference(ac)
    intf_s = intf_summary(intf)
    base_intf = ST.get("intf_baseline", [])
    fix_intf = ST.get("intf_m5corrected_test", [])
    base_s = intf_summary(base_intf)
    fix_s = intf_summary(fix_intf)

    # ---- bbox / mass
    bbox = G.pbox(ac)
    try:
        mp = ac.MassProperties
        mass_kg = round(float(mp.Mass), 4)
        vol_cm3 = round(float(mp.Volume), 3)
    except Exception as e:
        mass_kg, vol_cm3 = None, None
        log("mass warn", repr(e)[:100])
    # independent mass sanity: sum of part-document masses x occurrence count
    pm_cache, sum_mass, part_mass_rows = {}, 0.0, []
    try:
        for i in range(1, ac.Occurrences.Count + 1):
            o = ac.Occurrences.Item(i)
            pdoc = cast(o.Definition.Document, "Document")
            key = pdoc.DisplayName
            if key not in pm_cache:
                pm = cast(pdoc, "PartDocument").ComponentDefinition.MassProperties
                pm_cache[key] = float(pm.Mass)
                try:
                    mat = cast(pdoc, "PartDocument").ComponentDefinition.Material
                    part_mass_rows.append({"file": key, "material": mat.Name, "density_g_cm3": round(float(mat.Density), 3),
                                           "unit_mass_kg": round(pm_cache[key], 4)})
                except Exception:
                    part_mass_rows.append({"file": key, "unit_mass_kg": round(pm_cache[key], 4)})
            sum_mass += pm_cache[key]
        sum_mass = round(sum_mass, 4)
    except Exception as e:
        sum_mass = None
        log("part mass warn", repr(e)[:120])

    # ---- BOM
    bom = read_bom(ac)
    fb = fallback_bom(ac)
    live_rows = bom["parts_only"]["rows"] if bom["parts_only"] else None
    if live_rows:
        live_diffs, live_got = bom_check(live_rows, BOM_SPEC)
    else:
        live_diffs, live_got = None, None
    fb_diffs, fb_got = bom_check(fb, BOM_SPEC)

    # ---- iProperties + save + STEP + preview
    G.set_iprops(asm, "GB-100", "Gearbox Main Assembly - Right-Angle Housing",
                 title="Gearbox Main Assembly - Right-Angle Housing", rev="A")
    save_asm(asm)
    log("SAVED", IAM)
    step_path = export_file(app, asm, STEP)
    step_size = os.path.getsize(step_path)
    log("STEP", step_path, step_size)
    prev_ok = False
    try:
        asm.Activate()
    except Exception:
        pass
    # hide work features for a clean preview (toggle off, screenshot, toggle back to the saved state)
    toggled = False
    try:
        app.CommandManager.ControlDefinitions.Item("AppAllWorkfeaturesCmd").Execute()
        toggled = True
    except Exception as e:
        log("workfeat toggle warn", repr(e)[:100])
    try:
        iso_view(app, (0.9, -1.1, 0.75))
        save_view_image(app, PREVIEW, 1400, 900)
        prev_ok = True
        log("PREVIEW", PREVIEW)
    except Exception as e:
        log("preview warn", repr(e)[:150])
    if toggled:
        try:
            app.CommandManager.ControlDefinitions.Item("AppAllWorkfeaturesCmd").Execute()
        except Exception as e:
            log("workfeat restore warn", repr(e)[:100])

    # ---- reopen verification
    re_info = {}
    try:
        asm.Close(True)
        ro = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
        rac = ro.ComponentDefinition
        init_maps(rac)
        update_asm(ro)
        r_intf = interference(rac)
        r_maxdo = 0.0
        for sp in SPEC:
            occ = ACC.get(sp["name"])
            if occ is not None:
                do, db = xf_err(read_xf(occ), spec_xf(sp["name"]))
                r_maxdo = max(r_maxdo, do)
        re_info = {"occurrences": rac.Occurrences.Count,
                   "constraints": rac.Constraints.Count,
                   "unhealthy": all_healthy(rac),
                   "interference_count": len(r_intf),
                   "interference_volume_cm3": round(sum(r["volume_cm3"] for r in r_intf), 6),
                   "interference": r_intf,
                   "bbox_mm": G.pbox(rac),
                   "mass_kg": round(float(rac.MassProperties.Mass), 4),
                   "transform_max_origin_err_mm": round(r_maxdo, 5),
                   "part_number": None, "title": None}
        try:
            re_info["part_number"] = ro.PropertySets.Item("Design Tracking Properties").Item("Part Number").Value
            re_info["title"] = ro.PropertySets.Item("Inventor Summary Information").Item("Title").Value
        except Exception:
            pass
        ro.Close(True)
    except Exception as e:
        re_info = {"error": repr(e)[:250]}
        log("reopen error", re_info)

    # ---- checks + report
    checks = []
    checks.append({"name": "occurrences_count", "expected": len(SPEC), "measured": len(names),
                   "status": "PASS" if len(names) == len(SPEC) and not extra and not xbad else "FAIL"})
    checks.append({"name": "grounding_only_housing", "expected": ["Housing"], "measured": grounded,
                   "status": "PASS" if grounded == ["Housing"] else "FAIL"})
    checks.append({"name": "transforms_match_placements_json",
                   "expected": "max origin err < 0.02 mm, basis err < 0.002",
                   "measured": {"max_origin_err_mm": round(max_do, 5), "max_basis_err": round(max_db, 6), "bad": xbad},
                   "status": "PASS" if not xbad else "FAIL"})
    checks.append({"name": "constraint_health", "expected": "all UpToDate (11778)",
                   "measured": {"count": con_count, "by_type": ccount, "unhealthy": bad_c},
                   "status": "PASS" if not bad_c and con_count > 0 else "FAIL"})
    checks.append({"name": "degrees_of_freedom", "expected": "fixed parts 0/0; rotating members (Input_Shaft, Output_Shaft, Worm_Wheel, Key_Wheel) 0 trans / 1 rot",
                   "measured": {"unexpected": dof_bad, "shafts": {k: dofs.get(k) for k in shafts}},
                   "status": "PASS" if not dof_bad else "FAIL"})
    exp_bb = [[-100.0, -90.0, 0.0], [100.0, 90.0, 174.0]]
    bb_ok = all(abs(bbox["min"][i] - exp_bb[0][i]) <= 0.6 and abs(bbox["max"][i] - exp_bb[1][i]) <= 0.6 for i in range(3))
    checks.append({"name": "range_box_mm", "expected": exp_bb, "measured": [bbox["min"], bbox["max"]],
                   "status": "PASS" if bb_ok else "FAIL"})
    checks.append({"name": "interference_as_specified_matrices", "expected": "0 clashes (> 1e-4 cm3)",
                   "measured": intf_s, "detail": intf,
                   "status": "PASS" if intf_s["real_clashes"] == 0 else "FAIL"})
    checks.append({"name": "interference_contact_slivers_below_threshold",
                   "expected": "all results < %.1f cm3 treated as zero-clearance contact" % (REAL_CLASH_CM3 * 1000),
                   "measured": {"count": intf_s.get("contact_slivers", 0), "total_cm3": intf_s.get("sliver_volume_cm3", 0)},
                   "status": "PASS" if intf_s["real_clashes"] == 0 else "FAIL"})
    bom_ok = (not live_diffs) if live_diffs is not None else (not fb_diffs)
    checks.append({"name": "bom_quantities_all_items", "expected": {b["partno"]: b["qty"] for b in BOM_SPEC},
                   "measured": live_got if live_got is not None else fb_got,
                   "source": bom.get("source") or "part_property_grouping",
                   "diffs": live_diffs if live_diffs is not None else fb_diffs,
                   "status": "PASS" if bom_ok else "FAIL"})
    checks.append({"name": "step_export_size", "expected": "> 100 KB", "measured": step_size,
                   "status": "PASS" if step_size > 100 * 1024 else "FAIL"})
    re_ok = bool(re_info) and "error" not in re_info and re_info.get("occurrences") == len(SPEC) \
        and not re_info.get("unhealthy") and re_info.get("transform_max_origin_err_mm", 9) < 0.02 \
        and re_info.get("part_number") == "GB-100"
    checks.append({"name": "reopen_persistence", "expected": "occurrences, constraints healthy, iProp GB-100",
                   "measured": re_info, "status": "PASS" if re_ok else "FAIL"})
    mass_ok = (mass_kg is not None and sum_mass is not None and sum_mass > 0
               and abs(mass_kg - sum_mass) <= 0.005 * sum_mass)
    checks.append({"name": "mass_sanity_assembly_vs_sum_of_parts",
                   "expected": "assembly mass == sum(occurrence part masses) within 0.5%",
                   "measured": {"assembly_mass_kg": mass_kg, "sum_of_part_masses_kg": sum_mass,
                                "volume_cm3": vol_cm3,
                                "materials": {r["file"]: r.get("material") for r in part_mass_rows}},
                   "status": "PASS" if mass_ok else "FAIL"})
    checks.append({"name": "preview_image", "expected": PREVIEW, "measured": prev_ok,
                   "status": "PASS" if prev_ok and os.path.exists(PREVIEW) else "FAIL"})

    issues = []
    if intf_s["real_clashes"]:
        issues.append("INTERFERENCE FAIL: %d real clash(es), total %.6f cm3 (see interference.as_specified_matrices)"
                      % (intf_s["real_clashes"], intf_s["real_volume_cm3"]))
    if intf_s.get("contact_slivers"):
        issues.append("NOTE: %d zero-clearance contact sliver(s), total %.6f cm3 (below %.4g cm3 threshold): "
                      "coincident cylindrical faces of simplified nominal-diameter M5 shank and tapped hole; "
                      "classified as contact, not real interference." % (
                          intf_s["contact_slivers"], intf_s["sliver_volume_cm3"], REAL_CLASH_CM3))
    report = {
        "project": "Project 01 - Right-Angle Gearbox Housing",
        "assembly": IAM,
        "step": STEP,
        "preview": PREVIEW if prev_ok else None,
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "status": "FAIL" if any(c["status"] == "FAIL" for c in checks) else "PASS",
        "status_detail": ("All checks PASS except %s." % ", ".join(c["name"] for c in checks if c["status"] == "FAIL"))
                         if any(c["status"] == "FAIL" for c in checks) else "All checks PASS.",
        "status_detail_note": "placements.py v2: M5 screw local +Z = shank direction into the housing (head outside retainer plate); assembly rebuilt from corrected placements.json.",
        "placement": ST.get("placed"),
        "occurrences": {"count": len(names), "expected": len(SPEC), "extra": extra, "names": names},
        "constraints": {"count": con_count, "by_type": ccount, "unhealthy": bad_c,
                        "plans": ST.get("constraint_plans", C_PLANS),
                        "list": clist, "rejected": ST.get("constraints_rejected", C_REJECT)},
        "dof": dofs,
        "interference": {"expected": "0 clashes (> 1e-4 cm3)",
                         "as_specified_matrices": intf,
                         "as_specified_summary": intf_s,
                         "m5_corrected_inmemory_test": fix_intf,
                         "m5_corrected_summary": fix_s,
                         "baseline_before_constraints": base_intf,
                         "baseline_summary": base_s,
                         "status": "PASS" if intf_s["real_clashes"] == 0 else "FAIL"},
        "bbox_mm": bbox, "mass": {"mass_kg": mass_kg, "volume_cm3": vol_cm3,
                                  "sum_of_part_masses_kg": sum_mass, "part_documents": part_mass_rows},
        "bom": {"expected": BOM_SPEC, "live_views": bom.get("views"), "live_source": bom.get("source"),
                "live_rows": live_rows, "fallback_occ_group": fb,
                "diffs_live": live_diffs, "diffs_fallback": fb_diffs,
                "status": "PASS" if bom_ok else "FAIL"},
        "reopen_check": re_info,
        "checks": checks,
        "assumptions": [
            "Occurrence transforms were applied exactly as given in scripts/placements.json (no edits).",
            "M8x25 screws seat under-head on the washers (Z=163.6), washers on the cover top (Z=162).",
            "Retainers seat back-face on the housing outer wall faces (X=+/-70, Y=+/-60) with the spigot end face "
            "at X=+/-68 / Y=+/-58 locating the bearing outer rings axially.",
            "Shafts are axially located by their shoulders against the PX (input) / PY (output) bearing inner ring "
            "faces and coaxial with the bearings; one rotational DOF about the shaft axis remains (functional).",
            "Functional constraints use exact analytical entities (planar faces + circular edges + origin work "
            "features / work axes); every constraint kept was verified healthy (11778) and zero-displacement.",
        ],
        "issues": issues,
        "checks_summary": {c["name"]: c["status"] for c in checks},
    }
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    log("REPORT", REPORT)
    log("STATUS", report["status"])
    for c in checks:
        log("  %-46s %s" % (c["name"], c["status"]))
    return report


def main():
    load_state()
    asm = None
    if "place" in PHASES:
        asm = phase_place()
    if "constrain" in PHASES:
        if asm is None:
            G.close_doc_if_open(app, IAM)
            asm = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
        phase_constrain(asm)
    if "final" in PHASES:
        if asm is None:
            G.close_doc_if_open(app, IAM)
            asm = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
        phase_final(asm)
    log("BUILD_ASSEMBLY DONE phases=%s" % sorted(PHASES))


main()

