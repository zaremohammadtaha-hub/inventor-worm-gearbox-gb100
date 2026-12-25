# -*- coding: utf-8 -*-
"""private_inventor_finalize.py - private Inventor (DispatchEx): set iProps Taha Zare on all drawings,
count conjugate wheel faces, re-export all drawing PDFs/PNGs."""
import sys, os, time, glob, json, traceback
sys.path.insert(0, r"<WORKSPACE>")
sys.path.insert(0, r"<REPO_ROOT>\scripts")
import win32com.client, pythoncom
import pymupdf
from inv_helpers import open_doc, export_file, cast

GB = r"<REPO_ROOT>"
MODELS = os.path.join(GB, "01_Models")
DRAW = os.path.join(GB, "04_Drawings")
WORK = os.path.join(GB, "work")
NAME = "Taha Zare"

print("launching private Inventor ...", flush=True)
app = win32com.client.DispatchEx("Inventor.Application")
for _ in range(120):
    try:
        if app.Ready:
            break
    except Exception:
        pass
    time.sleep(1.0)
try:
    app.Visible = True
except Exception as e:
    print("vis warn", repr(e)[:80], flush=True)
print("private Inventor ready:", app.Caption, flush=True)


def set_props(d):
    ok = False
    try:
        d.PropertySets.Item("Inventor Summary Information").Item("Author").Value = NAME
        ok = True
    except Exception as e:
        print("  SI warn", repr(e)[:80], flush=True)
    try:
        dt = d.PropertySets.Item("Design Tracking Properties")
        for k in ("Designer", "Engineer"):
            try:
                dt.Item(k).Value = NAME
                ok = True
            except Exception as e:
                print("  DT warn", k, repr(e)[:80], flush=True)
    except Exception as e:
        print("  DT warn", repr(e)[:80], flush=True)
    return ok


OUT = {"exports": [], "faces": None}
DRAWINGS = [
    ("00_Main_Assembly_Drawing", "00_Main_Assembly_Drawing", ["00_Main_Assembly_Drawing_s1.png", "00_Main_Assembly_Drawing_s2.png"]),
    ("01_Housing_Drawing", "01_Housing_Drawing", ["01_Housing_Drawing.png"]),
    ("02_Top_Cover_Drawing", "02_Top_Cover_Drawing", ["02_Top_Cover_Drawing.png"]),
    ("03_Bearing_Retainer_Drawing", "03_Bearing_Retainer_Drawing", ["03_Bearing_Retainer_Drawing.png"]),
    ("04_Gasket_Drawing", "04_Gasket_Drawing", ["04_Gasket_Drawing.png"]),
    ("05a_Input_Shaft_Drawing", "05a_Input_Shaft_Drawing", ["05a_Input_Shaft_Drawing.png"]),
    ("05b_Output_Shaft_Drawing", "05b_Output_Shaft_Drawing", ["05b_Output_Shaft_Drawing.png"]),
    ("08_Worm_Wheel_Drawing", "08_Worm_Wheel_Drawing", ["08_Worm_Wheel_Drawing.png"]),
    ("09_Oil_Seals_Drawing", "09_Oil_Seals_Drawing", ["09_Oil_Seals_Drawing.png"]),
    ("HW16_Key_Drawing", "HW16_Key_Drawing", ["HW16_Key_Drawing.png"]),
]
TMP = os.path.join(WORK, "_reexport_tmp")
os.makedirs(TMP, exist_ok=True)

for stem, pdfstem, pngs in DRAWINGS:
    idw = os.path.join(DRAW, stem + ".idw")
    pdf = os.path.join(DRAW, pdfstem + ".pdf")
    t0 = time.time()
    try:
        d = open_doc(app, idw, False)
        set_props(d)
        d.Save()
        drw = cast(d, "DrawingDocument")
        n = drw.Sheets.Count
        tmp = []
        for si in range(1, n + 1):
            try:
                d.Activate()
            except Exception:
                pass
            sh = drw.Sheets.Item(si)
            sh.Activate()
            time.sleep(0.5)
            tp = os.path.join(TMP, "%s_s%d.pdf" % (stem, si))
            export_file(app, d, tp)
            tmp.append(tp)
        merged = pymupdf.open()
        for tp in tmp:
            src = pymupdf.open(tp); merged.insert_pdf(src); src.close()
        merged.save(pdf)
        for i in range(min(merged.page_count, len(pngs))):
            merged[i].get_pixmap(dpi=120).save(os.path.join(DRAW, pngs[i]))
        merged.close()
        OUT["exports"].append({"drawing": stem, "pages": n, "ok": True})
        print("EXPORTED", stem, "pages", n, "%.0fs" % (time.time() - t0), flush=True)
        d.Close(True)
    except Exception as e:
        print("EXPORT FAIL", stem, repr(e)[:160], flush=True)
        traceback.print_exc()
        OUT["exports"].append({"drawing": stem, "ok": False, "error": repr(e)[:160]})
        try:
            d.Close(True)
        except Exception:
            pass

# wheel faces
try:
    wp = os.path.join(MODELS, "08_Worm_Wheel.ipt")
    d = open_doc(app, wp, True)
    doc = cast(d, "PartDocument")
    comp = doc.ComponentDefinition
    body = comp.SurfaceBodies.Item(1)
    OUT["faces"] = {"file": "08_Worm_Wheel.ipt", "bodies": comp.SurfaceBodies.Count, "faces": body.Faces.Count,
                    "edges": body.Edges.Count, "volume_cm3": round(comp.MassProperties.Volume, 3),
                    "mass_kg": round(comp.MassProperties.Mass, 4), "features": comp.Features.Count}
    with open(os.path.join(WORK, "conj_wheel_faces.json"), "w", encoding="utf-8") as fh:
        json.dump(OUT["faces"], fh, indent=2)
    print("FACES", OUT["faces"], flush=True)
    d.Close(True)
except Exception as e:
    print("FACES FAIL", repr(e)[:160], flush=True)
    traceback.print_exc()

with open(os.path.join(WORK, "revc2_finalize_report.json"), "w", encoding="utf-8") as fh:
    json.dump(OUT, fh, indent=2)
print("PRIVATE FINALIZE DONE", flush=True)
try:
    app.Quit()
except Exception:
    pass
os._exit(0)
