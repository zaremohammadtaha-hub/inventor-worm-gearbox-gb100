# -*- coding: utf-8 -*-
r"""
draw_output_shaft.py - Project 01 Right-Angle Gearbox (GB-100 Rev C):
manufacturing drawing for 05b_Output_Shaft.ipt (GB-105B, Output Shaft, material C45 / 1.0503).
A3 ISO, first-angle, English, mm.  Outputs: 04_Drawings/05b_Output_Shaft_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\gearbox\scripts\draw_output_shaft.py"
Parallel-agent safe: explicit doc/sheet handles only, iso camera already saved in the part doc,
part is opened read-only (never saved / never closed here), only our own drawing is closed.
"""
import sys, os, json, traceback, math
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import inv_fast_draw as fd; fd.bind(app)
import inv_drawing_kit as kit
import pymupdf
from xml.sax.saxutils import escape as _esc

KH = C.kHorizontalDimensionType
KV = C.kVerticalDimensionType
NAME = "05b_Output_Shaft_Drawing"
IPT = os.path.join(MODELS, "05b_Output_Shaft.ipt")

X = "\u00d7"   # multiplication sign
DIA = "\u00d8"  # diameter sign
DEG = "\u00b0"


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


VIEWS = {}


def build():
    fd.reset_manifest(NAME, NAME)
    doc = open_doc(app, IPT, True)
    comp = doc.ComponentDefinition
    print("  PART mass %.4f kg  vol %.3f cm3" % (comp.MassProperties.Mass, comp.MassProperties.Volume))

    d, s = fd.new_sheet("OUTPUT SHAFT - GB-105B", "GB-105B",
                        "Output Shaft GB-105B - C45 (1.0503) - stepped shaft 164 long, dia54 collars, "
                        "dia45 k6 bearing seats, dia26 k6 wheel seat with 8N9 x 4 x 16 keyseat, 2x dia40 h11 seal journals",
                        rev="C", author="Taha Zare")
    try:
        dps = d.PropertySets.Item("Design Tracking Properties")
        for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                     ("Keywords", "Gearbox; Output Shaft; GB-105B; C45; ISO; First Angle")]:
            try:
                dps.Item(k).Value = v
            except Exception:
                pass
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    gn(s, 2.2, 28.15, "OUTPUT SHAFT  (GB-105B)  \u2014  GEARBOX GB-100", 0.46)
    gn(s, 2.2, 27.45, "MATERIAL: C45 (1.0503) STEEL, CAD MASS 1.667 kg  |  ISO 2768-mK  |  ISO 8015  |  "
                      "FIRST ANGLE PROJECTION  |  UNITS: mm  |  ORTHOGRAPHIC SCALE 1:1  |  ISOMETRIC 0.5:1", 0.22)

    # ================================================================== 1. SIDE ELEVATION
    # kBottom orientation: X horizontal, +Z up, viewed from the keyseat side (-Y) -> keyseat VISIBLE.
    # Rotated 90 deg clockwise: +Z points right, +X points down (keyseat 8 wide x 16 long centred on axis).
    CX, CY = 11.5, 18.3
    VE = fd.add_view(s, doc, CX, CY, 1.0, C.kBottomViewOrientation, fd.HLR0, settle=1.0)
    VE.RotateByAngle(math.radians(90.0), True)
    time.sleep(1.0)
    VIEWS["ELEV"] = VE
    print("  ELEV W=%.3f H=%.3f pos=(%.2f,%.2f)" % (VE.Width, VE.Height, VE.Position.X, VE.Position.Y))
    for z in (-82, 82):
        print("    mp z=%+d -> (%.3f, %.3f)" % (z, fd.mp(VE, 0, 0, z)[0], fd.mp(VE, 0, 0, z)[1]))

    # ---- radial dims (pseudo circles = edge-on shaft circles at each Z plane)
    ZS = [-82, -58, -39, -33, -14, -10, 10, 14, 33, 39, 58, 82]
    PC = {}
    for z in ZS + [-81]:
        PC[z] = fd.pseudo(VE, CX + z / 10.0, CY, tol=0.05)

    def i_pc(z):
        return fd.gi(s, PC[z])

    # overall length
    fd.dim_lin(s, "OS_Overall_164", (CX, 25.35), i_pc(-82), i_pc(82), KH, expect=164.0,
               note="overall length 164 (Z -82..+82)")
    # axial step chain, row A (all except the two 4 mm shoulders)
    Y_CH = 22.55
    chainA = [
        ("OS_Len_24_L", -82, -58, 24.0, "seal journal length left 24"),
        ("OS_Len_19_L1", -58, -39, 19.0, "bearing seat length left 19 (dia45 k6)"),
        ("OS_Len_6_L", -39, -33, 6.0, "collar width left 6"),
        ("OS_Len_19_L2", -33, -14, 19.0, "intermediate journal left 19"),
        ("OS_Len_20_Wheel", -10, 10, 20.0, "wheel seat length 20 (dia26 k6)"),
        ("OS_Len_19_R1", 14, 33, 19.0, "intermediate journal right 19"),
        ("OS_Len_6_R", 33, 39, 6.0, "collar width right 6"),
        ("OS_Len_19_R2", 39, 58, 19.0, "bearing seat length right 19 (dia45 k6)"),
        ("OS_Len_24_R", 58, 82, 24.0, "seal journal length right 24"),
    ]
    for tag, z0, z1, exp, note in chainA:
        fd.dim_lin(s, tag, (0.5 * (CX + z0 / 10.0 + CX + z1 / 10.0), Y_CH), i_pc(z0), i_pc(z1), KH,
                   expect=exp, note=note)
    # the two 4 mm shoulders (staggered one row higher: segments are only 4 mm wide)
    Y_CH2 = 23.65
    fd.dim_lin(s, "OS_Len_4_L", (CX - 1.2, Y_CH2), i_pc(-14), i_pc(-10), KH, expect=4.0,
               note="dia32 shoulder width left 4")
    fd.dim_lin(s, "OS_Len_4_R", (CX + 1.2, Y_CH2), i_pc(10), i_pc(14), KH, expect=4.0,
               note="dia32 shoulder width right 4")

    # ---- keyseat length 16 (end walls are edge-on pseudo arcs on the diameter 26 seat)
    a_k1 = fd.arc(VE, CX - 0.8, CY, r=0.4, tol=0.05, tolrad=0.05)
    a_k2 = fd.arc(VE, CX + 0.8, CY, r=0.4, tol=0.05, tolrad=0.05)
    fd.dim_lin(s, "OS_Keyseat_L_16", (CX, 14.05), fd.gi(s, a_k1), fd.gi(s, a_k2), KH, expect=16.0,
               note="keyseat length 16 (Z -8..+8), ends milled square")

    # ---- chamfer 1 x 45 deg at the left end (axial leg between Z=-82 face and Z=-81 cone edge)
    pc_m82 = fd.pseudo(VE, CX - 8.2, CY, tol=0.05)
    pc_m81 = fd.pseudo(VE, CX - 8.1, CY, tol=0.05)
    fd.dim_lin(s, "OS_Chamfer_1x45", (2.25, 14.45), fd.gi(s, pc_m82), fd.gi(s, pc_m81), KH, expect=1.0,
               override="1" + X + "45" + DEG, note="chamfer 1x45 deg both ends (axial leg)")

    # ---- centre line along the shaft axis (view sketch, long-dash-dotted)
    try:
        sk = VE.Sketches.Add()
        sk.Edit()
        l_c = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(-8.75, 0.0), tg.CreatePoint2d(8.75, 0.0))
        l_c.LineType = C.kLongDashDottedLineType
        sk.ExitEdit()
        time.sleep(0.4)
    except Exception as e:
        print("  elev centreline warn", str(e)[:100])

    # ================================================================== 2. END VIEW
    EX, EY = 30.2, 18.6
    VN = fd.add_view(s, doc, EX, EY, 1.0, C.kDefaultViewOrientation, fd.HLR, settle=1.2)
    VIEWS["END"] = VN
    print("  END W=%.3f H=%.3f pos=(%.2f,%.2f)" % (VN.Width, VN.Height, VN.Position.X, VN.Position.Y))
    c54 = fd.circle(VN, EX, EY, r=2.7)
    c45 = fd.circle(VN, EX, EY, r=2.25)
    c40 = fd.circle(VN, EX, EY, r=2.0)
    c38 = fd.circle(VN, EX, EY, r=1.9)
    c32 = fd.circle(VN, EX, EY, r=1.6)
    c26 = fd.circle(VN, EX, EY, r=1.3)
    v_kl = fd.vline(VN, EX - 0.4, y=EY - 1.05, tol=0.03)
    v_kr = fd.vline(VN, EX + 0.4, y=EY - 1.05, tol=0.03)
    h_floor = fd.hline(VN, EY - 0.9, x=EX, tol=0.03)
    fd.crmark(s, c54)

    # ---- diameter callouts (leaders around the end view)
    fd.dim_dia(s, "OS_Dia_2x54", (23.85, 22.15), c54, expect=54.0,
               override="2" + X + DIA + "54", note="collars 2x dia54, bearing inner-ring abutment")
    fd.dim_dia(s, "OS_Dia_2x45_k6", (21.95, 20.15), c45, expect=45.0,
               override="2" + X + DIA + "45 k6", note="bearing seats 2x dia45 k6, Ra 0.8")
    fd.dim_dia(s, "OS_Dia_4x40_h11", (34.25, 21.95), c40, expect=40.0,
               override="4" + X + DIA + "40 h11", note="2 seal journals (outer, Ra 0.4) + 2 intermediate journals")
    fd.dim_dia(s, "OS_Dia_2x32", (21.9, 15.95), c32, expect=32.0,
               override="2" + X + DIA + "32", note="shoulders 2x dia32, wheel axial location")
    fd.dim_dia(s, "OS_Dia_26_k6", (33.85, 16.25), c26, expect=26.0,
               override=DIA + "26 k6", note="wheel seat dia26 k6, Ra 1.6")

    # ---- keyseat width 8 N9 (between the two hidden slot walls) and across 22 (floor -> opposite dia26)
    fd.dim_lin(s, "OS_Keyseat_W_8N9", (EX, 14.62), fd.gi(s, v_kl), fd.gi(s, v_kr), KH, expect=8.0,
               override="8 N9", note="keyseat width 8 N9 (X -4..+4), DIN 6885")
    # linear dims attach to the circle centre -> dimension floor-to-axis = 9 (checked);
    # across distance (22) and depth (4.0 = 13 - 9) are stated in the note / notes block.
    fd.dim_lin(s, "OS_Keyseat_AxisToFloor_9", (34.55, 0.5 * ((EY - 0.9) + EY)),
               fd.gi(s, h_floor), fd.gi(s, c26, C.kCenterPointIntent), KV, expect=9.0,
               note="keyseat floor (-9) to shaft axis = 9 -> across 22 (13+9), depth 4.0 (13-9)")

    # ================================================================== 3. ISOMETRIC
    ISO_S = 0.5
    iso = fd.add_iso(s, doc, 33.2, 9.4, ISO_S, style=fd.SH, set_camera=False)
    VIEWS["ISO"] = iso
    print("  ISO W=%.3f H=%.3f pos=(%.2f,%.2f)" % (iso.Width, iso.Height, iso.Position.X, iso.Position.Y))

    # ================================================================== labels
    gn(s, 3.3, 13.25, "SIDE ELEVATION (VIEWED FROM KEYSEAT SIDE, -Y)  \u2014  SCALE 1:1", 0.23)
    gn(s, 22.0, 13.35, "END VIEW (FROM +Z END)  \u2014  SCALE 1:1", 0.23)
    gn(s, 26.9, 12.15, "ISOMETRIC VIEW  \u2014  SCALE 0.5:1 (SHADED)", 0.23)

    # ================================================================== notes
    notes = [
        "TECHNICAL REQUIREMENTS / NOTES:",
        "1. MATERIAL: C45 (1.0503) STEEL. CAD MASS 1.667 kg. QUANTITY: 1 OFF.",
        "2. GENERAL TOLERANCES: ISO 2768-mK. INDEPENDENCY PRINCIPLE ISO 8015. ALL DIMENSIONS IN mm.",
        "3. BEARING SEATS 2" + X + " " + DIA + "45 k6 (L = 19): Ra 0.8 \u00b5m; COLLARS 2" + X + " " + DIA + "54 ABUT THE BEARING INNER RINGS;",
        "   SHOULDERS 2" + X + " " + DIA + "32 LOCATE THE WHEEL AXIALLY; INTERMEDIATE JOURNALS 2" + X + " " + DIA + "40 h11.",
        "4. WHEEL SEAT " + DIA + "26 k6 (L = 20): Ra 1.6 \u00b5m.",
        "5. SEAL JOURNALS 2" + X + " " + DIA + "40 h11 (OUTER 24 AT EACH END, Z -82..-58 AND +58..+82): Ra 0.4 \u00b5m,",
        "   PLUNGE-GROUND WITHOUT HELICAL LEAD.",
        "6. KEYSEAT ON WHEEL SEAT: 8 N9 (WIDTH) " + X + " 4.0 DEEP " + X + " 16 LONG PER DIN 6885 (FLOOR 22 ACROSS FROM OPPOSITE",
        "   " + DIA + "26 SURFACE, 9 FROM AXIS); ENDS MILLED \u2014 SQUARE IN CAD, ROUNDED CUTTER ENDS PERMISSIBLE. KEY GB-114 8" + X + "7" + X + "16.",
        "7. CHAMFERS 1 " + X + " 45" + DEG + " AT BOTH ENDS (" + DIA + "40). DEBURR AND BREAK SHARP EDGES.",
        "8. WHEEL GB-113 (BORE " + DIA + "26 WITH KEYWAY 8" + X + "3.3) MOUNTS ON THE " + DIA + "26 k6 SEAT BETWEEN THE " + DIA + "32 SHOULDERS.",
        "9. DO NOT SCALE DRAWING.  REV C.",
    ]
    yy = 11.55
    for i, t in enumerate(notes):
        gn(s, 2.2, yy, t, 0.20 if i == 0 else 0.185)
        yy -= 0.44

    # ================================================================== export
    files = fd.export_sheet(d, DRAW, NAME)
    ok = fd.manifest_ok()
    pd = pymupdf.open(files["pdf"])
    n_pages = pd.page_count
    pg = pd[0].rect
    pd.close()
    # enrich the manifest with title-block metadata
    mp_path = os.path.join(DRAW, NAME + ".dims.json")
    with open(mp_path, "r", encoding="utf-8") as fh:
        man = json.load(fh)
    man["title"] = "OUTPUT SHAFT - GB-105B"
    man["part_no"] = "GB-105B"
    man["part_name"] = "Output Shaft"
    man["rev"] = "C"
    man["material"] = "C45 (1.0503)"
    man["mass_kg"] = 1.667
    man["model"] = IPT
    man["pdf_pages"] = n_pages
    man["pdf_size_mm"] = [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)]
    with open(mp_path, "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=2, ensure_ascii=False)
    print("  DIMS:", len(fd._MANIFEST["dims"]), "ALL_OK:", ok, "PDF pages:", n_pages,
          "size: %.1f x %.1f mm" % (pg.width * 25.4 / 72.0, pg.height * 25.4 / 72.0))
    summary = {
        "sheet": NAME, "part_no": "GB-105B", "model": IPT, "files": files,
        "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok, "pdf_pages": n_pages,
        "pdf_size_mm": man["pdf_size_mm"],
        "iso_size_cm": [round(iso.Width, 2), round(iso.Height, 2)],
    }
    with open(os.path.join(WORK, "dc_summary_output_shaft.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    try:
        d.Close(True)
    except Exception as e:
        print("  close warn", str(e)[:80])
    return summary


try:
    r = build()
    print("DRAW OUTPUT SHAFT DONE", r["dims_count"], r["dims_ok"])
except Exception as ex:
    traceback.print_exc()
    try:
        if VIEWS:
            fd.dump_views(os.path.join(WORK, "fail_05b_Output_Shaft.json"), VIEWS)
    except Exception:
        pass
    print("DRAW OUTPUT SHAFT FAILED")
