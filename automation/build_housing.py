# -*- coding: utf-8 -*-
# build_housing.py - Project 01 Right-Angle Gearbox, GB-101 Housing (01_Housing.ipt)
# Built in GLOBAL coordinates per DESIGN_SPEC.md section 2:
#   origin = centre of base underside (Z=0); X along input shaft, Y along output shaft, Z up.
# All dimensions come from gb_dims.py (D). Run via:
#   python inventor_bridge.py run "output\gearbox\scripts\build_housing.py"
import sys, os, json, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
import builtins
builtins.os = os                      # gb_common module uses os/mm/app from injected globals
from inv_helpers import *
from gb_common import *
import gb_common as _GBC
_GBC.app = app
_GBC.mm = mm
_GBC.save_doc = save_doc
import gb_dims as D

PART_PATH = os.path.join(MODELS, "01_Housing.ipt")
INFO_PATH = os.path.join(WORK, "housing_info.json")
LOG_PATH = os.path.join(WORK, "housing_build_log.json")
TPL = r"C:\Users\Public\Documents\Autodesk\Inventor 2027\Templates\en-US\Metric\Standard (mm).ipt"

stage_log = []
notes = []
_prev = {"vol": 0.0}
tg_ = app.TransientGeometry


def P2(x, y):
    return tg_.CreatePoint2d(mm(x), mm(y))


def gp(sp):
    g = sp.Geometry
    return (g.X * 10.0, g.Y * 10.0)


def merge_loop(ents):
    """Merge nearest endpoints of consecutive entities so the loop is truly connected."""
    n = len(ents)
    for i in range(n):
        e1, e2 = ents[i], ents[(i + 1) % n]
        best = None
        for a in (e1.StartSketchPoint, e1.EndSketchPoint):
            ga = gp(a)
            for b in (e2.StartSketchPoint, e2.EndSketchPoint):
                gb = gp(b)
                dd = math.hypot(ga[0] - gb[0], ga[1] - gb[1])
                if best is None or dd < best[0]:
                    best = (dd, a, b)
        best[1].Merge(best[2])


def rr_loop(sk, cx, cy, w, h, r):
    """Closed rounded rectangle (lines + tangent arcs, CCW), centred (cx,cy), mm."""
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    y0, y1 = cy - h / 2.0, cy + h / 2.0
    r = min(r, w / 2.0, h / 2.0)
    ents = []
    ents.append(sk.SketchLines.AddByTwoPoints(P2(x0 + r, y0), P2(x1 - r, y0)))
    ents.append(sk.SketchArcs.AddByCenterStartSweepAngle(P2(x1 - r, y0 + r), mm(r), math.radians(-90), math.radians(90)))
    ents.append(sk.SketchLines.AddByTwoPoints(P2(x1, y0 + r), P2(x1, y1 - r)))
    ents.append(sk.SketchArcs.AddByCenterStartSweepAngle(P2(x1 - r, y1 - r), mm(r), math.radians(0), math.radians(90)))
    ents.append(sk.SketchLines.AddByTwoPoints(P2(x1 - r, y1), P2(x0 + r, y1)))
    ents.append(sk.SketchArcs.AddByCenterStartSweepAngle(P2(x0 + r, y1 - r), mm(r), math.radians(90), math.radians(90)))
    ents.append(sk.SketchLines.AddByTwoPoints(P2(x0, y1 - r), P2(x0, y0 + r)))
    ents.append(sk.SketchArcs.AddByCenterStartSweepAngle(P2(x0 + r, y0 + r), mm(r), math.radians(180), math.radians(90)))
    merge_loop(ents)
    return ents


def closed_loop(sk, pts):
    """Closed polygon sharing endpoints (mm)."""
    first = sk.SketchLines.AddByTwoPoints(P2(*pts[0]), P2(*pts[1]))
    prev = first
    for p in pts[2:]:
        prev = sk.SketchLines.AddByTwoPoints(prev.EndSketchPoint, P2(*p))
    sk.SketchLines.AddByTwoPoints(prev.EndSketchPoint, first.StartSketchPoint)
    return first


def circles_mm(sk, centers, dia):
    for (cx, cy) in centers:
        circle_mm(app, sk, cx, cy, dia)


def ext(comp, sk, dist, op="join", direction="positive", name=None, expr=None):
    """Extrude sketch and optionally link its distance parameter to a user parameter."""
    f = extrude_mm(comp, sk, dist, op, direction)
    if name:
        try:
            f.Name = name
        except Exception as e:
            print("  name warn", name, str(e)[:60])
    if expr:
        ok = False
        try:
            for p in f.Parameters:
                ex = str(p.Expression).strip()
                if ex.lower().endswith("mm"):
                    p.Expression = expr
                    ok = True
                    break
        except Exception as e:
            print("  link warn", name, expr, str(e)[:100])
        if not ok:
            print("  link not applied:", name, expr)
    return f


def body_edges_list(comp):
    body = comp.SurfaceBodies.Item(1)
    return [body.Edges.Item(i) for i in range(1, body.Edges.Count + 1)]


def circ_edges(comp, cx, cy, cz, r, tol=0.25):
    """Edges whose curve geometry is a circle/arc with given centre (mm) and radius (mm)."""
    out = []
    for e in body_edges_list(comp):
        try:
            g = e.Geometry
            c = g.Center
            R = g.Radius
            if (abs(c.X * 10 - cx) < tol and abs(c.Y * 10 - cy) < tol and abs(c.Z * 10 - cz) < tol
                    and abs(R * 10 - r) < tol):
                out.append(e)
        except Exception:
            pass
    return out


def line_ends(e):
    """Return (xa,ya,za,xb,yb,zb) in mm for straight edges, None for arcs/circles/others."""
    try:
        g = e.Geometry
        _ = g.Center          # Circle/Arc geometry -> not a line
        return None
    except Exception:
        pass
    try:
        a = e.StartVertex.Point
        b = e.StopVertex.Point
        return (a.X * 10, a.Y * 10, a.Z * 10, b.X * 10, b.Y * 10, b.Z * 10)
    except Exception:
        return None


def do_fillet(comp, edges, r, tag):
    if not edges:
        print("  fillet %s: 0 edges found -> skipped" % tag)
        return False
    n0 = comp.Features.Count
    try:
        f = fillet_constant_mm(comp, edges, r)
        try:
            f.Name = "Fillet_" + tag
        except Exception:
            try:
                f.Name = "Fillet_%s_%d" % (tag, int(comp.Features.Count))
            except Exception:
                pass
        print("  fillet %s: %d edge(s) R%.1f OK" % (tag, len(edges), r))
        return True
    except Exception as e:
        print("  fillet %s: FAIL %s" % (tag, str(e)[:140]))
        try:
            while comp.Features.Count > n0:
                ff = comp.Features.Item(comp.Features.Count)
                ff.Delete()
        except Exception as e2:
            print("    cleanup warn", str(e2)[:100])
        return False


def do_chamfer(comp, edges, d, tag):
    if not edges:
        print("  chamfer %s: 0 edges found -> skipped" % tag)
        return False
    n0 = comp.Features.Count
    try:
        f = chamfer_mm(comp, edges, d)
        try:
            f.Name = "Chamfer_" + tag
        except Exception:
            pass
        print("  chamfer %s: %d edge(s) %.1fx45 OK" % (tag, len(edges), d))
        return True
    except Exception as e:
        print("  chamfer %s: FAIL %s" % (tag, str(e)[:140]))
        try:
            while comp.Features.Count > n0:
                ff = comp.Features.Item(comp.Features.Count)
                ff.Delete()
        except Exception as e2:
            print("    cleanup warn", str(e2)[:100])
        return False


def snap(comp, tag, exp_delta=None):
    d = info(comp, tag)
    vol = d["volume_cm3"] or 0.0
    delta = round(vol - _prev["vol"], 3)
    _prev["vol"] = vol
    rec = {"stage": tag, "bodies": d["bodies"], "bbox_mm": d["bbox_mm"], "vol_cm3": vol,
           "mass_kg": d["mass_kg"], "delta_cm3": delta, "expected_delta_cm3": exp_delta}
    if exp_delta is not None:
        tol = max(0.25, abs(exp_delta) * 0.03)
        rec["delta_ok"] = abs(delta - exp_delta) <= tol
        rec["delta_diff"] = round(delta - exp_delta, 3)
    stage_log.append(rec)
    try:
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            json.dump({"stages": stage_log, "notes": notes}, f, indent=2)
    except Exception:
        pass
    if exp_delta is not None:
        print("    delta=%+0.3f cm3 (expected %+0.3f, diff %+0.3f) %s" % (
            delta, exp_delta, delta - exp_delta, "OK" if rec.get("delta_ok") else "*** CHECK ***"))
    return rec


def add_uparam(comp, nm, val):
    expr = ("%d mm" % int(round(val))) if abs(val - round(val)) < 1e-9 else ("%g mm" % val)
    try:
        return comp.Parameters.UserParameters.AddByExpression(nm, expr, "mm")
    except Exception:
        return comp.Parameters.UserParameters.AddByExpression(nm, expr.replace(".", ","), "mm")


# ============================================================================
# SETUP: fresh document from metric template
# ============================================================================
close_doc_if_open(app, PART_PATH)
doc = new_part(app, TPL if os.path.isfile(TPL) else None)
comp = doc.ComponentDefinition
print("NEW DOC:", doc.FullFileName)

USER_PARAMS = [
    # required by DESIGN_SPEC section 2 item 18
    ("BaseL", D.BASE_L), ("BaseW", D.BASE_W), ("BaseT", D.BASE_T),
    ("BodyL", D.BODY_L), ("BodyW", D.BODY_W), ("BodyH", D.BODY_TOP - D.BODY_Z0),
    ("WallT", D.WALL_T), ("FloorT", D.FLOOR_T),
    ("FlangeL", D.FLANGE_L), ("FlangeW", D.FLANGE_W), ("FlangeT", D.FLANGE_T),
    ("BoltPitchX", 2.0 * D.COVER_BOLT_X), ("BoltPitchY", 2.0 * D.COVER_BOLT_Y),
    ("InAxisZ", D.IN_AXIS[2]), ("OutAxisZ", D.OUT_AXIS[2]),
    ("InSeatD", D.IN_SEAT_D), ("OutSeatD", D.OUT_SEAT_D),
    ("InSeatDepth", D.IN_SEAT_DEPTH), ("OutSeatDepth", D.OUT_SEAT_DEPTH),
    ("GrooveDepth", D.GROOVE_DEPTH),
    # additional parameters linked to features (from gb_dims)
    ("InBossD", D.IN_BOSS_D), ("OutBossD", D.OUT_BOSS_D),
    ("CornerPadD", D.CORNER_PAD_D), ("CornerPadDepth", D.CORNER_PAD_DEPTH),
    ("DrainPadD", D.DRAIN_PAD_D), ("DrainPadDepth", D.DRAIN_PAD_DEPTH), ("DrainAxisZ", D.DRAIN_AXIS_Z),
    ("DrainHoleD", D.DRAIN_HOLE_D), ("DrainHoleDepth", D.DRAIN_DRILL_DEPTH),
    ("RetTapD", D.IN_RET_SCREW_TAP_D), ("RetTapDepthIn", D.IN_RET_SCREW_TAP_DEPTH),
    ("RetTapDepthOut", D.OUT_RET_SCREW_TAP_DEPTH),
    ("CoverTapD", D.COVER_TAP_D), ("CoverTapDepth", D.COVER_TAP_DEPTH),
    ("BaseHoleD", D.BASE_HOLE_D), ("RibT", D.RIB_T),
    ("GrooveW", D.GROOVE_W), ("GrooveCX", D.GROOVE_CX), ("GrooveCY", D.GROOVE_CY), ("GrooveR", D.GROOVE_R),
]
for nm, val in USER_PARAMS:
    add_uparam(comp, nm, val)
print("UserParameters:", comp.Parameters.UserParameters.Count)

mat_lib, mat_req = apply_material(doc, "AlSi7Mg0.3-T6")
print("Material: library '%s' for spec '%s'" % (mat_lib, mat_req))
set_iprops(doc, D.PN["HOUSING"], "Gearbox Housing", material="AlSi7Mg0.3-T6", title="Gearbox Housing")
try:
    doc.PropertySets.Item("Design Tracking Properties").Item("Project").Value = "Project 01 - Right-Angle Gearbox"
except Exception as e:
    print("  Project iprop warn", str(e)[:80])

# work planes (offset along +normal of the origin plane)
WP_Z24 = offset_workplane(comp, "XY", D.FLOOR_Z, name="WP_CavityBottom_Z24")
WP_Z142 = offset_workplane(comp, "XY", D.FLANGE_Z0, name="WP_FlangeBottom_Z142")
WP_Z152 = offset_workplane(comp, "XY", D.BODY_TOP, name="WP_TopFace_Z152")
WP_Xp62 = offset_workplane(comp, "YZ", D.INNER_X, name="WP_CavityWall_Xp62")
WP_Xm62 = offset_workplane(comp, "YZ", -D.INNER_X, name="WP_CavityWall_Xm62")
WP_Yp52 = offset_workplane(comp, "XZ", D.INNER_Y, name="WP_CavityWall_Yp52")
WP_Ym52 = offset_workplane(comp, "XZ", -D.INNER_Y, name="WP_CavityWall_Ym52")
WP_Xp70 = offset_workplane(comp, "YZ", D.BODY_L / 2.0, name="WP_Face_Xp70")
WP_Xm70 = offset_workplane(comp, "YZ", -D.BODY_L / 2.0, name="WP_Face_Xm70")
WP_Yp60 = offset_workplane(comp, "XZ", D.BODY_W / 2.0, name="WP_Face_Yp60")
WP_Ym60 = offset_workplane(comp, "XZ", -D.BODY_W / 2.0, name="WP_Face_Ym60")
WP_Yp25 = offset_workplane(comp, "XZ", D.RIB_X_Y, name="WP_Rib_Xwall_Yp25")
WP_Ym25 = offset_workplane(comp, "XZ", -D.RIB_X_Y, name="WP_Rib_Xwall_Ym25")
print("Work planes created:", comp.WorkPlanes.Count)

# ============================================================================
# 1. BASE: XY rounded rect 200x180 R10 centred, extrude +12 (new body)
# ============================================================================
sk = add_sketch(comp, "XY", "SK_Base")
rr_loop(sk, 0, 0, D.BASE_L, D.BASE_W, D.BASE_CORNER_R)
ext(comp, sk, D.BASE_T, "new", "positive", "Base", "BaseT")
snap(comp, "01_Base", 430.970)

# ============================================================================
# 2. BODY BLOCK: XY rounded rect 140x120 R6, Z 0..142 join (sits on base, adds Z 12..142)
# ============================================================================
sk = add_sketch(comp, "XY", "SK_BodyBlock")
rr_loop(sk, 0, 0, D.BODY_L, D.BODY_W, D.BODY_CORNER_R)
ext(comp, sk, D.FLANGE_Z0, "join", "positive", "Body", "BaseT + BodyH - FlangeT")
snap(comp, "02_Body", 2179.983)

# ============================================================================
# 3. TOP FLANGE: XY @ Z=142, rounded rect 150x130 R8, +10 join (Z 142..152)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z142, "SK_TopFlange")
rr_loop(sk, 0, 0, D.FLANGE_L, D.FLANGE_W, D.FLANGE_CORNER_R)
ext(comp, sk, D.FLANGE_T, "join", "positive", "TopFlange", "FlangeT")
snap(comp, "03_TopFlange", 194.451)

# ============================================================================
# 4. CAVITY CUT: XY @ Z=24, rounded rect 124x104 R5, cut +118 (Z 24..142 only)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z24, "SK_Cavity")
rr_loop(sk, 0, 0, 2 * D.INNER_X, 2 * D.INNER_Y, D.INNER_CORNER_R)
ext(comp, sk, D.FLANGE_Z0 - D.FLOOR_Z, "cut", "positive", "Cavity", "BodyH - FlangeT - FloorT")
snap(comp, "04_Cavity", -1519.196)

# ============================================================================
# 5. TOP WINDOW CUT: XY @ Z=142, rounded rect 87x67 R5, cut +10 (Z 142..152)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z142, "SK_TopWindow")
rr_loop(sk, 0, 0, 2 * D.WINDOW_X, 2 * D.WINDOW_Y, D.WINDOW_R)
ext(comp, sk, D.FLANGE_T, "cut", "positive", "Window", "FlangeT")
snap(comp, "05_Window", -58.075)

# ============================================================================
# 6. CORNER PADS: XY @ Z=142, 4x circle D18 at (+-60,+-50), extrude -10 join (Z 132..142)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z142, "SK_CornerPads")
circles_mm(sk, D.COVER_BOLTS, D.CORNER_PAD_D)
ext(comp, sk, D.CORNER_PAD_DEPTH, "join", "negative", "CornerPads", "CornerPadDepth")
snap(comp, "06_CornerPads", 3.918)

# ============================================================================
# 7. INPUT BOSS PADS: on X=+62 / X=-62, circle D100 at (Y=0,Z=100), 12 mm into cavity
#    YZ sketch: x -> +Y, y -> +Z
# ============================================================================
for side, wpx, direction in (("Xp", WP_Xp62, "negative"), ("Xm", WP_Xm62, "positive")):
    sk = add_sketch_on_plane(comp, wpx, "SK_BossIn_" + side)
    circle_mm(app, sk, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_BOSS_D)
    ext(comp, sk, D.IN_SEAT_DEPTH - D.WALL_T, "join", direction, "Boss_In_" + side, "InSeatDepth - WallT")
snap(comp, "07_InputBossPads", 181.35)

# ============================================================================
# 8. OUTPUT BOSS PADS: on Y=+52 / Y=-52, circle D106 at (X=0,Z=68), 13 mm into cavity
#    XZ sketch: x -> -X (centre X=0 so symmetric), y -> +Z
# ============================================================================
for side, wpy, direction in (("Yp", WP_Yp52, "negative"), ("Ym", WP_Ym52, "positive")):
    sk = add_sketch_on_plane(comp, wpy, "SK_BossOut_" + side)
    circle_mm(app, sk, 0, D.OUT_AXIS[2], D.OUT_BOSS_D)
    ext(comp, sk, D.OUT_SEAT_DEPTH - D.WALL_T, "join", direction, "Boss_Out_" + side, "OutSeatDepth - WallT")
snap(comp, "08_OutputBossPads", 219.79)

# ============================================================================
# 9. DRAIN PAD: plane X=-62, circle D26 at (Y=0,Z=29.5), extrude +14 toward +X (to X=-48)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Xm62, "SK_DrainPad")
circle_mm(app, sk, D.DRAIN_Y, D.DRAIN_AXIS_Z, D.DRAIN_PAD_D)
ext(comp, sk, D.DRAIN_PAD_DEPTH, "join", "positive", "Boss_Drain", "DrainPadDepth")
snap(comp, "09_DrainPad", 5.657)

# ============================================================================
# 10. RIBS (8 gussets, 8 mm thick, triangles)
#   a) +-X walls at Y=+-25 (4 ribs): XZ-parallel planes; profile (X,Z) (70,12)-(94,12)-(70,54)
#      XZ sketch: sketch x = -X  ->  +X rib: (-70,12)-(-94,12)-(-70,54); -X rib: (70,12)-(94,12)-(70,54)
#      extrude symmetric 8 mm (total thickness 8: Y 21..29 / -29..-21)
# ============================================================================
for side, wpy in (("Yp25", WP_Yp25), ("Ym25", WP_Ym25)):
    sk = add_sketch_on_plane(comp, wpy, "SK_Ribs_Xwall_" + side)
    closed_loop(sk, [(-D.BODY_L / 2.0, D.BODY_Z0), (-D.BODY_L / 2.0, D.RIB_X_TOP), (-D.RIB_X_OUT, D.BODY_Z0)])
    closed_loop(sk, [(D.BODY_L / 2.0, D.BODY_Z0), (D.BODY_L / 2.0, D.RIB_X_TOP), (D.RIB_X_OUT, D.BODY_Z0)])
    ext(comp, sk, D.RIB_T, "join", "symmetric", "Ribs_Xwall_" + side, "RibT")
snap(comp, "10a_Ribs_Xwall", 16.128)

#   b) +-Y walls at X=+-62 (4 ribs): YZ-parallel planes; profile (Y,Z) (60,12)-(84,12)-(60,100)
#      YZ sketch: sketch x = +Y -> +Y rib: (60,12)-(84,12)-(60,100); -Y rib: (-60,12)-(-84,12)-(-60,100)
#      extrude symmetric 8 mm (X 58..66 / -66..-58)
# ============================================================================
for side, wpx in (("Xp62", WP_Xp62), ("Xm62", WP_Xm62)):
    sk = add_sketch_on_plane(comp, wpx, "SK_Ribs_Ywall_" + side)
    closed_loop(sk, [(D.BODY_W / 2.0, D.BODY_Z0), (D.BODY_W / 2.0, D.RIB_Y_TOP), (D.RIB_Y_OUT, D.BODY_Z0)])
    closed_loop(sk, [(-D.BODY_W / 2.0, D.BODY_Z0), (-D.BODY_W / 2.0, D.RIB_Y_TOP), (-D.RIB_Y_OUT, D.BODY_Z0)])
    ext(comp, sk, D.RIB_T, "join", "symmetric", "Ribs_Ywall_" + side, "RibT")
snap(comp, "10b_Ribs_Ywall", 33.792)

# ============================================================================
# 11. GASKET GROOVE CUT: XY @ Z=152, ring between rounded rects
#     outer 101.8x81.8 R7.9 / inner 94.2x74.2 R4.1 (centreline 98x78 R6, width 3.8)
#     cut 1.1 deep (down to Z=150.9)
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z152, "SK_GasketGroove")
rr_loop(sk, 0, 0, D.GROOVE_CX + D.GROOVE_W, D.GROOVE_CY + D.GROOVE_W, D.GROOVE_R + D.GROOVE_W / 2.0)
rr_loop(sk, 0, 0, D.GROOVE_CX - D.GROOVE_W, D.GROOVE_CY - D.GROOVE_W, D.GROOVE_R - D.GROOVE_W / 2.0)
ext(comp, sk, D.GROOVE_DEPTH, "cut", "negative", "Groove", "GrooveDepth")
snap(comp, "11_Groove", -1.428)

# ============================================================================
# 12. BEARING SEATS (4 cuts)
#     input: X=+-70 faces, D80 at (Y=0,Z=100), 20 deep (to X=+-50)
#     output: Y=+-60 faces, D85 at (X=0,Z=68), 21 deep (to Y=+-39)
# ============================================================================
for side, wpx, direction in (("Xp", WP_Xp70, "negative"), ("Xm", WP_Xm70, "positive")):
    sk = add_sketch_on_plane(comp, wpx, "SK_Seat_80_" + side)
    circle_mm(app, sk, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_SEAT_D)
    ext(comp, sk, D.IN_SEAT_DEPTH, "cut", direction, "Seat_80_" + side, "InSeatDepth")
    snap(comp, "12_Seat_80_" + side, -100.531)
for side, wpy, direction in (("Yp", WP_Yp60, "negative"), ("Ym", WP_Ym60, "positive")):
    sk = add_sketch_on_plane(comp, wpy, "SK_Seat_85_" + side)
    circle_mm(app, sk, 0, D.OUT_AXIS[2], D.OUT_SEAT_D)
    ext(comp, sk, D.OUT_SEAT_DEPTH, "cut", direction, "Seat_85_" + side, "OutSeatDepth")
    snap(comp, "12_Seat_85_" + side, -119.168)

# ============================================================================
# 13. RETAINER TAPPED HOLES (nominal major D5)
#     input: 4 per +-X face on R45 around (Y=0,Z=100), 45/135/225/315 deg, 10 deep from X=+-70
#     output: 4 per +-Y face on R47.5 around (X=0,Z=68), 45/135/225/315 deg, 12 deep from Y=+-60
# ============================================================================
in_taps = D.ret_positions(D.IN_RET_SCREW_R, D.IN_RET_SCREW_ANGLES, "X", D.IN_AXIS[1], D.IN_AXIS[2])
out_taps = D.ret_positions(D.OUT_RET_SCREW_R, D.OUT_RET_SCREW_ANGLES, "Y", D.OUT_AXIS[1], D.OUT_AXIS[2])
print("   input tap (Y,Z):", [(round(a, 4), round(b, 4)) for a, b in in_taps])
print("   output tap (X,Z):", [(round(a, 4), round(b, 4)) for a, b in out_taps])
for side, wpx, direction in (("Xp", WP_Xp70, "negative"), ("Xm", WP_Xm70, "positive")):
    sk = add_sketch_on_plane(comp, wpx, "SK_Taps_M5_In_" + side)
    circles_mm(sk, in_taps, D.IN_RET_SCREW_TAP_D)
    ext(comp, sk, D.IN_RET_SCREW_TAP_DEPTH, "cut", direction, "Taps_M5_In_" + side, "RetTapDepthIn")
    snap(comp, "13_Taps_M5_In_" + side, -0.785)
for side, wpy, direction in (("Yp", WP_Yp60, "negative"), ("Ym", WP_Ym60, "positive")):
    sk = add_sketch_on_plane(comp, wpy, "SK_Taps_M5_Out_" + side)
    circles_mm(sk, out_taps, D.OUT_RET_SCREW_TAP_D)
    ext(comp, sk, D.OUT_RET_SCREW_TAP_DEPTH, "cut", direction, "Taps_M5_Out_" + side, "RetTapDepthOut")
    snap(comp, "13_Taps_M5_Out_" + side, -0.943)

# ============================================================================
# 14. COVER TAPPED HOLES (nominal major D8): XY @ Z=152, 4x D8 at (+-60,+-50), cut 16 deep
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Z152, "SK_CoverTaps_M8")
circles_mm(sk, D.COVER_BOLTS, D.COVER_TAP_D)
ext(comp, sk, D.COVER_TAP_DEPTH, "cut", "negative", "Taps_M8_Cover", "CoverTapDepth")
snap(comp, "14_CoverTaps_M8", -3.217)

# ============================================================================
# 15. DRAIN HOLE (nominal major D12): X=-70 face, D12 at (Y=0,Z=29.5), cut +X 17 deep
# ============================================================================
sk = add_sketch_on_plane(comp, WP_Xm70, "SK_DrainHole_M12")
circle_mm(app, sk, D.DRAIN_Y, D.DRAIN_AXIS_Z, D.DRAIN_HOLE_D)
ext(comp, sk, D.DRAIN_DRILL_DEPTH, "cut", "positive", "Hole_Drain_M12", "DrainHoleDepth")
snap(comp, "15_DrainHole_M12", -1.923)

# ============================================================================
# 15b. BASE MOUNTING HOLES: 4x D13 through base at (+-85,+-75)
#      (gb_dims.BASE_HOLES / BASE_HOLE_D; required by drawing callout and preflight)
# ============================================================================
sk = add_sketch(comp, "XY", "SK_BaseHoles_D13")
circles_mm(sk, D.BASE_HOLES, D.BASE_HOLE_D)
ext(comp, sk, D.BASE_T, "cut", "positive", "Holes_Base_D13", "BaseT")
snap(comp, "15b_BaseHoles_D13", -6.371)

# ============================================================================
# 16. CHAMFERS 1 mm: seat mouths (D80 on X=+-70, D85 on Y=+-60), drain hole mouth,
#     optional top flange outer perimeter and base top perimeter
# ============================================================================
mouth_specs = [
    (D.BODY_L / 2.0, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_SEAT_D / 2.0),
    (-D.BODY_L / 2.0, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_SEAT_D / 2.0),
    (D.OUT_AXIS[1], D.BODY_W / 2.0, D.OUT_AXIS[2], D.OUT_SEAT_D / 2.0),
    (D.OUT_AXIS[1], -D.BODY_W / 2.0, D.OUT_AXIS[2], D.OUT_SEAT_D / 2.0),
    (-D.BODY_L / 2.0, D.DRAIN_Y, D.DRAIN_AXIS_Z, D.DRAIN_HOLE_D / 2.0),
]
mouth_edges = []
for (cx, cy, cz, r) in mouth_specs:
    es = circ_edges(comp, cx, cy, cz, r)
    print("   mouth edges at (%.1f,%.1f,%.1f) R%.1f: %d" % (cx, cy, cz, r, len(es)))
    mouth_edges += es
ch_ok = do_chamfer(comp, mouth_edges, D.CHAMFER_SEAT, "SeatMouths_Drain")
if not ch_ok:
    n_ok = 0
    for (cx, cy, cz, r) in mouth_specs:
        es = circ_edges(comp, cx, cy, cz, r)   # re-query: topology changes after each chamfer
        if es and do_chamfer(comp, es, D.CHAMFER_SEAT, "SeatMouth"):
            n_ok += 1
    print("   per-mouth chamfers OK:", n_ok, "of", len(mouth_specs))
    if n_ok < len(mouth_specs):
        notes.append("seat/drain mouth chamfer: %d of %d mouths chamfered" % (n_ok, len(mouth_specs)))
snap(comp, "16a_Chamfer_Mouths", -0.541)


def perimeter_edges(comp, z, hx, hy, rc, r_corner):
    out = []
    for e in body_edges_list(comp):
        le = line_ends(e)
        if le:
            xa, ya, za, xb, yb, zb = le
            if abs(za - z) < 0.05 and abs(zb - z) < 0.05:
                on_x = (abs(abs(xa) - hx) < 0.05 and abs(abs(xb) - hx) < 0.05 and abs(xa - xb) < 0.05
                        and abs(ya) <= hy - rc + 0.05 and abs(yb) <= hy - rc + 0.05)
                on_y = (abs(abs(ya) - hy) < 0.05 and abs(abs(yb) - hy) < 0.05 and abs(ya - yb) < 0.05
                        and abs(xa) <= hx - rc + 0.05 and abs(xb) <= hx - rc + 0.05)
                if on_x or on_y:
                    out.append(e)
            continue
        try:
            g = e.Geometry
            c = g.Center
            if (abs(c.Z * 10 - z) < 0.05 and abs(g.Radius * 10 - r_corner) < 0.05
                    and abs(abs(c.X * 10) - (hx - rc)) < 0.05 and abs(abs(c.Y * 10) - (hy - rc)) < 0.05):
                out.append(e)
        except Exception:
            pass
    return out


fper = perimeter_edges(comp, D.BODY_TOP, D.FLANGE_L / 2.0, D.FLANGE_W / 2.0, D.FLANGE_CORNER_R, D.FLANGE_CORNER_R)
print("   flange perimeter edges:", len(fper))
if do_chamfer(comp, fper, D.CHAMFER_EDGE, "FlangePerimeter"):
    snap(comp, "16b_Chamfer_FlangePerim", -0.273)
else:
    notes.append("optional top flange outer perimeter chamfer skipped")
    snap(comp, "16b_Chamfer_FlangePerim_SKIPPED", 0.0)

bper = perimeter_edges(comp, D.BASE_T, D.BASE_L / 2.0, D.BASE_W / 2.0, D.BASE_CORNER_R, D.BASE_CORNER_R)
print("   base top perimeter edges:", len(bper))
if do_chamfer(comp, bper, D.CHAMFER_EDGE, "BaseTopPerimeter"):
    snap(comp, "16c_Chamfer_BasePerim", -0.371)
else:
    notes.append("optional base top perimeter chamfer skipped")
    snap(comp, "16c_Chamfer_BasePerim_SKIPPED", 0.0)

# ============================================================================
# 17. FILLETS (best effort, after all cuts)
#   a) base-body junction at Z=12 (edges around body footprint on base top) R2.0
#   b) boss pad root edges on planes X=+-62 (D100) and Y=+-52 (D106) R3.0
# ============================================================================
r2_edges = []
for e in body_edges_list(comp):
    le = line_ends(e)
    if le:
        xa, ya, za, xb, yb, zb = le
        if abs(za - D.BODY_Z0) < 0.05 and abs(zb - D.BODY_Z0) < 0.05:
            if (abs(abs(xa) - D.BODY_L / 2.0) < 0.05 and abs(abs(xb) - D.BODY_L / 2.0) < 0.05
                    and abs(xa - xb) < 0.05
                    and abs(ya) <= D.BODY_W / 2.0 - D.BODY_CORNER_R + 0.05
                    and abs(yb) <= D.BODY_W / 2.0 - D.BODY_CORNER_R + 0.05):
                r2_edges.append(e)
            elif (abs(abs(ya) - D.BODY_W / 2.0) < 0.05 and abs(abs(yb) - D.BODY_W / 2.0) < 0.05
                    and abs(ya - yb) < 0.05
                    and abs(xa) <= D.BODY_L / 2.0 - D.BODY_CORNER_R + 0.05
                    and abs(xb) <= D.BODY_L / 2.0 - D.BODY_CORNER_R + 0.05):
                r2_edges.append(e)
        continue
    try:
        g = e.Geometry
        c = g.Center
        if (abs(c.Z * 10 - D.BODY_Z0) < 0.05 and abs(g.Radius * 10 - D.BODY_CORNER_R) < 0.05
                and abs(abs(c.X * 10) - (D.BODY_L / 2.0 - D.BODY_CORNER_R)) < 0.05
                and abs(abs(c.Y * 10) - (D.BODY_W / 2.0 - D.BODY_CORNER_R)) < 0.05):
            r2_edges.append(e)
    except Exception:
        pass
print("   R2 base-body candidate edges:", len(r2_edges))
r2_ok = do_fillet(comp, r2_edges, D.FILLET_BASE_BODY, "BaseBody_R2")
if not r2_ok:
    # try the straight side edges only (4 edges on +-X faces and 4 on +-Y faces, split by ribs)
    n_ok = 0
    for e in r2_edges:
        try:
            le = line_ends(e)
            if not le:
                continue
            cur = body_edges_list(comp)
            match = None
            for ce in cur:
                le2 = line_ends(ce)
                if le2 and all(abs(le2[k] - le[k]) < 0.05 for k in range(6)):
                    match = ce
                    break
            if match is not None and do_fillet(comp, [match], D.FILLET_BASE_BODY, "BaseBody_R2_e"):
                n_ok += 1
        except Exception as e3:
            print("    r2 edge warn", str(e3)[:90])
    print("   base-body per-edge R2 fillets OK:", n_ok, "of", len(r2_edges))
    if n_ok == 0:
        notes.append("cast fillets simplified: base-body junction fillet R2 skipped (failed/not stable)")
    else:
        notes.append("base-body junction fillet R2 applied per-edge on %d of %d candidate edges" % (n_ok, len(r2_edges)))
snap(comp, "17a_Fillet_BaseBody_R2")

root_specs = [
    (D.INNER_X, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_BOSS_D / 2.0),
    (-D.INNER_X, D.IN_AXIS[1], D.IN_AXIS[2], D.IN_BOSS_D / 2.0),
    (D.OUT_AXIS[1], D.INNER_Y, D.OUT_AXIS[2], D.OUT_BOSS_D / 2.0),
    (D.OUT_AXIS[1], -D.INNER_Y, D.OUT_AXIS[2], D.OUT_BOSS_D / 2.0),
]
r3_edges = []
for (cx, cy, cz, r) in root_specs:
    es = circ_edges(comp, cx, cy, cz, r)
    print("   root edges at (%.1f,%.1f,%.1f) R%.1f: %d" % (cx, cy, cz, r, len(es)))
    r3_edges += es
r3_ok = do_fillet(comp, r3_edges, D.FILLET_BOSS_ROOT, "BossRoots_R3")
if not r3_ok:
    n_ok = 0
    for (cx, cy, cz, r) in root_specs:
        es = circ_edges(comp, cx, cy, cz, r)   # re-query each time
        if es and do_fillet(comp, es, D.FILLET_BOSS_ROOT, "BossRoot_R3_e"):
            n_ok += 1
    print("   boss root per-spec R3 fillets OK:", n_ok, "of", len(root_specs))
    if n_ok == 0:
        notes.append("cast fillets simplified: boss pad root fillet R3 skipped (failed/not stable)")
    else:
        notes.append("cast fillets simplified: boss pad root fillet R3 applied on %d of %d roots "
                     "(input boss roots are split arcs at the cavity roof and were left unfilleted)" % (n_ok, len(root_specs)))
snap(comp, "17b_Fillet_BossRoots_R3")

# ============================================================================
# SAVE + READ-BACK VERIFICATION
# ============================================================================
for i in range(1, comp.WorkPlanes.Count + 1):
    try:
        comp.WorkPlanes.Item(i).Visible = False
    except Exception:
        pass
for i in range(1, comp.Sketches.Count + 1):
    try:
        comp.Sketches.Item(i).Visible = False
    except Exception:
        pass
try:
    doc.Update()
except Exception as e:
    print("doc.Update warn:", str(e)[:100])

bad_feats = []
for i in range(1, comp.Features.Count + 1):
    f = comp.Features.Item(i)
    try:
        if int(f.HealthStatus) != 11778:
            bad_feats.append((str(f.Name), int(f.HealthStatus)))
    except Exception:
        pass
print("features before save:", comp.Features.Count, "non-healthy:", bad_feats)
snap(comp, "99_FINAL_before_save")
save_part(doc, PART_PATH)
print("file size bytes:", os.path.getsize(PART_PATH))
time.sleep(0.3)
try:
    doc.Close(True)
except Exception as e:
    print("close warn", str(e)[:100])

doc2 = open_doc(app, PART_PATH, False)
comp2 = doc2.ComponentDefinition
bb2 = pbox(comp2)
vol2 = round(comp2.MassProperties.Volume, 3)
mass2 = round(comp2.MassProperties.Mass, 4)
bodies2 = comp2.SurfaceBodies.Count
mat2 = ""
try:
    mat2 = comp2.Material.Name
except Exception:
    pass
cylf = {}
try:
    faces = comp2.SurfaceBodies.Item(1).Faces
    for i in range(1, faces.Count + 1):
        fc = faces.Item(i)
        try:
            if fc.SurfaceType == 5891:
                r = round(fc.Geometry.Radius * 10.0, 2)
                cylf[str(r)] = cylf.get(str(r), 0) + 1
        except Exception:
            pass
except Exception as e:
    print("face scan warn", str(e)[:100])
uprops = {}
for i in range(1, comp2.Parameters.UserParameters.Count + 1):
    p = comp2.Parameters.UserParameters.Item(i)
    try:
        uprops[p.Name] = str(p.Expression)
    except Exception:
        pass
feats2 = []
bad2 = []
for i in range(1, comp2.Features.Count + 1):
    f = comp2.Features.Item(i)
    try:
        feats2.append(str(f.Name))
        if int(f.HealthStatus) != 11778:
            bad2.append((str(f.Name), int(f.HealthStatus)))
    except Exception:
        feats2.append("?")
iprops = {}
try:
    dtp = doc2.PropertySets.Item("Design Tracking Properties")
    for k in ("Part Number", "Description", "Material", "Designer", "Revision", "Project"):
        try:
            iprops[k] = str(dtp.Item(k).Value)
        except Exception:
            iprops[k] = ""
    iprops["Title"] = str(doc2.PropertySets.Item("Inventor Summary Information").Item("Title").Value)
except Exception as e:
    print("iprops read warn", str(e)[:100])

checks = []


def add_check(name, expected, measured, unit, ok):
    checks.append({"name": name, "expected": expected, "measured": measured, "unit": unit,
                   "status": "PASS" if ok else "FAIL"})


exp_min = [-(D.BASE_L / 2.0), -(D.BASE_W / 2.0), 0.0]
exp_max = [D.BASE_L / 2.0, D.BASE_W / 2.0, D.BODY_TOP]
add_check("file_exists_nonempty", ">0 bytes", os.path.getsize(PART_PATH) if os.path.isfile(PART_PATH) else 0, "bytes",
          os.path.isfile(PART_PATH) and os.path.getsize(PART_PATH) > 1024)
add_check("body_count", 1, bodies2, "count", bodies2 == 1)
add_check("bbox_min_mm", exp_min, bb2["min"], "mm", all(abs(bb2["min"][i] - exp_min[i]) <= 0.3 for i in range(3)))
add_check("bbox_max_mm", exp_max, bb2["max"], "mm", all(abs(bb2["max"][i] - exp_max[i]) <= 0.3 for i in range(3)))
add_check("overall_length_X", D.BASE_L, round(bb2["max"][0] - bb2["min"][0], 3), "mm",
          abs((bb2["max"][0] - bb2["min"][0]) - D.BASE_L) <= 0.3)
add_check("overall_width_Y", D.BASE_W, round(bb2["max"][1] - bb2["min"][1], 3), "mm",
          abs((bb2["max"][1] - bb2["min"][1]) - D.BASE_W) <= 0.3)
add_check("overall_height_Z", D.BODY_TOP, round(bb2["max"][2] - bb2["min"][2], 3), "mm",
          abs((bb2["max"][2] - bb2["min"][2]) - D.BODY_TOP) <= 0.3)
add_check("volume_cm3", "1210..1265 (analytic 1262 before radii)", vol2, "cm3", 1210.0 <= vol2 <= 1265.0)
add_check("mass_kg", "~3.3 (3.15..3.45)", mass2, "kg", 3.15 <= mass2 <= 3.45)
add_check("material_library", "Aluminum 6061", mat2, "-", "Aluminum 6061" in mat2)
add_check("ipart_number", D.PN["HOUSING"], iprops.get("Part Number", ""), "-", iprops.get("Part Number", "") == D.PN["HOUSING"])
req_params = ["BaseL", "BaseW", "BaseT", "BodyL", "BodyW", "BodyH", "WallT", "FloorT", "FlangeL", "FlangeW",
              "FlangeT", "BoltPitchX", "BoltPitchY", "InAxisZ", "OutAxisZ", "InSeatD", "OutSeatD",
              "InSeatDepth", "OutSeatDepth", "GrooveDepth"]
missing_p = [p for p in req_params if p not in uprops]
add_check("user_parameters_required", req_params, "missing: %s" % missing_p, "-", len(missing_p) == 0)
req_feats = ["Base", "Body", "TopFlange", "Cavity", "Window", "CornerPads", "Boss_In_Xp", "Boss_In_Xm",
             "Boss_Out_Yp", "Boss_Out_Ym", "Boss_Drain", "Ribs_Xwall_Yp25", "Ribs_Xwall_Ym25",
             "Ribs_Ywall_Xp62", "Ribs_Ywall_Xm62", "Groove", "Seat_80_Xp", "Seat_80_Xm", "Seat_85_Yp",
             "Seat_85_Ym", "Taps_M5_In_Xp", "Taps_M5_In_Xm", "Taps_M5_Out_Yp", "Taps_M5_Out_Ym",
             "Taps_M8_Cover", "Hole_Drain_M12", "Holes_Base_D13"]
missing_f = [f for f in req_feats if f not in feats2]
add_check("key_features_present", req_feats, "missing: %s" % missing_f, "-", len(missing_f) == 0)

# cylindrical faces by radius (mm): 40=seat80, 42.5=seat85, 50=input boss, 53=output boss,
# 9=corner pads, 13=drain pad, 2.5=M5 taps, 4=M8 taps, 6=body corners (4)+drain hole (1), 6.5=base holes
key_cyl = {"40.0": 2, "42.5": 2, "50.0": 2, "53.0": 2, "9.0": 4, "13.0": 1, "2.5": 16, "4.0": 4, "6.0": 5, "6.5": 4}
cyl_meas = {k: cylf.get(k, 0) for k in key_cyl}
cyl_ok = all(cyl_meas[k] >= key_cyl[k] for k in key_cyl)
add_check("key_cylindrical_faces", key_cyl, cyl_meas, "face count by radius mm", cyl_ok)
stage_bad = [s["stage"] for s in stage_log if s.get("delta_ok") is False]
add_check("stage_volume_deltas", "all stages within tolerance", "failed: %s" % stage_bad, "-", len(stage_bad) == 0)
add_check("features_healthy", "no failed features", "unhealthy: %s" % bad2, "-", len(bad2) == 0)

print("---- READ-BACK CHECKS ----")
for c in checks:
    print("[%s] %-28s expected=%s measured=%s" % (c["status"], c["name"], c["expected"], c["measured"]))
print("cyl face radius histogram:", cylf)
print("notes:", notes)

info_json = {
    "part_no": D.PN["HOUSING"],
    "part_file": PART_PATH,
    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "bodies": bodies2,
    "bbox_mm": bb2,
    "volume_cm3": vol2,
    "mass_kg": mass2,
    "material": mat2,
    "material_spec": "AlSi7Mg0.3-T6",
    "feature_count": len(feats2),
    "features": feats2,
    "sketch_count": comp2.Sketches.Count,
    "workplane_count": comp2.WorkPlanes.Count,
    "user_parameters": uprops,
    "iprops": iprops,
    "cylindrical_faces_radius_hist_mm": cylf,
    "checks": checks,
    "stages": stage_log,
    "notes": notes,
    "file_size_bytes": os.path.getsize(PART_PATH),
}
with open(INFO_PATH, "w", encoding="utf-8") as f:
    json.dump(info_json, f, indent=2, ensure_ascii=False)
print("WROTE", INFO_PATH)
try:
    doc2.Close(True)
except Exception as e:
    print("close2 warn", str(e)[:100])
print("BUILD_HOUSING DONE")
