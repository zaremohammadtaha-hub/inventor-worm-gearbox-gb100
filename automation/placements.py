# -*- coding: utf-8 -*-
"""Generate placements.json (rigid transforms, mm) for 00_Main_Assembly.iam.
Run: python output/gearbox/scripts/placements.py
"""
import os, sys, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gb_dims as D

MODELS = os.path.join(os.path.dirname(HERE), "01_Models")
HW = os.path.join(os.path.dirname(HERE), "02_Hardware")


def T(origin, lx, ly, lz):
    return {"origin": [round(v, 4) for v in origin],
            "lx": [round(v, 6) for v in lx], "ly": [round(v, 6) for v in ly], "lz": [round(v, 6) for v in lz]}


X = (1, 0, 0); Y = (0, 1, 0); Z = (0, 0, 1)
nX = (-1, 0, 0); nY = (0, -1, 0); nZ = (0, 0, -1)


def rot_local_z(t, deg):
    """Rotate a placement transform about its own local Z axis by deg (right-handed)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    lx, ly, lz = t["lx"], t["ly"], t["lz"]
    nx = [round(c * lx[i] + s * ly[i], 6) for i in range(3)]
    ny = [round(-s * lx[i] + c * ly[i], 6) for i in range(3)]
    return {"origin": t["origin"], "lx": nx, "ly": ny, "lz": lz}


PHI_W_DEG = 131.0        # worm-shaft mesh phase about its axis (local Z = global X)
PHASE_G_DEG = 8.1        # OBSOLETE (old straight-flank wheel only): conjugate wheel (Rev D) uses generator phase_b = 0.0 deg, not applied here


def build():
    occ = []
    def add(name, file, folder, t, group, partno, desc, material, qty_note=""):
        occ.append({"name": name, "file": os.path.join(folder, file), "transform": t,
                    "group": group, "partno": partno, "description": desc, "material": material, "note": qty_note})

    # 1 housing (grounded, identity)
    add("Housing", "01_Housing.ipt", MODELS, T((0, 0, 0), X, Y, Z), "Housing", D.PN["HOUSING"], "Gearbox Housing (body + base + seats)", "AlSi7Mg0.3-T6")
    # 2 cover
    add("Top_Cover", "02_Top_Cover.ipt", MODELS, T((0, 0, 152), X, Y, Z), "Cover", D.PN["COVER"], "Top Cover", "AlSi7Mg0.3-T6")
    # gasket installed
    add("Gasket", "04_Gasket_Installed.ipt", MODELS, T((0, 0, 150.9), X, Y, Z), "Seal", D.PN["GASKET"], "Gasket NBR flat 1.5 mm (installed model)", "NBR 70 Shore A")
    # retainers
    add("Retainer_In_PX", "03a_Bearing_Retainer_Input.ipt", MODELS, T((70, 0, 100), Y, Z, X), "Retainers", D.PN["RET_IN"], "Bearing Retainer Input (6208)", "S235JR zinc plated")
    add("Retainer_In_NX", "03a_Bearing_Retainer_Input.ipt", MODELS, T((-70, 0, 100), nY, Z, nX), "Retainers", D.PN["RET_IN"], "Bearing Retainer Input (6208)", "S235JR zinc plated")
    add("Retainer_Out_PY", "03b_Bearing_Retainer_Output.ipt", MODELS, T((0, 60, 68), X, nZ, Y), "Retainers", D.PN["RET_OUT"], "Bearing Retainer Output (6209)", "S235JR zinc plated")
    add("Retainer_Out_NY", "03b_Bearing_Retainer_Output.ipt", MODELS, T((0, -60, 68), X, Z, nY), "Retainers", D.PN["RET_OUT"], "Bearing Retainer Output (6209)", "S235JR zinc plated")
    # bearings
    add("Bearing_6208_PX", "06a_Bearing_6208.ipt", MODELS, T((50, 0, 100), Y, Z, X), "Bearings", D.PN["BRG_IN"], "Deep groove ball bearing 6208 (40x80x18)", "100Cr6 (bearing steel)")
    add("Bearing_6208_NX", "06a_Bearing_6208.ipt", MODELS, T((-50, 0, 100), nY, Z, nX), "Bearings", D.PN["BRG_IN"], "Deep groove ball bearing 6208 (40x80x18)", "100Cr6 (bearing steel)")
    add("Bearing_6209_PY", "06b_Bearing_6209.ipt", MODELS, T((0, 39, 68), X, nZ, Y), "Bearings", D.PN["BRG_OUT"], "Deep groove ball bearing 6209 (45x85x19)", "100Cr6 (bearing steel)")
    add("Bearing_6209_NY", "06b_Bearing_6209.ipt", MODELS, T((0, -39, 68), X, Z, nY), "Bearings", D.PN["BRG_OUT"], "Deep groove ball bearing 6209 (45x85x19)", "100Cr6 (bearing steel)")
    # shafts (rev B: input = integral worm shaft with mesh phase; output = wheel-seat shaft)
    add("Input_Shaft", "05a_Input_Shaft.ipt", MODELS,
        rot_local_z(T((0, 0, 100), Y, Z, X), PHI_W_DEG), "Shafts", D.PN["SHAFT_IN"],
        "Worm Shaft (input, integral worm z1=2 m=2 q=12 LH)", "C45 (1.0503)")
    add("Output_Shaft", "05b_Output_Shaft.ipt", MODELS, T((0, 0, 68), X, nZ, Y), "Shafts", D.PN["SHAFT_OUT"],
        "Output Shaft (wheel seat D26, keyseat 8x7x16)", "C45 (1.0503)")
    # worm wheel + parallel key (rev B): same local frame as Output_Shaft (local Z -> global +Y)
    add("Worm_Wheel", "08_Worm_Wheel.ipt", MODELS, T((0, 0, 68), X, nZ, Y), "Gears", D.PN["WHEEL"],
        "Worm Wheel (z2=20, m=2, LH, keyway 8x3.3)", "CuSn12 bronze")
    add("Key_Wheel", "HW16_Key_8x7x16.ipt", HW, T((0, 0, 68), X, nZ, Y), "Gears", D.PN["KEY"],
        "Parallel key DIN 6885-A 8x7x16", "C45 (1.0503)")
    # cover screws + washers
    for i, (bx, by) in enumerate(D.COVER_BOLTS):
        add("Washer_M8_%d" % (i + 1), "HW11_Washer_ISO7089_8.ipt", HW, T((bx, by, 162), X, Y, Z), "Fasteners", D.PN["WASHER_8"], "Plain washer ISO 7089 - 8", "Steel 8.8 (zinc plated)")
        add("SHCS_M8x25_%d" % (i + 1), "HW10_SHCS_M8x25.ipt", HW, T((bx, by, 162 + D.W8_T), X, nY, nZ), "Fasteners", D.PN["SHCS_M8"], "Hex socket head cap screw ISO 4762 M8x25", "Steel 8.8 (zinc plated)")
    # input retainer screws M5x12: local +Z = shank direction = toward the housing
    # (head sits outside the retainer plate, shank passes through the plate into the tapped hole)
    for side, sx, lx, ly, lz in (("PX", 1, nY, Z, nX), ("NX", -1, Y, Z, X)):
        for i, (y, z) in enumerate(D.ret_positions(D.IN_RET_SCREW_R, D.IN_RET_SCREW_ANGLES, "X", 0.0, D.IN_AXIS[2])):
            add("SHCS_M5x12_In_%s_%d" % (side, i + 1), "HW12_SHCS_M5x12.ipt", HW,
                T((sx * (70 + D.IN_RET_PLATE_T), y, z), lx, ly, lz), "Fasteners", D.PN["SHCS_M5x12"],
                "Hex socket head cap screw ISO 4762 M5x12", "Steel 8.8 (zinc plated)")
    # output retainer screws M5x16
    for side, sy, ly, lz in (("PY", 1, Z, nY), ("NY", -1, nZ, Y)):
        for i, (x, z) in enumerate(D.ret_positions(D.OUT_RET_SCREW_R, D.OUT_RET_SCREW_ANGLES, "Y", 0.0, D.OUT_AXIS[2])):
            add("SHCS_M5x16_Out_%s_%d" % (side, i + 1), "HW13_SHCS_M5x16.ipt", HW,
                T((x, sy * (60 + D.OUT_RET_PLATE_T), z), X, ly, lz), "Fasteners", D.PN["SHCS_M5x16"],
                "Hex socket head cap screw ISO 4762 M5x16", "Steel 8.8 (zinc plated)")
    # drain plug on -X wall
    add("Drain_Plug_M12", "HW14_Plug_M12x1.5.ipt", HW, T((-70, D.DRAIN_Y, D.DRAIN_AXIS_Z), nY, Z, nX), "Plugs", D.PN["DRAIN_PLUG"], "Drain plug M12x1.5 with bonded seal", "Steel 8.8 / NBR")
    # breather on cover
    add("Breather_M10", "HW15_Breather_M10x1.5.ipt", HW, T((D.BREATHER_XY[0], D.BREATHER_XY[1], 162), X, Y, Z), "Plugs", D.PN["BREATHER"], "Breather / filler plug M10x1.5", "Steel 8.8 / NBR")
    # Rev C: radial lip seals in the retainer seal seats (input 36x52x7 at X=69..76 / -76..-69; output 40x55x8 at Y=58..66 / -66..-58)
    add("OilSeal_In_PX", "HW17_OilSeal_36x52x7.ipt", HW, T((69, 0, 100), Y, Z, X), "Seals", D.PN["OILSEAL_IN"],
        "Oil seal DIN 3760 36x52x7 NBR (input shaft)", "NBR 70 Shore A")
    add("OilSeal_In_NX", "HW17_OilSeal_36x52x7.ipt", HW, T((-69, 0, 100), nY, Z, nX), "Seals", D.PN["OILSEAL_IN"],
        "Oil seal DIN 3760 36x52x7 NBR (input shaft)", "NBR 70 Shore A")
    add("OilSeal_Out_PY", "HW18_OilSeal_40x55x8.ipt", HW, T((0, 58, 68), X, nZ, Y), "Seals", D.PN["OILSEAL_OUT"],
        "Oil seal DIN 3760 40x55x8 NBR (output shaft)", "NBR 70 Shore A")
    add("OilSeal_Out_NY", "HW18_OilSeal_40x55x8.ipt", HW, T((0, -58, 68), X, Z, nY), "Seals", D.PN["OILSEAL_OUT"],
        "Oil seal DIN 3760 40x55x8 NBR (output shaft)", "NBR 70 Shore A")

    bom = [
        {"item": 1, "partno": D.PN["HOUSING"], "description": "Gearbox Housing", "qty": 1, "material": "AlSi7Mg0.3-T6", "standard": "GB-101"},
        {"item": 2, "partno": D.PN["COVER"], "description": "Top Cover", "qty": 1, "material": "AlSi7Mg0.3-T6", "standard": "GB-102"},
        {"item": 3, "partno": D.PN["RET_IN"], "description": "Bearing Retainer Input (6208) with oil seal seat D52x6", "qty": 2, "material": "S235JR (1.0038)", "standard": "GB-103A"},
        {"item": 4, "partno": D.PN["RET_OUT"], "description": "Bearing Retainer Output (6209) with oil seal seat D55x6", "qty": 2, "material": "S235JR (1.0038)", "standard": "GB-103B"},
        {"item": 5, "partno": D.PN["GASKET"], "description": "Gasket, flat 2.4x1.5, closed loop 98x78 R6", "qty": 1, "material": "NBR 70 Shore A", "standard": "GB-104"},
        {"item": 6, "partno": D.PN["SHAFT_IN"], "description": "Worm Shaft (integral worm z1=2, m=2, q=12, LH)", "qty": 1, "material": "C45 (1.0503)", "standard": "GB-105A"},
        {"item": 7, "partno": D.PN["SHAFT_OUT"], "description": "Output Shaft (wheel seat D26, keyseat 8x7x16)", "qty": 1, "material": "C45 (1.0503)", "standard": "GB-105B"},
        {"item": 8, "partno": D.PN["BRG_IN"], "description": "Ball bearing 6208 (40x80x18), simplified", "qty": 2, "material": "100Cr6 (bearing steel)", "standard": "ISO 15 / SKF 6208"},
        {"item": 9, "partno": D.PN["BRG_OUT"], "description": "Ball bearing 6209 (45x85x19), simplified", "qty": 2, "material": "100Cr6 (bearing steel)", "standard": "ISO 15 / SKF 6209"},
        {"item": 10, "partno": D.PN["SHCS_M8"], "description": "Hex socket head cap screw M8x25", "qty": 4, "material": "Steel 8.8 (zinc plated)", "standard": "ISO 4762"},
        {"item": 11, "partno": D.PN["WASHER_8"], "description": "Plain washer 8 (16x8.4x1.6)", "qty": 4, "material": "Steel 8.8 (zinc plated)", "standard": "ISO 7089"},
        {"item": 12, "partno": D.PN["SHCS_M5x12"], "description": "Hex socket head cap screw M5x12", "qty": 8, "material": "Steel 8.8 (zinc plated)", "standard": "ISO 4762"},
        {"item": 13, "partno": D.PN["SHCS_M5x16"], "description": "Hex socket head cap screw M5x16", "qty": 8, "material": "Steel 8.8 (zinc plated)", "standard": "ISO 4762"},
        {"item": 14, "partno": D.PN["DRAIN_PLUG"], "description": "Drain plug M12x1.5 with bonded seal, hex AF18", "qty": 1, "material": "Steel 8.8 / NBR", "standard": "DIN 910 (simplified)"},
        {"item": 15, "partno": D.PN["BREATHER"], "description": "Breather / filler plug M10x1.5, hex AF17", "qty": 1, "material": "Steel 8.8 / NBR", "standard": "DIN 3401 (simplified)"},
        {"item": 16, "partno": D.PN["WHEEL"], "description": "Worm Wheel (z2=20, m=2, LH, bore D26 keyed 8x3.3)", "qty": 1, "material": "CuSn12 (CuSn12-C)", "standard": "GB-113 / DIN 3975"},
        {"item": 17, "partno": D.PN["KEY"], "description": "Parallel key DIN 6885-A 8x7x16", "qty": 1, "material": "C45 (1.0503)", "standard": "DIN 6885-A"},
        {"item": 18, "partno": D.PN["OILSEAL_IN"], "description": "Oil seal DIN 3760 36x52x7 NBR (input shaft, in retainer seat)", "qty": 2, "material": "NBR 70 Shore A", "standard": "DIN 3760 / ISO 6194"},
        {"item": 19, "partno": D.PN["OILSEAL_OUT"], "description": "Oil seal DIN 3760 40x55x8 NBR (output shaft, in retainer seat)", "qty": 2, "material": "NBR 70 Shore A", "standard": "DIN 3760 / ISO 6194"},
    ]
    return {"occurrences": occ, "bom": bom}


if __name__ == "__main__":
    data = build()
    out = os.path.join(HERE, "placements.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    print("wrote", out, "occurrences:", len(data["occurrences"]))
    # quick sanity: each transform right-handed orthonormal
    for o in data["occurrences"]:
        t = o["transform"]
        lx, ly, lz = t["lx"], t["ly"], t["lz"]
        cx = [lx[1] * ly[2] - lx[2] * ly[1], lx[2] * ly[0] - lx[0] * ly[2], lx[0] * ly[1] - lx[1] * ly[0]]
        assert all(abs(cx[i] - lz[i]) < 1e-6 for i in range(3)), o["name"]
    print("all transforms right-handed OK")
