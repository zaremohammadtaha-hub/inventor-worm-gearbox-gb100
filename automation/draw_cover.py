# -*- coding: utf-8 -*-
r"""
draw_cover.py - Project 01 Right-Angle Gearbox: manufacturing drawing for 02_Top_Cover.ipt (GB-102).
A3 ISO, first-angle, English, mm.  Outputs: 04_Drawings/02_Top_Cover_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\gearbox\scripts\draw_cover.py"
Parallel-agent safe: explicit doc/sheet handles only, iso camera already saved in the part doc.
"""
import sys, os, json, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import inv_fast_draw as fd; fd.bind(app)
import inv_drawing_kit as kit
import pymupdf
from xml.sax.saxutils import escape as _esc

KH = C.kHorizontalDimensionType
KV = C.kVerticalDimensionType
NAME = "02_Top_Cover_Drawing"
IPT = os.path.join(MODELS, "02_Top_Cover.ipt")


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


def build():
    fd.reset_manifest("GB-102_Top_Cover_A3", NAME)
    doc = open_doc(app, IPT, True)
    d, s = fd.new_sheet("TOP COVER - GB-102", "GB-102",
                        "Top Cover - AlSi7Mg0.3-T6 - 150x130x10, 4x dia9 on 120x100, breather M10x1.5 at (34,0)")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Top Cover; GB-102; ISO; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "TOP COVER  (GB-102)", 0.46)
    gn(s, 2.2, 27.45, "MATERIAL: AlSi7Mg0.3-T6 CAST ALUMINIUM ALLOY, T6  |  ISO 2768-mK  |  ISO 8015  |  "
                      "FIRST ANGLE PROJECTION  |  UNITS: mm  |  ORTHOGRAPHIC SCALE 1:1", 0.22)

    # ------------------------------------------------------------------ views
    cxT, cyT = 12.2, 17.4
    VT = fd.add_view(s, doc, cxT, cyT, 1.0, C.kDefaultViewOrientation, fd.HLR0, settle=0.9)
    cxF, cyF = 12.2, 7.6
    VF = fd.add_view(s, doc, cxF, cyF, 1.0, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    ISO_S = 0.8
    iso = fd.add_iso(s, doc, 33.2, 19.7, ISO_S, style=fd.SH, set_camera=False)
    print("  views: TOP %.2fx%.2f  FRT %.2fx%.2f  ISO %.2fx%.2f" %
          (VT.Width, VT.Height, VF.Width, VF.Height, iso.Width, iso.Height))

    # ---------------------------------------------------- plan view geometry
    xL = fd.mp(VT, -75.0, 0, 0)[0]
    xR = fd.mp(VT, 75.0, 0, 0)[0]
    yB = fd.mp(VT, 0, -65.0, 0)[1]
    yT = fd.mp(VT, 0, 65.0, 0)[1]
    vl_L = fd.vline(VT, xL, y=cyT, tol=0.03)
    vl_R = fd.vline(VT, xR, y=cyT, tol=0.03)
    hl_B = fd.hline(VT, yB, x=cxT, tol=0.03)
    hl_T = fd.hline(VT, yT, x=cxT, tol=0.03)

    h_tl = fd.mp(VT, -60.0, 50.0, 0)      # 4x D9 holes
    h_tr = fd.mp(VT, 60.0, 50.0, 0)
    h_bl = fd.mp(VT, -60.0, -50.0, 0)
    h_br = fd.mp(VT, 60.0, -50.0, 0)
    h_bt = fd.mp(VT, 34.0, 0.0, 0)       # breather hole centre (R34 on X centreline)
    c_tl = fd.circle(VT, h_tl[0], h_tl[1], r=0.45)
    c_tr = fd.circle(VT, h_tr[0], h_tr[1], r=0.45)
    c_bl = fd.circle(VT, h_bl[0], h_bl[1], r=0.45)
    c_br = fd.circle(VT, h_br[0], h_br[1], r=0.45)
    c_bt = fd.circle(VT, h_bt[0], h_bt[1], r=0.50)
    # top-right outer corner arc R8 (centre at model (67,57)) - outside upper right, clear of other dims
    ac = fd.mp(VT, 67.0, 57.0, 0)
    a_r8 = fd.arc(VT, ac[0], ac[1], r=0.8, angle=45, tol=0.05, tolrad=0.06)

    # centermarks on holes
    for cc in (c_tl, c_tr, c_bl, c_br, c_bt):
        fd.crmark(s, cc)

    # view sketch: centre lines + R34 construction circle (breather hole centre locus)
    sk = VT.Sketches.Add()
    sk.Edit()
    l_h = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(-8.7, 0.0), tg.CreatePoint2d(8.7, 0.0))
    l_v = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(0.0, -7.5), tg.CreatePoint2d(0.0, 7.5))
    cir34 = sk.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(0.0, 0.0), 3.4)
    for ob in (l_h, l_v, cir34):
        try:
            ob.LineType = C.kLongDashDottedLineType
        except Exception as e:
            print("  sketch linetype warn", str(e)[:80])
    sk.ExitEdit()
    time.sleep(0.5)

    # ------------------------------------------------------------------ dims: plan
    fd.dim_lin(s, "Cover_L_150", (cxT, 25.0), fd.gi(s, vl_L), fd.gi(s, vl_R), KH, expect=150.0)
    fd.dim_lin(s, "Cover_W_130", (3.35, cyT), fd.gi(s, hl_B), fd.gi(s, hl_T), KV, expect=130.0)
    fd.dim_lin(s, "Cover_PitchX_120", (cxT, 10.05), fd.gi(s, c_bl, C.kCenterPointIntent),
               fd.gi(s, c_br, C.kCenterPointIntent), KH, expect=120.0, note="hole pattern X")
    fd.dim_lin(s, "Cover_PitchY_100", (21.0, cyT), fd.gi(s, c_br, C.kCenterPointIntent),
               fd.gi(s, c_tr, C.kCenterPointIntent), KV, expect=100.0, note="hole pattern Y")
    fd.dim_rad(s, "Cover_R8", (ac[0] + 1.55, ac[1] + 1.55), a_r8, expect=8.0)
    fd.dim_dia(s, "Cover_Bolt_4xD9", (15.75, 23.2), c_tr, expect=9.0, override="4\u00d7\u00d89",
               note="4 clearance holes for M8")
    fd.dim_dia(s, "Cover_Breather_M10x1.5", (17.55, 16.1), c_bt, expect=10.0, override="M10x1.5",
               note="breather tapped hole (nominal major dia)")
    fd.dim_rad(s, "Cover_Breather_R34", (17.15, 20.8), cir34, expect=34.0,
               note="breather centre 34 from plate centre on X centreline")

    # ---------------------------------------------------- front elevation
    y_z0 = fd.mp(VF, 0, 0, 0)[1]
    y_z9 = fd.mp(VF, 0, 0, 9)[1]
    y_z10 = fd.mp(VF, 0, 0, 10)[1]
    hl_z0 = fd.hline(VF, y_z0, x=cxF, tol=0.03)
    hl_z9 = fd.hline(VF, y_z9, x=cxF, tol=0.03)
    hl_z10 = fd.hline(VF, y_z10, x=cxF, tol=0.03)
    fd.dim_lin(s, "Cover_Thick_10", (20.75, cyF), fd.gi(s, hl_z0), fd.gi(s, hl_z10), KV, expect=10.0)
    fd.dim_lin(s, "Cover_Chamfer_1x45", (3.8, 8.25), fd.gi(s, hl_z9), fd.gi(s, hl_z10), KV, expect=1.0,
               override="1x45\u00b0", note="top perimeter chamfer leg")

    # ------------------------------------------------------------------ labels
    gn(s, 4.7, 25.85, "TOP VIEW (PLAN)  \u2014  SCALE 1:1", 0.24)
    gn(s, 4.7, 8.6, "FRONT ELEVATION  \u2014  SCALE 1:1   (CHAMFER 1 x 45\u00b0 ON TOP PERIMETER, UNDERSIDE AT BOTTOM)",
       0.24)
    gn(s, 28.75, 26.85, "ISOMETRIC VIEW  \u2014  SCALE 0.8 : 1 (SHADED)", 0.24)

    # ------------------------------------------------------------------ notes
    notes = [
        "TECHNICAL REQUIREMENTS / NOTES:",
        "1. MATERIAL: AlSi7Mg0.3-T6 CAST ALUMINIUM ALLOY, T6 HEAT TREATED (OR EQUIVALENT). MASS 0.515 kg. QUANTITY: 1 OFF.",
        "2. GENERAL TOLERANCES: ISO 2768-mK. INDEPENDENCY PRINCIPLE ISO 8015. ALL DIMENSIONS IN mm.",
        "3. DATUM A = UNDERSIDE SEALING FACE (Z = 0). FLATNESS OF DATUM A: 0.10 mm.",
        "4. CHAMFER 1 x 45\u00b0 ON TOP OUTER PERIMETER, ALL ROUND. BREAK SHARP EDGES.",
        "5. 4 x \u00d89 THROUGH CLEARANCE HOLES FOR M8 SCREWS (GB-107), ON 120 x 100 PATTERN (\u00b160, \u00b150 FROM CENTRE).",
        "6. BREATHER HOLE M10 x 1.5 THROUGH AT (34, 0) FROM PLATE CENTRE: CENTRE LIES ON R34 CONSTRUCTION CIRCLE",
        "   ON THE X CENTRELINE. THREAD SIMPLIFIED: NOMINAL MAJOR \u00d810 SHOWN; TAP DRILL \u00d88.5 THROUGH, THREAD DEPTH 10.",
        "7. COVER SEALS ON THE GASKET (GB-104) IN THE HOUSING GROOVE; UNDERSIDE MUST BE FLAT AND BURR-FREE.",
        "8. REVISION A. DO NOT SCALE DRAWING.",
    ]
    yy = 12.45
    for i, t in enumerate(notes):
        gn(s, 23.45, yy, t, 0.20 if i == 0 else 0.185)
        yy -= 0.47

    # ------------------------------------------------------------------ export
    files = fd.export_sheet(d, DRAW, NAME)
    ok = fd.manifest_ok()
    pd = pymupdf.open(files["pdf"])
    n_pages = pd.page_count
    pg = pd[0].rect
    pd.close()
    print("  DIMS:", len(fd._MANIFEST["dims"]), "ALL_OK:", ok, "PDF pages:", n_pages,
          "size: %.1f x %.1f mm" % (pg.width * 25.4 / 72.0, pg.height * 25.4 / 72.0))
    summary = {
        "sheet": NAME, "part_no": "GB-102", "model": IPT,
        "files": files, "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok,
        "pdf_pages": n_pages, "pdf_size_mm": [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)],
        "iso_size_cm": [round(iso.Width, 2), round(iso.Height, 2)],
    }
    with open(os.path.join(WORK, "dc_summary_cover.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80])
    return summary


try:
    r = build()
    print("DRAW COVER DONE", r["dims_count"], r["dims_ok"])
except Exception:
    traceback.print_exc()
    print("DRAW COVER FAILED")
