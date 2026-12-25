# -*- coding: utf-8 -*-
r"""
draw_gasket.py - Project 01 Right-Angle Gearbox: manufacturing drawing for 04_Gasket.ipt (GB-104, free state).
A3 ISO, first-angle, English, mm.  Outputs: 04_Drawings/04_Gasket_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\gearbox\scripts\draw_gasket.py"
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
NAME = "04_Gasket_Drawing"
IPT = os.path.join(MODELS, "04_Gasket.ipt")


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


def build():
    fd.reset_manifest("GB-104_Gasket_Free_A3", NAME)
    doc = open_doc(app, IPT, True)
    d, s = fd.new_sheet("GASKET - GB-104 (FREE STATE)", "GB-104",
                        "Gasket NBR flat 1.5 mm, closed loop 98x78 R6 (free 2.4x1.5; installed 3.2x1.1)")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Gasket; GB-104; NBR; ISO; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "GASKET, FLAT 2.4 x 1.5  \u2014  GB-104  (FREE STATE)", 0.46)
    gn(s, 2.2, 27.45, "MATERIAL: NBR 70 SHORE A, OIL RESISTANT  |  FLAT CLOSED-LOOP GASKET  |  ISO 2768-mK  |  "
                      "ISO 8015  |  FIRST ANGLE PROJECTION  |  UNITS: mm  |  SCALE 2:1 (ORTHO) / 1.4:1 (ISO)", 0.21)

    # ------------------------------------------------------------------ views
    SC = 2.0
    cxT, cyT = 12.9, 15.9
    VT = fd.add_view(s, doc, cxT, cyT, SC, C.kDefaultViewOrientation, fd.HLR0, settle=0.9)
    cxF, cyF = 12.9, 5.1
    VF = fd.add_view(s, doc, cxF, cyF, SC, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    ISO_S = 1.4
    iso = fd.add_iso(s, doc, 33.1, 19.5, ISO_S, style=fd.SH, set_camera=False)
    print("  views: TOP %.2fx%.2f  FRT %.2fx%.2f  ISO %.2fx%.2f" %
          (VT.Width, VT.Height, VF.Width, VF.Height, iso.Width, iso.Height))

    # ---------------------------------------------------- plan geometry (free state)
    xOL = fd.mp(VT, -50.2, 0, 0)[0]
    xOR = fd.mp(VT, 50.2, 0, 0)[0]
    yOB = fd.mp(VT, 0, -40.2, 0)[1]
    yOT = fd.mp(VT, 0, 40.2, 0)[1]
    xIL = fd.mp(VT, -47.8, 0, 0)[0]
    xIR = fd.mp(VT, 47.8, 0, 0)[0]
    yIB = fd.mp(VT, 0, -37.8, 0)[1]
    yIT = fd.mp(VT, 0, 37.8, 0)[1]
    vl_OL = fd.vline(VT, xOL, y=cyT, tol=0.03)
    vl_OR = fd.vline(VT, xOR, y=cyT, tol=0.03)
    hl_OB = fd.hline(VT, yOB, x=cxT, tol=0.03)
    hl_OT = fd.hline(VT, yOT, x=cxT, tol=0.03)
    vl_IL = fd.vline(VT, xIL, y=cyT, tol=0.03)
    vl_IR = fd.vline(VT, xIR, y=cyT, tol=0.03)
    hl_IB = fd.hline(VT, yIB, x=cxT, tol=0.03)
    hl_IT = fd.hline(VT, yIT, x=cxT, tol=0.03)
    ac = fd.mp(VT, 43.0, -33.0, 0)                 # common arc centre of bottom-right corners
    a_out = fd.arc(VT, ac[0], ac[1], r=1.44, angle=-45, tol=0.05, tolrad=0.06)
    a_in = fd.arc(VT, ac[0], ac[1], r=0.96, angle=-45, tol=0.05, tolrad=0.06)
    ac2 = fd.mp(VT, -43.0, 33.0, 0)                # top-left corner arc centre (outer R7.2)
    a_out_tl = fd.arc(VT, ac2[0], ac2[1], r=1.44, angle=135, tol=0.05, tolrad=0.06)

    # view sketch: centre lines (X and Y axes through centre).
    # NB: view-sketch coordinates are in UNSCALED view space (cm); sheet offset = local * view scale.
    sk = VT.Sketches.Add()
    sk.Edit()
    l_h = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(-5.35, 0.0), tg.CreatePoint2d(5.35, 0.0))
    l_v = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(0.0, -4.45), tg.CreatePoint2d(0.0, 4.45))
    for ob in (l_h, l_v):
        try:
            ob.LineType = C.kLongDashDottedLineType
        except Exception as e:
            print("  sketch linetype warn", str(e)[:80])
    sk.ExitEdit()
    time.sleep(0.5)

    # ------------------------------------------------------------------ dims: plan (free state)
    fd.dim_lin(s, "G_Outer_L_100.4", (cxT, 25.05), fd.gi(s, vl_OL), fd.gi(s, vl_OR), KH, expect=100.4)
    fd.dim_lin(s, "G_Outer_W_80.4", (1.95, cyT), fd.gi(s, hl_OB), fd.gi(s, hl_OT), KV, expect=80.4)
    fd.dim_lin(s, "G_Inner_L_95.6", (cxT, 6.95), fd.gi(s, vl_IL), fd.gi(s, vl_IR), KH, expect=95.6)
    fd.dim_lin(s, "G_Inner_W_75.6", (23.95, cyT), fd.gi(s, hl_IB), fd.gi(s, hl_IT), KV, expect=75.6)
    fd.dim_rad(s, "G_Outer_R7.2", (1.8, 24.65), a_out_tl, expect=7.2)
    fd.dim_rad(s, "G_Inner_R4.8", (20.35, 8.55), a_in, expect=4.8)
    fd.dim_lin(s, "G_Section_W_2.4", (24.35, 8.1), fd.gi(s, hl_OB), fd.gi(s, hl_IB), KV, expect=2.4,
               note="ring section width (outer bottom to inner bottom)")

    # front elevation: thickness 1.5
    y_z0 = fd.mp(VF, 0, 0, 0)[1]
    y_z15 = fd.mp(VF, 0, 0, 1.5)[1]
    hl_z0 = fd.hline(VF, y_z0, x=cxF, tol=0.03)
    hl_z15 = fd.hline(VF, y_z15, x=cxF, tol=0.03)
    fd.dim_lin(s, "G_Thick_1.5", (23.65, 5.1), fd.gi(s, hl_z0), fd.gi(s, hl_z15), KV, expect=1.5)

    # ------------------------------------------------------------------ labels
    gn(s, 2.86, 25.9, "TOP VIEW (PLAN)  \u2014  FREE STATE  \u2014  SCALE 2:1", 0.24)
    gn(s, 2.9, 6.2, "FRONT ELEVATION  \u2014  SCALE 2:1", 0.24)
    gn(s, 28.1, 11.85, "ISOMETRIC VIEW  \u2014  FREE STATE (SHADED)  \u2014  SCALE 1.4 : 1", 0.24)

    # ------------------------------------------------------------------ notes
    notes = [
        "GASKET \u2014 GB-104  (FREE STATE SHOWN)  \u2014  NOTES:",
        "\u2022 FLAT CLOSED-LOOP GASKET, NITRILE RUBBER (NBR) 70 SHORE A, OIL RESISTANT. MASS 0.001 kg. QUANTITY: 1 OFF.",
        "\u2022 FREE STATE (THIS DRAWING): SECTION 2.4 x 1.5; CENTRELINE ROUNDED RECT. 98 x 78, CORNER R6.",
        "   OUTER CONTOUR 100.4 x 80.4 R7.2; INNER CONTOUR 95.6 x 75.6 R4.8.",
        "\u2022 INSTALLED STATE: COMPRESSED IN THE HOUSING GROOVE 3.8 x 1.1 (DEPTH 1.1): SECTION 3.2 x 1.1 \u2014",
        "   SQUEEZE 26.7 % (1.5 -> 1.1), GROOVE FILL 86 % (CONSTANT VOLUME: 3.27 WIDE IN 3.8 GROOVE).",
        "\u2022 TWO MODELS, SAME PART No GB-104: 04_Gasket.ipt (FREE 2.4 x 1.5, SHOWN HERE) AND",
        "   04_Gasket_Installed.ipt (INSTALLED / COMPRESSED 3.2 x 1.1, USED IN THE ASSEMBLY MODEL).",
        "\u2022 GASKET LIES IN THE TOP-FLANGE GROOVE OF HOUSING GB-101 UNDER COVER GB-102: SURFACES FLAT,",
        "   FREE OF FLASH, VOIDS AND SPLITS; DO NOT STRETCH OR TWIST ON ASSEMBLY.",
        "\u2022 GENERAL TOLERANCES ISO 2768-mK; ISO 8015.  REVISION A.  DO NOT SCALE DRAWING.",
    ]
    yy = 11.0
    for i, t in enumerate(notes):
        gn(s, 25.6, yy, t, 0.20 if i == 0 else 0.185)
        yy -= 0.44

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
        "sheet": NAME, "part_no": "GB-104", "model": IPT,
        "files": files, "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok,
        "pdf_pages": n_pages, "pdf_size_mm": [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)],
        "iso_size_cm": [round(iso.Width, 2), round(iso.Height, 2)],
    }
    with open(os.path.join(WORK, "dc_summary_gasket.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80])
    return summary


try:
    r = build()
    print("DRAW GASKET DONE", r["dims_count"], r["dims_ok"])
except Exception:
    traceback.print_exc()
    print("DRAW GASKET FAILED")
