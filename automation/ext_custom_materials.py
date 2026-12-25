# -*- coding: utf-8 -*-
"""ext_custom_materials.py - create document-local custom Material Definitions with specified
density / mechanical properties and assign them to the delivered parts (Priority 5).
Run: python inventor_bridge.py run output\gearbox\scripts\ext_custom_materials.py
"""
import sys, os, json, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

# key: (base library material, custom name, density g/cm3, E GPa, nu, yield MPa, UTS MPa, expansion 1/K, comment)
MATS = {
    "AL": ("Aluminum 6061", "AlSi7Mg0.3-T6", 2.67, 71.0, 0.33, 220.0, 300.0, 2.1e-5,
           "Cast Al-Si7-Mg0.3, T6 (EN AC-42200 / EN 1706); typical values: rho 2.67 g/cm3, E 71 GPa, Rp0.2 220 MPa, Rm 300 MPa (ASSUMED)"),
    "BRONZE": ("Bronze, Cast", "CuSn12 (CuSn12-C)", 8.80, 110.0, 0.33, 170.0, 300.0, 1.8e-5,
               "Tin bronze CuSn12-C (EN 1982); assumed typical: rho 8.8 g/cm3, E 110 GPa, Rp0.2 170 MPa, Rm 300 MPa (ASSUMED)"),
    "C45": ("Steel, Mild", "C45 (1.0503)", 7.85, 210.0, 0.30, 430.0, 650.0, 1.15e-5,
            "C45 carbon steel, normalised (+N); assumed: rho 7.85, E 210 GPa, Rp0.2 430 MPa, Rm 650 MPa (ASSUMED)"),
    "S235": ("Steel, Mild", "S235JR (1.0038)", 7.85, 210.0, 0.30, 235.0, 360.0, 1.2e-5,
             "S235JR structural steel EN 10025-2; rho 7.85, E 210 GPa, Re 235 MPa, Rm 360 MPa"),
    "NBR": ("Rubber", "NBR 70 Shore A", 1.35, None, None, None, None, None,
            "Nitrile rubber 70 Shore A, oil resistant; rho 1.35 g/cm3 (ASSUMED); hyperelastic properties not modelled"),
    "100CR6": ("Steel, Alloy", "100Cr6 (bearing steel)", 7.81, 210.0, 0.30, 1100.0, 1600.0, 1.1e-5,
               "Bearing steel 100Cr6 (hardened); assumed: rho 7.81, E 210 GPa, Rp0.2 1100 MPa, Rm 1600 MPa (ASSUMED)"),
    "88": ("Steel, Mild", "Steel 8.8 (zinc plated)", 7.85, 200.0, 0.29, 640.0, 800.0, 1.2e-5,
           "Fastener steel class 8.8 per ISO 898-1, zinc plated; Rp0.2 640 MPa, Rm 800 MPa"),
}
PART_MAT = [
    (os.path.join(MODELS, "01_Housing.ipt"), "AL"),
    (os.path.join(MODELS, "02_Top_Cover.ipt"), "AL"),
    (os.path.join(MODELS, "03a_Bearing_Retainer_Input.ipt"), "S235"),
    (os.path.join(MODELS, "03b_Bearing_Retainer_Output.ipt"), "S235"),
    (os.path.join(MODELS, "04_Gasket.ipt"), "NBR"),
    (os.path.join(MODELS, "04_Gasket_Installed.ipt"), "NBR"),
    (os.path.join(MODELS, "05a_Input_Shaft.ipt"), "C45"),
    (os.path.join(MODELS, "05b_Output_Shaft.ipt"), "C45"),
    (os.path.join(MODELS, "06a_Bearing_6208.ipt"), "100CR6"),
    (os.path.join(MODELS, "06b_Bearing_6209.ipt"), "100CR6"),
    (os.path.join(MODELS, "08_Worm_Wheel.ipt"), "BRONZE"),
    (os.path.join(HW, "HW10_SHCS_M8x25.ipt"), "88"),
    (os.path.join(HW, "HW11_Washer_ISO7089_8.ipt"), "88"),
    (os.path.join(HW, "HW12_SHCS_M5x12.ipt"), "88"),
    (os.path.join(HW, "HW13_SHCS_M5x16.ipt"), "88"),
    (os.path.join(HW, "HW14_Plug_M12x1.5.ipt"), "88"),
    (os.path.join(HW, "HW15_Breather_M10x1.5.ipt"), "88"),
    (os.path.join(HW, "HW16_Key_8x7x16.ipt"), "C45"),
]


def ensure_material(doc, comp, key):
    base, name, dens, E, nu, ys, uts, exp, note = MATS[key]
    ms = doc.Materials
    found = None
    for i in range(1, ms.Count + 1):
        m = ms.Item(i)
        if m.Name == name:
            found = m
            break
    if found is None:
        # assign base library material first (doc.Materials includes library assets by name)
        base_mat = None
        for i in range(1, ms.Count + 1):
            m = ms.Item(i)
            if m.Name.lower() == base.lower():
                base_mat = m
                break
        if base_mat is None:
            raise KeyError("base material not found: " + base)
        comp.Material = base_mat
        found = comp.Material.Copy(name)
        for attr, val in (("Density", dens), ("YoungsModulus", E), ("PoissonsRatio", nu),
                          ("YieldStrength", ys), ("UltimateTensileStrength", uts), ("LinearExpansion", exp)):
            if val is None:
                continue
            try:
                setattr(found, attr, val)
            except Exception as e:
                print("   prop warn", name, attr, repr(e)[:70])
        try:
            found.Comment = note
        except Exception:
            pass
    comp.Material = found
    return comp.Material


def main():
    res = {}
    for path, key in PART_MAT:
        if not os.path.exists(path):
            print("MISSING", path); continue
        close_doc_if_open(app, path)
        try:
            doc = open_doc(app, path, True)
            comp = doc.ComponentDefinition
            mat = ensure_material(doc, comp, key)
            vol = comp.MassProperties.Volume
            mass = comp.MassProperties.Mass
            dens = mat.Density
            pn = ""
            try:
                pn = doc.PropertySets.Item("Design Tracking Properties").Item("Part Number").Value
            except Exception:
                pass
            try:
                doc.PropertySets.Item("Design Tracking Properties").Item("Material").Value = mat.Name
            except Exception:
                pass
            doc.Save()
            res[os.path.basename(path)] = {"partno": pn, "material": mat.Name, "density_g_cm3": round(float(dens), 4),
                                           "volume_cm3": round(float(vol), 3), "mass_kg": round(float(mass), 4)}
            print("[OK] %-32s material=%-26s rho=%.3f vol=%.2f cm3 mass=%.4f kg" % (os.path.basename(path), mat.Name, dens, vol, mass))
            doc.Close(True)
        except Exception as e:
            print("[ERR]", os.path.basename(path), repr(e)[:160])
            traceback.print_exc()
    with open(os.path.join(WORK, "custom_materials.json"), "w", encoding="utf-8") as f:
        json.dump({"materials": {k: list(v[:8]) for k, v in MATS.items()}, "parts": res}, f, indent=1)
    print("CUSTOM MATERIALS DONE")


try:
    main()
except Exception:
    traceback.print_exc()
