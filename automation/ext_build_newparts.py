# -*- coding: utf-8 -*-
"""ext_build_newparts.py - Rev C sealing & lubrication hardware + modified retainers + housing oil-level pad/hole.
   03a/03b retainers rebuilt with seal seat bore (plate bore = seal OD: 52 / 55 mm; spigot bore unchanged 64 / 70)
   HW17_OilSeal_36x52x7.ipt (GB-115), HW18_OilSeal_40x55x8.ipt (GB-116), HW19_OilLevel_Plug_M10x1.5.ipt (GB-117)
   01_Housing.ipt: append inner pad D24 x 8 + M10x1.5 nominal hole D10 x 15 at (-X wall, Y=+45, Z=68)
Run: python inventor_bridge.py run output\gearbox\scripts\ext_build_newparts.py
"""
import sys, os, json, math, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

MM_TPL = r"C:\Users\Public\Documents\Autodesk\Inventor 2027\Templates\en-US\Metric\Standard (mm).ipt"
SEAL_IN = {"od": 52.0, "id": 36.2, "w": 7.0, "file": "HW17_OilSeal_36x52x7.ipt", "pn": "GB-115",
           "desc": "Oil seal DIN 3760 / ISO 6194 - 36x52x7, NBR (input shaft, 2 off)"}
SEAL_OUT = {"od": 55.0, "id": 40.2, "w": 8.0, "file": "HW18_OilSeal_40x55x8.ipt", "pn": "GB-116",
            "desc": "Oil seal DIN 3760 / ISO 6194 - 40x55x8, NBR (output shaft, 2 off)"}
PLUG = {"file": "HW19_OilLevel_Plug_M10x1.5.ipt", "pn": "GB-117",
        "desc": "Oil level plug M10x1.5, hex AF14 with bonded seal (oil level Z=68)"}
OIL_Y, OIL_Z = 45.0, 68.0


def make_custom(doc, comp, base, name, dens, E=None, nu=None, ys=None, uts=None, exp=None, note=""):
    ms = doc.Materials
    found = None
    for i in range(1, ms.Count + 1):
        m = ms.Item(i)
        if m.Name == name:
            found = m; break
    if found is None:
        base_mat = None
        for i in range(1, ms.Count + 1):
            m = ms.Item(i)
            if m.Name.lower() == base.lower():
                base_mat = m; break
        if base_mat is None:
            raise KeyError("base material missing " + base)
        comp.Material = base_mat
        found = comp.Material.Copy(name)
        for attr, val in (("Density", dens), ("YoungsModulus", E), ("PoissonsRatio", nu),
                          ("YieldStrength", ys), ("UltimateTensileStrength", uts), ("LinearExpansion", exp)):
            if val is None:
                continue
            try:
                setattr(found, attr, val)
            except Exception as e:
                print("   prop warn", name, attr, repr(e)[:60])
        try:
            found.Comment = note
        except Exception:
            pass
    comp.Material = found
    return comp.Material


def rounded_rect(app_, sk, cx, cy, w, h, r):
    from inv_helpers import mm as _mm
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    y0, y1 = cy - h / 2.0, cy + h / 2.0
    r = min(r, w / 2.0, h / 2.0)
    P = lambda x, y: app_.TransientGeometry.CreatePoint2d(_mm(x), _mm(y))
    q = math.radians(90.0)
    l_bot = sk.SketchLines.AddByTwoPoints(P(x0 + r, y0), P(x1 - r, y0))
    a_br = sk.SketchArcs.AddByCenterStartSweepAngle(P(x1 - r, y0 + r), _mm(r), math.radians(-90.0), q)
    l_rgt = sk.SketchLines.AddByTwoPoints(P(x1, y0 + r), P(x1, y1 - r))
    a_tr = sk.SketchArcs.AddByCenterStartSweepAngle(P(x1 - r, y1 - r), _mm(r), 0.0, q)
    l_top = sk.SketchLines.AddByTwoPoints(P(x1 - r, y1), P(x0 + r, y1))
    a_tl = sk.SketchArcs.AddByCenterStartSweepAngle(P(x0 + r, y1 - r), _mm(r), math.radians(90.0), q)
    l_lft = sk.SketchLines.AddByTwoPoints(P(x0, y1 - r), P(x0, y0 + r))
    a_bl = sk.SketchArcs.AddByCenterStartSweepAngle(P(x0 + r, y0 + r), _mm(r), math.radians(180.0), q)
    chain = [l_bot, a_br, l_rgt, a_tr, l_top, a_tl, l_lft, a_bl]
    for i in range(len(chain)):
        e1, e2 = chain[i], chain[(i + 1) % len(chain)]
        try:
            e1.EndSketchPoint.Merge(e2.StartSketchPoint)
        except Exception:
            pass
    return chain


def build_retainer(kind):
    if kind == "in":
        path = os.path.join(MODELS, "03a_Bearing_Retainer_Input.ipt")
        plate_w, plate_h, plate_r, plate_cy = D.IN_RET_PLATE_W, D.IN_RET_PLATE_H, D.IN_RET_PLATE_R, D.IN_RET_PLATE_CY
        spigot_od, spigot_id, spigot_l = D.IN_RET_SPIGOT_OD, D.IN_RET_SPIGOT_ID, D.IN_RET_SPIGOT_L
        seal_od = SEAL_IN["od"]
        screw_r, screw_d = D.IN_RET_SCREW_R, D.IN_RET_SCREW_CLEAR_D
        pn, desc = D.PN["RET_IN"], "Bearing Retainer Input (6208) with oil seal seat D52x6"
    else:
        path = os.path.join(MODELS, "03b_Bearing_Retainer_Output.ipt")
        plate_w, plate_h, plate_r, plate_cy = D.OUT_RET_PLATE_D, D.OUT_RET_PLATE_D, None, 0.0
        spigot_od, spigot_id, spigot_l = D.OUT_RET_SPIGOT_OD, D.OUT_RET_SPIGOT_ID, D.OUT_RET_SPIGOT_L
        seal_od = SEAL_OUT["od"]
        screw_r, screw_d = D.OUT_RET_SCREW_R, D.OUT_RET_SCREW_CLEAR_D
        pn, desc = D.PN["RET_OUT"], "Bearing Retainer Output (6209) with oil seal seat D55x6"
    close_doc_if_open(app, path)
    doc = new_part(app, MM_TPL)
    comp = doc.ComponentDefinition
    # plate z 0..6
    sk = add_sketch(comp, "XY", "Retainer_Plate_Sketch")
    if kind == "in":
        rounded_rect(app, sk, 0.0, plate_cy, plate_w, plate_h, plate_r)
    else:
        circle_mm(app, sk, 0.0, 0.0, plate_w)
    extrude_mm(comp, sk, D.IN_RET_PLATE_T, "join", "positive").Name = "Retainer_Plate"
    # spigot z -2..0
    sk = add_sketch(comp, "XY", "Retainer_Spigot_Sketch")
    circle_mm(app, sk, 0.0, 0.0, spigot_od)
    extrude_mm(comp, sk, spigot_l, "join", "negative").Name = "Retainer_Spigot"
    # seal seat bore through plate: seal_od, z 0..6
    wp = offset_workplane(comp, "XY", 0.0, "WP_PlateBack")
    sk = add_sketch_on_plane(comp, wp, "SealSeat_Bore_Sketch")
    circle_mm(app, sk, 0.0, 0.0, seal_od)
    extrude_mm(comp, sk, D.IN_RET_PLATE_T, "cut", "positive").Name = "SealSeat_Bore_D%g" % seal_od
    # spigot bore: spigot_id, z -2..0 (clearance for bearing inner ring)
    wp2 = offset_workplane(comp, "XY", -spigot_l, "WP_SpigotFront")
    sk = add_sketch_on_plane(comp, wp2, "SpigotBore_Sketch")
    circle_mm(app, sk, 0.0, 0.0, spigot_id)
    extrude_mm(comp, sk, spigot_l, "cut", "positive").Name = "SpigotBore_D%g" % spigot_id
    # screw holes 4x
    sk = add_sketch(comp, "XY", "Retainer_ScrewHoles_Sketch")
    for (u, v) in D.ret_positions(screw_r, D.IN_RET_SCREW_ANGLES, c1=0.0, c2=0.0):
        circle_mm(app, sk, u, v, screw_d)
    extrude_mm(comp, sk, 0, "cut", "positive", through_all=True).Name = "Retainer_ScrewHoles_4xD%g" % screw_d
    # hide work features
    for coll in ("WorkPlanes", "WorkAxes"):
        try:
            c = getattr(comp, coll)
            for i in range(c.Count, 0, -1):
                try:
                    c.Item(i).Visible = False
                except Exception:
                    pass
        except Exception:
            pass
    make_custom(doc, comp, "Steel, Mild", "S235JR (1.0038)", 7.85, 210.0, 0.30, 235.0, 360.0, 1.2e-5,
                "S235JR EN 10025-2")
    set_iprops(doc, pn, desc, material="S235JR (1.0038)", title=desc, rev="C")
    info(comp, os.path.basename(path))
    doc.SaveAs(path, False)
    doc.Close(True)


def build_seal(spec):
    path = os.path.join(HW, spec["file"])
    close_doc_if_open(app, path)
    doc = new_part(app, MM_TPL)
    comp = doc.ComponentDefinition
    sk = add_sketch(comp, "XY", "Seal_Annulus")
    circle_mm(app, sk, 0.0, 0.0, spec["od"])
    circle_mm(app, sk, 0.0, 0.0, spec["id"])
    extrude_mm(comp, sk, spec["w"], "newbody", "positive").Name = "SealBody_D%gx%gx%g" % (spec["id"], spec["od"], spec["w"])
    # small chamfer look: none
    make_custom(doc, comp, "Rubber", "NBR 70 Shore A", 1.35, None, None, None, None, None, "Nitrile rubber 70 Shore A")
    set_iprops(doc, spec["pn"], spec["desc"], material="NBR 70 Shore A", title=spec["desc"], rev="A")
    info(comp, spec["file"])
    doc.SaveAs(path, False)
    doc.Close(True)


def build_plug(spec):
    path = os.path.join(HW, spec["file"])
    close_doc_if_open(app, path)
    doc = new_part(app, MM_TPL)
    comp = doc.ComponentDefinition
    # bonded seal ring OD16 ID10.2 z 0..1
    sk = add_sketch(comp, "XY", "SealRing")
    circle_mm(app, sk, 0.0, 0.0, 16.0)
    circle_mm(app, sk, 0.0, 0.0, 10.2)
    extrude_mm(comp, sk, 1.0, "newbody", "positive").Name = "BondedSeal_D16"
    # hex head AF14 z 1..7 (circumradius 14/sqrt3 = 8.0829)
    import inv_primitives
    wp = offset_workplane(comp, "XY", 1.0, "WP_HeadBase")
    skh = add_sketch_on_plane(comp, wp, "HexHead_AF14")
    R = 14.0 / math.sqrt(3.0)
    pts = [(R * math.cos(math.radians(60 * k)), R * math.sin(math.radians(60 * k))) for k in range(6)]
    # closed loop with shared endpoints
    p0 = app.TransientGeometry.CreatePoint2d(pts[0][0] / 10.0, pts[0][1] / 10.0)
    prev = None
    first = None
    for k in range(1, 7):
        q = pts[k % 6]
        cur = app.TransientGeometry.CreatePoint2d(q[0] / 10.0, q[1] / 10.0)
        ln = skh.SketchLines.AddByTwoPoints(p0 if k == 1 else prev, cur)
        if k == 1:
            first = ln
        prev = ln.EndSketchPoint
    extrude_mm(comp, skh, 6.0, "join", "positive").Name = "HexHead_AF14x6"
    # shank D10 z -10..+1
    wps = offset_workplane(comp, "XY", -10.0, "WP_ShankBottom")
    sks = add_sketch_on_plane(comp, wps, "Shank_D10")
    circle_mm(app, sks, 0.0, 0.0, 10.0)
    extrude_mm(comp, sks, 11.0, "join", "positive").Name = "ThreadShank_M10_D10x10"
    for coll in ("WorkPlanes", "WorkAxes"):
        try:
            c = getattr(comp, coll)
            for i in range(c.Count, 0, -1):
                try:
                    c.Item(i).Visible = False
                except Exception:
                    pass
        except Exception:
            pass
    make_custom(doc, comp, "Steel, Mild", "Steel 8.8 (zinc plated)", 7.85, 200.0, 0.29, 640.0, 800.0, 1.2e-5, "Steel 8.8")
    set_iprops(doc, spec["pn"], spec["desc"], material="Steel 8.8 (zinc plated)", title=spec["desc"], rev="A")
    info(comp, spec["file"])
    doc.SaveAs(path, False)
    doc.Close(True)


def modify_housing_oil():
    path = os.path.join(MODELS, "01_Housing.ipt")
    close_doc_if_open(app, path)
    doc = open_doc(app, path, True)
    comp = doc.ComponentDefinition
    v0 = comp.MassProperties.Volume
    # guard against double run: look for existing feature name
    names = [comp.Features.Item(i).Name for i in range(1, comp.Features.Count + 1)]
    if "OilLevel_Pad_D24" in names:
        print("  housing oil-level features already present; skipping")
        doc.Close(True); return
    # inner pad D24 x 8 on X=-62 plane toward +X
    wp = offset_workplane(comp, "YZ", -D.INNER_X, "WP_OilLvl_Inner")
    sk = add_sketch_on_plane(comp, wp, "OilLevel_PadSketch")
    circle_mm(app, sk, OIL_Y, OIL_Z, 24.0)
    extrude_mm(comp, sk, 8.0, "join", "positive").Name = "OilLevel_Pad_D24"
    # hole D10 x 15 (nominal major M10x1.5) from outer face X=-70 toward +X
    wp2 = offset_workplane(comp, "YZ", -70.0, "WP_OilLvl_Outer")
    sk2 = add_sketch_on_plane(comp, wp2, "OilLevel_HoleSketch")
    circle_mm(app, sk2, OIL_Y, OIL_Z, 10.0)
    extrude_mm(comp, sk2, 15.0, "cut", "positive").Name = "OilLevel_Hole_M10_D10x15"
    for coll in ("WorkPlanes", "WorkAxes"):
        try:
            c = getattr(comp, coll)
            for i in range(c.Count, 0, -1):
                try:
                    c.Item(i).Visible = False
                except Exception:
                    pass
        except Exception:
            pass
    info(comp, "housing after oil-level pad/hole (dVol %.3f cm3)" % (comp.MassProperties.Volume - v0))
    doc.Save()
    doc.Close(True)


try:
    close_docs = []
    build_retainer("in")
    build_retainer("out")
    build_seal(SEAL_IN)
    build_seal(SEAL_OUT)
    build_plug(PLUG)
    modify_housing_oil()
    print("NEWPARTS DONE")
except Exception:
    traceback.print_exc()
