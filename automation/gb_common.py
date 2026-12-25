# -*- coding: utf-8 -*-
"""
gb_common.py - shared helpers for Project 01 Right-Angle Gearbox Housing.
Scripts are executed by inventor_bridge.py run <script>; `app`, `C`, `tg`, `cast`,
`mm`, `math`, `win32com`, `pythoncom`, `os`, `time` are injected into globals().
"""
import sys, json, math as _m, os

ROOT = r"<WORKSPACE>"
GB = os.path.join(ROOT, "output", "gearbox")
MODELS = os.path.join(GB, "01_Models")
HW = os.path.join(GB, "02_Hardware")
ASSY = os.path.join(GB, "03_Assembly")
DRAW = os.path.join(GB, "04_Drawings")
EXPORT = os.path.join(GB, "05_Exports")
RENDER = os.path.join(GB, "06_Renders")
DOCS = os.path.join(GB, "07_Docs")
WORK = os.path.join(GB, "work")
REPORTS = os.path.join(GB, "Reports")
SCRIPTS = os.path.join(GB, "scripts")
for _d in (GB, MODELS, HW, ASSY, DRAW, EXPORT, RENDER, DOCS, WORK, REPORTS, SCRIPTS):
    os.makedirs(_d, exist_ok=True)

if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import gb_dims as D


# --------------------------------------------------------------------------- #
# materials / iProperties
# --------------------------------------------------------------------------- #
MAT_ALIASES = {
    # logical material -> candidate names in the Inventor document material library
    "AlSi7Mg0.3-T6": ["Aluminum 6061", "Aluminum 6061-AHC"],
    "NBR": ["Rubber", "Rubber, Silicone"],
    "S235": ["Steel, Mild"],
    "C45": ["Steel, Mild", "Steel, Carbon"],
    "BEARING": ["Steel, Alloy", "Steel, High Strength, Low Alloy"],
    "8.8": ["Steel, Mild", "Steel, High Strength, Low Alloy"],
    "STEEL": ["Steel, Mild"],
}


def apply_material(doc, key):
    """Assign the first available library material for a logical material key.
    Returns (library_name, requested_label)."""
    comp = doc.ComponentDefinition
    cands = MAT_ALIASES.get(key, [key])
    names = {}
    for mat in doc.Materials:
        names[mat.Name.lower()] = mat
    for cand in cands:
        mat = names.get(cand.lower())
        if mat is not None:
            comp.Material = mat
            return mat.Name, key
    # substring fallback
    for cand in cands:
        for low, mat in names.items():
            if cand.lower() in low:
                comp.Material = mat
                return mat.Name, key
    raise KeyError("material not found: %s" % key)


def set_iprops(doc, partno, desc, material="", title=None, rev="A",
               designer="OpenCode / Autodesk Inventor 2027", comments="Project 01 - Right-Angle Gearbox Housing"):
    sets = {
        "Inventor Summary Information": {
            "Title": title or desc, "Author": designer, "Revision Number": rev, "Comments": comments},
        "Design Tracking Properties": {
            "Part Number": partno, "Description": desc, "Designer": designer,
            "Material": material, "Revision": rev},
    }
    for sn, pairs in sets.items():
        try:
            ps = doc.PropertySets.Item(sn)
            for k, v in pairs.items():
                try:
                    ps.Item(k).Value = v
                except Exception as e:
                    print("  iprop warn", sn, k, str(e)[:70])
        except Exception as e:
            print("  ipropset warn", sn, str(e)[:70])


# --------------------------------------------------------------------------- #
# geometry / sketch helpers
# --------------------------------------------------------------------------- #
def add_rounded_rect(app, sk, cx, cy, w, h, r):
    """Closed rounded rectangle centred (cx,cy), width w, height h, corner radius r (mm).
    Connected chain: line -> arc -> ... sharing sketch endpoints."""
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    y0, y1 = cy - h / 2.0, cy + h / 2.0
    r = min(r, w / 2.0, h / 2.0)

    def P(x, y):
        return app.TransientGeometry.CreatePoint2d(mm(x), mm(y))

    lines, arcs = [], []
    lines.append(sk.SketchLines.AddByTwoPoints(P(x0 + r, y0), P(x1 - r, y0)))
    a = sk.SketchArcs.AddByCenterStartEndPoint(P(x1 - r, y0 + r), lines[-1].EndSketchPoint, P(x1, y0 + r), False)
    arcs.append(a)
    lines.append(sk.SketchLines.AddByTwoPoints(arcs[-1].EndSketchPoint, P(x1, y1 - r)))
    a = sk.SketchArcs.AddByCenterStartEndPoint(P(x1 - r, y1 - r), lines[-1].EndSketchPoint, P(x1 - r, y1), False)
    arcs.append(a)
    lines.append(sk.SketchLines.AddByTwoPoints(arcs[-1].EndSketchPoint, P(x0 + r, y1)))
    a = sk.SketchArcs.AddByCenterStartEndPoint(P(x0 + r, y1 - r), lines[-1].EndSketchPoint, P(x0, y1 - r), False)
    arcs.append(a)
    lines.append(sk.SketchLines.AddByTwoPoints(arcs[-1].EndSketchPoint, P(x0, y0 + r)))
    a = sk.SketchArcs.AddByCenterStartEndPoint(P(x0 + r, y0 + r), lines[-1].EndSketchPoint, P(x0 + r, y0), False)
    arcs.append(a)
    return lines, arcs


def pbox(comp, unit=10.0):
    rb = comp.RangeBox
    return {"min": [round(rb.MinPoint.X * unit, 3), round(rb.MinPoint.Y * unit, 3), round(rb.MinPoint.Z * unit, 3)],
            "max": [round(rb.MaxPoint.X * unit, 3), round(rb.MaxPoint.Y * unit, 3), round(rb.MaxPoint.Z * unit, 3)]}


def info(comp, tag="", print_it=True):
    b = pbox(comp)
    vol = mass = None
    try:
        vol = round(comp.MassProperties.Volume, 3)
        mass = round(comp.MassProperties.Mass, 4)
    except Exception:
        pass
    d = {"bodies": comp.SurfaceBodies.Count, "volume_cm3": vol, "mass_kg": mass, "bbox_mm": b}
    if print_it:
        print("[%s] bodies=%s vol_cm3=%s mass_kg=%s bbox=%s" % (tag, d["bodies"], vol, mass, b))
    return d


def save_part(doc, path, tag=""):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.SaveAs(path, False)
    print("SAVED", path, "(%s)" % tag)
    return path


def close_doc_if_open(app, path):
    """Close a document with this FullFileName if open (no save)."""
    for i in range(app.Documents.Count, 0, -1):
        d = app.Documents.Item(i)
        try:
            if os.path.normcase(os.path.abspath(d.FullFileName)) == os.path.normcase(os.path.abspath(path)):
                d.Close(True)
        except Exception:
            pass


def read_placements():
    with open(os.path.join(SCRIPTS, "placements.json"), "r", encoding="utf-8") as f:
        return json.load(f)
