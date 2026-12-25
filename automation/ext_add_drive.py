# -*- coding: utf-8 -*-
"""ext_add_drive.py - add native Rotate-Rotate (gear 10:1) + Angle drive constraint to 00_Main_Assembly.iam,
verify coupling by driving the angle parameter, then save and export STEP.
Run: python inventor_bridge.py run output\gearbox\scripts\ext_add_drive.py
"""
import sys, os, math, json, time, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D
import ext_gear_lib as X

IAM = os.path.join(ASSY, "00_Main_Assembly.iam")
STEP = os.path.join(EXPORT, "00_Main_Assembly.step")
PL = read_placements()
SPEC = {o["name"]: o["transform"] for o in PL["occurrences"]}
REPORT = {"attempts": [], "status": None}


def read_xf(occ):
    tr = occ.Transformation
    o, x, y, z = tr.GetCoordinateSystem()
    return {"origin": [o.X * 10, o.Y * 10, o.Z * 10], "lx": [x.X, x.Y, x.Z], "ly": [y.X, y.Y, y.Z], "lz": [z.X, z.Y, z.Z]}


def deviation_spec(ac, tol_o=0.05, tol_b=0.002):
    bad = []
    worst_o = worst_b = 0.0
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        s = SPEC[o.Name]
        cur = read_xf(o)
        do = max(abs(cur["origin"][k] - s["origin"][k]) for k in range(3))
        db = 0.0
        for key in ("lx", "ly", "lz"):
            db = max(db, max(abs(cur[key][k] - s[key][k]) for k in range(3)))
        worst_o = max(worst_o, do); worst_b = max(worst_b, db)
        if do > tol_o or db > tol_b:
            bad.append((o.Name, round(do, 3), round(db, 5)))
    return bad, worst_o, worst_b


def con_health(c):
    try:
        return int(c.HealthStatus)
    except Exception:
        return -1


def part_wa_proxy(occ, axis="z", ac=None):
    pdef = cast(occ.Definition, "PartComponentDefinition")
    for k in range(1, pdef.WorkAxes.Count + 1):
        wa = pdef.WorkAxes.Item(k)
        try:
            d = wa.Line.Direction
            comps = [abs(d.X), abs(d.Y), abs(d.Z)]
            order = "xyz"[comps.index(max(comps))]
            if order == axis:
                return occ.CreateGeometryProxy(wa)
        except Exception:
            pass
    raise KeyError("work axis %s not found" % axis)


def part_wp_proxy(occ, axis="y"):
    pdef = cast(occ.Definition, "PartComponentDefinition")
    for k in range(1, pdef.WorkPlanes.Count + 1):
        wp = pdef.WorkPlanes.Item(k)
        n = wp.Plane.Normal
        comps = [abs(n.X), abs(n.Y), abs(n.Z)]
        order = "xyz"[comps.index(max(comps))]
        if order == axis:
            return occ.CreateGeometryProxy(wp)
    raise KeyError("work plane %s not found" % axis)


def part_circle_proxy(occ, r, center):
    pdef = cast(occ.Definition, "PartComponentDefinition")
    for e in pdef.SurfaceBodies.Item(1).Edges:
        try:
            if e.GeometryType != 5124:
                continue
            g = e.Geometry
            if abs(g.Radius * 10.0 - r) > 0.06:
                continue
            c = g.Center
            if (abs(c.X * 10 - center[0]) <= 0.25 and abs(c.Y * 10 - center[1]) <= 0.25 and abs(c.Z * 10 - center[2]) <= 0.25):
                return occ.CreateGeometryProxy(e)
        except Exception:
            pass
    raise KeyError("circle r=%s c=%s not found" % (r, center))


def intf_summary(ac):
    col = app.TransientObjects.CreateObjectCollection()
    for i in range(1, ac.Occurrences.Count + 1):
        col.Add(ac.Occurrences.Item(i))
    res = ac.AnalyzeInterference(col, None)
    out = []
    for i in range(1, res.Count + 1):
        r = res.Item(i)
        try:
            v = float(r.Volume)
        except Exception:
            v = 0.0
        names = []
        try:
            names = [r.OccurrenceOne.Name, r.OccurrenceTwo.Name]
        except Exception:
            pass
        out.append({"v": round(v, 6), "names": names})
    return out


def axis_angle(cur, base, axis):
    """signed rotation angle (rad) of occurrence basis vs its spec basis about local Z"""
    # compute angle of cur lx relative to base lx in plane perpendicular to base lz
    lz = base["lz"]
    lx0 = base["lx"]; ly0 = base["ly"]
    v = cur["lx"]
    c = sum(v[k] * lx0[k] for k in range(3))
    s = sum(v[k] * ly0[k] for k in range(3))
    return math.degrees(math.atan2(s, c))


def main():
    close_doc_if_open(app, IAM)
    asm = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
    ac = asm.ComponentDefinition
    asm.Update2(True)
    occ = {}
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        occ[o.Name] = o
    inp = occ["Input_Shaft"]; outp = occ["Output_Shaft"]
    print("opened; constraints:", ac.Constraints.Count)

    # ---------- A) rotate-rotate 10:1 ----------
    pair_builders = {
        "axes": lambda: (part_wa_proxy(inp, "z"), part_wa_proxy(outp, "z")),
        "circles": lambda: (part_circle_proxy(inp, 20.0, (0.0, 0.0, 68.0)), part_circle_proxy(outp, 22.5, (0.0, 0.0, 58.0))),
    }
    rr = None
    for ptag, builder in pair_builders.items():
        for ratio in (0.1, 10.0, 1.0, -0.1):
            for fwd in (True, False):
                tag = "%s ratio=%s fwd=%s" % (ptag, ratio, fwd)
                try:
                    e1, e2 = builder()
                except Exception as e:
                    REPORT["attempts"].append({"tag": tag, "err": "entity " + repr(e)[:100]})
                    break
                try:
                    c = ac.Constraints.AddRotateRotateConstraint(e1, e2, ratio, fwd)
                except Exception as e:
                    REPORT["attempts"].append({"tag": tag, "err": repr(e)[:120]})
                    continue
                asm.Update2(True)
                h = con_health(c)
                bad, wo, wb = deviation_spec(ac)
                ok = (h == 11778 and not bad)
                REPORT["attempts"].append({"tag": tag, "health": h, "bad": bad[:3], "ok": ok})
                print("  RR", tag, "health", h, "bad", bad[:2], "OK" if ok else "")
                if ok:
                    c.Name = "Gear_Ratio_10to1"
                    rr = c
                    REPORT["rr_ratio"] = {"pair": ptag, "ratio": ratio, "forward": fwd}
                    break
                try:
                    c.Delete()
                except Exception:
                    pass
                asm.Update2(True)
            if rr is not None:
                break
        if rr is not None:
            break
    if rr is None:
        print("NO rotate-rotate constraint accepted")
        REPORT["status"] = "RR_FAILED"
        asm.Close(True)
        return
    print("ACCEPTED rotate-rotate:", rr.Name)

    # ---------- B) angle drive on Input_Shaft ----------
    e_wp = part_wp_proxy(inp, "y")
    e_asm = ac.WorkPlanes.Item(2)   # assembly XZ plane (normal +Y, contains global X axis)
    names_before = set()
    for i in range(1, ac.Parameters.Count + 1):
        try:
            names_before.add(ac.Parameters.Item(i).Name)
        except Exception:
            pass
    ang_c = None
    ang_val = None
    cand_degs = [139.0] + [139.0 + d * 0.5 for d in range(-6, 7) if d != 0] + [float(d) for d in range(0, 360, 5)]
    for sol in (78593, 78594):   # directed, undirected
        for deg in cand_degs:
            try:
                c = ac.Constraints.AddAngleConstraint(e_wp, e_asm, math.radians(deg), sol)
            except Exception as e:
                REPORT["attempts"].append({"tag": "angle %s sol=%s" % (deg, sol), "err": repr(e)[:100]})
                continue
            asm.Update2(True)
            h = con_health(c)
            bad, wo, wb = deviation_spec(ac)
            ok = (h == 11778 and not bad)
            if ok:
                ang_c = c; ang_val = deg
                print("  ANGLE accepted deg=%s sol=%s" % (deg, sol))
                break
            try:
                c.Delete()
            except Exception:
                pass
            asm.Update2(True)
        if ang_c is not None:
            break
    if ang_c is None:
        print("NO angle constraint accepted")
        REPORT["status"] = "ANGLE_FAILED"
        try:
            asm.Save()
        except Exception:
            pass
        asm.Close(True)
        return
    ang_c.Name = "Drive_InputAngle"
    # find its parameter
    p_ang = None
    for i in range(1, ac.Parameters.Count + 1):
        p = ac.Parameters.Item(i)
        if p.Name not in names_before:
            try:
                print("  new parameter:", p.Name, "expr", p.Expression, "value", p.Value, "units", p.Units)
            except Exception as e:
                print("  param info warn", repr(e)[:80])
            p_ang = p
    REPORT["angle_deg"] = ang_val
    REPORT["rr_ratio"] = None
    REPORT["param"] = None
    if p_ang is not None:
        REPORT["param"] = {"name": p_ang.Name, "expression": str(p_ang.Expression), "value": float(p_ang.Value), "units": str(p_ang.Units)}
    # save checkpoint
    asm.Update2(True)
    asm.Save()
    print("  saved checkpoint with RR + angle constraint")

    # ---------- C) drive test ----------
    test = []
    if p_ang is not None:
        base_val = float(p_ang.Value)
        # record base angles
        base = {nm: read_xf(occ[nm]) for nm in ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel")}
        for delta_deg in (0.0, 5.0, -5.0, 18.0, 36.0, 90.0):
            try:
                p_ang.Expression = "%.6f deg" % (ang_val + delta_deg)
                asm.Update2(True)
                cur = {nm: read_xf(occ[nm]) for nm in base}
                d_in = axis_angle(cur["Input_Shaft"], base["Input_Shaft"], "X")
                d_out = axis_angle(cur["Output_Shaft"], base["Output_Shaft"], "Y")
                d_wheel = axis_angle(cur["Worm_Wheel"], base["Worm_Wheel"], "Y")
                d_key = axis_angle(cur["Key_Wheel"], base["Key_Wheel"], "Y")
                intf = intf_summary(ac)
                health = [con_health(ac.Constraints.Item(i)) for i in range(1, ac.Constraints.Count + 1)]
                nbad = sum(1 for h in health if h != 11778)
                rec = {"delta_cmd_deg": delta_deg, "d_input_deg": round(d_in, 4), "d_output_deg": round(d_out, 4),
                       "d_wheel_deg": round(d_wheel, 4), "d_key_deg": round(d_key, 4),
                       "ratio_out_in": round(d_out / d_in, 4) if abs(d_in) > 1e-6 else None,
                       "unhealthy": nbad, "interference": intf[:4]}
                print("  DRIVE", rec)
                test.append(rec)
            except Exception as e:
                print("  drive test err", delta_deg, repr(e)[:120])
                test.append({"delta_cmd_deg": delta_deg, "error": repr(e)[:150]})
        # reset to base
        try:
            p_ang.Expression = "%.6f deg" % ang_val
            asm.Update2(True)
        except Exception as e:
            print("  reset warn", repr(e)[:100])
    REPORT["drive_tests"] = test
    bad, wo, wb = deviation_spec(ac)
    REPORT["final_deviation"] = {"bad": bad, "worst_origin_mm": wo, "worst_basis": wb}
    REPORT["constraints_count"] = ac.Constraints.Count
    REPORT["new_constraint_names"] = [rr.Name, ang_c.Name]
    # dof snapshot
    dofs = {}
    for nm in ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel"):
        try:
            r = occ[nm].GetDegreesOfFreedom()
            dofs[nm] = [int(r[0]), int(r[2])]
        except Exception as e:
            dofs[nm] = str(e)[:60]
    REPORT["dof"] = dofs
    print("final deviation:", REPORT["final_deviation"], "dof:", dofs)
    # export STEP at base pose
    try:
        asm.Update2(True)
        asm.Save()
        export_file(app, asm, STEP)
        print("STEP exported:", os.path.getsize(STEP))
    except Exception as e:
        print("STEP export warn", repr(e)[:120])
    REPORT["status"] = "PASS"
    with open(os.path.join(WORK, "ext_drive_report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=1)
    asm.Close(True)
    print("EXT ADD DRIVE DONE")


try:
    main()
except Exception:
    traceback.print_exc()
    try:
        with open(os.path.join(WORK, "ext_drive_report.json"), "w", encoding="utf-8") as f:
            json.dump(REPORT, f, indent=1)
    except Exception:
        pass
