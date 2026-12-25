# -*- coding: utf-8 -*-
"""ext_verify_revB.py - verify rev B assembly with symmetric worm: constraints, DOF, drive sweep interference."""
import sys, os, math, json, time
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D
import ext_gear_lib as X

IAM = os.path.join(ASSY, "00_Main_Assembly.iam")
STEP = os.path.join(EXPORT, "00_Main_Assembly.step")
PL = read_placements()
SPEC = {o["name"]: o["transform"] for o in PL["occurrences"]}
REPORT = {}


def read_xf(occ):
    tr = occ.Transformation
    o, x, y, z = tr.GetCoordinateSystem()
    return {"origin": [o.X * 10, o.Y * 10, o.Z * 10], "lx": [x.X, x.Y, x.Z], "ly": [y.X, y.Y, y.Z], "lz": [z.X, z.Y, z.Z]}


def axis_angle(cur, base):
    lx0, ly0, v = base["lx"], base["ly"], cur["lx"]
    c = sum(v[k] * lx0[k] for k in range(3))
    s = sum(v[k] * ly0[k] for k in range(3))
    return math.degrees(math.atan2(s, c))


def deviation_spec(ac, tol_o=0.05, tol_b=0.002):
    bad = []
    wo = wb = 0.0
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        s = SPEC[o.Name]
        cur = read_xf(o)
        do = max(abs(cur["origin"][k] - s["origin"][k]) for k in range(3))
        db = max(max(abs(cur[key][k] - s[key][k]) for k in range(3)) for key in ("lx", "ly", "lz"))
        wo = max(wo, do); wb = max(wb, db)
        if do > tol_o or db > tol_b:
            bad.append((o.Name, round(do, 3), round(db, 5)))
    return bad, wo, wb


def inter(ac):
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


def main():
    close_doc_if_open(app, IAM)
    asm = cast(app.Documents.Open(IAM, True), "AssemblyDocument")
    ac = asm.ComponentDefinition
    asm.Update2(True)
    occ = {}
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        occ[o.Name] = o
    cons = []
    for i in range(1, ac.Constraints.Count + 1):
        c = ac.Constraints.Item(i)
        cons.append({"name": c.Name, "type": int(c.Type), "health": int(c.HealthStatus)})
    unhealthy = [c for c in cons if c["health"] != 11778]
    REPORT["occurrences"] = len(occ)
    REPORT["constraints"] = {"count": len(cons), "unhealthy": unhealthy,
                             "special": [c for c in cons if "Gear_Ratio" in c["name"] or "Drive_Input" in c["name"]]}
    # dof
    dofs = {}
    for nm in ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel", "Top_Cover", "Housing"):
        try:
            r = occ[nm].GetDegreesOfFreedom()
            dofs[nm] = [int(r[0]), int(r[2])]
        except Exception as e:
            dofs[nm] = str(e)[:60]
    REPORT["dof"] = dofs
    bad, wo, wb = deviation_spec(ac)
    REPORT["base_deviation"] = {"bad": bad, "worst_origin_mm": wo, "worst_basis": wb}
    base = {nm: read_xf(occ[nm]) for nm in ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel")}
    # bbox & mass
    REPORT["bbox_mm"] = pbox(ac)
    REPORT["mass_kg"] = round(float(ac.MassProperties.Mass), 4)
    # find drive parameter
    p_ang = None
    for i in range(1, ac.Parameters.Count + 1):
        pp = ac.Parameters.Item(i)
        try:
            if str(pp.Units) == "deg" and pp.Name == "d90":
                p_ang = pp
        except Exception:
            pass
    if p_ang is None:
        for i in range(1, ac.Parameters.Count + 1):
            pp = ac.Parameters.Item(i)
            try:
                if str(pp.Units) == "deg":
                    p_ang = pp
            except Exception:
                pass
    REPORT["drive_param"] = {"name": p_ang.Name, "expression": str(p_ang.Expression)} if p_ang is not None else None
    sweep = []
    base0 = float(p_ang.Value)
    # sweep input rotation -180..+180 in 12 deg steps (31 poses) via parameter
    for dth in list(range(-180, 181, 12)):
        try:
            p_ang.Expression = "%.4f deg" % (139.0 + dth)
            asm.Update2(True)
            cur = {nm: read_xf(occ[nm]) for nm in base}
            din = axis_angle(cur["Input_Shaft"], base["Input_Shaft"])
            dout = axis_angle(cur["Output_Shaft"], base["Output_Shaft"])
            dwheel = axis_angle(cur["Worm_Wheel"], base["Worm_Wheel"])
            dkey = axis_angle(cur["Key_Wheel"], base["Key_Wheel"])
            it = inter(ac)
            unh = sum(1 for i in range(1, ac.Constraints.Count + 1) if int(ac.Constraints.Item(i).HealthStatus) != 11778)
            rec = {"cmd": dth, "in_deg": round(din, 3), "out_deg": round(dout, 3), "wheel_deg": round(dwheel, 3),
                   "key_deg": round(dkey, 3), "ratio": round(dout / din, 4) if abs(din) > 1e-6 else None,
                   "unhealthy": unh, "interference": it[:3], "interf_vol": round(sum(x["v"] for x in it), 6)}
            sweep.append(rec)
            print("  dth=%+4d in=%8.3f out=%7.3f ratio=%s interf=%.6f %s unhealthy=%d" % (
                dth, din, dout, rec["ratio"], rec["interf_vol"], it[:1], unh), flush=True)
        except Exception as e:
            sweep.append({"cmd": dth, "error": repr(e)[:140]})
            print("  dth", dth, "ERR", repr(e)[:120])
    REPORT["drive_sweep"] = sweep
    # reset to base
    p_ang.Expression = "139 deg"
    asm.Update2(True)
    bad, wo, wb = deviation_spec(ac)
    REPORT["reset_deviation"] = {"bad": bad, "worst_origin_mm": wo, "worst_basis": wb}
    it0 = inter(ac)
    REPORT["base_interference"] = it0
    # save + export STEP
    asm.Update2(True)
    asm.Save()
    try:
        export_file(app, asm, STEP)
        REPORT["step_bytes"] = os.path.getsize(STEP)
    except Exception as e:
        REPORT["step_error"] = repr(e)[:120]
    max_int = max([r.get("interf_vol", 0.0) for r in sweep])
    max_unh = max([r.get("unhealthy", 0) for r in sweep])
    REPORT["summary"] = {"max_interference_cm3": max_int, "max_unhealthy": max_unh,
                         "ratios": sorted(set(r.get("ratio") for r in sweep if r.get("ratio") is not None))}
    print("SUMMARY:", REPORT["summary"])
    print("dof:", dofs, "| unhealthy:", len(unhealthy), "| base interference:", it0)
    with open(os.path.join(WORK, "revB_drive_verification.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, indent=1)
    asm.Close(True)
    print("VERIFY REVB DONE")


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
