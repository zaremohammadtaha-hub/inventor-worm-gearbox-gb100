# -*- coding: utf-8 -*-
"""ext_build_conj_wheel.py - build 01_Models/08_Worm_Wheel.ipt with the TRUE CONJUGATE tooth form.

Reads work/conj_wheel_sections.json (written by scripts/conj_wheel_gen.py) and lofts 11 section
sketches on offset XY workplanes (480/240-pt closed polygons = 20 conjugate teeth each), then
adds hub D34x20, cuts bore D26 H7 + keyway 8x3.3 on local -Y side, chamfers bore edges 0.8x45,
assigns the custom CuSn12 (CuSn12-C) material and GB-113 Rev C iProperties, saves and reports
volume / mass / bbox.  Leaves the document closed.

Run:  python inventor_bridge.py run output\\gearbox\\scripts\\ext_build_conj_wheel.py
"""
import sys, os, math, json, time, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D
import ext_gear_lib as X

RESULT = {}
T0 = time.time()
IPT = os.path.join(MODELS, "08_Worm_Wheel.ipt")
SEC_JSON = os.path.join(WORK, "conj_wheel_sections.json")
OUT_INFO = os.path.join(WORK, "conj_wheel_build_info.json")
PREVIEW = os.path.join(WORK, "conj_wheel_preview.png")

MAT_BRONZE = {
    "base": "Bronze, Cast", "name": "CuSn12 (CuSn12-C)",
    "density": 8.80, "E": 110.0, "nu": 0.33, "ys": 170.0, "uts": 300.0, "exp": 1.8e-5,
    "note": ("Tin bronze CuSn12-C (EN 1982); assumed typical: rho 8.8 g/cm3, E 110 GPa, "
             "Rp0.2 170 MPa, Rm 300 MPa (ASSUMED)"),
}


def log(*a):
    print(*a, flush=True)


def chain_poly_retry(sk, pts, close=True):
    """Closed polyline through pts (mm) with COM retries on transient failures."""
    def P(x, y):
        return app.TransientGeometry.CreatePoint2d(mm(x), mm(y))

    def add(p, q):
        last = None
        for attempt in range(5):
            try:
                return sk.SketchLines.AddByTwoPoints(p, q)
            except Exception as e:
                last = e
                log("    line retry %d: %s" % (attempt + 1, repr(e)[:90]))
                time.sleep(2.5)
        raise last

    lines = []
    start = add(P(*pts[0]), P(*pts[1]))
    lines.append(start)
    prev = start.EndSketchPoint
    for (x, y) in pts[2:]:
        ln = add(prev, P(x, y))
        lines.append(ln)
        prev = ln.EndSketchPoint
    if close:
        ln = add(prev, start.StartSketchPoint)
        lines.append(ln)
    return lines


def hide_work(comp):
    for coll in ("WorkPlanes", "WorkAxes", "WorkPoints"):
        try:
            c = getattr(comp, coll)
            for i in range(c.Count, 0, -1):
                try:
                    c.Item(i).Visible = False
                except Exception:
                    pass
        except Exception:
            pass


def ensure_bronze_material(doc, comp):
    base, name = MAT_BRONZE["base"], MAT_BRONZE["name"]
    ms = doc.Materials
    found = None
    for i in range(1, ms.Count + 1):
        m = ms.Item(i)
        if m.Name == name:
            found = m
            break
    if found is None:
        base_mat = None
        for i in range(1, ms.Count + 1):
            m = ms.Item(i)
            if m.Name.lower() == base.lower():
                base_mat = m
                break
        if base_mat is None:
            # try to make library materials visible by assigning through comp.Material? enumerate names
            names = []
            for i in range(1, ms.Count + 1):
                try:
                    names.append(ms.Item(i).Name)
                except Exception:
                    pass
            raise KeyError("base material %r not found; available: %s" % (base, names[:40]))
        comp.Material = base_mat
        found = comp.Material.Copy(name)
        for attr, key in (("Density", "density"), ("YoungsModulus", "E"), ("PoissonsRatio", "nu"),
                          ("YieldStrength", "ys"), ("UltimateTensileStrength", "uts"),
                          ("LinearExpansion", "exp")):
            try:
                setattr(found, attr, MAT_BRONZE[key])
            except Exception as e:
                log("   material prop warn", attr, repr(e)[:80])
        try:
            found.Comment = MAT_BRONZE["note"]
        except Exception:
            pass
    comp.Material = found
    return comp.Material


def chamfer_bore(comp, radius_mm=13.0, z_list=(-10.0, 10.0), dist=0.8):
    edges = []
    for e in body_edges(comp):
        try:
            p1, p2 = e.StartVertex.Point, e.StopVertex.Point
            z1, z2 = p1.Z * 10, p2.Z * 10
            r1 = math.hypot(p1.X * 10, p1.Y * 10)
            r2 = math.hypot(p2.X * 10, p2.Y * 10)
            if abs(z1 - z2) < 0.05 and abs(r1 - radius_mm) < 0.5 and abs(r2 - radius_mm) < 0.5:
                if any(abs(z1 - zt) < 0.06 for zt in z_list):
                    edges.append(e)
        except Exception:
            pass
    log("  bore chamfer candidate edges:", len(edges))
    if edges:
        chamfer_mm(comp, edges, dist)
        log("  chamfer %d edges (%.2f mm)" % (len(edges), dist))
    return len(edges)


_DOC = [None]


def main():
    close_doc_if_open(app, IPT)
    with open(SEC_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    stats = data["stats"]; sections = data["sections"]
    log("BUILD CONJ WHEEL: phase_b=%.4f deg, %d sections, pts/section=%s, json phase=%s" % (
        stats["phase_b_deg"], len(sections), [s["n_points"] for s in sections], stats["phase_b_deg"]))

    doc = new_part(app)
    _DOC[0] = doc
    comp = doc.ComponentDefinition

    # ---------------- root/rim cylinder r = RF2 (17.65) over the 18 mm toothed face width
    wp_r = offset_workplane(comp, "XY", -9.0, "WP_Rim")
    skr = add_sketch_on_plane(comp, wp_r, "Rim_D35.3")
    circle_mm(app, skr, 0, 0, 2.0 * stats["RF2_mm"])
    er = extrude_mm(comp, skr, 18.0, "newbody", "positive")
    er.Name = "Rim_RootCyl_D35.3x18"
    log("  rim cylinder created: %s (%.1fs elapsed)" % (info(comp, "rim")["volume_cm3"], time.time() - T0))

    # ---------------- single-tooth loft (11 sections, closed tooth polygon with foot inside hub)
    secs = app.TransientObjects.CreateObjectCollection()
    for i, s in enumerate(sections):
        z = s["z_mm"]; pts = s["tooth_points"]
        wp = offset_workplane(comp, "XY", z, "WP_Tooth_%02d" % (i + 1))
        sk = add_sketch_on_plane(comp, wp, "ToothSec_%02d_z%+.1f" % (i + 1, z))
        chain_poly_retry(sk, pts, close=True)
        secs.Add(sk.Profiles.AddForSolid())
        log("  tooth section %2d z=%+5.1f  %d pts  sketch ok (%.1fs elapsed)" % (
            i + 1, z, len(pts), time.time() - T0))

    lf = comp.Features.LoftFeatures
    loft = lf.Add(lf.CreateLoftDefinition(secs, C.kJoinOperation))
    loft.Name = "WheelTooth_ConjLoft"
    d = info(comp, "after single conjugate tooth loft")
    RESULT["after_tooth_loft"] = d
    log("  tooth loft joined (%.1fs elapsed)" % (time.time() - T0))

    # ---------------- circular pattern 20x about the wheel Z axis
    ax = comp.WorkAxes.Item(3)                 # origin Z axis
    col = app.TransientObjects.CreateObjectCollection()
    col.Add(loft)
    pdef = comp.Features.CircularPatternFeatures.CreateDefinition(
        col, ax, True, int(stats["n_teeth"]), 2.0 * math.pi, True)
    pat = comp.Features.CircularPatternFeatures.AddByDefinition(pdef)
    pat.Name = "WheelTeeth_Pattern20x"
    try:
        doc.Update()
    except Exception:
        pass
    d = info(comp, "after 20x circular pattern (toothed blank)")
    RESULT["after_pattern"] = d
    RESULT["pattern_health"] = int(pat.HealthStatus)
    log("  pattern health=%s (%.1fs elapsed)" % (pat.HealthStatus, time.time() - T0))

    # ---------------- hub boss D34 x 20
    wp_h = offset_workplane(comp, "XY", -X.WHEEL_HUB_W / 2, "WP_Hub")
    skh = add_sketch_on_plane(comp, wp_h, "HubBoss_D34")
    circle_mm(app, skh, 0, 0, X.WHEEL_HUB_D)
    eh = extrude_mm(comp, skh, X.WHEEL_HUB_W, "join", "positive")
    eh.Name = "Hub_D34x20"

    # ---------------- bore D26 through
    wp_b = offset_workplane(comp, "XY", -X.WHEEL_HUB_W / 2, "WP_Bore")
    skb = add_sketch_on_plane(comp, wp_b, "Bore_D26")
    circle_mm(app, skb, 0, 0, X.WHEEL_BORE)
    eb = extrude_mm(comp, skb, X.WHEEL_HUB_W, "cut", "positive")
    eb.Name = "Bore_D26H7"

    # ---------------- hub keyway 8 x 3.3 on local -Y side, through 20
    wp_k = offset_workplane(comp, "XZ", -(X.WHEEL_BORE / 2.0 + X.KEYWAY_DEPTH_HUB))
    skk = add_sketch_on_plane(comp, wp_k, "HubKeyway_8x3.3")
    rect_corners_mm(app, skk, -X.KEY_B / 2.0, -11.0, X.KEY_B / 2.0, 11.0)
    ek = extrude_mm(comp, skk, 6.0, "cut", "positive")
    ek.Name = "HubKeyway_DIN6885_8x3.3"

    # ---------------- bore chamfer 0.8 x 45 deg at both faces (hub outer edges stay square, as old part)
    nch = chamfer_bore(comp, 13.0, (-10.0, 10.0), 0.8)
    d = info(comp, "final solid")
    RESULT["final_solid"] = d
    RESULT["bore_chamfer_edges"] = nch

    # ---------------- features summary
    feats = []
    for i in range(1, comp.Features.Count + 1):
        f = comp.Features.Item(i)
        feats.append({"name": f.Name, "type": int(f.Type)})
    RESULT["features"] = feats
    log("  features:", feats)

    # ---------------- material + iProperties
    hide_work(comp)
    mat = ensure_bronze_material(doc, comp)
    RESULT["material"] = {"name": mat.Name, "density": round(float(mat.Density), 4),
                          "E_GPa": round(float(mat.YoungsModulus), 2),
                          "nu": round(float(mat.PoissonsRatio), 3)}
    log("  material:", RESULT["material"])
    desc = "Worm Wheel (z2=20, m=2, LH, bore D26 keyed 8x3.3) - CONJUGATE flank"
    set_iprops(doc, D.PN["WHEEL"], desc, material=mat.Name, title="Worm Wheel GB-113", rev="C",
               designer="Taha Zare")
    try:
        dps = doc.PropertySets.Item("Design Tracking Properties")
        dps.Item("Engineer").Value = "Taha Zare"
        dps.Item("Designer").Value = "Taha Zare"
        dps.Item("Revision").Value = "C"
        dps.Item("Material").Value = mat.Name
    except Exception as e:
        log("  iprop extra warn", repr(e)[:100])
    try:
        sis = doc.PropertySets.Item("Inventor Summary Information")
        sis.Item("Author").Value = "Taha Zare"
        sis.Item("Revision Number").Value = "C"
    except Exception as e:
        log("  iprop summary warn", repr(e)[:100])
    # read back iProps
    ip = {}
    try:
        dps = doc.PropertySets.Item("Design Tracking Properties")
        for k in ("Part Number", "Description", "Revision", "Designer", "Engineer", "Material"):
            ip[k] = str(dps.Item(k).Value)
        sis = doc.PropertySets.Item("Inventor Summary Information")
        for k in ("Title", "Author", "Revision Number"):
            ip[k] = str(sis.Item(k).Value)
    except Exception as e:
        log("  iprop readback warn", repr(e)[:100])
    RESULT["iprops"] = ip
    log("  iProps:", ip)

    # ---------------- save + preview + readback
    save_doc(doc, IPT)
    RESULT["saved"] = IPT
    RESULT["bytes"] = os.path.getsize(IPT)
    try:
        d = info(comp, "saved conjugate wheel")
        RESULT["final"] = d
    except Exception as e:
        log("  info warn", repr(e)[:100])
    try:
        iso_view(app, (0.85, -1.0, 0.7), up=(0, 0, 1))
        save_view_image(app, PREVIEW, 1400, 900)
        log("  preview:", PREVIEW)
    except Exception as e:
        log("  preview warn", repr(e)[:100])
    doc.Close(True)

    # ---------------- reopen read-only and verify persisted volume/mass/material/iProps
    d2 = cast(app.Documents.Open(IPT, True), "PartDocument")
    c2 = d2.ComponentDefinition
    try:
        d = info(c2, "reopened conjugate wheel")
        RESULT["reopen"] = d
        RESULT["reopen_material"] = {"name": c2.Material.Name, "density": round(float(c2.Material.Density), 4)}
        log("  reopen material:", RESULT["reopen_material"])
    except Exception as e:
        log("  reopen info warn", repr(e)[:100])
    d2.Close(True)

    RESULT["elapsed_s"] = round(time.time() - T0, 1)
    with open(OUT_INFO, "w", encoding="utf-8") as f:
        json.dump(RESULT, f, indent=1)
    log("ELAPSED %.1fs" % (time.time() - T0))
    log("BUILD CONJ WHEEL DONE")


try:
    main()
except Exception:
    traceback.print_exc()
    try:
        if _DOC[0] is not None:
            _DOC[0].Close(True)
            print("closed partial doc", flush=True)
    except Exception as e:
        print("partial doc close warn", repr(e)[:100], flush=True)
    try:
        with open(OUT_INFO, "w", encoding="utf-8") as f:
            json.dump({"error": traceback.format_exc()[-2000:], **RESULT}, f, indent=1)
    except Exception:
        pass
    print("BUILD CONJ WHEEL FAILED", flush=True)
