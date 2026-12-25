# -*- coding: utf-8 -*-
"""
build_shafts_bearings.py - Project 01 gearbox: GB-105A/B shafts and GB-106A/B bearings (simplified).

Design basis: output/gearbox/DESIGN_SPEC.md sections 6-7, numbers from scripts/gb_dims.py (D).
Local coordinates: part axis = local Z (shafts centred on Z; bearings Z = 0..W).
Run (from <WORKSPACE>):
  python inventor_bridge.py run output/gearbox/scripts/build_shafts_bearings.py
Writes: 01_Models/05a_Input_Shaft.ipt, 05b_Output_Shaft.ipt, 06a_Bearing_6208.ipt,
        06b_Bearing_6209.ipt and work/sb_parts_info.json + work/sb_log.txt.
"""
import sys, os
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from sb_util import *

SHAFT_END_CHAMFER = 1.0   # DESIGN_SPEC 7: optional 1 mm end chamfers at both shaft ends


# --------------------------------------------------------------------------- #
# shafts: stacked cylinders from D.IN_SHAFT_SEGS / D.OUT_SHAFT_SEGS
# --------------------------------------------------------------------------- #
def seg_volume_cm3(segs):
    return sum(math.pi * (d / 2.0) ** 2 * (z1 - z0) for z0, z1, d in segs) / 1000.0


def build_shaft(app, partno, fname, desc, segs, spec_vol_cm3):
    path = os.path.join(MODELS, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    for i, (z0, z1, d) in enumerate(segs):
        cyl_z(app, comp, d, z0, z1, "new" if i == 0 else "join",
              "ShaftSeg_%02d_D%g" % (i + 1, d))
    # optional 1 mm chamfers on both end faces (outside edges, radius = end segment radius)
    r_l, r_r = segs[0][2] / 2.0, segs[-1][2] / 2.0
    ok_l = chamfer_circle_edge(app, comp, float(segs[0][0]), r_l, SHAFT_END_CHAMFER,
                               "EndChamfer_L")
    ok_r = chamfer_circle_edge(app, comp, float(segs[-1][1]), r_r, SHAFT_END_CHAMFER,
                               "EndChamfer_R")
    mat_lib, _ = apply_material(doc, "C45")
    set_props(doc, partno, desc, "C45")
    params = {
        "OverallLength": "%g mm" % (segs[-1][1] - segs[0][0]),
        "Stub_Dia": "%g mm" % segs[0][2],
        "Journal_Dia": "%g mm" % segs[1][2],
        "Collar_Dia": "%g mm" % segs[2][2],
        "Neck_Dia": "%g mm" % segs[4][2],
        "Neck_Length": "%g mm" % (segs[4][1] - segs[4][0]),
        "End_Chamfer": "%g mm" % SHAFT_END_CHAMFER,
    }
    add_params(doc, params)
    rebuild(doc)

    rmax = max(d for _, _, d in segs) / 2.0
    exp_bbox = {"min": [-rmax, -rmax, float(segs[0][0])],
                "max": [rmax, rmax, float(segs[-1][1])]}
    analytic = seg_volume_cm3(segs) - 2 * end_chamfer_removed_mm3(r_l, SHAFT_END_CHAMFER) / 1000.0
    rec = evaluate(partno, doc, exp_bbox, spec_vol_cm3, analytic)
    rec["checks"].append({"name": "end_chamfer_applied", "expected": 2,
                          "measured": int(ok_l) + int(ok_r), "unit": "ends",
                          "status": "PASS" if (ok_l and ok_r) else "FAIL"})
    if not (ok_l and ok_r):
        issues.append("optional 1 mm end chamfer not applied on all ends (L=%s R=%s)" % (ok_l, ok_r))
    rec["description"] = desc
    rec["material_text"] = "C45"
    rec["material_key"] = "C45"
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["segments_mm"] = [list(s) for s in segs]
    rec["issues"] = issues
    rec["status"] = "PASS" if all(c["status"] == "PASS" for c in rec["checks"]) else "FAIL"
    stat = save_and_stat(doc, path, partno)
    rec["file"] = path
    rec["file_status"] = stat
    if stat["status"] != "PASS":
        rec["issues"].append("file missing/too small after save: %s" % stat)
        rec["status"] = "FAIL"
    else:
        rec["checks"].append({"name": "file_saved_nonempty", "expected": ">10000 bytes",
                              "measured": stat["size_bytes"], "unit": "bytes", "status": "PASS"})
    try:
        doc.Close(True)
    except Exception as e:
        log("close warn: %s" % str(e)[:80])
    return rec


# --------------------------------------------------------------------------- #
# bearings 6208 / 6209: outer ring + inner ring + web joined into one solid
# --------------------------------------------------------------------------- #
def build_bearing(app, partno, fname, desc, b, spec_vol_cm3):
    od, bore, w = b["od"], b["id"], b["w"]
    ring_id, inner_od, web_w = b["ring_id"], b["inner_od"], b["web_w"]
    web_z0 = (w - web_w) / 2.0
    web_z1 = web_z0 + web_w
    path = os.path.join(MODELS, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    # 1) outer ring (OD x ring_id, Z 0..W)
    cyl_z(app, comp, od, 0.0, w, "new", "OuterRing_OD%g" % od)
    cut_bore(app, comp, ring_id, 0.0, through=True, name="OuterRing_Bore_ID%g" % ring_id)
    # 2) web blank OD ring_id+2 mm x (web_w) over Z web_z0..web_z1: 1 mm radial overlap
    #    into the outer ring -> robust union without changing the final envelope
    cyl_z(app, comp, ring_id + 2.0, web_z0, web_z1, "join", "WebBlank_D%g" % (ring_id + 2.0))
    cut_bore(app, comp, inner_od - 2.0, web_z0, depth=web_w, through=False,
             name="WebInnerCut_ID%g" % (inner_od - 2.0))
    # 3) inner ring (inner_od x bore, Z 0..W): overlaps the web 1 mm radially
    cyl_z(app, comp, inner_od, 0.0, w, "join", "InnerRing_OD%g" % inner_od)
    cut_bore(app, comp, bore, 0.0, through=True, name="InnerRing_Bore_ID%g" % bore)
    mat_lib, _ = apply_material(doc, "BEARING")
    set_props(doc, partno, desc, "100Cr6")
    params = {
        "Bearing_OD": "%g mm" % od,
        "Bore_Dia": "%g mm" % bore,
        "Width": "%g mm" % w,
        "OuterRing_ID": "%g mm" % ring_id,
        "InnerRing_OD": "%g mm" % inner_od,
        "Web_Width": "%g mm" % web_w,
        "Web_Z0": "%g mm" % web_z0,
    }
    add_params(doc, params)
    rebuild(doc)

    rmax = od / 2.0
    exp_bbox = {"min": [-rmax, -rmax, 0.0], "max": [rmax, rmax, float(w)]}
    analytic = math.pi / 1000.0 * (
        ((od / 2.0) ** 2 - (ring_id / 2.0) ** 2) * w
        + ((inner_od / 2.0) ** 2 - (bore / 2.0) ** 2) * w
        + ((ring_id / 2.0) ** 2 - (inner_od / 2.0) ** 2) * web_w)
    rec = evaluate(partno, doc, exp_bbox, spec_vol_cm3, analytic)
    rec["description"] = desc
    rec["material_text"] = "100Cr6"
    rec["material_key"] = "BEARING"
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["design"] = {"od": od, "bore": bore, "width": w, "outer_ring_id": ring_id,
                     "inner_ring_od": inner_od, "web_width": web_w, "web_z0": web_z0}
    rec["issues"] = issues
    rec["status"] = "PASS" if all(c["status"] == "PASS" for c in rec["checks"]) else "FAIL"
    stat = save_and_stat(doc, path, partno)
    rec["file"] = path
    rec["file_status"] = stat
    if stat["status"] != "PASS":
        rec["issues"].append("file missing/too small after save: %s" % stat)
        rec["status"] = "FAIL"
    else:
        rec["checks"].append({"name": "file_saved_nonempty", "expected": ">10000 bytes",
                              "measured": stat["size_bytes"], "unit": "bytes", "status": "PASS"})
    try:
        doc.Close(True)
    except Exception as e:
        log("close warn: %s" % str(e)[:80])
    return rec


# --------------------------------------------------------------------------- #
# build all four
# --------------------------------------------------------------------------- #
RECS = []
TASKS = [
    ("GB-105A", lambda: build_shaft(
        app, "GB-105A", "05a_Input_Shaft.ipt",
        "Input Shaft (simplified, relieved neck D28)", D.IN_SHAFT_SEGS, 186.0)),
    ("GB-105B", lambda: build_shaft(
        app, "GB-105B", "05b_Output_Shaft.ipt",
        "Output Shaft (simplified, relieved neck D26)", D.OUT_SHAFT_SEGS, 206.6)),
    ("GB-106A", lambda: build_bearing(
        app, "GB-106A", "06a_Bearing_6208.ipt",
        "Ball bearing 6208 (simplified) 40x80x18", D.B_IN, 62.0)),
    ("GB-106B", lambda: build_bearing(
        app, "GB-106B", "06b_Bearing_6209.ipt",
        "Ball bearing 6209 (simplified) 45x85x19", D.B_OUT, 71.3)),
]
for pn, fn in TASKS:
    try:
        RECS.append(fn())
    except Exception:
        log("BUILD FAIL %s:\n%s" % (pn, traceback.format_exc()[-1500:]))
        RECS.append({"part_no": pn, "status": "FAIL",
                     "issues": ["build exception: " + traceback.format_exc().splitlines()[-1][:200]]})

finish(app, RECS, "shafts+bearings")
