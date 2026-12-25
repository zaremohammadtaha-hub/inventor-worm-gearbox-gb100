# -*- coding: utf-8 -*-
"""make_renders.py - 5 renders for 06_Renders (run when no other agent uses Inventor).
Run: python inventor_bridge.py run output\gearbox\scripts\make_renders.py
"""
import sys, os, shutil, time
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

PL = read_placements()
IAM = os.path.join(ASSY, "00_Main_Assembly.iam")
EXP = os.path.join(ASSY, "Exploded_Display.iam")
HOUSING = os.path.join(MODELS, "01_Housing.ipt")
CUT_PART = os.path.join(WORK, "housing_cutaway_Y0.ipt")
CUT_ASM = os.path.join(WORK, "Render_Cutaway.iam")


def toggle_workfeat():
    try:
        app.CommandManager.ControlDefinitions.Item("AppAllWorkfeaturesCmd").Execute()
        return True
    except Exception as e:
        print("  workfeat toggle warn", repr(e)[:90])
        return False


def ensure_workfeat_hidden(doc):
    """Hide work features only if they are currently visible (toggle command)."""
    try:
        vis = bool(doc.ComponentDefinition.WorkPlanes.Item(1).Visible)
    except Exception as e:
        print("  workfeat state unknown:", repr(e)[:80])
        vis = False
    print("  workplane[1].Visible =", vis)
    if vis:
        toggle_workfeat()
        print("  toggled work features OFF")


def hide_occs(ac, pred, tag=""):
    """Hide occurrences through a NEW Design View Representation (the built-in Default/Master rep is read-only)."""
    try:
        reps = ac.RepresentationsManager.DesignViewRepresentations
        newrep = reps.Add("Render_Hidden_" + (tag or "x"))
        newrep.Activate()
        col = app.TransientObjects.CreateObjectCollection()
        for i in range(1, ac.Occurrences.Count + 1):
            o = ac.Occurrences.Item(i)
            if pred(o.Name):
                col.Add(o)
        newrep.SetVisibilityOfOccurrences(col, False)
        print("  hidden %d occurrences (%s) in new DVR %s" % (col.Count, tag, newrep.Name))
        return col.Count
    except Exception as e:
        print("  hide via DVR warn:", repr(e)[:160])
        return 0


def has_highlights(png):
    """Detect blue selection/work-feature highlight pixels in a rendered image."""
    try:
        from PIL import Image
        im = Image.open(png).convert("RGB")
        im.thumbnail((700, 470))
        n = 0
        for r, g, b in im.getdata():
            if b > 140 and (b - r) > 70 and (b - g) > 55:
                n += 1
        return n
    except Exception as e:
        print("  highlight check warn", repr(e)[:80])
        return 0


def shoot(doc, cam, up, out_png, w=1800, h=1200):
    for attempt in range(3):
        iso_view(app, cam, up=up)
        try:
            app.ActiveView.Fit()
        except Exception:
            pass
        save_view_image(app, out_png, w, h)
        hl = has_highlights(out_png)
        print("  render attempt %d -> %s (%d bytes, highlight-blue px=%d)" % (attempt + 1, os.path.basename(out_png), os.path.getsize(out_png), hl))
        if hl <= 60:
            break
        toggle_workfeat()
    return out_png


def mat_from(org_mm, lx, ly, lz):
    m = tg.CreateMatrix()
    m.SetCoordinateSystem(tg.CreatePoint(org_mm[0] / 10.0, org_mm[1] / 10.0, org_mm[2] / 10.0),
                          tg.CreateVector(*lx), tg.CreateVector(*ly), tg.CreateVector(*lz))
    return m


# ---------------------------------------------------------------- 1) cutaway part copy
def make_cut_part():
    close_doc_if_open(app, HOUSING)
    close_doc_if_open(app, CUT_PART)
    if os.path.exists(CUT_PART):
        os.remove(CUT_PART)
    doc = open_doc(app, HOUSING, True)
    doc.SaveAs(CUT_PART, False)          # original file untouched; in-memory doc now points to the work copy
    comp = doc.ComponentDefinition
    print("  cut copy opened:", doc.FullFileName)
    sk = add_sketch(comp, "XY", "Cutaway_Yneg")
    rect_corners_mm(app, sk, -150.0, -150.0, 150.0, 0.0)
    extrude_mm(comp, sk, 0.0, operation="cut", direction="positive", through_all=True)
    info(comp, "housing cutaway Y>=0")
    doc.Save()
    doc.Close(True)
    # verify original unchanged bbox
    d0 = open_doc(app, HOUSING, False)
    info(d0.ComponentDefinition, "original housing (unchanged)")
    d0.Close(True)


def make_cut_asm():
    close_doc_if_open(app, CUT_ASM)
    if os.path.exists(CUT_ASM):
        os.remove(CUT_ASM)
    asm = new_assembly(app)
    asm.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
    ac = asm.ComponentDefinition
    hide_prefixes = ("Retainer_Out_NY", "Bearing_6209_NY", "SHCS_M5x16_Out_NY", "Washer_M8", "SHCS_M8x25", "Breather_M10")
    hide_exact = {"Top_Cover", "Gasket"}
    for sp in PL["occurrences"]:
        t = sp["transform"]
        path = CUT_PART if sp["name"] == "Housing" else sp["file"]
        occ = ac.Occurrences.Add(path, mat_from(t["origin"], t["lx"], t["ly"], t["lz"]))
        occ.Name = sp["name"]
        if sp["name"] == "Housing":
            occ.Grounded = True
    asm.Update()
    hide_occs(ac, lambda n: n in ("Top_Cover", "Gasket", "Breather_M10") or n.startswith(("Retainer_Out_NY", "Bearing_6209_NY", "SHCS_M5x16_Out_NY", "Washer_M8", "SHCS_M8x25")), "cutaway")
    asm.SaveAs(CUT_ASM, False)
    return asm


def main():
    R = RENDER
    results = []
    # clean session
    from inv_helpers import close_all
    close_all(app, skip_save=True)
    print("work features hidden-state check at session start")

    # ---- main assembly front & rear & open-top
    d = open_doc(app, IAM, True)
    ensure_workfeat_hidden(d)
    shoot(d, (0.9, -1.1, 0.75), (0, 0, 1), os.path.join(R, "01_Assembly_ISO_Front.png"))
    results.append("01_Assembly_ISO_Front.png")
    shoot(d, (-1.0, 1.15, 0.7), (0, 0, 1), os.path.join(R, "02_Assembly_ISO_Rear.png"))
    results.append("02_Assembly_ISO_Rear.png")
    # open-top view: hide cover group
    ac = d.ComponentDefinition
    hide_occs(ac, lambda n: n in ("Top_Cover", "Gasket", "Breather_M10") or n.startswith(("Washer_M8", "SHCS_M8x25")), "open-top")
    d.Update()
    shoot(d, (0.65, -0.85, 1.05), (0, 0, 1), os.path.join(R, "05_Open_Housing_Top.png"))
    results.append("05_Open_Housing_Top.png")
    d.Close(True)

    # ---- exploded display
    close_doc_if_open(app, EXP)
    e = open_doc(app, EXP, True)
    ensure_workfeat_hidden(e)
    shoot(e, (1.0, -1.15, 0.85), (0, 0, 1), os.path.join(R, "04_Exploded_ISO.png"))
    results.append("04_Exploded_ISO.png")
    e.Close(True)

    # ---- cutaway (housing cut at Y=0, cover & -Y hardware hidden)
    d.Close(True) if False else None
    make_cut_part()
    ca = make_cut_asm()
    ensure_workfeat_hidden(ca)
    shoot(ca, (0.95, -1.25, 0.72), (0, 0, 1), os.path.join(R, "03_Cutaway_Housing_Y0.png"))
    results.append("03_Cutaway_Housing_Y0.png")
    ca.Close(True)

    print("RENDERS:", results)
    print("MAKE_RENDERS DONE")


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
