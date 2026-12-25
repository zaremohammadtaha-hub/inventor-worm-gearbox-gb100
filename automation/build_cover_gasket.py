# -*- coding: utf-8 -*-
"""
build_cover_gasket.py - Project 01 Right-Angle Gearbox Housing
Builds (LOCAL coordinates, origin centre, Z up):
  * 02_Top_Cover.ipt          GB-102  150x130x10 R8, 4xD9 thru at (+-60,+-50), breather D10 thru at (34,0), 1 mm top perimeter chamfer
  * 04_Gasket.ipt             GB-104  free ring  outer 100.4x80.4 R7.2 / inner 95.6x75.6 R4.8, t=1.5
  * 04_Gasket_Installed.ipt   GB-104  installed  outer 101.2x81.2 R7.6 / inner 94.8x74.8 R4.4, t=1.1
Design basis: output/gearbox/DESIGN_SPEC.md sections 3-4; all numbers from scripts/gb_dims.py.
Run: python inventor_bridge.py run "output\\gearbox\\scripts\\build_cover_gasket.py"
"""
import sys, os, json, builtins
sys.path.insert(0, r"<REPO_ROOT>\scripts")
# gb_common.py uses the bridge-injected `os` global at module import time; make it visible in
# imported modules too (this process only, shared files untouched).
builtins.os = os
builtins.json = json
from inv_helpers import *
from gb_common import *
builtins.save_doc = save_doc   # gb_common.save_part() calls save_doc() from its own globals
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


# --------------------------------------------------------------------------- #
# geometry / bookkeeping helpers
# --------------------------------------------------------------------------- #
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


def new_metric_part():
    doc = new_part(app, MM_TPL)
    try:
        doc.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
    except Exception as e:
        log("  units warn", str(e)[:70])
    return doc


# --------------------------------------------------------------------------- #
# 02_Top_Cover.ipt  (GB-102)
# --------------------------------------------------------------------------- #
def build_cover():
    tag = "02_Top_Cover"
    path = os.path.join(MODELS, "02_Top_Cover.ipt")
    log("=== " + tag)
    close_doc_if_open(app, path)
    doc = new_metric_part()
    comp = doc.ComponentDefinition

    L, W, T, R = D.FLANGE_L, D.FLANGE_W, D.COVER_T, D.COVER_CORNER_R
    hd = D.COVER_CLEAR_D
    brx, bry = D.BREATHER_XY
    brd = D.BREATHER_D
    ch = D.CHAMFER_EDGE

    for nm, ex in [("Cover_Length", "%g mm" % L), ("Cover_Width", "%g mm" % W),
                   ("Cover_Thickness", "%g mm" % T), ("Cover_Corner_R", "%g mm" % R),
                   ("Cover_Bolt_Pitch_X", "%g mm" % (2.0 * D.COVER_BOLT_X)),
                   ("Cover_Bolt_Pitch_Y", "%g mm" % (2.0 * D.COVER_BOLT_Y)),
                   ("Cover_Bolt_Clear_D", "%g mm" % hd), ("Breather_D", "%g mm" % brd),
                   ("Breather_X", "%g mm" % brx), ("Cover_Chamfer", "%g mm" % ch)]:
        add_uparam(doc, nm, ex)

    # 1) blank 150 x 130 x 10, R8, Z 0..10
    sk = add_sketch(comp, "XY", "Cover_Profile")
    rounded_rect(sk, 0.0, 0.0, L, W, R)
    f = extrude_mm(comp, sk, T, "join", "positive")
    f.Name = "Cover_Plate"
    info(comp, tag + " plate")

    # 2) through holes: 4x D9 at (+-60,+-50) + breather D10 at (34,0)
    sk = add_sketch(comp, "XY", "Cover_Holes_Sketch")
    for (x, y) in D.COVER_BOLTS:
        circle_mm(app, sk, x, y, hd)
    circle_mm(app, sk, brx, bry, brd)
    f = extrude_mm(comp, sk, 0, "cut", "positive", through_all=True)
    f.Name = "Cover_Holes_Cut"
    info(comp, tag + " holes")

    # 3) 1 mm chamfer on top outer perimeter (8 open edges: 4 lines + 4 corner arcs)
    top = []
    for e in body_edges(comp):
        try:
            p1, p2 = e.StartVertex.Point, e.StopVertex.Point
            if abs(p1.Z - mm(T)) < 0.002 and abs(p2.Z - mm(T)) < 0.002:
                d = math.sqrt((p1.X - p2.X) ** 2 + (p1.Y - p2.Y) ** 2 + (p1.Z - p2.Z) ** 2)
                if d > 0.05:      # excludes closed hole circles (start == stop)
                    top.append(e)
        except Exception:
            pass
    log("  top perimeter edges for chamfer:", len(top))
    if len(top) == 8:
        try:
            cf = chamfer_mm(comp, top, ch)
            cf.Name = "Cover_Chamfer_Top_1mm"
            info(comp, tag + " chamfer")
        except Exception as e:
            log("  CHAMFER FAILED:", str(e)[:200])
    else:
        log("  CHAMFER SKIPPED: unexpected edge count", len(top))

    mat_name, mat_key = apply_material(doc, "AlSi7Mg0.3-T6")
    log("  material:", mat_name, "<-", mat_key)
    set_iprops(doc, D.PN["COVER"], "Top Cover", material=D.MAT_CAST_AL, title="Top Cover")
    return verify_save(doc, comp, path, tag, {
        "part_no": D.PN["COVER"], "description": "Top Cover", "title": "Top Cover",
        "material_key": "AlSi7Mg0.3-T6 (->%s)" % mat_name,
        "exp_bodies": 1, "exp_min": [-75.0, -65.0, 0.0], "exp_max": [75.0, 65.0, 10.0],
        "exp_vol_cm3": 190.0,   # analytic blank+holes 191.67; chamfer reduces ~0.27 -> ~191.4
    })


# --------------------------------------------------------------------------- #
# 04_Gasket.ipt / 04_Gasket_Installed.ipt  (GB-104)
# --------------------------------------------------------------------------- #
GASKET_DESC = "Gasket NBR flat 1.5 mm, closed loop 98x78 R6 (free 2.4x1.5; installed model 3.2x1.1)"


def build_gasket(fname, tag, width, thick, outer_r, inner_r, title, desc, extra_note):
    path = os.path.join(MODELS, fname)
    log("=== " + tag)
    close_doc_if_open(app, path)
    doc = new_metric_part()
    comp = doc.ComponentDefinition

    ow = D.GROOVE_CX + width          # outer rounded-rect width  (98 + w)
    oh = D.GROOVE_CY + width          # outer rounded-rect height (78 + w)
    iw = D.GROOVE_CX - width          # inner rounded-rect width  (98 - w)
    ih = D.GROOVE_CY - width          # inner rounded-rect height (78 - w)

    for nm, ex in [("Gasket_CL_X", "%g mm" % D.GROOVE_CX), ("Gasket_CL_Y", "%g mm" % D.GROOVE_CY),
                   ("Gasket_CL_R", "%g mm" % D.GROOVE_R), ("Gasket_Width", "%g mm" % width),
                   ("Gasket_Thickness", "%g mm" % thick), ("Gasket_Outer_R", "%g mm" % outer_r),
                   ("Gasket_Inner_R", "%g mm" % inner_r), ("Gasket_Outer_X", "%g mm" % ow),
                   ("Gasket_Outer_Y", "%g mm" % oh), ("Gasket_Inner_X", "%g mm" % iw),
                   ("Gasket_Inner_Y", "%g mm" % ih)]:
        add_uparam(doc, nm, ex)

    sk = add_sketch(comp, "XY", "Gasket_Ring_Sketch")
    rounded_rect(sk, 0.0, 0.0, ow, oh, outer_r)
    rounded_rect(sk, 0.0, 0.0, iw, ih, inner_r)
    prof = sk.Profiles.AddForSolid()
    log("  profile count:", prof.Count)
    f = extrude_mm(comp, prof, thick, "join", "positive")
    f.Name = "Gasket_Ring"
    info(comp, tag + " ring")

    mat_name, mat_key = apply_material(doc, "NBR")
    log("  material:", mat_name, "<-", mat_key)
    set_iprops(doc, D.PN["GASKET"], desc, material=D.MAT_GASKET, title=title)
    return verify_save(doc, comp, path, tag, {
        "part_no": D.PN["GASKET"], "description": desc, "title": title,
        "material_key": "NBR 70 Shore A (->%s)" % mat_name,
        "exp_bodies": 1, "exp_min": [-ow / 2.0, -oh / 2.0, 0.0], "exp_max": [ow / 2.0, oh / 2.0, thick],
        "exp_vol_cm3": 1.23 if thick > 1.3 else 1.20,
        "note": extra_note,
    })


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
RECS = []
for fn in (build_cover,):
    try:
        RECS.append(fn())
    except Exception as e:
        import traceback
        traceback.print_exc()
        log("BUILD FAILED", fn.__name__, repr(e)[:200])

try:
    RECS.append(build_gasket("04_Gasket.ipt", "04_Gasket",
                             D.GASKET_FREE_W, D.GASKET_FREE_T,
                             D.GROOVE_R + D.GASKET_FREE_W / 2.0, D.GROOVE_R - D.GASKET_FREE_W / 2.0,
                             "Gasket, flat 2.4x1.5 (free state)", GASKET_DESC, "free state 2.4 x 1.5"))
except Exception as e:
    import traceback
    traceback.print_exc()
    log("BUILD FAILED 04_Gasket", repr(e)[:200])

try:
    RECS.append(build_gasket("04_Gasket_Installed.ipt", "04_Gasket_Installed",
                             D.GASKET_INST_W, D.GASKET_INST_T,
                             D.GROOVE_R + D.GASKET_INST_W / 2.0, D.GROOVE_R - D.GASKET_INST_W / 2.0,
                             "Gasket installed/compressed 3.2x1.1 (assembly model)",
                             GASKET_DESC + " - installed/compressed model 3.2x1.1",
                             "installed/compressed in groove 3.8 x 1.1"))
except Exception as e:
    import traceback
    traceback.print_exc()
    log("BUILD FAILED 04_Gasket_Installed", repr(e)[:200])

record_results(RECS)
try:
    with open(os.path.join(WORK, "cg_build_cover_gasket.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LOG) + "\n")
except Exception as e:
    print("log write warn", e)

for r in RECS:
    print("SUMMARY", os.path.basename(r["file"]), r["status"], "vol", r["volume_cm3"], "mass", r["mass_kg"],
          "bbox", r["bbox_mm"])
