# -*- coding: utf-8 -*-
"""
build_retainers.py - Project 01 Right-Angle Gearbox Housing
Builds (LOCAL coordinates: origin = bearing axis, plate Z 0..+6, spigot Z -2..0):
  * 03a_Bearing_Retainer_Input.ipt   GB-103A  plate rounded rect 100 x 84 R14 centred (0,-2), bore D64,
                                               spigot annulus OD 79.6 / ID 64 x 2, 4xD5.5 thru on R45 @45/135/225/315
  * 03b_Bearing_Retainer_Output.ipt  GB-103B  plate circle D106, bore D70, spigot annulus OD 84.6 / ID 70 x 2,
                                               4xD5.5 thru on R47.5 @45/135/225/315
Design basis: output/gearbox/DESIGN_SPEC.md section 5; all numbers from scripts/gb_dims.py.
Run: python inventor_bridge.py run "output\\gearbox\\scripts\\build_retainers.py"
"""
import sys, os, json, builtins
sys.path.insert(0, r"<REPO_ROOT>\scripts")
# gb_common.py references the bridge-injected `os` / `save_doc` globals; expose them to imported
# modules in this process only (shared files untouched).
builtins.os = os
builtins.json = json
from inv_helpers import *
from gb_common import *
builtins.save_doc = save_doc
import gb_dims as D

MM_TPL = r"C:\Users\Public\Documents\Autodesk\Inventor 2027\Templates\en-US\Metric\Standard (mm).ipt"
INFO_JSON = os.path.join(WORK, "cg_parts_info.json")
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)


def P2(x, y):
    return app.TransientGeometry.CreatePoint2d(mm(x), mm(y))


def rounded_rect(sk, cx, cy, w, h, r):
    """Closed rounded rectangle centred (cx, cy), width w, height h, corner radius r (mm).
    Built CCW from lines + 90 deg arcs (AddByCenterStartSweepAngle) with merged endpoints."""
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    y0, y1 = cy - h / 2.0, cy + h / 2.0
    r = min(r, w / 2.0, h / 2.0)
    rc = mm(r)
    q = math.radians(90.0)
    l_bot = sk.SketchLines.AddByTwoPoints(P2(x0 + r, y0), P2(x1 - r, y0))
    a_br = sk.SketchArcs.AddByCenterStartSweepAngle(P2(x1 - r, y0 + r), rc, math.radians(-90.0), q)
    l_rgt = sk.SketchLines.AddByTwoPoints(P2(x1, y0 + r), P2(x1, y1 - r))
    a_tr = sk.SketchArcs.AddByCenterStartSweepAngle(P2(x1 - r, y1 - r), rc, 0.0, q)
    l_top = sk.SketchLines.AddByTwoPoints(P2(x1 - r, y1), P2(x0 + r, y1))
    a_tl = sk.SketchArcs.AddByCenterStartSweepAngle(P2(x0 + r, y1 - r), rc, math.radians(90.0), q)
    l_lft = sk.SketchLines.AddByTwoPoints(P2(x0, y1 - r), P2(x0, y0 + r))
    a_bl = sk.SketchArcs.AddByCenterStartSweepAngle(P2(x0 + r, y0 + r), rc, math.radians(180.0), q)
    chain = [l_bot, a_br, l_rgt, a_tr, l_top, a_tl, l_lft, a_bl]
    for i in range(len(chain)):
        e1 = chain[i]
        e2 = chain[(i + 1) % len(chain)]
        try:
            e1.EndSketchPoint.Merge(e2.StartSketchPoint)
        except Exception as ex:
            log("  merge warn", str(ex)[:90])
    return chain


def add_uparam(doc, name, expr, unit="mm"):
    ups = doc.ComponentDefinition.Parameters.UserParameters
    try:
        p = ups.Item(name)
        p.Expression = expr
    except Exception:
        p = ups.AddByExpression(name, expr, unit)
    return p


def evaluate(rec, exp_bodies, exp_min, exp_max, exp_vol_cm3, bbox_tol=0.3, vol_tol=0.02):
    checks = []
    ok = (rec["bodies"] == exp_bodies)
    checks.append({"name": "solid_bodies", "expected": exp_bodies, "measured": rec["bodies"],
                   "status": "PASS" if ok else "FAIL"})
    b = rec["bbox_mm"]
    for i, ax in enumerate("XYZ"):
        for which, exp, got in (("min", exp_min[i], b["min"][i]), ("max", exp_max[i], b["max"][i])):
            ok = abs(got - exp) <= bbox_tol
            checks.append({"name": "bbox_%s_%s" % (which, ax.lower()), "expected": exp, "measured": got,
                           "unit": "mm", "tol": bbox_tol, "status": "PASS" if ok else "FAIL"})
    v = rec["volume_cm3"]
    okv = (v is not None) and (abs(v - exp_vol_cm3) <= vol_tol * exp_vol_cm3)
    checks.append({"name": "volume", "expected": exp_vol_cm3, "measured": v, "unit": "cm3",
                   "tol_pct": vol_tol * 100.0, "status": "PASS" if okv else "FAIL"})
    okm = bool(rec.get("material"))
    checks.append({"name": "material_assigned", "expected": rec.get("material_key"), "measured": rec.get("material"),
                   "status": "PASS" if okm else "FAIL"})
    okp = (rec.get("part_number") == rec.get("expected_part_no"))
    checks.append({"name": "ipart_number", "expected": rec.get("expected_part_no"), "measured": rec.get("part_number"),
                   "status": "PASS" if okp else "FAIL"})
    oks = (rec.get("size_bytes", 0) > 10000)
    checks.append({"name": "file_size_bytes", "expected": ">10000", "measured": rec.get("size_bytes"),
                   "status": "PASS" if oks else "FAIL"})
    rec["checks"] = checks
    rec["status"] = "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL"
    return rec


def verify_save(doc, comp, path, tag, meta):
    """Save the part, close it, reopen it from disk and measure the saved model."""
    save_part(doc, path, tag)
    close_doc_if_open(app, path)
    d2 = open_doc(app, path, True)
    c2 = d2.ComponentDefinition
    inf = info(c2, tag + " REOPENED")
    rec = {
        "file": path, "part_no": meta["part_no"], "expected_part_no": meta["part_no"],
        "description": meta["description"], "title": meta.get("title", meta["description"]),
        "bodies": inf["bodies"], "bbox_mm": inf["bbox_mm"], "volume_cm3": inf["volume_cm3"],
        "mass_kg": inf["mass_kg"], "material": None, "material_key": meta["material_key"],
    }
    try:
        rec["material"] = c2.Material.Name
    except Exception as e:
        log("  material read warn", str(e)[:90])
    try:
        dps = d2.PropertySets.Item("Design Tracking Properties")
        sis = d2.PropertySets.Item("Inventor Summary Information")
        rec["part_number"] = dps.Item("Part Number").Value
        rec["description_readback"] = dps.Item("Description").Value
        rec["material_text_readback"] = dps.Item("Material").Value
        rec["revision_readback"] = sis.Item("Revision Number").Value
        rec["title_readback"] = sis.Item("Title").Value
    except Exception as e:
        log("  iprop read warn", str(e)[:90])
    try:
        rec["features"] = [c2.Features.Item(i).Name for i in range(1, c2.Features.Count + 1)]
        rec["sketches"] = [c2.Sketches.Item(i).Name for i in range(1, c2.Sketches.Count + 1)]
        rec["user_params"] = dict((p.Name, p.Expression) for p in c2.Parameters.UserParameters)
    except Exception as e:
        log("  tree read warn", str(e)[:90])
    rec["size_bytes"] = os.path.getsize(path) if os.path.exists(path) else 0
    evaluate(rec, meta["exp_bodies"], meta["exp_min"], meta["exp_max"], meta["exp_vol_cm3"])
    try:
        d2.Close(True)
    except Exception as e:
        log("  close warn", str(e)[:90])
    log("[%s] %s  vol=%s cm3  mass=%s kg  mat=%s  bbox=%s" % (tag, rec["status"], rec["volume_cm3"],
                                                              rec["mass_kg"], rec["material"], rec["bbox_mm"]))
    for c in rec["checks"]:
        if c["status"] != "PASS":
            log("    FAIL CHECK:", c)
    return rec


def record_results(recs):
    data = {}
    if os.path.exists(INFO_JSON):
        try:
            with open(INFO_JSON, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            data = {}
    for r in recs:
        data[os.path.basename(r["file"])] = r
    with open(INFO_JSON, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    log("wrote", INFO_JSON, "->", sorted(data.keys()))


# --------------------------------------------------------------------------- #
# generic bearing retainer builder
# --------------------------------------------------------------------------- #
def build_retainer(spec):
    tag = spec["tag"]
    path = os.path.join(MODELS, spec["file"])
    log("=== " + tag)
    close_doc_if_open(app, path)
    doc = new_part(app, MM_TPL)
    try:
        doc.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
    except Exception as e:
        log("  units warn", str(e)[:70])
    comp = doc.ComponentDefinition

    for nm, ex in spec["uparams"]:
        add_uparam(doc, nm, ex)

    # 1) plate Z 0..6
    sk = add_sketch(comp, "XY", "Retainer_Plate_Sketch")
    if spec["plate"] == "rect":
        rounded_rect(sk, 0.0, spec["plate_cy"], spec["plate_w"], spec["plate_h"], spec["plate_r"])
    else:
        circle_mm(app, sk, 0.0, 0.0, spec["plate_d"])
    f = extrude_mm(comp, sk, spec["plate_t"], "join", "positive")
    f.Name = "Retainer_Plate"
    info(comp, tag + " plate")

    # 2) spigot boss (plain cylinder, bored in step 3) Z -2..0
    sk = add_sketch(comp, "XY", "Retainer_Spigot_Sketch")
    circle_mm(app, sk, 0.0, 0.0, spec["spigot_od"])
    f = extrude_mm(comp, sk, spec["spigot_l"], "join", "negative")
    f.Name = "Retainer_Spigot"
    st = info(comp, tag + " spigot")
    if abs(st["bbox_mm"]["min"][2] - (-spec["spigot_l"])) > 0.05:
        log("  WARNING spigot Z-min unexpected:", st["bbox_mm"])

    # 3) central bearing bore through plate + spigot (symmetric cut from Z=0)
    sk = add_sketch(comp, "XY", "Retainer_Bore_Sketch")
    circle_mm(app, sk, 0.0, 0.0, spec["bore_d"])
    f = extrude_mm(comp, sk, 16.0, "cut", "symmetric")
    f.Name = "Retainer_Bore_D%g_Cut" % spec["bore_d"]
    info(comp, tag + " bore")

    # 4) 4 screw clearance holes through the plate at R, 45/135/225/315 deg around the bearing axis
    sk = add_sketch(comp, "XY", "Retainer_ScrewHoles_Sketch")
    pts = D.ret_positions(spec["screw_r"], D.IN_RET_SCREW_ANGLES, c1=0.0, c2=0.0)
    log("  screw hole centres:", [(round(u, 3), round(v, 3)) for (u, v) in pts])
    for (u, v) in pts:
        circle_mm(app, sk, u, v, spec["screw_d"])
    f = extrude_mm(comp, sk, 0, "cut", "positive", through_all=True)
    f.Name = "Retainer_ScrewHoles_4xD%g" % spec["screw_d"]
    info(comp, tag + " screw holes")

    mat_name, mat_key = apply_material(doc, "S235")
    log("  material:", mat_name, "<-", mat_key)
    set_iprops(doc, spec["part_no"], spec["desc"], material=D.MAT_RETAINER, title=spec["desc"])
    return verify_save(doc, comp, path, tag, {
        "part_no": spec["part_no"], "description": spec["desc"], "title": spec["desc"],
        "material_key": "S235JR zinc plated (->%s)" % mat_name,
        "exp_bodies": 1, "exp_min": spec["exp_min"], "exp_max": spec["exp_max"],
        "exp_vol_cm3": spec["exp_vol"],
    })


# --------------------------------------------------------------------------- #
# part definitions (all numbers from gb_dims / DESIGN_SPEC section 5)
# --------------------------------------------------------------------------- #
SPEC_IN = {
    "tag": "03a_Bearing_Retainer_Input", "file": "03a_Bearing_Retainer_Input.ipt",
    "part_no": D.PN["RET_IN"], "desc": "Bearing Retainer Input (6208)",
    "plate": "rect", "plate_w": D.IN_RET_PLATE_W, "plate_h": D.IN_RET_PLATE_H,
    "plate_r": D.IN_RET_PLATE_R, "plate_cy": D.IN_RET_PLATE_CY, "plate_t": D.IN_RET_PLATE_T,
    "spigot_od": D.IN_RET_SPIGOT_OD, "bore_d": D.IN_RET_SPIGOT_ID, "spigot_l": D.IN_RET_SPIGOT_L,
    "screw_r": D.IN_RET_SCREW_R, "screw_d": D.IN_RET_SCREW_CLEAR_D,
    "exp_min": [-D.IN_RET_PLATE_W / 2.0, D.IN_RET_PLATE_CY - D.IN_RET_PLATE_H / 2.0, -D.IN_RET_SPIGOT_L],
    "exp_max": [D.IN_RET_PLATE_W / 2.0, D.IN_RET_PLATE_CY + D.IN_RET_PLATE_H / 2.0, D.IN_RET_PLATE_T],
    "exp_vol": 33.0,   # analytic 33.04 cm3
    "uparams": [
        ("Ret_Plate_W", "%g mm" % D.IN_RET_PLATE_W), ("Ret_Plate_H", "%g mm" % D.IN_RET_PLATE_H),
        ("Ret_Plate_R", "%g mm" % D.IN_RET_PLATE_R), ("Ret_Plate_T", "%g mm" % D.IN_RET_PLATE_T),
        ("Ret_Plate_CY", "%g mm" % D.IN_RET_PLATE_CY), ("Ret_Spigot_OD", "%g mm" % D.IN_RET_SPIGOT_OD),
        ("Ret_Bore_D", "%g mm" % D.IN_RET_SPIGOT_ID), ("Ret_Spigot_L", "%g mm" % D.IN_RET_SPIGOT_L),
        ("Ret_Screw_R", "%g mm" % D.IN_RET_SCREW_R), ("Ret_Screw_D", "%g mm" % D.IN_RET_SCREW_CLEAR_D),
    ],
}

SPEC_OUT = {
    "tag": "03b_Bearing_Retainer_Output", "file": "03b_Bearing_Retainer_Output.ipt",
    "part_no": D.PN["RET_OUT"], "desc": "Bearing Retainer Output (6209)",
    "plate": "circle", "plate_d": D.OUT_RET_PLATE_D, "plate_t": D.OUT_RET_PLATE_T,
    "spigot_od": D.OUT_RET_SPIGOT_OD, "bore_d": D.OUT_RET_SPIGOT_ID, "spigot_l": D.OUT_RET_SPIGOT_L,
    "screw_r": D.OUT_RET_SCREW_R, "screw_d": D.OUT_RET_SCREW_CLEAR_D,
    "exp_min": [-D.OUT_RET_PLATE_D / 2.0, -D.OUT_RET_PLATE_D / 2.0, -D.OUT_RET_SPIGOT_L],
    "exp_max": [D.OUT_RET_PLATE_D / 2.0, D.OUT_RET_PLATE_D / 2.0, D.OUT_RET_PLATE_T],
    "exp_vol": 32.8,   # analytic 32.83 cm3
    "uparams": [
        ("Ret_Plate_D", "%g mm" % D.OUT_RET_PLATE_D), ("Ret_Plate_T", "%g mm" % D.OUT_RET_PLATE_T),
        ("Ret_Spigot_OD", "%g mm" % D.OUT_RET_SPIGOT_OD), ("Ret_Bore_D", "%g mm" % D.OUT_RET_SPIGOT_ID),
        ("Ret_Spigot_L", "%g mm" % D.OUT_RET_SPIGOT_L), ("Ret_Screw_R", "%g mm" % D.OUT_RET_SCREW_R),
        ("Ret_Screw_D", "%g mm" % D.OUT_RET_SCREW_CLEAR_D),
    ],
}

RECS = []
for spec in (SPEC_IN, SPEC_OUT):
    try:
        RECS.append(build_retainer(spec))
    except Exception as e:
        import traceback
        traceback.print_exc()
        log("BUILD FAILED", spec["tag"], repr(e)[:200])

record_results(RECS)
try:
    with open(os.path.join(WORK, "cg_build_retainers.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LOG) + "\n")
except Exception as e:
    print("log write warn", e)

for r in RECS:
    print("SUMMARY", os.path.basename(r["file"]), r["status"], "vol", r["volume_cm3"], "mass", r["mass_kg"],
          "bbox", r["bbox_mm"])
