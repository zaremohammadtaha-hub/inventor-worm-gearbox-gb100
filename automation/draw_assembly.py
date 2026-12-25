# -*- coding: utf-8 -*-
"""draw_assembly.py - GB-100 Main Assembly DRAWING (A2, 2 sheets in one IDW).

Sheet 1: General arrangement - front / side / top views (scale 1:2), SECTION A-A (plane Y=0,
         cut from the top view, full section incl. input shaft, 6208 bearings, retainers, cover,
         gasket, drain plug), shaded isometric, checked key dimensions, shaft direction labels,
         assembly notes + engineering data.
Sheet 2: Exploded view (shaded isometric of Exploded_Display.iam) + balloons 1..15, BOM table
         (ITEM | PART No | DESCRIPTION | QTY | MATERIAL, rows 1..15 from placements.json),
         front elevation of exploded display (balloon 5 for the gasket, hidden in the iso).

Run (workdir <WORKSPACE>):
  python inventor_bridge.py run "output\\gearbox\\scripts\\draw_assembly.py"

Rules honoured: no ActiveDocument / ActiveView / iso_view / snapshot / close_all / CommandManager.
Only explicit doc/sheet handles. Does NOT modify the assembly or parts (read-only views).
"""
import sys, os, json, time, math
from xml.sax.saxutils import escape as _esc

ROOT = r"<WORKSPACE>"
sys.path.insert(0, os.path.join(ROOT, "output", "gearbox", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "gear_pump"))
from inv_helpers import *          # noqa
from gb_common import *            # noqa  (GB, DRAW, WORK, ASSY, ASSY paths, read_placements)
import inv_fast_draw as fd
import dwg_common as dc
import pymupdf
from PIL import Image, ImageDraw

fd.bind(app)

MAIN = os.path.join(ASSY, "00_Main_Assembly.iam")
EXP = os.path.join(ASSY, "Exploded_Display.iam")
OUT_IDW = os.path.join(DRAW, "00_Main_Assembly_Drawing.idw")
OUT_PDF = os.path.join(DRAW, "00_Main_Assembly_Drawing.pdf")
OUT_PNG1 = os.path.join(DRAW, "00_Main_Assembly_Drawing_s1.png")
OUT_PNG2 = os.path.join(DRAW, "00_Main_Assembly_Drawing_s2.png")
OUT_DIMS = os.path.join(DRAW, "00_Main_Assembly_Drawing.dims.json")
TMP_DIR = os.path.join(WORK, "da_tmp")
os.makedirs(TMP_DIR, exist_ok=True)
REPORT = os.path.join(WORK, "da_report.json")

REPORT_DATA = {"sheets": [], "balloons": [], "bom_rows": [], "dims": [], "views": {}, "issues": [], "assumptions": []}


def log(*a):
    print(*a)


# --------------------------------------------------------------------------- docs
def find_open(path, cls=None):
    ap = os.path.normcase(os.path.abspath(path))
    for i in range(1, app.Documents.Count + 1):
        try:
            d0 = app.Documents.Item(i)
            if os.path.normcase(os.path.abspath(d0.FullFileName)) == ap:
                return cast(d0, cls) if cls else d0
        except Exception:
            pass
    return None


def close_leftovers():
    """Close only MY leftover documents (probe drawings / previous run of this drawing)."""
    for i in range(app.Documents.Count, 0, -1):
        try:
            d0 = app.Documents.Item(i)
            nm = d0.DisplayName
            fn = os.path.normcase(os.path.abspath(d0.FullFileName or ""))
            if nm.upper().startswith("PROBE") or fn == os.path.normcase(os.path.abspath(OUT_IDW)):
                d0.Close(True)
                log("  closed leftover:", nm)
        except Exception:
            pass


close_leftovers()

mainDoc = find_open(MAIN, "AssemblyDocument")
if mainDoc is None:
    mainDoc = cast(app.Documents.Open(MAIN, True), "AssemblyDocument")
    time.sleep(1.0)
expDoc = find_open(EXP, "AssemblyDocument")
exp_opened = False
if expDoc is None:
    expDoc = cast(app.Documents.Open(EXP, True), "AssemblyDocument")
    exp_opened = True
    time.sleep(1.2)
log("docs: main=%s exp=%s (opened now: %s)" % (mainDoc is not None, expDoc is not None, exp_opened))

PL = read_placements()
BOM = PL["bom"]
assert len(BOM) == 19 and [b["item"] for b in BOM] == list(range(1, 20)), "BOM must be 19 items in order"
BOM_MAP = {b["item"]: b for b in BOM}
N_OCC = len(PL["occurrences"])
ASM_MASS = 10.52   # live model mass (kg) from work/revB_drive_verification.json (Rev D, conjugate wheel, 45 occurrences; 10.5176 kg)


def clean_material(m):
    return str(m).replace(" (lib: Aluminum 6061)", "").strip()


# --------------------------------------------------------------------------- text helpers
def note(s, x, y, text, size=0.24):
    txt = "<StyleOverride FontSize='%.3f'>%s</StyleOverride>" % (size, _esc(str(text)))
    return s.DrawingNotes.GeneralNotes.AddFitted(fd.p2(x, y), txt)


def center_note(s, cx, cy, text, size=0.26):
    n = note(s, cx, cy, text, size)
    rb = n.RangeBox
    ccx = 0.5 * (rb.MinPoint.X + rb.MaxPoint.X)
    ccy = 0.5 * (rb.MinPoint.Y + rb.MaxPoint.Y)
    p = n.Position
    n.Position = fd.p2(p.X + (cx - ccx), p.Y + (cy - ccy))
    return n


def cell_note(s, x_left, y_center, text, size=0.24):
    n = note(s, x_left, y_center, text, size)
    rb = n.RangeBox
    ccy = 0.5 * (rb.MinPoint.Y + rb.MaxPoint.Y)
    p = n.Position
    n.Position = fd.p2(p.X + (x_left - rb.MinPoint.X), p.Y + (y_center - ccy))
    return n


def notes_block(s, x, y, lines, size=0.20, lh=0.46):
    yy = y
    for t in lines:
        note(s, x, yy, t, size)
        yy -= lh
    return yy


# --------------------------------------------------------------------------- sketch helpers
def sk_line(sk, p1, p2):
    return sk.SketchLines.AddByTwoPoints(tg.CreatePoint2d(p1[0], p1[1]), tg.CreatePoint2d(p2[0], p2[1]))


def sk_circle(sk, c, r):
    return sk.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(c[0], c[1]), r)


def arrow_head(sk, tip, frm, length=0.30, half_angle=0.40):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    for sgn in (+1, -1):
        a = ang + math.pi + sgn * half_angle
        sk_line(sk, tip, (tip[0] + length * math.cos(a), tip[1] + length * math.sin(a)))


def sk_arrow(sk, p_from, p_to, head=0.30, half_angle=0.40):
    sk_line(sk, p_from, p_to)
    arrow_head(sk, p_to, p_from, head, half_angle)


# --------------------------------------------------------------------------- manifest / dims
fd.reset_manifest("00_Main_Assembly_Drawing", "GB-100 Main Assembly")
DIM_TAGS = []


def look(tag, fn):
    try:
        return fn()
    except Exception as e:
        log("  LOOKUP FAIL %s: %s" % (tag, str(e)[:150]))
        REPORT_DATA["issues"].append("lookup fail %s: %s" % (tag, str(e)[:120]))
        return None


def dlin(sheet, tag, pos, i1, i2, dtype, expect):
    if i1 is None or i2 is None:
        log("  DIM SKIP %s (missing intent)" % tag)
        fd._MANIFEST["dims"].append({"tag": tag, "kind": "lin", "expect": expect, "ok": False, "note": "missing intent"})
        return None
    dm = fd.dim_lin(sheet, tag, pos, i1, i2, dtype, expect=expect)
    DIM_TAGS.append(tag)
    return dm


# =========================================================================== DRAWING DOC
d, s1 = dc.make_sheet("MAIN ASSEMBLY GB-100 - GEARBOX HOUSING",
                      "GB-100", "Main Assembly GB-100 - General Arrangement, Exploded View & BOM",
                      size='A2', author="Taha Zare", rev="C")
try:
    ps = d.PropertySets.Item("Design Tracking Properties")
    for k, v in [("Designer", "Taha Zare"), ("Company", "Project 01 - Right-Angle Gearbox Housing"),
                 ("Keywords", "Right-Angle Gearbox; GB-100; Main Assembly; ISO; First Angle"),
                 ("Checked By", ""), ("Approved By", "")]:
        try:
            ps.Item(k).Value = v
        except Exception:
            pass
except Exception as e:
    log("iprops warn", str(e)[:80])
log("drawing created: sheet", round(s1.Width, 2), "x", round(s1.Height, 2))

# =========================================================================== SHEET 1
log("=== SHEET 1: general arrangement ===")
d.Activate()
s1.Activate()

note(s1, 2.2, 40.75, "RIGHT-ANGLE GEARBOX HOUSING - MAIN ASSEMBLY (GB-100) - GENERAL ARRANGEMENT", 0.40)
note(s1, 2.2, 40.0, "SHEET 1 - GENERAL ARRANGEMENT  |  ISO 128 / ISO 5457 / ISO 7200  |  FIRST ANGLE PROJECTION  |  UNITS: mm  |  SCALES AS NOTED", 0.24)

# ---- views (scale 1:2)
SC = 0.5
FRONT = fd.add_view(s1, mainDoc, 13.0, 31.8, SC, C.kBottomViewOrientation, fd.HLR0, settle=1.0)
SIDE = fd.add_proj(s1, FRONT, 32.5, 31.8, fd.HLR0)
TOP = fd.add_view(s1, mainDoc, 13.0, 20.8, SC, C.kDefaultViewOrientation, fd.HLR0, settle=1.0)
for nm, v in (("FRONT", FRONT), ("SIDE", SIDE), ("TOP", TOP)):
    log("  view %s: W=%.2f H=%.2f pos=(%.2f, %.2f) name=%s" % (nm, v.Width, v.Height, v.Position.X, v.Position.Y, v.Name))
    REPORT_DATA["views"]["s1_" + nm] = {"w": round(v.Width, 3), "h": round(v.Height, 3),
                                        "pos": [round(v.Position.X, 3), round(v.Position.Y, 3)], "scale": v.Scale}

# section A-A: cut in the TOP view along model Y=0 (horizontal line) -> section plane Y=0, X right / Z up
p0 = fd.mp(TOP, 0, 0, 0)
dxl = p0[0] - TOP.Position.X
dyl = p0[1] - TOP.Position.Y
log("  TOP model origin local offset: (%.3f, %.3f)" % (dxl, dyl))
SEC = None
try:
    SEC = dc.add_section_edit(s1, TOP, (13.0, 9.4), ((dxl - 12.0, dyl), (dxl + 12.0, dyl)), SC, style=fd.HLR0, name="A")
    time.sleep(1.2)
    log("  view SEC: W=%.2f H=%.2f pos=(%.2f, %.2f) name=%s" % (SEC.Width, SEC.Height, SEC.Position.X, SEC.Position.Y, SEC.Name))
    REPORT_DATA["views"]["s1_SECTION_AA"] = {"w": round(SEC.Width, 3), "h": round(SEC.Height, 3),
                                             "pos": [round(SEC.Position.X, 3), round(SEC.Position.Y, 3)], "scale": SEC.Scale}
    for pt in ((-100, 0, 0), (100, 0, 0), (0, 0, 0), (0, 0, 162), (0, 0, 174)):
        try:
            log("    SEC mp %s -> (%.2f, %.2f)" % (pt, *fd.mp(SEC, *pt)))
        except Exception as e:
            log("    SEC mp ERR", pt, str(e)[:80])
    # clean up the section label text (default format carries the parent sheet zone; cut-line end labels
    # keep Inventor's own "A / .B7" identifier - left as generated by Inventor)
    try:
        SEC.Label.FormattedText = "A-A"
        try:
            s1.Update()
        except Exception:
            pass
        log("    SEC label set -> %r" % SEC.Label.Text)
    except Exception as e:
        log("    SEC label warn", str(e)[:100])
except Exception as e:
    log("  SECTION ERR", repr(e)[:200])
    REPORT_DATA["issues"].append("section A-A failed: " + str(e)[:160])

# shaded isometric of the main assembly (saved camera, do NOT touch camera)
try:
    ISOM = fd.add_iso(s1, mainDoc, 52.3, 33.2, 0.42, style=fd.SH, set_camera=False)
    log("  view ISO(main): W=%.2f H=%.2f pos=(%.2f, %.2f)" % (ISOM.Width, ISOM.Height, ISOM.Position.X, ISOM.Position.Y))
    REPORT_DATA["views"]["s1_ISO"] = {"w": round(ISOM.Width, 3), "h": round(ISOM.Height, 3),
                                      "pos": [round(ISOM.Position.X, 3), round(ISOM.Position.Y, 3)], "scale": ISOM.Scale}
except Exception as e:
    log("  ISO ERR", repr(e)[:160])
    REPORT_DATA["issues"].append("iso view failed: " + str(e)[:120])

# ---- view labels
note(s1, 8.2, 37.05, "FRONT VIEW (X-Z) - LOOKING FROM -Y  -  SCALE 1:2", 0.24)
note(s1, 28.2, 37.05, "SIDE VIEW (Y-Z) - FROM -X  -  SCALE 1:2", 0.24)
note(s1, 19.9, 26.55, "TOP VIEW (X-Y) - SCALE 1:2", 0.24)
note(s1, 8.2, 14.75, "SECTION A-A  (SCALE 1:2)  -  CUT PLANE Y=0 THROUGH INPUT SHAFT AXIS", 0.24, )
note(s1, 8.2, 14.25, "SHOWS INPUT SHAFT, 2x BALL BEARING 6208, INPUT RETAINERS, COVER, GASKET AND DRAIN PLUG REGION", 0.165)
note(s1, 47.4, 26.85, "ISOMETRIC VIEW - REFERENCE (SHADED MODEL VIEW)", 0.20)

# ---- checked key dimensions (fd.dim_lin verifies ModelValue vs expect)
log("  --- dimensions ---")
# y / x maps at scale 0.5 (bbox centres): FRONT (13.0,31.8): x=13+0.05X, y=27.45+0.05Z
HL0 = look("FRONT z0", lambda: fd.hline(FRONT, 27.45, x=13.0))          # base underside Z=0
HL12 = look("FRONT z12", lambda: fd.hline(FRONT, 28.05, x=17.0))         # base top Z=12
HL152 = look("FRONT z152", lambda: fd.hline(FRONT, 35.05, x=13.0))       # flange top / cover seam Z=152
HL162 = look("FRONT z162", lambda: fd.hline(FRONT, 35.55, x=13.0))       # cover top Z=162
PC_174 = look("FRONT breather top pseudo", lambda: fd.pseudo(FRONT, 14.7, 36.15))   # breather cap top edge Z=174
VL_M100 = look("FRONT x-100", lambda: fd.vline(FRONT, 8.0, y=27.75))
VL_P100 = look("FRONT x+100", lambda: fd.vline(FRONT, 18.0, y=27.75))
dlin(s1, "overall_X_200", (13.0, 26.4),
     fd.gi(s1, VL_M100) if VL_M100 is not None else None,
     fd.gi(s1, VL_P100) if VL_P100 is not None else None, C.kHorizontalDimensionType, 200)
dlin(s1, "overall_H_174", (5.95, 31.8),
     fd.gi(s1, HL0) if HL0 is not None else None, fd.center(s1, PC_174) if PC_174 is not None else None,
     C.kVerticalDimensionType, 174)
dlin(s1, "height_to_cover_162", (7.15, 31.3),
     fd.gi(s1, HL0) if HL0 is not None else None, fd.gi(s1, HL162) if HL162 is not None else None,
     C.kVerticalDimensionType, 162)
dlin(s1, "base_12", (19.45, 27.75),
     fd.gi(s1, HL0) if HL0 is not None else None, fd.gi(s1, HL12) if HL12 is not None else None,
     C.kVerticalDimensionType, 12)
dlin(s1, "cover_10", (19.45, 35.3),
     fd.gi(s1, HL152) if HL152 is not None else None, fd.gi(s1, HL162) if HL162 is not None else None,
     C.kVerticalDimensionType, 10)
PC_IN = look("FRONT input shaft end pseudo", lambda: fd.pseudo(FRONT, 17.3, 32.45))
dlin(s1, "input_axis_Z_100", (20.35, 29.6),
     fd.gi(s1, HL0) if HL0 is not None else None, fd.center(s1, PC_IN) if PC_IN is not None else None,
     C.kVerticalDimensionType, 100)

# TOP view: x=13+0.05X, y=20.8+0.05Y  (shaft end circles appear edge-on -> pseudo circles at their centres)
TL_Y90 = look("TOP y+90", lambda: fd.hline(TOP, 25.3, x=13.0))
TL_YM90 = look("TOP y-90", lambda: fd.hline(TOP, 16.3, x=13.0))
PC_IN_M = look("TOP input shaft end -86 pseudo", lambda: fd.pseudo(TOP, 8.7, 20.8))
PC_IN_P = look("TOP input shaft end +86 pseudo", lambda: fd.pseudo(TOP, 17.3, 20.8))
PC_OUT_P = look("TOP output shaft end +82 pseudo", lambda: fd.pseudo(TOP, 13.0, 24.9))
PC_OUT_M = look("TOP output shaft end -82 pseudo", lambda: fd.pseudo(TOP, 13.0, 16.7))
dlin(s1, "overall_Y_180", (19.3, 20.8),
     fd.gi(s1, TL_Y90) if TL_Y90 is not None else None, fd.gi(s1, TL_YM90) if TL_YM90 is not None else None,
     C.kVerticalDimensionType, 180)
dlin(s1, "input_shaft_172", (13.0, 15.4),
     fd.center(s1, PC_IN_M) if PC_IN_M is not None else None, fd.center(s1, PC_IN_P) if PC_IN_P is not None else None,
     C.kHorizontalDimensionType, 172)
dlin(s1, "output_shaft_164", (6.75, 20.8),
     fd.center(s1, PC_OUT_P) if PC_OUT_P is not None else None, fd.center(s1, PC_OUT_M) if PC_OUT_M is not None else None,
     C.kVerticalDimensionType, 164)

# SIDE view: xY=32.5-0.05Y, yZ=27.45+0.05Z
SHL0 = look("SIDE z0", lambda: fd.hline(SIDE, 27.45, x=32.5))
PC_OUT = look("SIDE output shaft end pseudo", lambda: fd.pseudo(SIDE, 36.6, 30.85))
dlin(s1, "output_axis_Z_68", (40.7, 29.2),
     fd.gi(s1, SHL0) if SHL0 is not None else None, fd.center(s1, PC_OUT) if PC_OUT is not None else None,
     C.kVerticalDimensionType, 68)
C_IN = None
for rr in (1.8, 1.6, 2.0, 1.7, 2.4):
    try:
        C_IN = fd.circle(SIDE, 32.5, 32.45, r=rr)
        log("    SIDE axis circle found r=%.2f cm" % rr)
        break
    except Exception:
        C_IN = None
dlin(s1, "axis_offset_32", (38.35, 31.6),
     fd.center(s1, C_IN) if C_IN is not None else None, fd.center(s1, PC_OUT) if PC_OUT is not None else None,
     C.kVerticalDimensionType, 32)

# ---- direction labels + sketch arrows (sheet sketch, edit mode)
log("  --- sheet1 sketch arrows ---")
try:
    sk1 = s1.Sketches.Add()
    sk1.Edit()
    # INPUT SHAFT label (block between FRONT and SIDE views)
    note(s1, 20.6, 35.55, "INPUT SHAFT Ø40 - AXIS ALONG X (Y=0, Z=100)", 0.24)
    note(s1, 20.6, 34.95, "SHAFT AXES 90° ±0.1° | VERTICAL OFFSET 32 mm", 0.20)
    sk_arrow(sk1, (20.35, 35.35), (17.42, 33.12))
    # OUTPUT SHAFT label (right of SIDE view)
    note(s1, 38.6, 33.55, "OUTPUT SHAFT Ø45 - AXIS ALONG Y (X=0, Z=68)", 0.24)
    note(s1, 38.6, 32.95, "PROTRUSION ±82 FROM CENTRE", 0.20)
    sk_arrow(sk1, (38.4, 33.3), (36.62, 31.62))
    # clean section A-A cutting line across the TOP view at model Y=0 (sheet y = 20.8): chain line + arrows + labels
    ycut = 20.8
    x = 8.35
    while x < 17.9:
        x2 = min(x + 0.85, 17.95)
        sk_line(sk1, (x, ycut), (x2, ycut))
        x = x2 + 0.12
        if x < 17.9:
            sk_line(sk1, (x, ycut), (min(x + 0.10, 17.92), ycut))
            x = min(x + 0.10, 17.92) + 0.14
    for xe in (7.40, 18.50):
        for dy in (-0.04, 0.0, 0.04):
            sk_line(sk1, (xe, ycut + dy), (xe + 0.85, ycut + dy))
    sk_arrow(sk1, (7.62, ycut), (7.62, ycut + 0.66), 0.25, 0.42)
    sk_arrow(sk1, (18.12, ycut), (18.12, ycut + 0.66), 0.25, 0.42)
    note(s1, 7.32, ycut + 0.98, "A", 0.30)
    note(s1, 17.82, ycut + 0.98, "A", 0.30)
    sk1.ExitEdit()
except Exception as e:
    log("  sketch1 ERR", repr(e)[:160])
    REPORT_DATA["issues"].append("sheet1 sketch arrows: " + str(e)[:120])

# ---- assembly notes block
log("  --- notes ---")
note(s1, 20.6, 25.3, "ASSEMBLY NOTES:", 0.27)
NOTE_LINES1 = [
    "1. CLEAN ALL PARTS; DEBURR AND REMOVE SHARP EDGES BEFORE ASSEMBLY.",
    "2. PRESS 2x BALL BEARING 6208 (GB-106A) INTO Ø80 H7 SEATS AND 2x BALL BEARING 6209 (GB-106B) INTO Ø85 H7",
    "   SEATS UNTIL SEATED AGAINST BOSS SHOULDERS (ITEMS 8, 9).",
    "3. PRESS 2x OIL SEAL 36x52x7 (GB-115, ITEM 18) INTO Ø52 SEATS OF INPUT RETAINERS GB-103A AND",
    "   2x OIL SEAL 40x55x8 (GB-116, ITEM 19) INTO Ø55 SEATS OF OUTPUT RETAINERS GB-103B, LIP INWARD",
    "   TOWARD THE OIL SIDE (SEAL FACE FLUSH WITH RETAINER OUTER FACE).",
    "4. INSTALL WORM SHAFT GB-105A ALONG X (Y=0, Z=100) AND OUTPUT SHAFT GB-105B ALONG Y (X=0, Z=68) WITH",
    "   COLLARS SEATED AGAINST BEARING INNER RINGS (ITEMS 6, 7); FIT KEY GB-114 (ITEM 17) IN KEYSEAT AND",
    "   PRESS WORM WHEEL GB-113 (ITEM 16) ONTO OUTPUT SHAFT SEAT (HUB FLUSH, KEY ENGAGED).",
    "5. FIT RETAINERS: 2x GB-103A ON ±X FACES, 2x GB-103B ON ±Y FACES; SPIGOTS ENTER SEAT BORES AND CLAMP",
    "   BEARING OUTER RINGS; 4x SHCS ISO 4762 M5 PER RETAINER (ITEMS 3, 4, 12, 13).",
    "6. PLACE NBR GASKET GB-104 IN HOUSING GROOVE 3.8 x 1.1 (CENTRELINE 98x78 R6) (ITEM 5).",
    "7. FIT TOP COVER GB-102 WITH 4x SHCS ISO 4762 M8x25 + 4x WASHER ISO 7089 8; TIGHTEN DIAGONALLY (ITEMS 2, 10, 11).",
    "8. FIT DRAIN PLUG M12x1.5 WITH BONDED SEAL AT -X WALL (Y=0, Z=29.5); FIT BREATHER / FILLER M10x1.5 ON COVER",
    "   AT (34, 0) (ITEMS 14, 15).",
    "9. LUBRICATION: FILL WITH ISO VG 220 EP MINERAL WORM-GEAR OIL, ≈0.40 L (OIL LEVEL Z=68, WHEEL AXIS).",
    "   OIL LEVEL CHECK: WITH UNIT LEVEL, INSERT A CLEAN DIPSTICK THROUGH THE FILLER PORT GB-112; WET LENGTH 94 mm",
    "   FROM COVER TOP FACE = OIL SURFACE Z=68±2 (FILL / TOP UP THROUGH THIS PORT AFTER REMOVING GB-112). CHECK: NO",
    "   LEAKAGE AT SEALS AFTER 10 min RUN-IN; REPLACE SEALS IF LEAKING. RUN-IN 30 min NO-LOAD, CHECK TEMP < 80 °C.",
    "10. DECLARED RATING (REV C2 CONJUGATE WHEEL, SHARP ROOT) 0.16 kW AT 1400 min-1: TIN = 1.091 N·m, TOUT = 8.73 N·m;",
    "    i = 10:1, η = 0.80; 2x PEAK ≤ 0.32 kW / 17.5 N·m; GOVERNED BY WHEEL ROOT FEA SF 2.54 / 1.27 (SEE REPORTS).",
    "11. WHEEL TOOTH FLANK IS CONJUGATE (TCA ENVELOPE); WORM THREAD / THREADS SIMPLIFIED. ASSEMBLY MASS 10.52 kg (MODEL 10.518 kg);",
    "    19 UNIQUE ITEMS, 45 OCCURRENCES.",
    "12. GENERAL TOLERANCES ISO 2768-mK; INDEPENDENCY PER ISO 8015; FIRST-ANGLE PROJECTION; DIMENSIONS IN mm.",
]
NOTES1 = NOTE_LINES1
yy = notes_block(s1, 20.6, 24.75, NOTES1, size=0.20, lh=0.455)
log("  notes end y=%.2f" % yy)

note(s1, 20.6, yy - 0.15, "ENGINEERING DATA / INTERFACE (MEASURED FROM ASSEMBLY MODEL):", 0.255)
DATA1 = [
    "OVERALL ENVELOPE: 200 (X) x 180 (Y) x 162 (Z TO COVER TOP); 174 OVERALL INCLUDING BREATHER.",
    "BASE 12 THK; COVER 10 THK; FLANGE TOP / COVER SEAT AT Z=152. OVERALL MASS 10.52 kg (MODEL 10.518 kg).",
    "SHAFT AXES: INPUT ALONG X AT Y=0, Z=100; OUTPUT ALONG Y AT X=0, Z=68; ANGLE 90° ±0.1°; VERTICAL OFFSET 32;",
    "AXES INTERSECT AT (X=0, Y=0). SHAFT PROTRUSIONS: INPUT ±86 FROM CENTRE (172 TOTAL); OUTPUT ±82 (164 TOTAL).",
    "BEARINGS: 2x 6208 (40x80x18) AND 2x 6209 (45x85x19), SIMPLIFIED ENVELOPES; SEATS Ø80 H7 / Ø85 H7, RA 1.6.",
    "WORM SET: z1=2 (LH) INTEGRAL WORM / z2=20 CONJUGATE WHEEL, m=2, q=12, x=0, a=68, i=10:1; WHEEL CuSn12-C, WORM C45.",
    "SEALS: DIN 3760 36x52x7 (INPUT, 2x) IN RETAINER SEATS Ø52x6; 40x55x8 (OUTPUT, 2x) IN SEATS Ø55x6; NBR 70 SH A.",
    "LUBRICATION: ISO VG 220 EP MINERAL OIL, FILL ≈0.40 L, LEVEL Z=68 (DIPSTICK 94 mm FROM COVER TOP); DRAIN GB-111 Z=29.5.",
    "MATERIALS: HOUSING / COVER AlSi7Mg0.3-T6; RETAINERS S235JR; SHAFTS C45; WHEEL CuSn12; BEARINGS 100Cr6;",
    "HARDWARE 8.8 ZINC; GASKET / SEALS NBR 70 SHORE A; KEY C45.",
]
YY = notes_block(s1, 20.6, yy - 0.68, DATA1, size=0.20, lh=0.455)

# =========================================================================== SHEET 2
log("=== SHEET 2: exploded view + BOM ===")
s2 = d.Sheets.Add(C.kA2DrawingSheetSize, C.kLandscapePageOrientation, "Exploded + BOM")
s2.AddDefaultBorder()
try:
    s2.AddTitleBlock(s1.TitleBlock.Definition)
except Exception as e:
    log("  sheet2 titleblock warn", str(e)[:100])
log("  sheet2 size %.2f x %.2f" % (s2.Width, s2.Height))
s2.Activate()

note(s2, 2.2, 40.75, "RIGHT-ANGLE GEARBOX HOUSING - MAIN ASSEMBLY (GB-100) - EXPLODED VIEW & BILL OF MATERIALS", 0.40)
note(s2, 2.2, 40.0, "SHEET 2 - EXPLODED VIEW + BILL OF MATERIALS  |  ISO 7573 / ISO 6433  |  FIRST ANGLE PROJECTION  |  UNITS: mm", 0.24)

# ---- exploded shaded isometric
SC2 = 0.50
ISOE = fd.add_iso(s2, expDoc, 14.0, 25.0, SC2, style=fd.SH, set_camera=False)
log("  view ISOE: W=%.2f H=%.2f pos=(%.2f, %.2f)" % (ISOE.Width, ISOE.Height, ISOE.Position.X, ISOE.Position.Y))
REPORT_DATA["views"]["s2_EXPLODED_ISO"] = {"w": round(ISOE.Width, 3), "h": round(ISOE.Height, 3),
                                           "pos": [round(ISOE.Position.X, 3), round(ISOE.Position.Y, 3)], "scale": ISOE.Scale}

# ---- secondary view: front elevation of the exploded display (gasket visible here)
EXF = None
try:
    EXF = fd.add_view(s2, expDoc, 43.5, 11.3, 0.38, C.kBottomViewOrientation, fd.SH, settle=1.1)
    log("  view EXF(front exploded): W=%.2f H=%.2f pos=(%.2f, %.2f)" % (EXF.Width, EXF.Height, EXF.Position.X, EXF.Position.Y))
    REPORT_DATA["views"]["s2_EXPLODED_FRONT"] = {"w": round(EXF.Width, 3), "h": round(EXF.Height, 3),
                                                  "pos": [round(EXF.Position.X, 3), round(EXF.Position.Y, 3)], "scale": EXF.Scale}
except Exception as e:
    log("  EXF ERR", repr(e)[:160])
    REPORT_DATA["issues"].append("exploded front view failed: " + str(e)[:120])

# ---- balloons on the exploded iso (items 1..15 except 5) + balloon 5 on the exploded front view
# target points in EXPLODED model coordinates (mm): main placement origin + explosion offset + local point
BALLOONS = [
    # item, exploded-model target (X, Y, Z), balloon centre (sheet cm)
    (1,  (95.0, -80.0, 12.0),    (21.9, 20.4)),   # GB-101 housing: base top face near +X/-Y corner
    (2,  (-55.0, 10.0, 232.0),   (2.55, 22.3)),   # GB-102 cover: plate face, left area
    (3,  (276.0, 42.0, 100.0),   (26.6, 20.3)),   # GB-103A retainer input: PX plate outer face
    (4,  (47.0, 260.0, 68.0),    (19.9, 36.9)),   # GB-103B retainer output: PY round plate
    (6,  (130.0, 0.0, 100.0),    (20.7, 21.9)),   # GB-105A input shaft: Ø40 journal mid-surface (X=130)
    (7,  (0.0, 129.0, 95.0),     (17.2, 27.9)),   # GB-105B output shaft: Ø54 collar top
    (8,  (229.0, -40.0, 100.0),  (18.3, 11.6)),   # GB-106A bearing 6208: PX outer cylinder bottom
    (9,  (-42.5, 213.5, 68.0),   (4.8, 33.7)),    # GB-106B bearing 6209: PY outer cylinder left
    (10, (66.5, -50.0, 276.0),   (5.6, 12.5)),    # GB-107 SHCS M8x25: head at (60,-50) corner
    (11, (-68.0, -50.0, 257.8),  (2.55, 18.6)),   # GB-108 washer 8: rim at (-60,-50) corner
    (12, (308.5, 31.8, 68.2),    (27.2, 16.1)),   # GB-109 SHCS M5x12: PX screw head lower right
    (13, (-33.6, 303.0, 101.6),  (6.4, 38.0)),    # GB-110 SHCS M5x16: PY screw head upper left
    (14, (-130.0, 0.0, 29.5),    (6.4, 30.3)),    # GB-111 drain plug: hex head
    (15, (38.0, 0.0, 257.0),     (2.55, 15.5)),   # GB-112 breather: hex/cap
    (16, (15.0, 90.0, 83.0),     (17.4, 30.6)),   # GB-113 worm wheel: front face near rim
    (17, (34.0, 80.0, 80.5),     (17.0, 24.8)),   # GB-114 key 8x7x16: end face (floats right of wheel)
    (18, (291.0, 22.0, 100.0),   (25.2, 13.9)),   # GB-115 oil seal 36x52x7: PX seal outer face
    (19, (0.0, 280.0, 90.0),     (16.6, 35.2)),   # GB-116 oil seal 40x55x8: PY seal outer face
]

log("  --- balloons / sketch primitives ---")
BALLOON_R = 0.52
try:
    sk2 = s2.Sketches.Add()
    sk2.Edit()
    for item, tm, (bx, by) in BALLOONS:
        try:
            tx, ty = fd.mp(ISOE, *tm)
        except Exception as e:
            log("    mp fail item", item, str(e)[:80])
            continue
        sk_circle(sk2, (bx, by), BALLOON_R)
        ang = math.atan2(ty - by, tx - bx)
        sx0, sy0 = bx + BALLOON_R * math.cos(ang), by + BALLOON_R * math.sin(ang)
        sk_line(sk2, (sx0, sy0), (tx, ty))
        arrow_head(sk2, (tx, ty), (sx0, sy0), 0.30, 0.40)
        center_note(s2, bx, by, str(item), 0.26)
        rec = {"item": item, "partno": BOM_MAP[item]["partno"], "view": "exploded_iso",
               "balloon": [round(bx, 3), round(by, 3)], "target_model": list(tm),
               "target_sheet": [round(tx, 3), round(ty, 3)]}
        REPORT_DATA["balloons"].append(rec)
        log("    balloon %2d %-8s -> target (%.2f, %.2f) balloon (%.2f, %.2f)" % (item, BOM_MAP[item]["partno"], tx, ty, bx, by))
    # balloon 5: gasket on the exploded front elevation
    if EXF is not None:
        tm5 = (0.0, -39.0, 196.5)
        try:
            tx5, ty5 = fd.mp(EXF, *tm5)
            bx5, by5 = tx5 + 4.3, ty5 - 1.05
            sk_circle(sk2, (bx5, by5), BALLOON_R)
            ang = math.atan2(ty5 - by5, tx5 - bx5)
            sx0, sy0 = bx5 + BALLOON_R * math.cos(ang), by5 + BALLOON_R * math.sin(ang)
            sk_line(sk2, (sx0, sy0), (tx5, ty5))
            arrow_head(sk2, (tx5, ty5), (sx0, sy0), 0.28, 0.40)
            center_note(s2, bx5, by5, "5", 0.26)
            rec = {"item": 5, "partno": BOM_MAP[5]["partno"], "view": "exploded_front",
                   "balloon": [round(bx5, 3), round(by5, 3)], "target_model": list(tm5),
                   "target_sheet": [round(tx5, 3), round(ty5, 3)]}
            REPORT_DATA["balloons"].append(rec)
            log("    balloon  5 %-8s -> target (%.2f, %.2f) balloon (%.2f, %.2f) [front view]" % (BOM_MAP[5]["partno"], tx5, ty5, bx5, by5))
        except Exception as e:
            log("    balloon 5 fail", repr(e)[:120])
    sk2.ExitEdit()
except Exception as e:
    log("  sketch2 ERR", repr(e)[:200])
    REPORT_DATA["issues"].append("balloons sketch: " + str(e)[:160])

# ---- BOM table (ruled grid via sheet sketch + text notes from placements.json bom)
log("  --- BOM table ---")
BOM_TOP = 36.3
COL_W = [1.3, 2.3, 13.5, 1.2, 8.5]
COL_X = [30.0]
for w in COL_W:
    COL_X.append(COL_X[-1] + w)
COL_X[-1] = 56.8
ROW_H = 0.56
HDR_H = 0.66
note(s2, 30.0, 36.85, "BILL OF MATERIALS (GB-100 MAIN ASSEMBLY) - 19 ITEMS / 45 OCCURRENCES", 0.27)
y_hdr_top = BOM_TOP
y_hdr_bot = BOM_TOP - HDR_H
NB = len(BOM)
y_bot = y_hdr_bot - NB * ROW_H
try:
    sk3 = s2.Sketches.Add()
    sk3.Edit()
    # horizontal lines
    for k in range(0, NB + 2):
        yy_ = y_hdr_top if k == 0 else (y_hdr_bot if k == 1 else y_hdr_bot - (k - 1) * ROW_H)
        if k == NB + 1:
            yy_ = y_bot
        sk_line(sk3, (COL_X[0], yy_), (COL_X[-1], yy_))
    # vertical lines
    for xx_ in COL_X:
        sk_line(sk3, (xx_, y_hdr_top), (xx_, y_bot))
    sk3.ExitEdit()
except Exception as e:
    log("  table grid ERR", repr(e)[:160])
HEADERS = ["ITEM", "PART No", "DESCRIPTION", "QTY", "MATERIAL"]
for k, h in enumerate(HEADERS):
    cell_note(s2, COL_X[k] + 0.13, 0.5 * (y_hdr_top + y_hdr_bot) - 0.01, h, 0.24)
for r, b in enumerate(BOM):
    yc = y_hdr_bot - (r + 0.5) * ROW_H
    row = [str(b["item"]), b["partno"], b["description"], str(b["qty"]), clean_material(b["material"])]
    for k, val in enumerate(row):
        cell_note(s2, COL_X[k] + 0.13, yc, val, 0.205)
    REPORT_DATA["bom_rows"].append({"item": b["item"], "partno": b["partno"], "description": b["description"],
                                    "qty": b["qty"], "material": clean_material(b["material"]),
                                    "bom_material_raw": b["material"], "standard": b.get("standard", "")})
log("  BOM table y: %.2f .. %.2f" % (y_hdr_top, y_bot))

# ---- sheet 2 labels & notes
note(s2, 2.4, 10.95, "EXPLODED ISOMETRIC (SHADED) - SCALE 0.50", 0.24)
if EXF is not None:
    note(s2, 33.8, 17.15, "EXPLODED DISPLAY - FRONT ELEVATION (X-Z) - SCALE 0.38", 0.24)
note(s2, 30.0, y_bot - 0.75, "NOTES:", 0.27)
NOTES2 = [
    "1. EXPLODED DISPLAY SHOWN FOR CLARITY ONLY - PART POSITIONS DO NOT REPRESENT THE ASSEMBLED STATE.",
    "2. BALLOON NUMBERS REFER TO BILL OF MATERIALS ITEMS 1..19 ABOVE.",
    "3. ITEM 5 (GASKET GB-104) IS HIDDEN BEHIND THE TOP COVER IN THE ISOMETRIC - SEE BALLOON 5 IN THE",
    "   FRONT ELEVATION OF THE EXPLODED DISPLAY BELOW.",
    "4. ITEMS 3, 4, 8, 9, 10, 11, 12, 13, 18, 19 ARE SHOWN FOR ONE INSTANCE ONLY; QUANTITIES PER BOM.",
    "5. ASSEMBLY SEQUENCE: OIL SEALS IN RETAINERS -> PRESS BEARINGS -> FIT RETAINERS -> INSTALL SHAFTS ->",
    "   WHEEL + KEY -> GASKET -> COVER -> PLUGS -> FILL OIL.",
    "6. WHEEL TEETH CONJUGATE (TCA ENVELOPE); WORM THREAD SIMPLIFIED. TOTAL MASS 10.52 kg. GENERAL TOLERANCES ISO 2768-mK, ISO 8015.",
    "7. EXPLODED DISPLAY ASSEMBLY IS A STATIC DRAWING COPY - NOT PART OF THE GB-100 BOM.",
]
notes_block(s2, 30.0, y_bot - 1.25, NOTES2, size=0.195, lh=0.42)

# =========================================================================== SAVE / EXPORT
log("=== SAVE / EXPORT ===")
d.Activate()
s1.Activate()
time.sleep(0.5)
save_doc(d, OUT_IDW)
log("  saved", OUT_IDW)
REPORT_DATA["files"] = {"idw": OUT_IDW, "pdf": OUT_PDF, "png_s1": OUT_PNG1, "png_s2": OUT_PNG2, "dims": OUT_DIMS}

tmp_pdfs = []
for idx, s in ((1, s1), (2, s2)):
    try:
        d.Activate()
        s.Activate()
        time.sleep(0.6)
        tp = os.path.join(TMP_DIR, "00_Main_Assembly_Drawing_s%d.pdf" % idx)
        export_file(app, d, tp)
        tmp_pdfs.append(tp)
        log("  exported sheet %d -> %s (%d bytes)" % (idx, os.path.basename(tp), os.path.getsize(tp)))
    except Exception as e:
        log("  EXPORT ERR sheet", idx, repr(e)[:180])
        REPORT_DATA["issues"].append("export sheet %d: %s" % (idx, str(e)[:120]))

merged = pymupdf.open()
for tp in tmp_pdfs:
    if os.path.exists(tp):
        src = pymupdf.open(tp)
        merged.insert_pdf(src)
        src.close()
merged.save(OUT_PDF)
npg = merged.page_count
sizes = [[round(p.rect.width, 1), round(p.rect.height, 1)] for p in merged]
log("  merged PDF pages=%d sizes=%s" % (npg, sizes))
if npg >= 1:
    merged[0].get_pixmap(dpi=120).save(OUT_PNG1)
if npg >= 2:
    merged[1].get_pixmap(dpi=120).save(OUT_PNG2)
merged.close()

# dims manifest
man = fd.save_manifest(OUT_DIMS)
log("  dims manifest: count=%d all_ok=%s" % (man["count"], man["all_ok"]))
REPORT_DATA["dims"] = man["dims"]

# debug overlay for sheet 2 balloons (work/da_debug_s2.png)
try:
    if os.path.exists(OUT_PNG2):
        im = Image.open(OUT_PNG2).convert("RGB")
        W, H = im.size
        sx = W / 59.4
        sy = H / 42.0
        c0 = (30.0 * sx, H - (BOM_TOP + 1.0) * sy, 58.4 * sx, H - 7.0 * sy)
        crop = im.crop((int(c0[0]), int(c0[1]), int(c0[2]), int(c0[3])))
        crop.save(os.path.join(WORK, "da_debug_s2_bom.png"))
        box = (int(1.0 * sx), int(H - 39.6 * sy), int(30.0 * sx), int(H - 2.0 * sy))
        im.crop(box).save(os.path.join(WORK, "da_debug_s2_left.png"))
        box3 = (int(29.0 * sx), int(H - 26.0 * sy), int(59.0 * sx), int(H - 4.0 * sy))
        im.crop(box3).save(os.path.join(WORK, "da_debug_s2_front.png"))
    if os.path.exists(OUT_PNG1):
        im1 = Image.open(OUT_PNG1).convert("RGB")
        W, H = im1.size
        sx = W / 59.4
        sy = H / 42.0
        im1.crop((int(1.0 * sx), int(H - 39.0 * sy), int(29.0 * sx), int(H - 24.0 * sy))).save(os.path.join(WORK, "da_debug_s1_v1.png"))
        im1.crop((int(1.0 * sx), int(H - 15.5 * sy), int(29.0 * sx), int(H - 3.0 * sy))).save(os.path.join(WORK, "da_debug_s1_v2.png"))
        im1.crop((int(18.0 * sx), int(H - 39.0 * sy), int(59.0 * sx), int(H - 22.0 * sy))).save(os.path.join(WORK, "da_debug_s1_v3.png"))
        im1.crop((int(18.0 * sx), int(H - 26.0 * sy), int(59.0 * sx), int(H - 3.0 * sy))).save(os.path.join(WORK, "da_debug_s1_notes.png"))
except Exception as e:
    log("  debug crop warn", repr(e)[:120])

# =========================================================================== REPORT + CLOSE
REPORT_DATA["status"] = "PASS" if (npg == 2 and man["all_ok"] and len(REPORT_DATA["balloons"]) == 19 and sorted(b["item"] for b in REPORT_DATA["balloons"]) == list(range(1, 20))) else "CHECK"
REPORT_DATA["pdf_pages"] = npg
REPORT_DATA["pdf_page_sizes_pt"] = sizes
REPORT_DATA["sheet_count"] = d.Sheets.Count
REPORT_DATA["checks"] = {
    "idw_exists": os.path.exists(OUT_IDW) and os.path.getsize(OUT_IDW) > 50000,
    "pdf_pages_is_2": npg == 2,
    "a2_page_size": all(abs(s0[0] - 1684.0) < 2 and abs(s0[1] - 1191.0) < 2 for s0 in sizes),
    "png_s1_exists": os.path.exists(OUT_PNG1),
    "png_s2_exists": os.path.exists(OUT_PNG2),
    "dims_count": man["count"],
    "dims_all_ok": man["all_ok"],
    "balloons_count": len(REPORT_DATA["balloons"]),
    "balloon_items": sorted(b["item"] for b in REPORT_DATA["balloons"]),
    "bom_rows": len(REPORT_DATA["bom_rows"]),
}
REPORT_DATA["views_summary"] = REPORT_DATA["views"]
with open(REPORT, "w", encoding="utf-8") as f:
    json.dump(REPORT_DATA, f, indent=2, ensure_ascii=False)
log("  report ->", REPORT)
log("  status:", REPORT_DATA["status"], "| checks:", json.dumps(REPORT_DATA["checks"]))

# close only my docs
try:
    d.Close(True)
    log("  closed drawing doc")
except Exception as e:
    log("  close drawing warn", str(e)[:80])
if exp_opened and expDoc is not None:
    try:
        expDoc.Close(True)
        log("  closed exploded doc")
    except Exception as e:
        log("  close exploded warn", str(e)[:80])
log("DRAW ASSEMBLY DONE")
