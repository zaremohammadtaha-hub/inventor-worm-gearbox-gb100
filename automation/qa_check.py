r"""qa_check.py - post-build inspection of all gearbox parts (read-only).
Run: python inventor_bridge.py run output\gearbox\scripts\qa_check.py
Writes work/qa_parts.json and prints a table."""
import sys, os, json, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

# (file, label, bbox_min, bbox_max, bbox_tol, volume_cm3, vol_tol_pct)
PARTS = [
    (os.path.join(MODELS, "01_Housing.ipt"), "Housing GB-101", (-100, -90, 0), (100, 90, 152), 0.35, 1262.0, 6.0),
    (os.path.join(MODELS, "02_Top_Cover.ipt"), "Top Cover GB-102", (-75, -65, 0), (75, 65, 10), 0.3, 191.7, 3.0),
    (os.path.join(MODELS, "04_Gasket.ipt"), "Gasket free GB-104", (-50.2, -40.2, 0), (50.2, 40.2, 1.5), 0.3, 1.230, 5.0),
    (os.path.join(MODELS, "04_Gasket_Installed.ipt"), "Gasket inst GB-104", (-50.6, -40.6, 0), (50.6, 40.6, 1.1), 0.3, 1.200, 5.0),
    (os.path.join(MODELS, "03a_Bearing_Retainer_Input.ipt"), "Retainer In GB-103A", (-50, -44, -2), (50, 40, 6), 0.3, 39.597, 4.0),
    (os.path.join(MODELS, "03b_Bearing_Retainer_Output.ipt"), "Retainer Out GB-103B", (-53, -53, -2), (53, 53, 6), 0.3, 41.669, 4.0),
    (os.path.join(MODELS, "05a_Input_Shaft.ipt"), "Worm Shaft GB-105A", (-24, -24, -86), (24, 24, 86), 0.3, 169.35, 4.0),
    (os.path.join(MODELS, "05b_Output_Shaft.ipt"), "Output Shaft GB-105B", (-27, -27, -82), (27, 27, 82), 0.3, 212.43, 4.0),
    (os.path.join(MODELS, "08_Worm_Wheel.ipt"), "Worm Wheel GB-113", (-21.25, -21.25, -10), (21.25, 21.25, 10), 0.35, 12.714, 4.0),
    (os.path.join(HW, "HW16_Key_8x7x16.ipt"), "Key 8x7x16 GB-114", (-4, -16, -8), (4, -9, 8), 0.3, 0.896, 5.0),
    (os.path.join(MODELS, "06a_Bearing_6208.ipt"), "Bearing 6208 GB-106A", (-40, -40, 0), (40, 40, 18), 0.3, 62.03, 4.0),
    (os.path.join(MODELS, "06b_Bearing_6209.ipt"), "Bearing 6209 GB-106B", (-42.5, -42.5, 0), (42.5, 42.5, 19), 0.3, 71.26, 4.0),
    (os.path.join(HW, "HW10_SHCS_M8x25.ipt"), "SHCS M8x25 GB-107", (-6.5, -6.5, -8), (6.5, 6.5, 25), 0.3, 2.194, 6.0),
    (os.path.join(HW, "HW11_Washer_ISO7089_8.ipt"), "Washer 8 GB-108", (-8, -8, 0), (8, 8, 1.6), 0.3, 0.233, 6.0),
    (os.path.join(HW, "HW12_SHCS_M5x12.ipt"), "SHCS M5x12 GB-109", (-4.25, -4.25, -5), (4.25, 4.25, 12), 0.3, 0.485, 7.0),
    (os.path.join(HW, "HW13_SHCS_M5x16.ipt"), "SHCS M5x16 GB-110", (-4.25, -4.25, -5), (4.25, 4.25, 16), 0.3, 0.563, 7.0),
    (os.path.join(HW, "HW14_Plug_M12x1.5.ipt"), "Drain Plug GB-111", (-10.4, -10.4, -12), (10.4, 10.4, 9.5), 1.45, 4.067, 8.0),
    (os.path.join(HW, "HW15_Breather_M10x1.5.ipt"), "Breather GB-112", (-9.9, -9.9, -10), (9.9, 9.9, 12), 1.4, 2.936, 8.0),
    (os.path.join(HW, "HW17_OilSeal_36x52x7.ipt"), "Oil Seal 36x52x7 GB-115", (-26, -26, 0), (26, 26, 7), 0.3, 7.661, 5.0),
    (os.path.join(HW, "HW18_OilSeal_40x55x8.ipt"), "Oil Seal 40x55x8 GB-116", (-27.5, -27.5, 0), (27.5, 27.5, 8), 0.3, 8.853, 5.0),
]


def find_open(app, path):
    ap = os.path.normcase(os.path.abspath(path))
    for i in range(1, app.Documents.Count + 1):
        d = app.Documents.Item(i)
        try:
            if os.path.normcase(os.path.abspath(d.FullFileName)) == ap:
                return d, True
        except Exception:
            pass
    return None, False


def get_doc(app, path):
    d, is_open = find_open(app, path)
    if d is None:
        d = app.Documents.Open(path, False)
        is_open = False
    tid = d._oleobj_.GetTypeInfo().GetDocumentation(-1)[0]
    return cast(d, tid), is_open


def main():
    out = {"parts": [], "missing": []}
    all_ok = True
    for (path, label, bmin, bmax, bt, vexp, vt) in PARTS:
        rec = {"label": label, "path": path, "exists": os.path.exists(path)}
        if not rec["exists"]:
            rec["ok"] = False
            rec["error"] = "file missing"
            out["missing"].append(path)
            all_ok = False
            out["parts"].append(rec)
            print("[FAIL] %-24s MISSING %s" % (label, path))
            continue
        try:
            doc, was_open = get_doc(app, path)
            comp = doc.ComponentDefinition
            b = pbox(comp)
            vol = comp.MassProperties.Volume
            mass = comp.MassProperties.Mass
            try:
                mat = comp.Material.Name
            except Exception:
                mat = "?"
            pn = desc = ""
            try:
                dtp = doc.PropertySets.Item("Design Tracking Properties")
                pn = dtp.Item("Part Number").Value
                desc = dtp.Item("Description").Value
            except Exception:
                pass
            bb_ok = (abs(b["min"][0] - bmin[0]) <= bt and abs(b["min"][1] - bmin[1]) <= bt and abs(b["min"][2] - bmin[2]) <= bt
                     and abs(b["max"][0] - bmax[0]) <= bt and abs(b["max"][1] - bmax[1]) <= bt and abs(b["max"][2] - bmax[2]) <= bt)
            # allow hex bbox 9.0..10.4 etc: if bb_ok false, retry with symmetric tolerance on min/max (for plugs/hex)
            if not bb_ok and label.startswith(("Drain Plug", "Breather", "SHCS")):
                bb_ok = all(abs(b["min"][k]) <= abs(bmin[k]) + 0.01 and abs(b["max"][k]) <= abs(bmax[k]) + 0.01 for k in range(3))
            v_lo = vexp * (1 - vt / 100.0)
            v_hi = vexp * (1 + vt / 100.0)
            # housing analytic 1262 before radii/fillets: accept 1180..1280
            if label.startswith("Housing"):
                v_lo, v_hi = 1180.0, 1280.0
            vol_ok = (v_lo <= vol <= v_hi)
            bodies_ok = (comp.SurfaceBodies.Count == 1)
            ok = bb_ok and vol_ok and bodies_ok
            rec.update({"bodies": comp.SurfaceBodies.Count, "bbox_mm": b, "volume_cm3": round(vol, 3), "mass_kg": round(mass, 4),
                        "material": mat, "partno": pn, "description": desc,
                        "bbox_ok": bb_ok, "vol_ok": vol_ok, "vol_expected": vexp, "vol_range": [round(v_lo, 2), round(v_hi, 2)], "ok": ok})
            print("[%s] %-24s bodies=%d vol=%8.2f cm3 (exp %.2f) mass=%.3f kg  bbox=%s  pn=%s mat=%s" % (
                "OK" if ok else "FAIL", label, comp.SurfaceBodies.Count, vol, vexp, mass, b, pn, mat))
            if not was_open:
                try:
                    doc.Close(True)
                except Exception:
                    pass
        except Exception as e:
            rec["ok"] = False
            rec["error"] = repr(e)[:300]
            print("[FAIL] %-24s ERROR %s" % (label, repr(e)[:200]))
        all_ok = all_ok and rec.get("ok", False)
        out["parts"].append(rec)
    out["all_ok"] = all_ok
    with open(os.path.join(WORK, "qa_parts.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("QA PARTS RESULT:", "ALL OK" if all_ok else "ISSUES", "| saved work/qa_parts.json")


try:
    main()
except Exception:
    traceback.print_exc()
