# -*- coding: utf-8 -*-
r"""
draw_retainer.py - Project 01 Right-Angle Gearbox: bearing retainer drawing (GB-103A input + GB-103B output)
on ONE A3 ISO sheet, first-angle, English, mm.
Outputs: 04_Drawings/03_Bearing_Retainer_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\gearbox\scripts\draw_retainer.py"
Parallel-agent safe: explicit doc/sheet handles only, iso cameras already saved in the part docs.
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
KA = C.kAlignedDimensionType
NAME = "03_Bearing_Retainer_Drawing"
IPT_IN = os.path.join(MODELS, "03a_Bearing_Retainer_Input.ipt")
IPT_OUT = os.path.join(MODELS, "03b_Bearing_Retainer_Output.ipt")


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


def build():
    fd.reset_manifest("GB-103A_103B_Bearing_Retainers_A3", NAME)
    doc_in = open_doc(app, IPT_IN, True)
    doc_out = open_doc(app, IPT_OUT, True)
    d, s = fd.new_sheet("BEARING RETAINERS - GB-103A / GB-103B", "GB-103A / GB-103B",
                        "Bearing Retainer Input (6208) GB-103A with oil seal seat D52x6 / Output (6209) GB-103B with oil seal seat D55x6 - S235JR zinc plated - 2 off each",
                        rev="C")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Bearing Retainer; GB-103A; GB-103B; ISO; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "BEARING RETAINERS  \u2014  GB-103A (INPUT) / GB-103B (OUTPUT)  \u2014  2 OFF EACH  (REV C: OIL SEAL SEATS)", 0.40)
    gn(s, 2.2, 27.45, "MATERIAL: S235JR STEEL, ZINC PLATED  |  ISO 2768-mK  |  ISO 8015  |  FIRST ANGLE PROJECTION  |  "
                      "UNITS: mm  |  ORTHOGRAPHIC SCALE 1:1  |  ISOMETRIC 0.75:1", 0.22)
    gn(s, 2.2, 25.95, "INPUT RETAINER  \u2014  GB-103A  (BEARING 6208, SEAL SEAT \u00d852, 2 OFF)", 0.30)
    gn(s, 21.5, 25.95, "OUTPUT RETAINER  \u2014  GB-103B  (BEARING 6209, SEAL SEAT \u00d855, 2 OFF)", 0.30)

    ISO_S = 0.75

    # ================================================================== INPUT
    cxI, cyI = 8.4, 19.6
    VT = fd.add_view(s, doc_in, cxI, cyI, 1.0, C.kDefaultViewOrientation, fd.HLR, settle=0.9)
    VE = fd.add_view(s, doc_in, cxI, 11.0, 1.0, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    isoI = fd.add_iso(s, doc_in, 17.55, 14.6, ISO_S, style=fd.SH, set_camera=False)
    print("  INPUT views: TOP %.2fx%.2f  ELEV %.2fx%.2f  ISO %.2fx%.2f" %
          (VT.Width, VT.Height, VE.Width, VE.Height, isoI.Width, isoI.Height))
    ax, ay = fd.mp(VT, 0.0, 0.0, 0.0)            # bearing axis on sheet (8.4, 19.8)
    vl_L = fd.vline(VT, fd.mp(VT, -50.0, 0, 0)[0], y=cyI, tol=0.03)
    vl_R = fd.vline(VT, fd.mp(VT, 50.0, 0, 0)[0], y=cyI, tol=0.03)
    hl_B = fd.hline(VT, fd.mp(VT, 0, -44.0, 0)[1], x=cxI, tol=0.03)
    hl_T = fd.hline(VT, fd.mp(VT, 0, 40.0, 0)[1], x=cxI, tol=0.03)
    c_bore = fd.circle(VT, ax, ay, r=2.6)        # seal seat D52 (visible, through plate)
    c_sb = fd.circle(VT, ax, ay, r=3.2)          # spigot bore D64 (hidden, behind plate)
    c_spig = fd.circle(VT, ax, ay, r=3.98)
    hp = fd.mp(VT, 31.8198, 31.8198, 0)
    hq = fd.mp(VT, -31.8198, -31.8198, 0)
    c_htl = fd.circle(VT, hp[0], hp[1], r=0.275)
    c_hbr = fd.circle(VT, hq[0], hq[1], r=0.275)
    c_htr = fd.circle(VT, fd.mp(VT, 31.8198, -31.8198, 0)[0], fd.mp(VT, 31.8198, -31.8198, 0)[1], r=0.275)
    c_hbl = fd.circle(VT, fd.mp(VT, -31.8198, 31.8198, 0)[0], fd.mp(VT, -31.8198, 31.8198, 0)[1], r=0.275)
    ac = fd.mp(VT, 36.0, -30.0, 0)               # bottom-right corner arc R14 centre
    a_r14 = fd.arc(VT, ac[0], ac[1], r=1.4, angle=-45, tol=0.05, tolrad=0.06)
    for cc in (c_bore, c_htl, c_hbr, c_htr, c_hbl):
        fd.crmark(s, cc)

    fd.dim_lin(s, "IN_Plate_W_100", (cxI, 24.35), fd.gi(s, vl_L), fd.gi(s, vl_R), KH, expect=100.0)
    fd.dim_lin(s, "IN_Plate_H_84_ref", (1.95, cyI), fd.gi(s, hl_B), fd.gi(s, hl_T), KV, expect=84.0, override="(84)",
               note="reference: 44 + 40")
    fd.dim_lin(s, "IN_AxisToEdge_44", (2.68, 17.7), fd.gi(s, c_bore, C.kCenterPointIntent), fd.gi(s, hl_B), KV,
               expect=44.0, note="bearing axis to lower plate edge")
    fd.dim_lin(s, "IN_AxisToEdge_40", (13.9, 21.8), fd.gi(s, c_bore, C.kCenterPointIntent), fd.gi(s, hl_T), KV,
               expect=40.0, note="bearing axis to upper plate edge")
    fd.dim_rad(s, "IN_Corner_R14", (13.72, 14.95), a_r14, expect=14.0)
    fd.dim_dia(s, "IN_Seat_D52", (9.75, 21.45), c_bore, expect=52.0, note="oil seal seat D52 H8 through plate")
    fd.dim_dia(s, "IN_SpigotBore_D64", (12.65, 16.6), c_sb, expect=64.0, note="spigot bore D64 (hidden line)")
    fd.dim_dia(s, "IN_Spigot_OD_79.6", (10.55, 18.25), c_spig, expect=79.6, note="spigot dia (hidden line)")
    fd.dim_dia(s, "IN_Holes_4x5.5", (10.75, 15.0), c_htr, expect=5.5, override="4\u00d7\u00d85.5",
               note="4 clearance holes for M5 (bottom-right hole)")
    fd.dim_lin(s, "IN_PCD_R45_aligned", (6.78, 18.18), fd.gi(s, c_bore, C.kCenterPointIntent),
               fd.gi(s, c_hbr, C.kCenterPointIntent), KA, expect=45.0, note="axis to hole centre on R45 PCD")

    # INPUT elevation (spigot down, Z -2..0)
    x_s0 = fd.mp(VE, 0, 0, 0)
    hl_z0 = fd.hline(VE, x_s0[1], x=cxI, tol=0.03)                 # Z=0 plate back face (y=10.8)
    hl_z6 = fd.hline(VE, fd.mp(VE, 0, 0, 6)[1], x=cxI, tol=0.03)   # Z=6 plate outer face (y=11.4)
    pc_sp = fd.pseudo(VE, cxI, fd.mp(VE, 0, 0, -2)[1])             # spigot bottom silhouette (y=10.6)
    fd.dim_lin(s, "IN_Plate_T_6", (14.3, 11.1), fd.gi(s, hl_z0), fd.gi(s, hl_z6), KV, expect=6.0)
    fd.dim_lin(s, "IN_Spigot_L_2", (14.3, 10.35), fd.gi(s, pc_sp, C.kCenterPointIntent), fd.gi(s, hl_z0), KV,
               expect=2.0, note="spigot length Z -2..0")

    # labels + notes INPUT
    gn(s, 3.4, 12.35, "FRONT ELEVATION (SPIGOT ON BACK)  \u2014  SCALE 1:1", 0.22)
    gn(s, 14.78, 19.25, "ISOMETRIC \u2014 SPIGOT SIDE (0.75:1)", 0.22)
    notes_in = [
        "INPUT RETAINER \u2014 GB-103A (QTY 2)  NOTES:",
        "\u2022 MATERIAL: S235JR STEEL, ZINC PLATED.  MASS 0.311 kg.",
        "\u2022 PLATE 100 x 84 x 6, CORNER R14; PLATE CENTRED ON (0, -2): 44 FROM AXIS TO LOWER EDGE, 40 TO UPPER EDGE.",
        "\u2022 SEAL SEAT \u00d852 H8 THROUGH PLATE (6 DEEP) \u2014 PRESS FIT FOR OIL SEAL GB-115 36x52x7 (DIN 3760);",
        "   PRESS SEAL SQUARE, LIP TOWARD OIL SIDE, OUTER FACE FLUSH WITH PLATE FACE (SEAL 7 WIDE, 1 mm PROJECTS",
        "   INTO THE \u00d864 SPIGOT BORE).",
        "\u2022 SPIGOT ON BACK: \u00d879.6 / \u00d864 x 2 LONG (Z -2..0); CENTRES THE RETAINER IN THE \u00d880 H7 HOUSING",
        "   SEAT (0.2 mm RADIAL CLEARANCE); \u00d864 SPIGOT BORE CLEARS THE BEARING INNER RING / SHAFT AND THE",
        "   SEAL BODY.",
        "\u2022 4 x \u00d85.5 THROUGH HOLES ON R45 PCD AT 45\u00b0 SPACING (45/135/225/315\u00b0) FOR 4 x M5x12 SCREWS (GB-109).",
        "\u2022 MATING FACES FLAT; DEBURR AND BREAK SHARP EDGES.",
        "\u2022 THE RETAINER CLAMPS THE BEARING OUTER RING ONLY \u2014 IT MUST NOT TOUCH THE INNER RING OR THE SHAFT.",
        "\u2022 GENERAL TOLERANCES ISO 2768-mK; ISO 8015.",
    ]
    yy = 9.9
    for i, t in enumerate(notes_in):
        gn(s, 2.2, yy, t, 0.20 if i == 0 else 0.175)
        yy -= 0.42

    # ================================================================== OUTPUT
    cxO, cyO = 28.6, 19.4
    VTO = fd.add_view(s, doc_out, cxO, cyO, 1.0, C.kDefaultViewOrientation, fd.HLR, settle=0.9)
    VEO = fd.add_view(s, doc_out, cxO, 10.9, 1.0, C.kBottomViewOrientation, fd.HLR0, settle=0.9)
    isoO = fd.add_iso(s, doc_out, 37.85, 15.0, ISO_S, style=fd.SH, set_camera=False)
    print("  OUTPUT views: TOP %.2fx%.2f  ELEV %.2fx%.2f  ISO %.2fx%.2f" %
          (VTO.Width, VTO.Height, VEO.Width, VEO.Height, isoO.Width, isoO.Height))
    oax, oay = fd.mp(VTO, 0.0, 0.0, 0.0)         # output axis (28.6, 19.4)
    o_plate = fd.circle(VTO, oax, oay, r=5.3)
    o_spig = fd.circle(VTO, oax, oay, r=4.23)
    o_bore = fd.circle(VTO, oax, oay, r=2.75)     # seal seat D55 (visible, through plate)
    o_sb = fd.circle(VTO, oax, oay, r=3.5)        # spigot bore D70 (hidden, behind plate)
    oh_tl = fd.mp(VTO, -33.5877, 33.5877, 0)
    oh_br = fd.mp(VTO, 33.5877, -33.5877, 0)
    oh_bl = fd.mp(VTO, -33.5877, -33.5877, 0)
    oh_tr = fd.mp(VTO, 33.5877, 33.5877, 0)
    o_htl = fd.circle(VTO, oh_tl[0], oh_tl[1], r=0.275)
    o_hbr = fd.circle(VTO, oh_br[0], oh_br[1], r=0.275)
    o_hbl = fd.circle(VTO, oh_bl[0], oh_bl[1], r=0.275)
    o_htr = fd.circle(VTO, oh_tr[0], oh_tr[1], r=0.275)
    for cc in (o_bore, o_htl, o_hbr, o_hbl, o_htr):
        fd.crmark(s, cc)

    fd.dim_dia(s, "OUT_Plate_OD_106", (21.65, 20.25), o_plate, expect=106.0)
    fd.dim_dia(s, "OUT_Spigot_OD_84.6", (26.7, 22.2), o_spig, expect=84.6, note="spigot dia (hidden line)")
    fd.dim_dia(s, "OUT_Seat_D55", (30.35, 17.05), o_bore, expect=55.0, note="oil seal seat D55 H8 through plate")
    fd.dim_dia(s, "OUT_SpigotBore_D70", (31.8, 21.35), o_sb, expect=70.0, note="spigot bore D70 (hidden line)")
    fd.dim_dia(s, "OUT_Holes_4x5.5", (33.35, 15.1), o_hbr, expect=5.5, override="4\u00d7\u00d85.5",
               note="4 clearance holes for M5")
    fd.dim_lin(s, "OUT_PCD_R47.5_aligned", (26.88, 17.68), fd.gi(s, o_bore, C.kCenterPointIntent),
               fd.gi(s, o_hbl, C.kCenterPointIntent), KA, expect=47.5, note="axis to hole centre on R47.5 PCD")

    # OUTPUT elevation (all circular silhouettes -> pseudo circles at Z=-2, 0, +6)
    pc_m2 = fd.pseudo(VEO, cxO, fd.mp(VEO, 0, 0, -2)[1])
    pc_0 = fd.pseudo(VEO, cxO, fd.mp(VEO, 0, 0, 0)[1])
    pc_6 = fd.pseudo(VEO, cxO, fd.mp(VEO, 0, 0, 6)[1])
    fd.dim_lin(s, "OUT_Plate_T_6", (34.55, 11.05), fd.gi(s, pc_0, C.kCenterPointIntent),
               fd.gi(s, pc_6, C.kCenterPointIntent), KV, expect=6.0)
    fd.dim_lin(s, "OUT_Spigot_L_2", (34.55, 10.28), fd.gi(s, pc_m2, C.kCenterPointIntent),
               fd.gi(s, pc_0, C.kCenterPointIntent), KV, expect=2.0, note="spigot length Z -2..0")

    gn(s, 23.3, 12.2, "FRONT ELEVATION (SPIGOT ON BACK)  \u2014  SCALE 1:1", 0.22)
    gn(s, 34.95, 19.3, "ISOMETRIC \u2014 SPIGOT SIDE (0.75:1)", 0.22)
    notes_out = [
        "OUTPUT RETAINER \u2014 GB-103B (QTY 2)  NOTES:",
        "\u2022 MATERIAL: S235JR STEEL, ZINC PLATED.  MASS 0.327 kg.",
        "\u2022 PLATE \u00d8106 x 6 THICK, CENTRED ON THE BEARING AXIS.",
        "\u2022 SEAL SEAT \u00d855 H8 THROUGH PLATE (6 DEEP) \u2014 PRESS FIT FOR OIL SEAL GB-116 40x55x8 (DIN 3760);",
        "   PRESS SEAL SQUARE, LIP TOWARD OIL SIDE, OUTER FACE FLUSH WITH PLATE FACE (SEAL 8 WIDE, 2 mm PROJECTS",
        "   INTO THE \u00d870 SPIGOT BORE).",
        "\u2022 SPIGOT ON BACK: \u00d884.6 / \u00d870 x 2 LONG (Z -2..0); CENTRES THE RETAINER IN THE \u00d885 H7 HOUSING",
        "   SEAT (0.2 mm RADIAL CLEARANCE); \u00d870 SPIGOT BORE CLEARS THE BEARING INNER RING / SHAFT AND THE",
        "   SEAL BODY.",
        "\u2022 4 x \u00d85.5 THROUGH HOLES ON R47.5 PCD AT 45\u00b0 SPACING (45/135/225/315\u00b0) FOR 4 x M5x16 SCREWS (GB-110).",
        "\u2022 MATING FACES FLAT; DEBURR AND BREAK SHARP EDGES.",
        "\u2022 THE RETAINER CLAMPS THE BEARING OUTER RING ONLY \u2014 IT MUST NOT TOUCH THE INNER RING OR THE SHAFT.",
        "\u2022 GENERAL TOLERANCES ISO 2768-mK; ISO 8015.",
    ]
    yy = 10.25
    for i, t in enumerate(notes_out):
        gn(s, 21.8, yy, t, 0.20 if i == 0 else 0.175)
        yy -= 0.42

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
        "sheet": NAME, "part_no": ["GB-103A", "GB-103B"], "models": [IPT_IN, IPT_OUT],
        "files": files, "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok,
        "pdf_pages": n_pages, "pdf_size_mm": [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)],
        "iso_size_cm": {"in": [round(isoI.Width, 2), round(isoI.Height, 2)],
                        "out": [round(isoO.Width, 2), round(isoO.Height, 2)]},
    }
    with open(os.path.join(WORK, "dc_summary_retainer.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80])
    return summary


try:
    r = build()
    print("DRAW RETAINER DONE", r["dims_count"], r["dims_ok"])
except Exception:
    traceback.print_exc()
    print("DRAW RETAINER FAILED")
