# -*- coding: utf-8 -*-
"""ext_animate.py - working-gearbox animation: cutaway display assembly, worm shaft rotating 360 deg
with worm wheel + output shaft + key following at exactly 1/10 (native kinematics verified).
Outputs: work/anim_frames/f_###.png, 06_Renders/06_Gearbox_Working_Animation.gif (+ stills).
Run: python inventor_bridge.py run output\gearbox\scripts\ext_animate.py
"""
import sys, os, math, json, time, shutil
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D
import ext_gear_lib as X

PL = read_placements()
CUT_PART = os.path.join(WORK, "housing_cutaway_Y0.ipt")
ANIM_ASM = os.path.join(WORK, "Animation_Display.iam")
FRAMES = os.path.join(WORK, "anim_frames")
GIF_OUT = os.path.join(RENDER, "06_Gearbox_Working_Animation.gif")
ROT = -1.0   # rotation ratio sign: input +theta -> output +theta/10 (verified zero-interference)


def T_of(name):
    for o in PL["occurrences"]:
        if o["name"] == name:
            return o["transform"]
    raise KeyError(name)


def rot_basis(t, ang_deg):
    a = math.radians(ang_deg)
    c, s = math.cos(a), math.sin(a)
    lx, ly, lz = t["lx"], t["ly"], t["lz"]
    return {"origin": t["origin"],
            "lx": [c * lx[i] + s * ly[i] for i in range(3)],
            "ly": [-s * lx[i] + c * ly[i] for i in range(3)],
            "lz": lz}


def mat_from(t):
    o, lx, ly, lz = t["origin"], t["lx"], t["ly"], t["lz"]
    m = tg.CreateMatrix()
    m.SetCoordinateSystem(tg.CreatePoint(o[0] / 10.0, o[1] / 10.0, o[2] / 10.0),
                          tg.CreateVector(*lx), tg.CreateVector(*ly), tg.CreateVector(*lz))
    return m


def toggle_workfeat():
    try:
        app.CommandManager.ControlDefinitions.Item("AppAllWorkfeaturesCmd").Execute()
        return True
    except Exception as e:
        print("  wf toggle warn", repr(e)[:80])
        return False


def has_highlights(png):
    from PIL import Image
    im = Image.open(png).convert("RGB"); im.thumbnail((600, 400))
    n = 0
    for r, g, b in im.getdata():
        if b > 140 and (b - r) > 70 and (b - g) > 55:
            n += 1
    return n


def build_display_asm():
    close_doc_if_open(app, ANIM_ASM)
    if os.path.exists(ANIM_ASM):
        os.remove(ANIM_ASM)
    asm = new_assembly(app)
    asm.UnitsOfMeasure.LengthUnits = C.kMillimeterLengthUnits
    ac = asm.ComponentDefinition
    for sp in PL["occurrences"]:
        t = sp["transform"]
        path = CUT_PART if sp["name"] == "Housing" else sp["file"]
        occ = ac.Occurrences.Add(path, mat_from(t))
        occ.Name = sp["name"]
        if sp["name"] == "Housing":
            occ.Grounded = True
    asm.Update()
    # new DVR hiding cover group + -Y output hardware (cutaway view)
    try:
        reps = ac.RepresentationsManager.DesignViewRepresentations
        newrep = reps.Add("Anim_Cutaway")
        newrep.Activate()
        col = app.TransientObjects.CreateObjectCollection()
        for i in range(1, ac.Occurrences.Count + 1):
            o = ac.Occurrences.Item(i)
            n = o.Name
            if n in ("Top_Cover", "Gasket", "Breather_M10") or n.startswith(("Washer_M8", "SHCS_M8x25", "Retainer_Out_NY", "Bearing_6209_NY", "SHCS_M5x16_Out_NY")):
                col.Add(o)
        newrep.SetVisibilityOfOccurrences(col, False)
        print("  hidden", col.Count, "occurrences in Anim_Cutaway")
    except Exception as e:
        print("  DVR warn", repr(e)[:120])
    asm.SaveAs(ANIM_ASM, False)
    return asm


def main():
    os.makedirs(FRAMES, exist_ok=True)
    for f in os.listdir(FRAMES):
        if f.endswith(".png"):
            os.remove(os.path.join(FRAMES, f))
    if not os.path.exists(CUT_PART):
        raise RuntimeError("cutaway housing part missing: " + CUT_PART)
    close_doc_if_open(app, ANIM_ASM)
    asm = build_display_asm()
    asm.Close(True)
    # reopen freshly saved display assembly (in-memory doc after SaveAs does not accept Transform edits reliably)
    asm = cast(app.Documents.Open(ANIM_ASM, True), "AssemblyDocument")
    ac = asm.ComponentDefinition
    # activate the cutaway DVR explicitly (after reload the Primary DVR is active by default)
    try:
        reps = ac.RepresentationsManager.DesignViewRepresentations
        for i in range(1, reps.Count + 1):
            if reps.Item(i).Name == "Anim_Cutaway":
                reps.Item(i).Activate()
                print("  activated DVR Anim_Cutaway")
                break
    except Exception as e:
        print("  DVR activate warn", repr(e)[:120])
    asm.Activate()
    occ = {}
    for i in range(1, ac.Occurrences.Count + 1):
        o = ac.Occurrences.Item(i)
        occ[o.Name] = o
    key_names = ("Input_Shaft", "Output_Shaft", "Worm_Wheel", "Key_Wheel")

    def read_xf(oc_):
        tr = oc_.Transformation
        o_, x_, y_, z_ = tr.GetCoordinateSystem()
        return {"origin": [o_.X * 10, o_.Y * 10, o_.Z * 10], "lx": [x_.X, x_.Y, x_.Z],
                "ly": [y_.X, y_.Y, y_.Z], "lz": [z_.X, z_.Y, z_.Z]}

    spec = {n: read_xf(occ[n]) for n in key_names}   # full-precision orthonormal bases from the live assembly
    cam = (0.88, -1.25, 0.80)
    iso_view(app, cam, up=(0, 0, 1))
    try:
        app.ActiveView.Fit()
    except Exception:
        pass
    # work features must be hidden (toggle command; retry until rendered probe is clean)
    test_png = os.path.join(WORK, "anim_probe.png")
    for attempt in range(4):
        save_view_image(app, test_png, 900, 600)
        hl = has_highlights(test_png)
        print("  probe attempt %d highlights: %d" % (attempt + 1, hl), flush=True)
        if hl <= 60:
            break
        toggle_workfeat()
        time.sleep(0.3)

    N = 100
    step = 360.0 / N
    W, H = 1040, 720
    t0 = time.time()
    for k in range(N):
        th = k * step
        occ["Input_Shaft"].Transformation = mat_from(rot_basis(spec["Input_Shaft"], th))
        out = ROT * th / 10.0
        for nm in ("Output_Shaft", "Worm_Wheel", "Key_Wheel"):
            occ[nm].Transformation = mat_from(rot_basis(spec[nm], out))
        asm.Update()
        png = os.path.join(FRAMES, "f_%03d.png" % k)
        save_view_image(app, png, W, H)
        if k % 10 == 0:
            print("  frame %d/%d theta=%.1f (%.1fs)" % (k, N, th, time.time() - t0), flush=True)
    print("frames rendered in %.1fs" % (time.time() - t0))
    # still frames to renders
    for src_k, name in ((0, "07_Working_Cutaway_theta000.png"), (33, "08_Working_Cutaway_theta120.png"), (66, "09_Working_Cutaway_theta240.png")):
        shutil.copyfile(os.path.join(FRAMES, "f_%03d.png" % src_k), os.path.join(RENDER, name))
    # GIF
    from PIL import Image
    imgs = []
    for k in range(N):
        im = Image.open(os.path.join(FRAMES, "f_%03d.png" % k)).convert("RGB")
        im = im.resize((780, 540), Image.LANCZOS)
        p = im.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
        imgs.append(p)
    imgs[0].save(GIF_OUT, save_all=True, append_images=imgs[1:], duration=90, loop=0, optimize=True, disposal=2)
    print("GIF:", GIF_OUT, os.path.getsize(GIF_OUT), "bytes, frames", N)
    asm.Close(True)
    print("ANIMATE DONE")


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
