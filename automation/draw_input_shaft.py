# -*- coding: utf-8 -*-
r"""
draw_input_shaft.py - Project 01 Right-Angle Gearbox (GB-100 Rev C):
manufacturing drawing for 05a_Input_Shaft.ipt (GB-105A, Worm Shaft / Input Shaft, material C45 / 1.0503).
A3 ISO, first-angle, English, mm.  Outputs: 04_Drawings/05a_Input_Shaft_Drawing.{idw,pdf,png,dims.json}
Run: python inventor_bridge.py run "output\gearbox\scripts\draw_input_shaft.py"
      (add --test after the script name to write into work\ds_test for layout iterations)

Parallel-agent safe: explicit doc/sheet handles only, the part is opened read-only and never saved.
The saved camera of the part is an END view, so the shaded isometric is taken from a work copy of the
part (work\05a_Input_Shaft_iso_ref.ipt) whose camera is primed to an isometric direction; only the
work copy is saved/closed.  Only our own drawing document is closed at the end.
"""
import sys, os, json, traceback, math, shutil
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import inv_fast_draw as fd; fd.bind(app)
import inv_drawing_kit as kit
import pymupdf
from xml.sax.saxutils import escape as _esc

KH = C.kHorizontalDimensionType
KV = C.kVerticalDimensionType
NAME = "05a_Input_Shaft_Drawing"
IPT = os.path.join(MODELS, "05a_Input_Shaft.ipt")
TEST = "--test" in sys.argv
OUT = os.path.join(WORK, "ds_test") if TEST else DRAW

X = "\u00d7"    # multiplication sign
DIA = "\u00d8"  # diameter sign
DEG = "\u00b0"
MU = "\u00b5"

# layout constants (cm, sheet coordinates from bottom-left)
CX, CY = 11.5, 18.3          # side elevation centre
EX, EY = 32.0, 18.5          # end view centre
ISOX, ISOY, ISO_S = 33.2, 9.3, 0.6

VIEWS = {}


def gn(s, x, y, text, size=0.20):
    txt = "<StyleOverride FontSize='%s'>%s</StyleOverride>" % (size, _esc(str(text)))
    try:
        s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)
    except Exception as e:
        print("  gn warn", str(e)[:80], str(text)[:40])


def build():
    fd.reset_manifest(NAME, NAME)
    if not TEST:
        for ext in (".idw", ".pdf", ".png", ".dims.json"):
            p = os.path.join(DRAW, NAME + ext)
            if os.path.exists(p):
                raise RuntimeError("refusing to overwrite existing deliverable: " + p)

    # ------------------------------------------------------------------ part (read-only)
    doc = open_doc(app, IPT, True)
    comp = doc.ComponentDefinition
    mass = comp.MassProperties.Mass
    vol = comp.MassProperties.Volume
    print("  PART mass %.4f kg  vol %.3f cm3" % (mass, vol))

    # ------------------------------------------------------------------ iso camera on a WORK COPY only
    iso_doc = None
    iso_copy = os.path.join(WORK, "05a_Input_Shaft_iso_ref.ipt")
    try:
        if os.path.exists(iso_copy):
            os.remove(iso_copy)
        shutil.copy2(IPT, iso_copy)
        iso_doc = open_doc(app, iso_copy, True)
        try:
            iso_doc.Activate()
        except Exception as e:
            print("  iso copy activate warn", str(e)[:90])
        iso_view(app, (1.0, -1.0, 0.60), up=(-1.0, -1.0, 1.0))
        iso_doc.Save()
        print("  iso camera primed on work copy (original part untouched)")
    except Exception:
        traceback.print_exc()
        iso_doc = None

    d = None
    try:
        d, s = fd.new_sheet("WORM SHAFT (INPUT SHAFT) - GB-105A", "GB-105A",
                            "Worm Shaft GB-105A - C45 (1.0503) - stepped shaft 172 long, dia48 collars, "
                            "dia40 k6 bearing seats, dia36 h11 seal journals, dia18 relief necks, "
                            "integral 2-start LH worm m=2 z1=2 d1=24 da1=28 df1=19.2",
                            rev="C", author="Taha Zare")
        try:
            dps = d.PropertySets.Item("Design Tracking Properties")
            for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Gearbox"),
                         ("Keywords", "Gearbox; Worm Shaft; Input Shaft; GB-105A; C45; ISO; First Angle")]:
                try:
                    dps.Item(k).Value = v
                except Exception:
                    pass
        except Exception:
            pass
        try:
            d.Activate()
        except Exception as e:
            print("  drawing activate warn", str(e)[:80])

        # ------------------------------------------------------------------ header
        gn(s, 2.2, 28.15, "WORM SHAFT  (INPUT SHAFT)  (GB-105A)  \u2014  GEARBOX GB-100", 0.46)
        gn(s, 2.2, 27.45, "MATERIAL: C45 (1.0503) STEEL, CAD MASS 1.329 kg  |  ISO 2768-mK  |  ISO 8015  |  "
                          "FIRST ANGLE PROJECTION  |  UNITS: mm  |  ORTHOGRAPHIC SCALE 1:1  |  ISOMETRIC 0.6:1", 0.22)

        # ================================================================== 1. SIDE ELEVATION
        # kLeftViewOrientation: Z horizontal (+Z to the right), Y up -> shaft axis horizontal.
        VE = fd.add_view(s, doc, CX, CY, 1.0, C.kLeftViewOrientation, fd.HLR0, settle=1.0)
        VIEWS["ELEV"] = VE
        print("  ELEV W=%.3f H=%.3f pos=(%.2f,%.2f)" % (VE.Width, VE.Height, VE.Position.X, VE.Position.Y))
        x_zp = fd.mp(VE, 0, 0, 86)[0]
        x_zm = fd.mp(VE, 0, 0, -86)[0]
        print("    mp z+86 -> %.3f, z-86 -> %.3f" % (x_zp, x_zm))
        SIGN = 1.0 if x_zp > x_zm else -1.0

        def sx(z):
            return CX + SIGN * z / 10.0

        # edge-on pseudo circles (shaft circles at each Z plane)
        ZS = [86, 85, 68, 50, 44, 24, -24, -44, -50, -68, -85, -86]
        PC = {}
        for z in ZS:
            PC[z] = fd.pseudo(VE, sx(z), CY, tol=0.05)
        # worm end faces (Z = +/-14): arc centres lie on the axis
        A_WP = fd.arc(VE, sx(14), CY, r=0.895, tol=0.05, tolrad=0.03)
        A_WM = fd.arc(VE, sx(-14), CY, r=0.3334, tol=0.05, tolrad=0.03)

        def i_pc(z):
            return fd.gi(s, PC[z])

        def i_b(z):
            """boundary intent at axial plane z (edge-on circle, or worm-end arc centre)."""
            if z == 14:
                return fd.gi(s, A_WP, C.kCenterPointIntent)
            if z == -14:
                return fd.gi(s, A_WM, C.kCenterPointIntent)
            return i_pc(z)

        # overall length
        fd.dim_lin(s, "IS_Overall_172", (CX, 25.05), i_pc(86), i_pc(-86), KH, expect=172.0,
                   note="overall length 172 (Z -86..+86)")
        # full axial step chain (one row; +Z end on the sheet right)
        Y_CH = 22.55
        chain = [
            ("IS_Len_18_SealR", 86, 68, 18.0, "seal journal right 18 (dia36 h11, outer)"),
            ("IS_Len_18_SeatR", 68, 50, 18.0, "bearing seat right 18 (dia40 k6)"),
            ("IS_Len_6_CollarR", 50, 44, 6.0, "collar width right 6 (dia48)"),
            ("IS_Len_20_JourR", 44, 24, 20.0, "intermediate journal right 20 (dia40)"),
            ("IS_Len_10_NeckR", 24, 14, 10.0, "relief neck right 10 (dia18)"),
            ("IS_Len_28_Worm", 14, -14, 28.0, "worm threaded length 28 (Z -14..+14)"),
            ("IS_Len_10_NeckL", -14, -24, 10.0, "relief neck left 10 (dia18)"),
            ("IS_Len_20_JourL", -24, -44, 20.0, "intermediate journal left 20 (dia40)"),
            ("IS_Len_6_CollarL", -44, -50, 6.0, "collar width left 6 (dia48)"),
            ("IS_Len_18_SeatL", -50, -68, 18.0, "bearing seat left 18 (dia40 k6)"),
            ("IS_Len_18_SealL", -68, -86, 18.0, "seal journal left 18 (dia36 h11, outer)"),
        ]
        for tag, z0, z1, exp, note in chain:
            fd.dim_lin(s, tag, (0.5 * (sx(z0) + sx(z1)), Y_CH), i_b(z0), i_b(z1), KH, expect=exp, note=note)

        # chamfer 1 x 45 deg at the right end (Z=+86 face -> Z=+85 chamfer circle; drawn on the LEFT end sheet-side)
        # left end on sheet = Z = -86: use the -86 / -85 pseudo circles at pos x=2.3
        fd.dim_lin(s, "IS_Chamfer_1x45", (2.3, 14.55), i_pc(-86), i_pc(-85), KH, expect=1.0,
                   override="1" + X + "45" + DEG, note="end chamfer 1x45 deg (both ends, axial leg)")

        # centre line along the shaft axis (view sketch, long-dash-dotted)
        try:
            sk = VE.Sketches.Add()
            sk.Edit()
            l_c = sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(-8.8, 0.0), tg.CreatePoint2d(8.8, 0.0))
            l_c.LineType = C.kLongDashDottedLineType
            sk.ExitEdit()
            time.sleep(0.4)
        except Exception as e:
            print("  elev centreline warn", str(e)[:100])

        # worm tip diameter da1 = 28 is dimensioned in the END VIEW (hidden r=1.4 tip arc of the worm)

        # ================================================================== 2. END VIEW (from +Z end)
        VN = fd.add_view(s, doc, EX, EY, 1.0, C.kFrontViewOrientation, fd.HLR, settle=1.5)
        VIEWS["END"] = VN
        print("  END W=%.3f H=%.3f pos=(%.2f,%.2f)" % (VN.Width, VN.Height, VN.Position.X, VN.Position.Y))
        c48 = fd.circle(VN, EX, EY, r=2.4)
        c40 = fd.circle(VN, EX, EY, r=2.0)
        c36 = fd.circle(VN, EX, EY, r=1.8)
        c18 = fd.circle(VN, EX, EY, r=0.9)
        fd.crmark(s, c48)

        # ---- diameter callouts (leaders around the end view)
        fd.dim_dia(s, "IS_Dia_2x48", (EX - 6.2, EY + 3.65), c48, expect=48.0,
                   override="2" + X + DIA + "48", note="collars 2x dia48, bearing inner-ring abutment")
        fd.dim_dia(s, "IS_Dia_2x40_k6", (EX - 8.3, EY + 1.55), c40, expect=40.0,
                   override="2" + X + DIA + "40 k6", note="bearing seats 2x dia40 k6, Ra 0.8")
        fd.dim_dia(s, "IS_Dia_2x40_Journals", (EX - 8.5, EY - 1.85), c40, expect=40.0,
                   override="2" + X + DIA + "40 (JOURNALS)", note="intermediate journals 2x dia40, L = 20 each")
        fd.dim_dia(s, "IS_Dia_2x36_h11", (EX + 4.0, EY + 3.45), c36, expect=36.0,
                   override="2" + X + DIA + "36 h11", note="seal journals 2x dia36 h11, Ra 0.4 plunge-ground")
        fd.dim_dia(s, "IS_Dia_2x18", (EX + 3.9, EY - 2.35), c18, expect=18.0,
                   override="2" + X + DIA + "18", note="relief necks 2x dia18 (hidden circle, each L = 10)")
        # ---- worm tip diameter da1 = 28: hidden r=1.4 arc of the worm tip lands in the end view
        a_tip = fd.arc(VN, EX, EY, r=1.4, mid=(EX + 1.39, EY + 0.19), tol=0.05, tolrad=0.02)
        fd.dim_dia(s, "IS_Worm_Tip_28", (EX + 6.9, EY + 0.1), a_tip, expect=28.0,
                   override=DIA + "28", note="worm tip diameter da1 = 28 (hidden tip arc, end view); over tip lands")

        # ================================================================== 3. ISOMETRIC (shaded)
        try:
            iso_src = iso_doc if iso_doc is not None else doc
            iso = fd.add_iso(s, iso_src, ISOX, ISOY, ISO_S, style=fd.SH, set_camera=False)
            VIEWS["ISO"] = iso
            print("  ISO W=%.3f H=%.3f pos=(%.2f,%.2f)" % (iso.Width, iso.Height, iso.Position.X, iso.Position.Y))
        except Exception:
            traceback.print_exc()
            iso = None
        try:
            d.Activate()
        except Exception as e:
            print("  drawing re-activate warn", str(e)[:80])

        # ================================================================== labels
        gn(s, 3.3, 13.25, "SIDE ELEVATION  \u2014  SCALE 1:1", 0.23)
        gn(s, EX - 9.0, 14.85, "END VIEW (FROM +Z END)  \u2014  SCALE 1:1", 0.23)
        gn(s, 27.6, 13.3, "ISOMETRIC VIEW  \u2014  SCALE 0.6:1 (SHADED)", 0.23)

        # ================================================================== notes (bottom-left)
        notes = [
            "TECHNICAL REQUIREMENTS / NOTES:",
            "1. MATERIAL: C45 (1.0503) STEEL, QUENCHED AND TEMPERED. CAD MASS 1.329 kg. QUANTITY: 1 OFF.",
            "2. GENERAL TOLERANCES: ISO 2768-mK. INDEPENDENCY PRINCIPLE ISO 8015. ALL DIMENSIONS IN mm.",
            "3. BEARING SEATS 2" + X + " " + DIA + "40 k6 (L = 18, Z +50..+68 AND -68..-50): Ra 0.8 " + MU + "m;",
            "   COLLARS 2" + X + " " + DIA + "48 ABUT THE BEARING INNER RINGS AXIALLY; INTERMEDIATE JOURNALS 2" + X + " " + DIA + "40 (L = 20);",
            "   RELIEF NECKS 2" + X + " " + DIA + "18 (L = 10) CLEAR THE BEARING INNER RINGS / SEAL TOOLS.",
            "4. SEAL JOURNALS 2" + X + " " + DIA + "36 h11 (OUTER 18 AT EACH END, Z -86..-68 AND +68..+86): Ra 0.4 " + MU + "m,",
            "   PLUNGE-GROUND WITHOUT HELICAL LEAD.",
            "5. BOTH END CHAMFERS 1 " + X + " 45" + DEG + " (" + DIA + "36 ENDS). DEBURR AND BREAK SHARP EDGES.",
            "6. INTEGRAL WORM: 2-START LEFT-HAND, m = 2, d1 = 24, da1 = 28, df1 = 19.2 (SEE WORM DATA TABLE).",
            "   THE CAD MODEL USES A SIMPLIFIED COIL-GROOVE REPRESENTATION OF THE THREAD; FLANK GEOMETRY AND CONTACT",
            "   ANALYSIS SEE 06_Analysis TCA REPORT. WORM WHEEL GB-113 (z2 = 20), CENTRE DISTANCE a = 68.",
            "7. DO NOT SCALE DRAWING.  REV C.",
        ]
        yy = 11.55
        for i, t in enumerate(notes):
            gn(s, 2.2, yy, t, 0.20 if i == 0 else 0.185)
            yy -= 0.44

        # ================================================================== worm data table
        wx, wy, ws = 20.7, 12.35, 0.41
        tbl = [
            ("WORM DATA (INTEGRAL WORM, GB-105A):", 0.20),
            ("AXIAL MODULE  m = 2.000", 0.18),
            ("NUMBER OF STARTS  z1 = 2", 0.18),
            ("DIAMETRAL QUOTIENT  q = 12.0", 0.18),
            ("PITCH DIA  d1 = 24.000  (REF)", 0.18),
            ("TIP DIA  da1 = 28.000", 0.18),
            ("ROOT DIA  df1 = 19.200  (REF)", 0.18),
            ("LEAD ANGLE  9.4623" + DEG, 0.18),
            ("LEAD  pz = 12.566 mm", 0.18),
            ("AXIAL PITCH  px = 6.283 mm", 0.18),
            ("PRESSURE ANGLE  20" + DEG + " (AXIAL)", 0.18),
            ("HAND OF HELIX  LEFT-HAND (LH)", 0.18),
            ("THREAD LENGTH  L = 28", 0.18),
            ("MATING WHEEL  GB-113, z2 = 20", 0.18),
            ("CENTRE DISTANCE  a = 68.000", 0.18),
        ]
        for i, (t, sz) in enumerate(tbl):
            gn(s, wx, wy - i * ws, t, sz)

        # ================================================================== export
        files = fd.export_sheet(d, OUT, NAME)
        ok = fd.manifest_ok()
        pd = pymupdf.open(files["pdf"])
        n_pages = pd.page_count
        pg = pd[0].rect
        pd.close()
        # enrich the manifest with title-block metadata
        mp_path = os.path.join(OUT, NAME + ".dims.json")
        with open(mp_path, "r", encoding="utf-8") as fh:
            man = json.load(fh)
        man["title"] = "WORM SHAFT (INPUT SHAFT) - GB-105A"
        man["part_no"] = "GB-105A"
        man["part_name"] = "Worm Shaft (Input Shaft)"
        man["rev"] = "C"
        man["material"] = "C45 (1.0503)"
        man["mass_kg"] = round(float(mass), 3)
        man["volume_cm3"] = round(float(vol), 2)
        man["model"] = IPT
        man["pdf_pages"] = n_pages
        man["pdf_size_mm"] = [round(pg.width * 25.4 / 72.0, 1), round(pg.height * 25.4 / 72.0, 1)]
        with open(mp_path, "w", encoding="utf-8") as fh:
            json.dump(man, fh, indent=2, ensure_ascii=False)
        print("  DIMS:", len(fd._MANIFEST["dims"]), "ALL_OK:", ok, "PDF pages:", n_pages,
              "size: %.1f x %.1f mm" % (pg.width * 25.4 / 72.0, pg.height * 25.4 / 72.0))
        summary = {
            "sheet": NAME, "part_no": "GB-105A", "model": IPT, "files": files,
            "dims_count": len(fd._MANIFEST["dims"]), "dims_ok": ok, "pdf_pages": n_pages,
            "pdf_size_mm": man["pdf_size_mm"],
            "iso_size_cm": None if iso is None else [round(iso.Width, 2), round(iso.Height, 2)],
            "test": TEST,
        }
        if not TEST:
            with open(os.path.join(WORK, "dc_summary_input_shaft.json"), "w", encoding="utf-8") as fh:
                json.dump(summary, fh, indent=2)
        return summary
    finally:
        # dump curves for inspection (no-op on success, useful when tuning)
        try:
            if VIEWS:
                fd.dump_views(os.path.join(WORK, "ds_05a_views.json"), VIEWS)
        except Exception as e:
            print("  dump warn", str(e)[:80])
        if d is not None:
            try:
                d.Close(True)
            except Exception as e:
                print("  close drawing warn", str(e)[:80])
        if iso_doc is not None:
            try:
                iso_doc.Close(True)
            except Exception as e:
                print("  close iso copy warn", str(e)[:80])


try:
    r = build()
    print("DRAW INPUT SHAFT DONE", r["dims_count"], r["dims_ok"])
except Exception as ex:
    traceback.print_exc()
    try:
        if VIEWS:
            fd.dump_views(os.path.join(WORK, "fail_05a_Input_Shaft.json"), VIEWS)
    except Exception:
        pass
    print("DRAW INPUT SHAFT FAILED")
