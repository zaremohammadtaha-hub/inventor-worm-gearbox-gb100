# -*- coding: utf-8 -*-
"""private_export_list.py <stem[,stem...]> - private Inventor: set iProps Taha Zare + re-export listed drawings."""
import sys, os, time, json, traceback
sys.path.insert(0, r"<WORKSPACE>")
sys.path.insert(0, r"<REPO_ROOT>\scripts")
import win32com.client
import pymupdf
from inv_helpers import open_doc, export_file, cast

GB = r"<REPO_ROOT>"
DRAW = os.path.join(GB, "04_Drawings")
WORK = os.path.join(GB, "work")
NAME = "Taha Zare"
ALL = {
    "00_Main_Assembly_Drawing": ["00_Main_Assembly_Drawing_s1.png", "00_Main_Assembly_Drawing_s2.png"],
    "01_Housing_Drawing": ["01_Housing_Drawing.png"], "02_Top_Cover_Drawing": ["02_Top_Cover_Drawing.png"],
    "03_Bearing_Retainer_Drawing": ["03_Bearing_Retainer_Drawing.png"], "04_Gasket_Drawing": ["04_Gasket_Drawing.png"],
    "05a_Input_Shaft_Drawing": ["05a_Input_Shaft_Drawing.png"], "05b_Output_Shaft_Drawing": ["05b_Output_Shaft_Drawing.png"],
    "08_Worm_Wheel_Drawing": ["08_Worm_Wheel_Drawing.png"], "09_Oil_Seals_Drawing": ["09_Oil_Seals_Drawing.png"],
    "HW16_Key_Drawing": ["HW16_Key_Drawing.png"],
}
stems = sys.argv[1].split(",") if len(sys.argv) > 1 else list(ALL.keys())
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
except Exception:
    pass
print("ready", flush=True)
TMP = os.path.join(WORK, "_reexport_tmp")
os.makedirs(TMP, exist_ok=True)
res = []
for stem in stems:
    idw = os.path.join(DRAW, stem + ".idw")
    pdf = os.path.join(DRAW, stem + ".pdf")
    pngs = ALL[stem]
    t0 = time.time()
    d = None
    try:
        d = open_doc(app, idw, False)
        print("opened", stem, "%.0fs" % (time.time() - t0), flush=True)
        si = d.PropertySets.Item("Inventor Summary Information"); si.Item("Author").Value = NAME
        dt = d.PropertySets.Item("Design Tracking Properties")
        for k in ("Designer", "Engineer"):
            try:
                dt.Item(k).Value = NAME
            except Exception as e:
                print("  warn", k, repr(e)[:70], flush=True)
        d.Save()
        drw = cast(d, "DrawingDocument")
        n = drw.Sheets.Count
        tmp = []
        for k in range(1, n + 1):
            try:
                d.Activate()
            except Exception:
                pass
            drw.Sheets.Item(k).Activate()
            time.sleep(0.4)
            tp = os.path.join(TMP, "%s_s%d.pdf" % (stem, k))
            export_file(app, d, tp)
            print("  sheet %d exported %.0fs" % (k, time.time() - t0), flush=True)
            tmp.append(tp)
        merged = pymupdf.open()
        for tp in tmp:
            s = pymupdf.open(tp); merged.insert_pdf(s); s.close()
        merged.save(pdf)
        for i in range(min(merged.page_count, len(pngs))):
            merged[i].get_pixmap(dpi=120).save(os.path.join(DRAW, pngs[i]))
        merged.close()
        d.Close(True)
        res.append({"stem": stem, "ok": True})
        print("EXPORTED", stem, "%.0fs" % (time.time() - t0), flush=True)
    except Exception as e:
        res.append({"stem": stem, "ok": False, "err": repr(e)[:160]})
        print("FAIL", stem, repr(e)[:160], flush=True)
        traceback.print_exc()
        try:
            if d is not None:
                d.Close(True)
        except Exception:
            pass
with open(os.path.join(WORK, "private_export_result.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2)
print("DONE", res, flush=True)
try:
    app.Quit()
except Exception:
    pass
os._exit(0)
