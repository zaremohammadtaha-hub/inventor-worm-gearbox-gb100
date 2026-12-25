# -*- coding: utf-8 -*-
"""
build_hardware.py - Project 01 gearbox: GB-107..GB-112 hardware (02_Hardware).

Design basis: output/gearbox/DESIGN_SPEC.md section 8; numbers from scripts/gb_dims.py (D)
where defined there (M8/M5 screws, washers, plug/breather families).
Local coordinates: fastener/plug axis = local Z, origin at head bearing face / sealing face.
Run (from <WORKSPACE>):
  python inventor_bridge.py run output/gearbox/scripts/build_hardware.py
Writes: 02_Hardware/HW10..HW15*.ipt and merges records into work/sb_parts_info.json.
"""
import sys, os
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from sb_util import *

MAT_TEXT = "Steel 8.8 zinc plated"
MAT_KEY = "8.8"

# Values quoted in DESIGN_SPEC.md section 8 (not all present in gb_dims.py):
#   M8 socket depth 4, M5 shank lengths 12/16, M5 tip chamfer 0.8, socket depths,
#   bonded seal IDs 12.2 (M12 plug) and 10.2 (M10 breather).
SHCS_SPEC = {
    "HW10": dict(partno="GB-107", fname="HW10_SHCS_M8x25.ipt",
                 desc="Hex socket head cap screw ISO 4762 M8x25",
                 head_d=D.M8_HEAD_D, head_h=D.M8_HEAD_H, shank_d=8.0, shank_l=D.M8_L,
                 socket_af=D.M8_SOCKET_AF, socket_depth=4.0, tip_ch=D.SHCS_TIP_CHAMFER,
                 spec_vol=2.19),
    "HW12": dict(partno="GB-109", fname="HW12_SHCS_M5x12.ipt",
                 desc="Hex socket head cap screw ISO 4762 M5x12",
                 head_d=D.M5_HEAD_D, head_h=D.M5_HEAD_H, shank_d=5.0, shank_l=12.0,
                 socket_af=D.M5_SOCKET_AF, socket_depth=2.5, tip_ch=0.8,
                 spec_vol=0.485),
    "HW13": dict(partno="GB-110", fname="HW13_SHCS_M5x16.ipt",
                 desc="Hex socket head cap screw ISO 4762 M5x16",
                 head_d=D.M5_HEAD_D, head_h=D.M5_HEAD_H, shank_d=5.0, shank_l=16.0,
                 socket_af=D.M5_SOCKET_AF, socket_depth=2.5, tip_ch=0.8,
                 spec_vol=0.563),
}


# --------------------------------------------------------------------------- #
def build_shcs(app, s):
    partno, fname, desc = s["partno"], s["fname"], s["desc"]
    path = os.path.join(HW_DIR, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    # head D x head_h from z=-head_h..0, shank D x shank_l from z=0..+shank_l
    cyl_z(app, comp, s["head_d"], -s["head_h"], 0.0, "new", "Head_D%g" % s["head_d"])
    cyl_z(app, comp, s["shank_d"], 0.0, s["shank_l"], "join", "Shank_D%g" % s["shank_d"])
    ok_ch = chamfer_circle_edge(app, comp, s["shank_l"], s["shank_d"] / 2.0, s["tip_ch"],
                                "TipChamfer")
    # hex socket cut from head top face (z=-head_h) depth socket_depth into head (+Z)
    hex_prism_z(app, comp, s["socket_af"], -s["head_h"], s["socket_depth"], "cut",
                "HexSocket_AF%g" % s["socket_af"])
    mat_lib, _ = apply_material(doc, MAT_KEY)
    set_props(doc, partno, desc, MAT_TEXT)
    params = {
        "Head_Dia": "%g mm" % s["head_d"],
        "Head_Height": "%g mm" % s["head_h"],
        "Shank_Dia": "%g mm" % s["shank_d"],
        "Shank_Length": "%g mm" % s["shank_l"],
        "Socket_AF": "%g mm" % s["socket_af"],
        "Socket_Depth": "%g mm" % s["socket_depth"],
        "Tip_Chamfer": "%g mm" % s["tip_ch"],
    }
    add_params(doc, params)
    rebuild(doc)

    rmax = max(s["head_d"] / 2.0, s["shank_d"] / 2.0)
    exp_bbox = {"min": [-rmax, -rmax, -s["head_h"]], "max": [rmax, rmax, s["shank_l"]]}
    head_v = math.pi * (s["head_d"] / 2.0) ** 2 * s["head_h"]
    shank_v = math.pi * (s["shank_d"] / 2.0) ** 2 * s["shank_l"]
    tip_v = end_chamfer_removed_mm3(s["shank_d"] / 2.0, s["tip_ch"])
    sock_v = (math.sqrt(3.0) / 2.0) * s["socket_af"] ** 2 * s["socket_depth"]
    analytic = (head_v + shank_v - tip_v - sock_v) / 1000.0
    rec = evaluate(partno, doc, exp_bbox, s["spec_vol"], analytic)
    rec["checks"].append({"name": "tip_chamfer_applied", "expected": 1, "measured": int(ok_ch),
                          "unit": "edges", "status": "PASS" if ok_ch else "FAIL"})
    if not ok_ch:
        issues.append("tip chamfer not applied")
    rec["description"] = desc
    rec["material_text"] = MAT_TEXT
    rec["material_key"] = MAT_KEY
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["assumptions"] = [
        "standard part simplified envelope per DESIGN_SPEC 8: plain shank, no helical thread",
        "hex socket AF%g x %g deep cut as straight prism" % (s["socket_af"], s["socket_depth"]),
        "material 8.8 mapped to Inventor library 'Steel, Mild' (spec text 'Steel 8.8 zinc plated')",
    ]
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
def build_washer(app, partno, fname, desc, od, id_, t, spec_vol):
    path = os.path.join(HW_DIR, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    cyl_z(app, comp, od, 0.0, t, "new", "Washer_OD%g" % od)
    cut_bore(app, comp, id_, 0.0, through=True, name="Washer_ID%g" % id_)
    mat_lib, _ = apply_material(doc, MAT_KEY)
    set_props(doc, partno, desc, MAT_TEXT)
    params = {"Washer_OD": "%g mm" % od, "Washer_ID": "%g mm" % id_, "Thickness": "%g mm" % t}
    add_params(doc, params)
    rebuild(doc)
    rmax = od / 2.0
    exp_bbox = {"min": [-rmax, -rmax, 0.0], "max": [rmax, rmax, float(t)]}
    analytic = math.pi * ((od / 2.0) ** 2 - (id_ / 2.0) ** 2) * t / 1000.0
    rec = evaluate(partno, doc, exp_bbox, spec_vol, analytic)
    rec["description"] = desc
    rec["material_text"] = MAT_TEXT
    rec["material_key"] = MAT_KEY
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["assumptions"] = [
        "plain washer ISO 7089 annulus, no chamfers per DESIGN_SPEC 8",
        "material 8.8 mapped to Inventor library 'Steel, Mild' (spec text 'Steel 8.8 zinc plated')",
    ]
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
def build_plug(app):
    partno, fname = "GB-111", "HW14_Plug_M12x1.5.ipt"
    desc = "Drain plug M12x1.5 with bonded seal"
    seal_od, seal_id, seal_t = D.DRAIN_SEAL_OD, 12.2, D.DRAIN_SEAL_T
    hex_af, hex_h = D.DRAIN_PLUG_HEAD_AF, D.DRAIN_PLUG_HEAD_H
    shank_d, shank_len = D.DRAIN_HOLE_D, D.DRAIN_PLUG_THREAD_L
    tip_ch = D.SHCS_TIP_CHAMFER
    hex_z0 = seal_t
    shank_z0 = -shank_len
    path = os.path.join(HW_DIR, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    # bonded seal washer (z 0..seal_t)
    cyl_z(app, comp, seal_od, 0.0, seal_t, "new", "BondedSeal_OD%g" % seal_od)
    cut_bore(app, comp, seal_id, 0.0, through=True, name="BondedSeal_ID%g" % seal_id)
    # hex head AF x hex_h on top of seal (z seal_t..seal_t+hex_h)
    hex_prism_z(app, comp, hex_af, hex_z0, hex_h, "join", "HexHead_AF%g" % hex_af)
    # shank D from z=-shank_len to seal_t, extended 0.5 mm into the hex for a robust union
    cyl_z(app, comp, shank_d, shank_z0, hex_z0 + 0.5, "join", "ThreadShank_D%g" % shank_d)
    ok_ch = chamfer_circle_edge(app, comp, shank_z0, shank_d / 2.0, tip_ch, "TipChamfer")
    mat_lib, _ = apply_material(doc, MAT_KEY)
    set_props(doc, partno, desc, MAT_TEXT)
    params = {
        "Seal_OD": "%g mm" % seal_od, "Seal_ID": "%g mm" % seal_id,
        "Seal_Thickness": "%g mm" % seal_t,
        "Hex_AF": "%g mm" % hex_af, "Hex_Height": "%g mm" % hex_h,
        "Shank_Dia": "%g mm" % shank_d, "Shank_Length": "%g mm" % shank_len,
        "Tip_Chamfer": "%g mm" % tip_ch,
    }
    add_params(doc, params)
    rebuild(doc)
    R = hex_af / math.sqrt(3.0)
    hx = max(seal_od / 2.0, R)
    hy = max(seal_od / 2.0, R * math.sin(math.radians(60.0)))
    exp_bbox = {"min": [-hx, -hy, float(shank_z0)],
                "max": [hx, hy, float(hex_z0 + hex_h)]}
    seal_v = math.pi * ((seal_od / 2.0) ** 2 - (seal_id / 2.0) ** 2) * seal_t
    hex_v = (math.sqrt(3.0) / 2.0) * hex_af ** 2 * hex_h
    shank_v = math.pi * (shank_d / 2.0) ** 2 * (hex_z0 - shank_z0)
    tip_v = end_chamfer_removed_mm3(shank_d / 2.0, tip_ch)
    analytic = (seal_v + hex_v + shank_v - tip_v) / 1000.0
    rec = evaluate(partno, doc, exp_bbox, 4.07, analytic)
    rec["checks"].append({"name": "tip_chamfer_applied", "expected": 1, "measured": int(ok_ch),
                          "unit": "edges", "status": "PASS" if ok_ch else "FAIL"})
    if not ok_ch:
        issues.append("tip chamfer not applied")
    rec["description"] = desc
    rec["material_text"] = MAT_TEXT
    rec["material_key"] = MAT_KEY
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["assumptions"] = [
        "single solid: bonded seal NBR washer modelled as part of the steel solid per DESIGN_SPEC 8 note (material assigned to whole body 'Steel, Mild' for 8.8)",
        "thread M12x1.5 simplified: plain shank D12 length 12 below sealing face, no helix",
        "hex head AF18 modelled 8 mm tall as straight prism",
    ]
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
def build_breather(app):
    partno, fname = "GB-112", "HW15_Breather_M10x1.5.ipt"
    desc = "Breather / filler plug M10x1.5"
    seal_od, seal_id, seal_t = D.BREATHER_PLUG_SEAL_OD, 10.2, D.BREATHER_PLUG_SEAL_T
    hex_af, hex_h = D.BREATHER_PLUG_AF, D.BREATHER_PLUG_HEAD_H
    shank_d, shank_len = D.BREATHER_D, D.BREATHER_PLUG_SHANK_L
    cap_d, cap_h = D.BREATHER_PLUG_CAP_D, D.BREATHER_PLUG_CAP_H
    hex_z0 = seal_t
    shank_z0 = -shank_len
    cap_z0 = hex_z0 + hex_h
    path = os.path.join(HW_DIR, fname)
    close_doc_if_open(app, path)
    doc = new_metric_part(app)
    comp = doc.ComponentDefinition
    log("=== %s: %s ===" % (partno, fname))
    issues = []
    cyl_z(app, comp, seal_od, 0.0, seal_t, "new", "BondedSeal_OD%g" % seal_od)
    cut_bore(app, comp, seal_id, 0.0, through=True, name="BondedSeal_ID%g" % seal_id)
    hex_prism_z(app, comp, hex_af, hex_z0, hex_h, "join", "HexHead_AF%g" % hex_af)
    # shank D10 from z=-10 to seal face +0.5 into the hex
    cyl_z(app, comp, shank_d, shank_z0, hex_z0 + 0.5, "join", "ThreadShank_D%g" % shank_d)
    # top cap D8 (z 8..12), embedded 1 mm into the hex for a robust union
    cyl_z(app, comp, cap_d, cap_z0 - 1.0, cap_z0 + cap_h, "join", "TopCap_D%g" % cap_d)
    mat_lib, _ = apply_material(doc, MAT_KEY)
    set_props(doc, partno, desc, MAT_TEXT)
    params = {
        "Seal_OD": "%g mm" % seal_od, "Seal_ID": "%g mm" % seal_id,
        "Seal_Thickness": "%g mm" % seal_t,
        "Hex_AF": "%g mm" % hex_af, "Hex_Height": "%g mm" % hex_h,
        "Shank_Dia": "%g mm" % shank_d, "Shank_Length": "%g mm" % shank_len,
        "Cap_Dia": "%g mm" % cap_d, "Cap_Height": "%g mm" % cap_h,
    }
    add_params(doc, params)
    rebuild(doc)
    R = hex_af / math.sqrt(3.0)
    hx = max(seal_od / 2.0, R)
    hy = max(seal_od / 2.0, R * math.sin(math.radians(60.0)))
    exp_bbox = {"min": [-hx, -hy, float(shank_z0)],
                "max": [hx, hy, float(cap_z0 + cap_h)]}
    seal_v = math.pi * ((seal_od / 2.0) ** 2 - (seal_id / 2.0) ** 2) * seal_t
    hex_v = (math.sqrt(3.0) / 2.0) * hex_af ** 2 * hex_h
    shank_v = math.pi * (shank_d / 2.0) ** 2 * (hex_z0 - shank_z0)
    cap_v = math.pi * (cap_d / 2.0) ** 2 * cap_h
    analytic = (seal_v + hex_v + shank_v + cap_v) / 1000.0
    rec = evaluate(partno, doc, exp_bbox, 2.94, analytic)
    rec["description"] = desc
    rec["material_text"] = MAT_TEXT
    rec["material_key"] = MAT_KEY
    rec["material_lib"] = mat_lib
    rec["parameters_used"] = params
    rec["assumptions"] = [
        "single solid: bonded seal NBR washer modelled as part of the steel solid per DESIGN_SPEC 8 note (material assigned to whole body 'Steel, Mild' for 8.8)",
        "thread M10x1.5 simplified: plain shank D10 length 10 below sealing face, no helix",
        "hex head AF17 x 7 and top cap D8 x 4 modelled plain per DESIGN_SPEC 8",
    ]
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
RECS = []
TASKS = [
    ("GB-107", lambda: build_shcs(app, SHCS_SPEC["HW10"])),
    ("GB-108", lambda: build_washer(
        app, "GB-108", "HW11_Washer_ISO7089_8.ipt", "Plain washer ISO 7089 - 8",
        D.W8_OD, D.W8_ID, D.W8_T, 0.233)),
    ("GB-109", lambda: build_shcs(app, SHCS_SPEC["HW12"])),
    ("GB-110", lambda: build_shcs(app, SHCS_SPEC["HW13"])),
    ("GB-111", lambda: build_plug(app)),
    ("GB-112", lambda: build_breather(app)),
]
for pn, fn in TASKS:
    try:
        RECS.append(fn())
    except Exception:
        log("BUILD FAIL %s:\n%s" % (pn, traceback.format_exc()[-1500:]))
        RECS.append({"part_no": pn, "status": "FAIL",
                     "issues": ["build exception: " + traceback.format_exc().splitlines()[-1][:200]]})

finish(app, RECS, "hardware")
