# -*- coding: utf-8 -*-
r"""
draw_key.py - Project 01 Right-Angle Gearbox: manufacturing drawing for HW16_Key_8x7x16.ipt (GB-114).
A3 ISO, first-angle, English, mm, scale 5:1.
Outputs: 04_Drawings/HW16_Key_Drawing.{idw,pdf,png,dims.json}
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
NAME = "HW16_Key_Drawing"
IPT = os.path.join(HW, "HW16_Key_8x7x16.ipt")


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40], flush=True)


def build():
    fd.reset_manifest("HW16_Key_Drawing", NAME)
    doc = open_doc(app, IPT, True)
    comp = doc.ComponentDefinition
    print("  part mass=%.4f vol=%.3f" % (comp.MassProperties.Mass, comp.MassProperties.Volume), flush=True)
    d, s = fd.new_sheet("PARALLEL KEY 8 x 7 x 16 - GB-114", "GB-114",
                        "Parallel Key DIN 6885-A / ISO 2491 form A 8x7x16 - C45 (1.0503) - shaft keyseat 8 N9 / hub keyway 8 JS9",
                        rev="C", author="Taha Zare")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Engineer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Parallel Key; GB-114; DIN 6885-A; ISO 2491; C45; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "PARALLEL KEY 8 x 7 x 16  (GB-114)", 0.46)
    gn(s, 2.2, 27.45, "MATERIAL: C45 (1.0503) STEEL  |  DIN 6885-A / ISO 2491 FORM A  |  ISO 2768-mK  |  ISO 8015  |  "
                      "FIRST ANGLE PROJECTION  |  UNITS: mm  |  ORTHOGRAPHIC SCALE 5:1", 0.22)

    # ------------------------------------------------------------------ views (scale 5:1)
    SC = 5.0
    cxT, cyT = 12.5, 20.6
    VT = fd.add_view(s, doc, cxT, cyT, SC, C.kTopViewOrientation, fd.HLR, settle=1.0)
    try:
        VT.Rotation = math.radians(90.0)
        time.sleep(0.8)
    except Exception as e:
        print("  rotate warn", str(e)[:100], flush=True)
    cxF, cyF = 12.5, 12.0
    VE = fd.add_view(s, doc, cxF, cyF, SC, C.kLeftViewOrientation, fd.HLR, settle=1.0)
    cxD, cyD = 22.8, 12.0
    VD = fd.add_view(s, doc, cxD, cyD, SC, C.kDefaultViewOrientation, fd.HLR, settle=1.0)
    ISO_S = 5.0
    iso = fd.add_iso(s, doc, 33.7, 22.05, ISO_S, style=fd.SH, set_camera=False)
    print("  views: TOP %.2fx%.2f @(%.2f,%.2f)  ELEV %.2fx%.2f @(%.2f,%.2f)  END %.2fx%.2f @(%.2f,%.2f)  ISO %.2fx%.2f" %
          (VT.Width, VT.Height, VT.Position.X, VT.Position.Y, VE.Width, VE.Height, VE.Position.X, VE.Position.Y,
           VD.Width, VD.Height, VD.Position.X, VD.Position.Y, iso.Width, iso.Height), flush=True)

    # ---------------------------------------------------- top view (rotated: Z horizontal 16, X vertical 8)
    xL = fd.mp(VT, 0, 0, -8.0)[0]
    xR = fd.mp(VT, 0, 0, 8.0)[0]
    yB = fd.mp(VT, -4.0, 0, 0)[1]
    yT = fd.mp(VT, 4.0, 0, 0)[1]
    print("  TOP: xL=%.3f xR=%.3f yB=%.3f yT=%.3f" % (xL, xR, yB, yT), flush=True)
    vl_L = fd.vline(VT, xL, y=cyT, tol=0.03)
    vl_R = fd.vline(VT, xR, y=cyT, tol=0.03)
    hl_B = fd.hline(VT, yB, x=cxT, tol=0.03)
    hl_T = fd.hline(VT, yT, x=cxT, tol=0.03)
    fd.dim_lin(s, "Key_Length_16", (cxT, yT + 1.05), fd.gi(s, vl_L), fd.gi(s, vl_R), KH, expect=16.0,
               note="overall length 16 (square ends in CAD)")
    fd.dim_lin(s, "Key_Width_8", (xR + 1.25, cyT), fd.gi(s, hl_B), fd.gi(s, hl_T), KV, expect=8.0,
               note="key width b = 8 (local X)")

    # ---------------------------------------------------- elevation (Z horizontal 16, Y vertical 7)
    x2L = fd.mp(VE, 0, 0, -8.0)[0]
    x2R = fd.mp(VE, 0, 0, 8.0)[0]
    y2B = fd.mp(VE, 0, -16.0, 0)[1]
    y2T = fd.mp(VE, 0, -9.0, 0)[1]
    print("  ELEV: x2L=%.3f x2R=%.3f y2B=%.3f y2T=%.3f" % (x2L, x2R, y2B, y2T), flush=True)
    hl2_B = fd.hline(VE, y2B, x=cxF, tol=0.03)
    hl2_T = fd.hline(VE, y2T, x=cxF, tol=0.03)
    fd.dim_lin(s, "Key_Height_7", (x2R + 1.30, cyF), fd.gi(s, hl2_B), fd.gi(s, hl2_T), KV, expect=7.0,
               note="key height h = 7 (local Y, -16..-9)")

    # end view sanity: 8 x 7 rectangle; no dims needed (width 8 above, height 7 in elevation)
    print("  END view: W=%.3f H=%.3f" % (VD.Width, VD.Height), flush=True)

    # ------------------------------------------------------------------ labels
    gn(s, 8.45, 17.55, "TOP VIEW (PLAN)  \u2014  SCALE 5:1   (LENGTH 16 x WIDTH 8)", 0.24)
    gn(s, 8.45, 9.35, "FRONT ELEVATION  \u2014  SCALE 5:1   (LENGTH 16 x HEIGHT 7)", 0.24)
    gn(s, 20.75, 14.35, "END VIEW  \u2014  SCALE 5:1", 0.24)
    gn(s, 28.85, 26.5, "ISOMETRIC VIEW  \u2014  SCALE 5 : 1 (SHADED)", 0.24)

    # ------------------------------------------------------------------ notes
    notes = [
        "PARALLEL KEY \u2014 GB-114  (DIN 6885-A / ISO 2491 FORM A, 8 x 7 x 16)  NOTES:",
        "\u2022 MATERIAL: C45 (1.0503) STEEL.  MASS 0.007 kg.  QUANTITY: 1 OFF.",
        "\u2022 FORM A 8 x 7 x 16 PER DIN 6885-1 / ISO 2491: ROUNDED ENDS R4 ARE PERMISSIBLE IN",
        "   PRODUCTION; CAD MODEL IS SIMPLIFIED WITH SQUARE ENDS (16 OVERALL, 8 x 7 SECTION).",
        "\u2022 CHAMFER / BREAK ALL EDGES 0.2 - 0.4 (OPTIONAL; SHOWN SQUARE AS MODELLED).",
        "\u2022 FITS: SHAFT KEYSEAT 8 N9 (OUTPUT SHAFT GB-105B, KEYSEAT 8 x 4 x 16, DEPTH 4.0);",
        "   HUB KEYWAY 8 JS9 (WORM WHEEL GB-113, KEYWAY DEPTH 3.3).",
        "\u2022 ASSEMBLY STACK: KEY HEIGHT 7.0 SEATS IN SHAFT GROOVE DEPTH 4.0; HUB GROOVE",
        "   DEPTH 3.3 + SHAFT GROOVE 4.0 = 7.3 > 7.0 \u2192 0.3 mm TOP CLEARANCE IN HUB KEYWAY.",
        "\u2022 GENERAL TOLERANCES ISO 2768-mK; ISO 8015.  ALL DIMENSIONS IN mm.  REVISION C.",
        "   DO NOT SCALE DRAWING.",
    ]
    yy = 17.15
    for i, t in enumerate(notes):
        gn(s, 24.8, yy, t, 0.20 if i == 0 else 0.185)
        yy -= 0.45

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
        "sheet": NAME, "part_no": "GB-114", "model": IPT,
        "files": files, "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok,
        "pdf_pages": n_pages, "pdf_size_mm": [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)],
        "iso_size_cm": [round(iso.Width, 2), round(iso.Height, 2)],
        "dims": fd._MANIFEST["dims"],
    }
    with open(os.path.join(WORK, "wk_summary_key.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80], flush=True)
    return summary


try:
    r = build()
    print("DRAW KEY DONE", r["dims_count"], r["dims_ok"], flush=True)
except Exception:
    traceback.print_exc()
    print("DRAW KEY FAILED", flush=True)
