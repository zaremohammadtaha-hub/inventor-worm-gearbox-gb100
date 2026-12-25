# -*- coding: utf-8 -*-
"""
sb_util.py - shared helpers for the GB-105A/B shafts, GB-106A/B bearings and
GB-107..112 hardware build (Project 01 Right-Angle Gearbox Housing).

Design basis: output/gearbox/DESIGN_SPEC.md sections 6, 7, 8 + scripts/gb_dims.py (D).
Only mechanics here; every number comes from D or DESIGN_SPEC (passed in by the build scripts).
"""
import sys, os, builtins, json, time, math, traceback

# gb_common.py references os at module scope without importing it; expose it via builtins
# instead of editing the shared file.
builtins.os = os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import inv_helpers as H
from inv_helpers import *
from gb_common import GB, MODELS, HW, WORK, apply_material, set_iprops, pbox, info, close_doc_if_open
import inv_primitives as P
import gb_dims as D

TEMPLATE = r"C:\Users\Public\Documents\Autodesk\Inventor 2027\Templates\en-US\Metric\Standard (mm).ipt"
INFO_PATH = os.path.join(WORK, "sb_parts_info.json")
LOG_PATH = os.path.join(WORK, "sb_log.txt")
PROJECT = "Project 01 - Right-Angle Gearbox Housing"
HW_DIR = HW  # 02_Hardware folder (gb_common.HW)
MM_LENGTH_UNITS = 11269  # kMillimeterLengthUnits, observed from the metric (mm) template


# --------------------------------------------------------------------------- #
# logging / json
# --------------------------------------------------------------------------- #
def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    try:
        print(line)
    except Exception:
        pass
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def write_info(recs):
    """Merge the part records into work/sb_parts_info.json (keeps records of other script)."""
    data = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "units": "mm", "parts": {}}
    if os.path.isfile(INFO_PATH):
        try:
            with open(INFO_PATH, "r", encoding="utf-8") as f:
                old = json.load(f)
            if isinstance(old.get("parts"), dict):
                data["parts"].update(old["parts"])
        except Exception as e:
            log("info load warn: %s" % str(e)[:120])
    for r in recs:
        data["parts"][r["part_no"]] = r
    with open(INFO_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    log("wrote %s (%d parts)" % (INFO_PATH, len(data["parts"])))
    return INFO_PATH


# --------------------------------------------------------------------------- #
# document + geometry helpers (all dimensions mm, axis = local Z)
# --------------------------------------------------------------------------- #
def new_metric_part(app):
    tpl = TEMPLATE if os.path.isfile(TEMPLATE) else None
    doc = new_part(app, tpl)
    try:
        doc.Activate()
    except Exception as e:
        log("activate warn: %s" % str(e)[:100])
    return doc


def cyl_z(app, comp, d, z0, z1, op="join", name="Cyl"):
    """Solid cylinder diameter d (mm) from z=z0 to z=z1 along +Z; op: new|join|cut|intersect."""
    if abs(z0) > 1e-9:
        wp = offset_workplane(comp, "XY", z0, name=name + "_WP")
        sk = add_sketch_on_plane(comp, wp, name)
    else:
        sk = add_sketch(comp, "XY", name)
    circle_mm(app, sk, 0, 0, d)
    f = extrude_mm(comp, sk, z1 - z0, op, "positive")
    try:
        f.Name = name
    except Exception:
        pass
    return f


def cut_bore(app, comp, d, z_from, depth=None, through=True, name="Bore"):
    """Coaxial circular cut diameter d from plane z=z_from in +Z (through all or fixed depth)."""
    if abs(z_from) > 1e-9:
        wp = offset_workplane(comp, "XY", z_from, name=name + "_WP")
        sk = add_sketch_on_plane(comp, wp, name)
    else:
        sk = add_sketch(comp, "XY", name)
    circle_mm(app, sk, 0, 0, d)
    if through:
        f = extrude_mm(comp, sk, 100.0, "cut", "positive", through_all=True)
    else:
        f = extrude_mm(comp, sk, depth, "cut", "positive")
    try:
        f.Name = name
    except Exception:
        pass
    return f


def hex_pts(af):
    """Regular hexagon across flats AF (mm), vertices at 0/60/... deg; circumradius AF/sqrt(3)."""
    R = af / math.sqrt(3.0)
    return [(R * math.cos(math.radians(60 * k)), R * math.sin(math.radians(60 * k))) for k in range(6)]


def hex_prism_z(app, comp, af, z0, h, op="join", name="Hex"):
    """Regular hexagonal prism AF x h from z=z0 upwards along +Z (op new|join|cut)."""
    if abs(z0) > 1e-9:
        wp = offset_workplane(comp, "XY", z0, name=name + "_WP")
        sk = add_sketch_on_plane(comp, wp, name)
    else:
        sk = add_sketch(comp, "XY", name)
    P.sketch_polygon(app, sk, hex_pts(af))
    f = extrude_mm(comp, sk, h, op, "positive")
    try:
        f.Name = name
    except Exception:
        pass
    return f


def chamfer_circle_edge(app, comp, z_mm, r_mm, d_mm, tag="chamfer"):
    """Equal-distance chamfer d_mm on circular edge(s) at height z, radius r (mm)."""
    def pred(e):
        try:
            if e.CurveType != 5124:
                return False
            g = e.Geometry
            return abs(g.Radius * 10.0 - r_mm) < 0.2 and abs(g.Center.Z * 10.0 - z_mm) < 0.2
        except Exception:
            return False
    try:
        return bool(P.chamfer_edges(comp, pred, d_mm, tag))
    except Exception as e:
        log("chamfer %s warn: %s" % (tag, str(e)[:100]))
        return False


def rebuild(doc):
    for obj in (doc, doc.ComponentDefinition):
        try:
            obj.Update()
            return True
        except Exception:
            pass
    return False


def end_chamfer_removed_mm3(R, c):
    """Volume removed by a c x 45 deg chamfer on a circular edge of radius R (mm) -> mm3."""
    if not c or c <= 0:
        return 0.0
    r = R - c
    return math.pi * R * R * c - math.pi * c / 3.0 * (R * R + R * r + r * r)


def add_params(doc, pairs):
    """Named user parameters (mm lengths). Inventor API: UserParameters.AddByExpression(name, expr, units)."""
    up = doc.ComponentDefinition.Parameters.UserParameters
    out = {}
    for name, expr in pairs.items():
        try:
            try:
                p = up.Item(name)
                p.Expression = expr
            except Exception:
                p = up.AddByExpression(name, expr, "mm")
            out[name] = p.Expression
        except Exception as e:
            log("param warn %s: %s" % (name, repr(e)[:110]))
    return out


def set_props(doc, partno, desc, material_text, title=None):
    """iProperties. Design Tracking 'Material' is read-only in Inventor 2027 and 'Revision' does not
    exist there, so set_iprops() prints a warn for those two; the spec material text and project are
    recorded in Summary Comments, Revision Number 'A' in Inventor Summary Information."""
    try:
        set_iprops(doc, partno, desc, material=material_text, title=title or desc, rev="A")
    except Exception as e:
        log("set_iprops warn: %s" % str(e)[:100])
    try:
        doc.PropertySets.Item("Design Tracking Properties").Item("Project").Value = PROJECT
    except Exception as e:
        log("iprop Project warn: %s" % str(e)[:90])
    try:
        doc.PropertySets.Item("Inventor Summary Information").Item("Comments").Value = \
            "Material spec: %s; %s" % (material_text, PROJECT)
    except Exception as e:
        log("iprop Comments warn: %s" % str(e)[:90])


def get_iprops(doc):
    keys = ("Title", "Author", "Revision Number", "Part Number", "Description", "Designer",
            "Material", "Revision", "Project", "Comments")
    out = {}
    for sn in ("Inventor Summary Information", "Design Tracking Properties"):
        try:
            ps = doc.PropertySets.Item(sn)
            for i in range(1, ps.Count + 1):
                try:
                    p = ps.Item(i)
                    if p.Name in keys:
                        out[p.Name] = str(p.Value)
                except Exception:
                    pass
        except Exception:
            pass
    return out


# --------------------------------------------------------------------------- #
# verification
# --------------------------------------------------------------------------- #
def evaluate(partno, doc, exp_bbox, spec_vol_cm3, analytic_vol_cm3=None, tol_bbox=0.3, tol_vol_pct=2.0):
    """Compare measured body count / bbox / volume / density / material against expected."""
    comp = doc.ComponentDefinition
    info(comp, tag="BUILT " + partno, print_it=True)
    b = pbox(comp)
    vol = float(comp.MassProperties.Volume)
    mass = float(comp.MassProperties.Mass)
    bodies = comp.SurfaceBodies.Count
    checks = []

    def add(name, exp, meas, ok, unit, extra=None):
        c = {"name": name, "expected": exp, "measured": meas, "unit": unit,
             "status": "PASS" if ok else "FAIL"}
        if extra:
            c.update(extra)
        checks.append(c)

    add("solid_body_count", 1, bodies, bodies == 1, "count")
    for i, ax in enumerate("xyz"):
        add("bbox_min_" + ax, exp_bbox["min"][i], b["min"][i],
            abs(b["min"][i] - exp_bbox["min"][i]) <= tol_bbox, "mm")
        add("bbox_max_" + ax, exp_bbox["max"][i], b["max"][i],
            abs(b["max"][i] - exp_bbox["max"][i]) <= tol_bbox, "mm")
    dev = (vol - spec_vol_cm3) / spec_vol_cm3 * 100.0
    add("volume_vs_spec", spec_vol_cm3, round(vol, 4), abs(dev) <= tol_vol_pct, "cm3",
        {"deviation_pct": round(dev, 3)})
    if analytic_vol_cm3 is not None:
        dev2 = (vol - analytic_vol_cm3) / analytic_vol_cm3 * 100.0
        add("volume_vs_analytic", round(analytic_vol_cm3, 4), round(vol, 4), abs(dev2) <= tol_vol_pct,
            "cm3", {"deviation_pct": round(dev2, 3)})
    dens = (mass / (vol * 1e-6)) if vol > 0 else 0.0
    add("density_plausible_steel", "6500..8500", round(dens, 1), 6500.0 <= dens <= 8500.0, "kg/m3")
    mat = ""
    try:
        mat = comp.Material.Name
    except Exception:
        pass
    add("material_assigned", "non-empty", mat, bool(mat), "text")
    try:
        lu = doc.UnitsOfMeasure.LengthUnits
        add("units_mm", MM_LENGTH_UNITS, lu, lu == MM_LENGTH_UNITS, "enum")
    except Exception as e:
        log("units check warn: %s" % str(e)[:80])
    feats = []
    try:
        for i in range(1, comp.Features.Count + 1):
            feats.append(comp.Features.Item(i).Name)
    except Exception:
        pass
    return {
        "part_no": partno, "bodies": bodies, "bbox_mm": b,
        "volume_cm3": round(vol, 4), "mass_kg": round(mass, 5),
        "density_kg_m3": round(dens, 1), "material": mat,
        "features": feats, "checks": checks,
        "status": "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL",
    }


def save_and_stat(doc, path, tag=""):
    H.save_doc(doc, path)   # gb_common.save_part is broken in this project (save_doc not imported there)
    print("SAVED", path, "(%s)" % tag)
    time.sleep(0.3)
    exists = os.path.isfile(path)
    size = os.path.getsize(path) if exists else 0
    return {"exists": exists, "size_bytes": size, "status": "PASS" if (exists and size > 10000) else "FAIL"}


def readback_all(app, recs):
    """Reopen each saved .ipt from disk, measure it and merge the readback checks into the records."""
    for rec in recs:
        if rec.get("status") == "FAIL" and not rec.get("file"):
            continue
        path = rec.get("file")
        d = None
        try:
            d = open_doc(app, path, True)
            c = d.ComponentDefinition
            rb = info(c, tag="READBACK " + rec["part_no"], print_it=True)
            mat = ""
            try:
                mat = c.Material.Name
            except Exception:
                pass
            ip = get_iprops(d)
            params_rb = {}
            try:
                up = c.Parameters.UserParameters
                for i in range(1, up.Count + 1):
                    p = up.Item(i)
                    params_rb[p.Name] = p.Expression
            except Exception as e:
                log("readback params warn %s: %s" % (rec["part_no"], str(e)[:90]))
            chk = []

            def add(name, exp, meas, ok, unit):
                chk.append({"name": name, "expected": exp, "measured": meas, "unit": unit,
                            "status": "PASS" if ok else "FAIL"})

            add("readback_bodies", 1, rb["bodies"], rb["bodies"] == 1, "count")
            dvol = abs(rb["volume_cm3"] - rec["volume_cm3"])
            add("readback_volume_matches", rec["volume_cm3"], rb["volume_cm3"],
                dvol <= max(0.005, 0.001 * rec["volume_cm3"]), "cm3")
            bb = rb["bbox_mm"]
            bmax_diff = max(abs(bb[k][i] - rec["bbox_mm"][k][i]) for k in ("min", "max") for i in (0, 1, 2))
            add("readback_bbox_matches", rec["bbox_mm"], bb, bmax_diff <= 0.01, "mm")
            add("readback_material", rec["material"], mat, mat == rec["material"], "text")
            for key, exp, nm in (("Part Number", rec["part_no"], "iprop_part_number"),
                                 ("Description", rec["description"], "iprop_description"),
                                 ("Revision Number", "A", "iprop_revision_number"),
                                 ("Title", rec["description"], "iprop_title"),
                                 ("Project", PROJECT, "iprop_project")):
                val = ip.get(key, "")
                add(nm, exp, val, val == exp, "text")
            # Design Tracking 'Material' is read-only: holds the library material name
            mval = ip.get("Material", "")
            add("iprop_material_library", rec.get("material_lib", ""), mval,
                mval == rec.get("material_lib", ""), "text")
            # requested spec material text is stored in Summary Comments (Design Tracking 'Material' read-only)
            cm = ip.get("Comments", "")
            add("iprop_material_spec_text", rec["material_text"], cm,
                rec["material_text"] in cm, "text")
            ok_params = all(params_rb.get(k) == v for k, v in rec.get("parameters_used", {}).items())
            add("readback_user_parameters", len(rec.get("parameters_used", {})), len(params_rb),
                ok_params and len(params_rb) >= len(rec.get("parameters_used", {})), "count")
            rec["readback"] = {
                "bodies": rb["bodies"], "bbox_mm": bb, "volume_cm3": rb["volume_cm3"],
                "mass_kg": rb["mass_kg"], "material": mat, "iprops": ip,
                "user_parameters": params_rb, "checks": chk,
            }
            rec["checks"] = list(rec.get("checks", [])) + chk
            rec["status"] = "PASS" if all(x["status"] == "PASS" for x in rec["checks"]) else "FAIL"
        except Exception as e:
            log("readback FAIL %s: %s" % (rec.get("part_no"), traceback.format_exc()[-600:]))
            rec.setdefault("issues", []).append("readback: " + str(e)[:200])
            rec["status"] = "FAIL"
            rec["readback"] = {"error": str(e)[:200]}
        finally:
            if d is not None:
                try:
                    d.Close(True)
                except Exception as e:
                    log("close warn: %s" % str(e)[:80])


def finish(app, recs, heading):
    readback_all(app, recs)
    write_info(recs)
    log("DONE %s: %s" % (heading, ", ".join("%s=%s" % (r["part_no"], r.get("status")) for r in recs)))
    summary = {r["part_no"]: {"status": r.get("status"), "volume_cm3": r.get("volume_cm3"),
                              "mass_kg": r.get("mass_kg"), "file": r.get("file")} for r in recs}
    print(json.dumps(summary, indent=1))
    return recs
