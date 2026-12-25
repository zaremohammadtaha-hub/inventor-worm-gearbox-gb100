# -*- coding: utf-8 -*-
"""
draw_oilseals.py - GB-100 Gearbox Rev C: oil seal data/manufacturing drawing (GB-115 36x52x7 + GB-116 40x55x8)
on ONE A3 ISO sheet, first-angle, English, mm.
Outputs: 04_Drawings/09_Oil_Seals_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\\gearbox\\scripts\\draw_oilseals.py"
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
NAME = "09_Oil_Seals_Drawing"
IPT_IN = os.path.join(HW, "HW17_OilSeal_36x52x7.ipt")
IPT_OUT = os.path.join(HW, "HW18_OilSeal_40x55x8.ipt")


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


def cell_note(s, x_left, y_center, text, size=0.16):
    txt = "<StyleOverride FontSize='%.3f'>%s</StyleOverride>" % (size, _esc(str(text)))
    n = s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x_left, y_center - 0.07), txt)
    rb = n.RangeBox
    ccy = 0.5 * (rb.MinPoint.Y + rb.MaxPoint.Y)
    p = n.Position
    n.Position = fd.p2(p.X + (x_left - rb.MinPoint.X), p.Y + (y_center - ccy))
    return n


def build():
    fd.reset_manifest("GB-115_GB-116_Oil_Seals_A3", NAME)
    doc_in = open_doc(app, IPT_IN, True)
    doc_out = open_doc(app, IPT_OUT, True)
    d, s = fd.new_sheet("OIL SEALS - GB-115 / GB-116", "GB-115 / GB-116",
                        "Oil seals DIN 3760 / ISO 6194: GB-115 36x52x7 (input, 2 off) and GB-116 40x55x8 (output, 2 off) - NBR 70 Shore A",
                        rev="C")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Oil Seal; DIN 3760; GB-115; GB-116; NBR; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "OIL SEALS  \u2014  GB-115 (36x52x7) / GB-116 (40x55x8)  \u2014  PURCHASED PART DATA SHEET", 0.44)
    gn(s, 2.2, 27.45, "DIN 3760 / ISO 6194, TYPE B (elastomer-covered OD, single lip with garter spring)  |  MATERIAL: NBR 70 SHORE A  |  "
                      "ISO 2768-mK  |  FIRST ANGLE PROJECTION  |  UNITS: mm  |  SCALE 1.5:1", 0.21)

    SC = 1.5
    # ================================================================== INPUT SEAL GB-115
    gn(s, 2.2, 25.65, "INPUT SHAFT SEAL  \u2014  GB-115  36 x 52 x 7  (QTY 2)", 0.29)
    cx1, cy1 = 8.2, 20.5
    VT1 = fd.add_view(s, doc_in, cx1, cy1, SC, C.kDefaultViewOrientation, fd.HLR0, settle=0.9)
    VE1 = fd.add_view(s, doc_in, cx1, 13.2, SC, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    iso1 = fd.add_iso(s, doc_in, 15.6, 19.6, 0.9, style=fd.SH, set_camera=False)
    print("  SEAL IN views: TOP %.2fx%.2f ELEV %.2fx%.2f ISO %.2fx%.2f" % (VT1.Width, VT1.Height, VE1.Width, VE1.Height, iso1.Width, iso1.Height))
    c_od1 = fd.circle(VT1, cx1, cy1, r=3.9)
    c_id1 = fd.circle(VT1, cx1, cy1, r=2.715)
    for cc in (c_od1, c_id1):
        fd.crmark(s, cc)
    fd.dim_dia(s, "IN_Seal_OD_52", (11.6, 22.6), c_od1, expect=52.0)
    fd.dim_dia(s, "IN_Seal_ID_36.2", (9.4, 17.6), c_id1, expect=36.2, override="\u00d836 (36.2)", note="lip ID 36.2 (shaft seal journal D36 h11)")
    y1_0 = fd.mp(VE1, 0, 0, 0)[1]
    y1_7 = fd.mp(VE1, 0, 0, 7)[1]
    pc1_b = fd.pseudo(VE1, cx1, min(y1_0, y1_7))
    pc1_t = fd.pseudo(VE1, cx1, max(y1_0, y1_7))
    fd.dim_lin(s, "IN_Seal_W_7", (12.85, 0.5 * (y1_0 + y1_7)), fd.gi(s, pc1_b, C.kCenterPointIntent), fd.gi(s, pc1_t, C.kCenterPointIntent), KV, expect=7.0)
    gn(s, 4.6, 14.35, "FRONT VIEW (ON AXIS) - SCALE 1.5:1", 0.19)
    gn(s, 4.6, 11.95, "SIDE ELEVATION", 0.19)

    # ================================================================== OUTPUT SEAL GB-116
    gn(s, 20.0, 25.65, "OUTPUT SHAFT SEAL  \u2014  GB-116  40 x 55 x 8  (QTY 2)", 0.29)
    cx2, cy2 = 25.8, 20.5
    VT2 = fd.add_view(s, doc_out, cx2, cy2, SC, C.kDefaultViewOrientation, fd.HLR0, settle=0.9)
    VE2 = fd.add_view(s, doc_out, cx2, 13.2, SC, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    iso2 = fd.add_iso(s, doc_out, 33.6, 19.6, 0.9, style=fd.SH, set_camera=False)
    print("  SEAL OUT views: TOP %.2fx%.2f ELEV %.2fx%.2f ISO %.2fx%.2f" % (VT2.Width, VT2.Height, VE2.Width, VE2.Height, iso2.Width, iso2.Height))
    c_od2 = fd.circle(VT2, cx2, cy2, r=4.125)
    c_id2 = fd.circle(VT2, cx2, cy2, r=3.015)
    for cc in (c_od2, c_id2):
        fd.crmark(s, cc)
    fd.dim_dia(s, "OUT_Seal_OD_55", (29.45, 22.6), c_od2, expect=55.0)
    fd.dim_dia(s, "OUT_Seal_ID_40.2", (27.15, 17.6), c_id2, expect=40.2, override="\u00d840 (40.2)", note="lip ID 40.2 (shaft seal journal D40 h11)")
    y2_0 = fd.mp(VE2, 0, 0, 0)[1]
    y2_8 = fd.mp(VE2, 0, 0, 8)[1]
    pc2_b = fd.pseudo(VE2, cx2, min(y2_0, y2_8))
    pc2_t = fd.pseudo(VE2, cx2, max(y2_0, y2_8))
    fd.dim_lin(s, "OUT_Seal_W_8", (30.65, 0.5 * (y2_0 + y2_8)), fd.gi(s, pc2_b, C.kCenterPointIntent), fd.gi(s, pc2_t, C.kCenterPointIntent), KV, expect=8.0)
    gn(s, 22.3, 14.35, "FRONT VIEW (ON AXIS) - SCALE 1.5:1", 0.19)
    gn(s, 22.3, 12.1, "SIDE ELEVATION", 0.19)

    # ================================================================== data table (right block)
    rows = [
        ["PARAMETER", "GB-115 (INPUT)", "GB-116 (OUTPUT)"],
        ["SEAL TYPE", "DIN 3760 / ISO 6194, B (1 LIP + SPRING)", "DIN 3760 / ISO 6194, B (1 LIP + SPRING)"],
        ["SHAFT SEAL JOURNAL", "\u00d836 h11, Ra 0.4 PLUNGE GROUND", "\u00d840 h11, Ra 0.4 PLUNGE GROUND"],
        ["HOUSING SEAL SEAT", "\u00d852 H8 x 6 IN RETAINER GB-103A", "\u00d855 H8 x 6 IN RETAINER GB-103B"],
        ["SEAL OD / LIP ID (FREE) / WIDTH", "\u00d852 / \u00d836.2 / 7", "\u00d855 / \u00d840.2 / 8"],
        ["ELASTOMER", "NBR 70 SHORE A", "NBR 70 SHORE A"],
        ["GARTER SPRING", "CARBON STEEL (STAINLESS ON REQUEST)", "CARBON STEEL (STAINLESS ON REQUEST)"],
        ["TEMPERATURE RANGE", "-30 \u00b0C .. +100 \u00b0C (CONTINUOUS)", "-30 \u00b0C .. +100 \u00b0C (CONTINUOUS)"],
        ["MEDIUM", "ISO VG 220 EP MINERAL WORM-GEAR OIL", "ISO VG 220 EP MINERAL WORM-GEAR OIL"],
        ["PERIPHERAL SPEED AT 1400 min-1", "\u2248 2.6 m/s", "\u2248 2.9 m/s"],
        ["QTY PER GEARBOX", "2 (ONE EACH INPUT RETAINER)", "2 (ONE EACH OUTPUT RETAINER)"],
        ["CAD MASS (SIMPLIFIED RING)", "0.010 kg", "0.012 kg"],
    ]
    tx, ty, cw = 20.0, 11.75, [5.4, 7.7, 7.4]
    rh = 0.41
    cx_ = [tx]
    for w in cw:
        cx_.append(cx_[-1] + w)
    try:
        sk = s.Sketches.Add()
        sk.Edit()
        for k in range(0, len(rows) + 1):
            yy_ = ty - k * rh
            sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(cx_[0], yy_), tg.CreatePoint2d(cx_[-1], yy_))
        for xx_ in cx_:
            sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(xx_, ty), tg.CreatePoint2d(xx_, ty - len(rows) * rh))
        sk.ExitEdit()
    except Exception as e:
        print("  table grid warn", repr(e)[:100])
    for r, row in enumerate(rows):
        yc = ty - (r + 0.5) * rh
        for c_, val in enumerate(row):
            cell_note(s, cx_[c_] + 0.08, yc, val, 0.15 if r > 0 else 0.17)
    print("  table y: %.2f .. %.2f, right edge %.2f" % (ty, ty - len(rows) * rh, cx_[-1]))

    # ================================================================== notes (left block)
    notes = [
        "NOTES:",
        "1. PURCHASED PART PER DIN 3760 / ISO 6194 \u2014 CAD SOLID IS A SIMPLIFIED RING ENVELOPE (OD / ID / WIDTH ONLY);",
        "   THE SUPPLIER PART SHALL BE A SINGLE-LIP SEAL WITH GARTER SPRING, ELASTOMER-COVERED OD (TYPE B).",
        "2. PRESS SEAL SQUARE INTO THE RETAINER SEAT UNTIL THE OUTER FACE IS FLUSH WITH THE RETAINER OUTER FACE;",
        "   LIP FACES THE OIL SIDE (INWARD). DO NOT DAMAGE THE LIP; LUBRICATE LIP WITH CLEAN GEAR OIL BEFORE ASSEMBLY.",
        "3. SHAFT SEAL JOURNALS: Ra 0.4 \u00b5m, PLUNGE GROUND (NO HELICAL LEAD), NO SCORE MARKS; CHAMFER 1 x 45\u00b0 AT SHAFT ENDS.",
        "4. SEAT BORE TOLERANCE H8, Ra 1.6 \u00b5m; RETAINER PLATE SEAT DEPTH 6 (GB-115 1 mm / GB-116 2 mm OF THE SEAL BODY",
        "   PROJECTS INTO THE SPIGOT BORE \u00d864 / \u00d870 WHICH CLEARS IT).",
        "5. OIL LEVEL Z=68 (WHEEL AXIS); SEALS RUN PARTIALLY IMMERSED \u2014 COMPATIBILITY WITH ISO VG 220 EP MINERAL OIL REQUIRED.",
        "6. LEAK TEST: NO DRIPS AT SEALS AFTER 10 min RUN-IN; REPLACE SEAL IF LEAKING.",
        "7. GENERAL TOLERANCES ISO 2768-mK; ISO 8015.",
    ]
    yy = 10.9
    for i, t in enumerate(notes):
        gn(s, 2.2, yy, t, 0.185 if i == 0 else 0.16)
        yy -= 0.39

    files = fd.export_sheet(d, DRAW, NAME)
    ok = fd.manifest_ok()
    pd = pymupdf.open(files["pdf"])
    n_pages = pd.page_count
    pg = pd[0].rect
    pd.close()
    print("  DIMS:", len(fd._MANIFEST["dims"]), "ALL_OK:", ok, "PDF pages:", n_pages,
          "size: %.1f x %.1f mm" % (pg.width * 25.4 / 72.0, pg.height * 25.4 / 72.0))
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80])
    try:
        doc_in.Close(True); doc_out.Close(True)
    except Exception:
        pass


try:
    build()
    print("DRAW OILSEALS DONE")
except Exception:
    traceback.print_exc()
    print("DRAW OILSEALS FAILED")
