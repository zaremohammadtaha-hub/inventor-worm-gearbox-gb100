# -*- coding: utf-8 -*-
"""ext_fix_shcs.py - add the missing constraints for SHCS_M5x16_Out_PY_1 (transient COM failure during bulk build)."""
import sys, os, math, json
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *

IAM = os.path.join(ASSY, "00_Main_Assembly.iam")
PL = read_placements()
SPEC = {o["name"]: o["transform"] for o in PL["occurrences"]}

close_doc_if_open(app, IAM)
asm = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
ac = asm.ComponentDefinition
asm.Update2(True)
occ = {}
for i in range(1, ac.Occurrences.Count + 1):
    o = ac.Occurrences.Item(i)
    occ[o.Name] = o
name = "SHCS_M5x16_Out_PY_1"
ret = "Retainer_Out_PY"


def read_xf(o):
    tr = o.Transformation
    o0, x, y, z = tr.GetCoordinateSystem()
    return {"origin": [o0.X * 10, o0.Y * 10, o0.Z * 10], "lx": [x.X, x.Y, x.Z], "ly": [y.X, y.Y, y.Z], "lz": [z.X, z.Y, z.Z]}


def dev_ok():
    bad = []
    for nm, o in occ.items():
        s = SPEC[nm]; cur = read_xf(o)
        do = max(abs(cur["origin"][k] - s["origin"][k]) for k in range(3))
        db = max(max(abs(cur[key][k] - s[key][k]) for k in range(3)) for key in ("lx", "ly", "lz"))
        if do > 0.05 or db > 0.002:
            bad.append((nm, round(do, 3), round(db, 5)))
    return bad


def proxy_circle(o, r, center):
    pdef = cast(o.Definition, "PartComponentDefinition")
    for e in pdef.SurfaceBodies.Item(1).Edges:
        try:
            if e.GeometryType != 5124:
                continue
            g = e.Geometry
            if abs(g.Radius * 10 - r) > 0.06:
                continue
            c = g.Center
            if abs(c.X * 10 - center[0]) <= 0.25 and abs(c.Y * 10 - center[1]) <= 0.25 and abs(c.Z * 10 - center[2]) <= 0.25:
                return o.CreateGeometryProxy(e)
        except Exception:
            pass
    raise KeyError("circle r=%s c=%s not found" % (r, center))


def proxy_wp(o, axis):
    pdef = cast(o.Definition, "PartComponentDefinition")
    for k in range(1, pdef.WorkPlanes.Count + 1):
        wp = pdef.WorkPlanes.Item(k)
        n = wp.Plane.Normal
        comps = [abs(n.X), abs(n.Y), abs(n.Z)]
        if "xyz"[comps.index(max(comps))] == axis:
            return o.CreateGeometryProxy(wp)
    raise KeyError("wp " + axis)


# local hole position of retainer for this screw
R = SPEC[ret]
P = SPEC[name]["origin"]
rel = [P[i] - R["origin"][i] for i in range(3)]
dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
u, v, w = dot(rel, R["lx"]), dot(rel, R["ly"]), dot(rel, R["lz"])
print("retainer local hole:", round(u, 3), round(v, 3), round(w, 3))

e1 = proxy_circle(occ[name], 4.25, (0.0, 0.0, 0.0))
e2 = proxy_circle(occ[ret], 2.75, (round(u, 4), round(v, 4), 6.0))
c1 = None
for axes_opposed in (True, False):
    try:
        c = ac.Constraints.AddInsertConstraint(e1, e2, axes_opposed, 0.0)
    except Exception as e:
        print("insert err", repr(e)[:120]); continue
    asm.Update2(True)
    h = int(c.HealthStatus)
    bad = dev_ok()
    print("insert", axes_opposed, "health", h, "bad", bad[:2])
    if h == 11778 and not bad:
        c.Name = name + "_Head_Insert"
        c1 = c
        break
    try:
        c.Delete()
    except Exception:
        pass
    asm.Update2(True)
# spin lock like build_assembly.spin_lock_step
if c1 is not None:
    t = SPEC[name]
    Pn, basis = t["origin"], [t["lx"], t["ly"], t["lz"]]
    done = False
    for a in range(3):
        if "xyz"[a] == "z":
            continue
        d = basis[a]
        g = [abs(d[0]), abs(d[1]), abs(d[2])].index(max(abs(d[0]), abs(d[1]), abs(d[2])))
        if abs(d[g]) < 0.999:
            continue
        s = 1 if d[g] > 0 else -1
        la, coord = "xyz"[a], Pn[g]
        vars_ = [("flush", -coord, 0.0)] if s > 0 else [("mate", coord, 0.0), ("mate", -coord, 0.0)]
        for (kind, p1, p2) in vars_:
            try:
                ee1 = proxy_wp(occ[name], la)
                ee2 = ac.WorkPlanes.Item(g + 1)
                c = ac.Constraints.AddFlushConstraint(ee1, ee2, mm(p1)) if kind == "flush" else ac.Constraints.AddMateConstraint(ee1, ee2, mm(p1))
            except Exception as e:
                print("spin add err", repr(e)[:120]); continue
            asm.Update2(True)
            h = int(c.HealthStatus)
            bad = dev_ok()
            print("spin", la, kind, "health", h, "bad", bad[:2])
            if h == 11778 and not bad:
                c.Name = name + "_SpinLock_" + la.upper()
                done = True
                break
            try:
                c.Delete()
            except Exception:
                pass
            asm.Update2(True)
        if done:
            break
asm.Update2(True)
bad = dev_ok()
unh = [ac.Constraints.Item(i).Name for i in range(1, ac.Constraints.Count + 1) if int(ac.Constraints.Item(i).HealthStatus) != 11778]
print("final constraints", ac.Constraints.Count, "unhealthy", unh, "bad", bad[:3])
r = occ[name].GetDegreesOfFreedom()
print("SHCS DOF trans", r[0], "rot", r[2])
asm.Save()
asm.Close(True)
print("FIX SHCS DONE")
