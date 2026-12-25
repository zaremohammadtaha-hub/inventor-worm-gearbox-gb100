# -*- coding: utf-8 -*-
"""build_exploded.py - visual exploded-display assembly (NOT the main assembly) + saved iso camera.
Run: python inventor_bridge.py run output\gearbox\scripts\build_exploded.py
"""
import sys, os, json
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

EXP = os.path.join(ASSY, "Exploded_Display.iam")
PL = read_placements()

# explosion offsets (global mm) by occurrence name / prefix
def offsets_for(name):
    # top cover group
    if name == "Top_Cover": return (0, 0, 70)
    if name == "Gasket": return (0, 0, 45)
    if name.startswith("Washer_M8"): return (0, 0, 95)
    if name.startswith("SHCS_M8x25"): return (0, 0, 110)
    if name == "Breather_M10": return (0, 0, 85)
    if name == "Drain_Plug_M12": return (-55, 0, 0)
    # input shaft + PX-side train
    if name == "Input_Shaft": return (170, 0, 0)
    if name == "Bearing_6208_PX": return (170, 0, 0)
    if name == "Retainer_In_PX": return (200, 0, 0)
    if name.startswith("SHCS_M5x12_In_PX"): return (230, 0, 0)
    if name == "Bearing_6208_NX": return (-45, 0, 0)
    if name == "Retainer_In_NX": return (-85, 0, 0)
    if name.startswith("SHCS_M5x12_In_NX"): return (-120, 0, 0)
    # output shaft + PY-side train
    if name == "Worm_Wheel": return (0, 80, 0)
    if name == "Key_Wheel": return (30, 80, 0)
    if name == "OilSeal_In_PX": return (215, 0, 0)
    if name == "OilSeal_In_NX": return (-100, 0, 0)
    if name == "OilSeal_Out_PY": return (0, 214, 0)
    if name == "OilSeal_Out_NY": return (0, -92, 0)
    if name == "Output_Shaft": return (0, 165, 0)
    if name == "Bearing_6209_PY": return (0, 165, 0)
    if name == "Retainer_Out_PY": return (0, 200, 0)
    if name.startswith("SHCS_M5x16_Out_PY"): return (0, 235, 0)
    if name == "Bearing_6209_NY": return (0, -45, 0)
    if name == "Retainer_Out_NY": return (0, -85, 0)
    if name.startswith("SHCS_M5x16_Out_NY"): return (0, -120, 0)
    return (0, 0, 0)


def mat_from(origin_mm, lx, ly, lz):
    m = tg.CreateMatrix()
    m.SetCoordinateSystem(tg.CreatePoint(origin_mm[0] / 10.0, origin_mm[1] / 10.0, origin_mm[2] / 10.0),
                          tg.CreateVector(*lx), tg.CreateVector(*ly), tg.CreateVector(*lz))
    return m


close_doc_if_open(app, EXP)
asm = new_assembly(app)
asm.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
ac = asm.ComponentDefinition
for sp in PL["occurrences"]:
    t = sp["transform"]
    off = offsets_for(sp["name"])
    org = [t["origin"][i] + off[i] for i in range(3)]
    occ = ac.Occurrences.Add(sp["file"], mat_from(org, t["lx"], t["ly"], t["lz"]))
    occ.Name = sp["name"]
    if sp["name"] == "Housing":
        occ.Grounded = True
asm.Update()
save_doc(asm, EXP)
print("saved", EXP, "occurrences:", ac.Occurrences.Count)
iso_view(app, (1.0, -1.15, 0.85), up=(0, 0, 1))
try:
    asm.Update()
except Exception:
    pass
asm.Save()
save_view_image(app, os.path.join(WORK, "exploded_preview_iso.png"), 1600, 1100)
print("preview saved")
print("EXPLODED DONE")
