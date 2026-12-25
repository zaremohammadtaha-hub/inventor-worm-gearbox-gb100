# -*- coding: utf-8 -*-
r"""
draw_worm_wheel.py - Project 01 Right-Angle Gearbox: manufacturing drawing for 08_Worm_Wheel.ipt (GB-113).
A3 ISO, first-angle, English, mm, orthographic scale 2:1, shaded iso 1.4:1.
Outputs: 04_Drawings/08_Worm_Wheel_Drawing.{idw,pdf,png,dims.json}
Parallel-agent safe: explicit doc/sheet handles only, iso camera already saved in the part doc.
"""
import sys, os, json, traceback, time
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import inv_fast_draw as fd; fd.bind(app)
import inv_drawing_kit as kit
import pymupdf
from xml.sax.saxutils import escape as _esc

KH = C.kHorizontalDimensionType
KV = C.kVerticalDimensionType
KA = C.kAlignedDimensionType
NAME = "08_Worm_Wheel_Drawing"
IPT = os.path.join(MODELS, "08_Worm_Wheel.ipt")


def P(*a, **k):
    print(*a, flush=True)


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40], flush=True)


def find_arc(v, cx, cy, r, tolpos=0.03, tolrad=0.02):
    for rr, x, y, c in kit.arcs_of(v):
        if abs(x - cx) < tolpos and abs(y - cy) < tolpos and abs(rr - r) < tolrad:
            return c
    raise LookupError("arc c=(%.3f,%.3f) r=%.3f rc=%s" % (
        cx, cy, r, [(round(a, 3), round(b, 3), round(cc, 3)) for cc, a, b, _ in kit.arcs_of(v)]))


def opp_pair(v, cx, cy, scale, r_mm, target_ang, tol_mm=0.03):
    """Find two opposite visible outline vertices (lines' endpoints) at radius r_mm from view centre,
    choosing the pair whose direction is nearest to target_ang (deg). Returns dict with curves/points."""
    ends = []
    for c in kit.lines_of(v):
        sp, ep = c.StartPoint, c.EndPoint
        if sp is None or ep is None:
            continue
        L = math.hypot(ep.X - sp.X, ep.Y - sp.Y)
        for pt in (sp, ep):
            x = (pt.X - cx) / scale * 10.0
            y = (pt.Y - cy) / scale * 10.0
            if abs(math.hypot(x, y) - r_mm) < tol_mm:
                ends.append((x, y, c, pt, L))
    best = None
    for (x, y, c, pt, L) in ends:
        ang = math.degrees(math.atan2(y, x)) % 360.0
        da = abs(((ang - target_ang + 180.0) % 360.0) - 180.0)
        for (x2, y2, c2, pt2, L2) in ends:
            if abs(x2 + x) < 0.03 and abs(y2 + y) < 0.03:
                score = da - 0.01 * min(L, L2)
                if best is None or score < best[0]:
                    best = (score, c, (pt.X, pt.Y), c2, (pt2.X, pt2.Y), ang, x, y, x2, y2)
    if best is None:
        raise LookupError("no opposite pair r=%.3f ang=%.2f (ends=%d)" % (r_mm, target_ang, len(ends)))
    return {"score": best[0], "c1": best[1], "p1": best[2], "c2": best[3], "p2": best[4],
            "ang": best[5], "P": (best[6], best[7]), "Q": (best[8], best[9])}


def add_centre_lines(view, half_mm, vertical=True, horizontal=True, v_gap=None):
    """Dash-dot centre lines in view-sketch space (unscaled cm; sheet offset = local * view scale).
    v_gap = (y_lo, y_hi) in unscaled cm leaves the vertical centreline open (e.g. at the keyway dim text)."""
    try:
        sk = view.Sketches.Add()
        sk.Edit()
        h = half_mm / 10.0
        if horizontal:
            l_h = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(-h, 0.0), tg.CreatePoint2d(h, 0.0))
            l_h.LineType = C.kLongDashDottedLineType
        if vertical:
            if v_gap is None:
                segs = [(-h, h)]
            else:
                segs = [(-h, v_gap[0]), (v_gap[1], h)]
            for (ya, yb) in segs:
                l_v = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(0.0, ya), tg.CreatePoint2d(0.0, yb))
                l_v.LineType = C.kLongDashDottedLineType
        sk.ExitEdit()
        time.sleep(0.4)
    except Exception as e:
        print("  centreline warn", str(e)[:100], flush=True)


def build():
    fd.reset_manifest("GB-113_Worm_Wheel_A3", NAME)
    doc = open_doc(app, IPT, True)
    comp = doc.ComponentDefinition
    P("  part mass=%.4f vol=%.4f" % (comp.MassProperties.Mass, comp.MassProperties.Volume))
    d, s = fd.new_sheet("WORM WHEEL - GB-113", "GB-113",
                        "Worm Wheel z2=20 m=2 LH, bore D26 H7 keyed 8 JS9 x 3.3, hub D34 x 20 - CuSn12-C bronze",
                        rev="C", author="Taha Zare")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Engineer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Worm Wheel; GB-113; CuSn12; DIN 3975; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "WORM WHEEL  (GB-113)", 0.46)
    gn(s, 2.2, 27.45, "MATERIAL: CuSn12-C (CuSn12) TIN BRONZE  |  z2=20, m=2, LH  |  ISO 2768-mK  |  ISO 8015  |  "
                      "FIRST ANGLE PROJECTION  |  UNITS: mm  |  ORTHOGRAPHIC SCALE 2:1  |  ISOMETRIC 1.4:1", 0.215)

    # ------------------------------------------------------------------ views
    SC = 2.0
    cxF, cyF = 10.2, 18.0
    VF = fd.add_view(s, doc, cxF, cyF, SC, C.kDefaultViewOrientation, fd.HLR0, settle=1.2)
    P("  VF done")
    cxS, cyS = 20.7, 18.0
    VS = fd.add_view(s, doc, cxS, cyS, SC, C.kLeftViewOrientation, fd.HLR0, settle=1.2)
    P("  VS done")
    ISO_S = 1.4
    iso = fd.add_iso(s, doc, 33.3, 22.25, ISO_S, style=fd.SH, set_camera=False)
    P("  views: FRONT %.3fx%.3f @(%.2f,%.2f)  SIDE %.3fx%.3f @(%.2f,%.2f)  ISO %.3fx%.3f @(%.2f,%.2f)" % (
        VF.Width, VF.Height, VF.Position.X, VF.Position.Y, VS.Width, VS.Height, VS.Position.X, VS.Position.Y,
        iso.Width, iso.Height, iso.Position.X, iso.Position.Y))

    # centre lines (front view both axes; side view axis only)
    add_centre_lines(VF, 23.0, vertical=True, horizontal=True, v_gap=(-1.72, -1.25))
    add_centre_lines(VS, 12.0, vertical=False, horizontal=True)

    # ------------------------------------------------------------------ curves (front view)
    c_hub = fd.circle(VF, cxF, cyF, r=3.4)                      # hub dia 34 circle
    a_bore = find_arc(VF, cxF, cyF, 2.6)                        # bore dia 26 arc (interrupted by keyway)
    a_cham = find_arc(VF, cxF, cyF, 2.76)                       # bore chamfer dia 27.6 at face
    vl_kl = fd.vline(VF, cxF - 0.8, y=cyF - 2.95, tol=0.03)     # keyway side (8 wide -> +-4 mm -> +-0.8 cm at 2:1)
    vl_kr = fd.vline(VF, cxF + 0.8, y=cyF - 2.95, tol=0.03)
    hl_kt = fd.hline(VF, cyF - 3.26, x=cxF, tol=0.03)           # keyway top/bottom line at y = -16.3 mm
    P("  front curves: bore arc mid=(%.4f,%.4f), chamfer arc mid=(%.4f,%.4f)" % (
        a_bore.MidPoint.X, a_bore.MidPoint.Y, a_cham.MidPoint.X, a_cham.MidPoint.Y))
    P("  keyway lines: vL x=%.4f  vR x=%.4f  hTop y=%.4f" % (
        vl_kl.StartPoint.X, vl_kr.StartPoint.X, hl_kt.StartPoint.Y))

    # ------------------------------------------------------------------ dims: front view
    fd.dim_dia(s, "WW_Bore_Dia_26", (cxF + 0.56, cyF + 1.55), a_bore, expect=26.0,
               note="bore dia 26 H7 through (arc; keyway interrupts bottom)")
    fd.dim_dia(s, "WW_Hub_Dia_34", (cxF - 5.05, cyF - 2.36), c_hub, expect=34.0,
               note="hub dia 34 x 20 flush with faces")
    fd.dim_lin(s, "WW_Keyway_Width_8", (cxF, cyF - 2.95), fd.gi(s, vl_kl), fd.gi(s, vl_kr), KH, expect=8.0,
               note="keyway width 8 JS9 (DIN 6885), on local -Y side")
    i_bore_top = fd.gi(s, a_bore, C.kMidPointIntent)
    i_cham_top = fd.gi(s, a_cham, C.kMidPointIntent)
    fd.dim_lin(s, "WW_Keyway_29.3", (cxF + 5.45, cyF - 0.33), i_bore_top, fd.gi(s, hl_kt), KV, expect=29.3,
               override="29.3", note="bore bottom to keyway top = 26 + 3.3 (hub keyway depth 3.3)")
    fd.dim_lin(s, "WW_BoreChamfer_0.8", (cxF + 5.45, cyF + 3.35), i_bore_top, i_cham_top, KV, expect=0.8,
               override="0.8 x 45\u00b0", note="bore end chamfer 0.8 (arcs dia 26 / dia 27.6 at faces)")

    # tip dia 42.4 (ref): opposite tip vertices of the tooth ring outline
    try:
        b = opp_pair(VF, cxF, cyF, SC, 21.2, 60.22)
        P("  TIP pair: ang=%.2f P(%.2f,%.2f) Q(%.2f,%.2f)" % (b["ang"], b["P"][0], b["P"][1], b["Q"][0], b["Q"][1]))
        i1 = fd.endpoint(s, b["c1"], b["p1"])
        i2 = fd.endpoint(s, b["c2"], b["p2"])
        ux, uy = math.cos(math.radians(b["ang"])), math.sin(math.radians(b["ang"]))
        fd.dim_lin(s, "WW_TipDia_42.4_ref", (cxF + 5.55 * ux, cyF + 5.55 * uy), i1, i2, KA, expect=42.4,
                   override="\u00d842.4 (ref)", note="reference: across opposite tip vertices (r=21.2, nominal da2=42.4)")
    except Exception:
        traceback.print_exc()

    # root dia 35.3 (ref): opposite root vertices of the tooth ring outline
    try:
        b = opp_pair(VF, cxF, cyF, SC, 17.65, 126.64)
        P("  ROOT pair: ang=%.2f P(%.2f,%.2f) Q(%.2f,%.2f)" % (b["ang"], b["P"][0], b["P"][1], b["Q"][0], b["Q"][1]))
        i1 = fd.endpoint(s, b["c1"], b["p1"])
        i2 = fd.endpoint(s, b["c2"], b["p2"])
        ux, uy = math.cos(math.radians(b["ang"])), math.sin(math.radians(b["ang"]))
        fd.dim_lin(s, "WW_RootDia_35.3_ref", (cxF + 5.75 * ux, cyF + 5.75 * uy), i1, i2, KA, expect=35.3,
                   override="\u00d835.3 (ref)", note="reference: across opposite root vertices (r=17.65, nominal df2=35.3)")
    except Exception:
        traceback.print_exc()

    # ------------------------------------------------------------------ dims: side view (width 20)
    try:
        pcL = fd.pseudo(VS, cxS - 2.0, cyS)
        pcR = fd.pseudo(VS, cxS + 2.0, cyS)
        fd.dim_lin(s, "WW_Width_20", (cxS, cyS - 5.25), fd.gi(s, pcL, C.kCenterPointIntent),
                   fd.gi(s, pcR, C.kCenterPointIntent), KH, expect=20.0,
                   note="width 20 = hub width; toothed ring 18 (z -9..+9)")
    except Exception:
        traceback.print_exc()

    # ------------------------------------------------------------------ labels
    gn(s, 5.75, 12.1, "FRONT VIEW (ALONG AXIS Z)  \u2014  SCALE 2:1", 0.24)
    gn(s, 18.35, 12.1, "SIDE ELEVATION  \u2014  SCALE 2:1", 0.24)
    gn(s, 28.75, 26.35, "ISOMETRIC VIEW  \u2014  SCALE 1.4 : 1 (SHADED)", 0.24)

    # ------------------------------------------------------------------ tooth data + notes (right column)
    notes = [
        "TOOTH DATA  (WORM WHEEL GB-113):",
        "\u2022 TRANSVERSE MODULE m = 2 mm;  TEETH z2 = 20;  PROFILE SHIFT x = 0;  PRESSURE ANGLE \u03b1 = 20\u00b0.",
        "\u2022 PITCH DIA d2 = 40 mm;  TIP DIA da2 = 42.4 mm (NOMINAL, r 21.2);  ROOT DIA df2 = 35.3 mm (NOMINAL, r 17.65).",
        "\u2022 FACE WIDTH b = 20 mm (HUB 20, TOOTHED RING 18);  HAND LH;  HELIX TWIST \u2248 8.6\u00b0 ACROSS FACE.",
        "\u2022 MATING WORM GB-105A: z1 = 2, m = 2, q = 12, d1 = 24 mm, LH;  CENTRE DISTANCE a = 68 mm;  RATIO i = 10 : 1.",
        "",
        "NOTES:",
        "1. MATERIAL: CuSn12-C (CuSn12) TIN BRONZE.  CAD MASS 0.112 kg (VOLUME 12.714 cm\u00b3).  QUANTITY: 1 OFF.",
        "2. BORE \u00d826 H7 THROUGH, Ra 1.6.  KEYWAY 8 JS9, DEPTH 3.3 (29.3 OVER BORE + KEYWAY), Ra 3.2, ON -Y SIDE, THROUGH.",
        "3. CHAMFERS: BORE EDGES 0.8 x 45\u00b0 (MODELLED, \u00d827.6 AT FACES); HUB OUTER EDGES 1 x 45\u00b0 (REQUIREMENT, NOT",
        "   MODELLED IN CAD \u2014 HUB SHOWN SQUARE).  DEBURR TEETH AFTER CUTTING; BREAK SHARP EDGES.",
        "4. GENERAL TOLERANCES ISO 2768-mK; ISO 8015.  ALL DIMENSIONS IN mm.  DO NOT SCALE DRAWING.",
        "5. TOOTH FLANK GEOMETRY IS CONJUGATE (TCA ENVELOPE OF THE ZA WORM, LOFT 11 SECTIONS, 20 TEETH, 0.285 mm/FLANK",
        "   BACKLASH THINNING, SHARP ROOT) \u2014 SEE 06_Analysis TCA REPORT.  TIP / ROOT DIAS (ref) ACROSS OPPOSITE VERTICES.",
    ]
    yy = 18.05
    for i, t in enumerate(notes):
        if not t:
            yy -= 0.34
            continue
        gn(s, 24.4, yy, t, 0.20 if i in (0, 6) else 0.18)
        yy -= 0.455 if i not in (13, 14) else 0.42

    # ------------------------------------------------------------------ export
    files = fd.export_sheet(d, DRAW, NAME)
    ok = fd.manifest_ok()
    pd = pymupdf.open(files["pdf"])
    n_pages = pd.page_count
    pg = pd[0].rect
    pd.close()
    print("  DIMS:", len(fd._MANIFEST["dims"]), "ALL_OK:", ok, "PDF pages:", n_pages,
          "size: %.1f x %.1f mm" % (pg.width * 25.4 / 72.0, pg.height * 25.4 / 72.0), flush=True)
    summary = {
        "sheet": NAME, "part_no": "GB-113", "model": IPT,
        "files": files, "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok,
        "pdf_pages": n_pages, "pdf_size_mm": [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)],
        "iso_size_cm": [round(iso.Width, 2), round(iso.Height, 2)],
        "dims": fd._MANIFEST["dims"],
    }
    with open(os.path.join(WORK, "wk_summary_wheel.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80], flush=True)
    return summary


try:
    r = build()
    print("DRAW WORM WHEEL DONE", r["dims_count"], r["dims_ok"], flush=True)
except Exception:
    traceback.print_exc()
    print("DRAW WORM WHEEL FAILED", flush=True)
