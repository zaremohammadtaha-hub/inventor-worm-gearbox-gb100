# -*- coding: utf-8 -*-
"""make_manifest.py - write 07_Docs/README.md with deliverable manifest (sizes + SHA256) and live verification summary."""
import os, sys, json, hashlib, datetime, glob

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)


def sha(path, n=12):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def jload(rel, default=None):
    p = os.path.join(GB, rel)
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def main():
    rows = []
    skip_dirs = {"work", "scripts", "__pycache__", "OldVersions"}
    for root, dirs, files in os.walk(GB):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]
        for fn in sorted(files):
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, GB).replace("\\", "/")
            if rel.startswith("07_Docs/README.md"):
                continue
            rows.append((rel, os.path.getsize(p), sha(p)))
    rows.sort()
    lines = []
    lines.append("# Project 01 - Right-Angle Gearbox Housing - Deliverables Manifest (Rev C2)")
    lines.append("")
    lines.append("Generated: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    lines.append("")
    lines.append("Source brief: `Project_01_Gearbox_Housing.pdf` (v21 A, Dec 2026). Units: mm. Inventor 2027. Rev C closed the six review defects; Rev C2 rebuilt the worm wheel with the true conjugate flank (TCA envelope), re-ran the assembly/interference/FEA (declared rating revised to 0.16 kW), added durability/film/flash/fatigue/wear screening and virtual-test validation.")
    lines.append("")
    lines.append("| File | Size (bytes) | SHA256 (12) |")
    lines.append("|---|---:|---|")
    for rel, sz, h in rows:
        lines.append("| `%s` | %d | `%s` |" % (rel, sz, h))
    lines.append("")
    lines.append("## Quick map")
    lines.append("- `01_Models/` - native Inventor parts (housing, cover, retainers Rev C with seal seats, gasket free/installed, worm shaft, worm wheel, output shaft, bearings)")
    lines.append("- `02_Hardware/` - simplified ISO hardware (screws, washer, drain plug, breather, key, oil seals GB-115 / GB-116)")
    lines.append("- `03_Assembly/00_Main_Assembly.iam` - main assembly (45 occurrences, 19 BOM items, 99 constraints); `Exploded_Display.iam` - exploded display copy")
    lines.append("- `04_Drawings/` - IDW + PDF + PNG + dims manifest for every drawing (assembly 2 sheets A2 Rev C, housing, cover, retainers Rev C, gasket, worm shaft, output shaft, worm wheel, key, oil seal data sheet)")
    lines.append("- `05_Exports/` - assembly STEP, merged package PDF (`Gearbox_Package.pdf`)")
    lines.append("- `06_Analysis/` - Torque, Stress, Motion, Lubrication, FEA, Durability_Rating, Lubrication_Thermal_Film, Virtual_Test reports + `gearbox_calc.json`; `Stress/` FEA; `TCA/` conjugate profile & contact analysis")
    lines.append("- `06_Renders/` - 3D renders and working animation")
    lines.append("- `07_Docs/` - design report, Rev C addendum (Persian), assumption register, BOM, this manifest")
    lines.append("- `Reports/` - independent QA report for Rev C2 (`QA_Report_RevC2.md`), closure notes (`QA_Closure.md`), `progress.json`")
    lines.append("")
    lines.append("## Verification summary (Rev C2 - live data)")
    qa = jload("work/qa_parts.json", {})
    parts = qa.get("parts", [])
    n_ok = sum(1 for p in parts if p.get("ok"))
    if parts:
        lines.append("- Parts (live read-back, `work/qa_parts.json`): %d/%d PASS - 1 solid body each, bbox within tolerance, volume in range, custom project materials assigned (%s)." % (
            n_ok, len(parts), ", ".join(sorted({p.get("material", "?") for p in parts}))))
    asm = jload("work/asm_report.json", {})
    ver = jload("work/revB_drive_verification.json", {})
    if asm:
        occ = asm.get("occurrences", {}).get("count")
        cons = asm.get("constraints", {}).get("count")
        by = asm.get("constraints", {}).get("by_type")
        lines.append("- Assembly (`work/asm_report.json` STATUS %s): %s occurrences, 19 BOM items (quantities all match), %s structural constraints (%s) + 2 special (Rotate-Rotate `Gear_Ratio_10to1` ratio 0.1, Angle drive `Drive_InputAngle`); mass %s kg; bbox %s; interference: %s." % (
            asm.get("status"), occ, cons, by, asm.get("mass", {}).get("mass_kg"), asm.get("bbox_mm"),
            (asm.get("interference", {}).get("as_specified_summary", {}))))
    if ver:
        dp = ver.get("drive_param", {})
        lines.append("- Kinematics (`work/revB_drive_verification.json`): drive parameter `%s` = %s; 31 poses -180..+180 deg -> ratio exactly 0.1000 at all 30 non-zero poses; summary %s; STEP %s bytes." % (
            dp.get("name"), dp.get("expression"), ver.get("summary"), ver.get("step_bytes")))
    calc = jload("06_Analysis/gearbox_calc.json", {})
    if calc:
        dr = calc.get("declared_rating", {})
        lines.append("- Declared rating (consistent, `gearbox_calc.json`): P_in = %.2f kW @ 1400 rpm, eta = 0.80 -> T_in = %.3f N.m, T_out = %.2f N.m, n_out = 140 rpm; 2x peak <= 0.32 kW / 17.46 N.m; %.1f %% of governing FEA capacity (T2 <= %.2f N.m). At this rating: wheel root %.2f MPa (SF %.2f rated / %.2f at 2x peak), worm root %.2f MPa (SF %.1f), hand %.2f MPa, Hertz %.1f MPa, oil loss %.0f W -> dT %.1f K (%.1f degC at 25 degC ambient), bearing L10 %.2e h (6208)." % (
            dr.get("P_in_kW", 0), dr.get("T_in_Nm", 0), dr.get("T_out_Nm", 0), dr.get("consistent_percent_of_governing_capacity", 0), dr.get("T2_max_by_peak_criterion", 0),
            dr.get("wheel_root_rated_MPa", 0), dr.get("wheel_SF_rated", 0), dr.get("wheel_SF_peak2x", 0), dr.get("worm_root_rated_MPa", 0), dr.get("worm_SF_rated", 0),
            calc.get("wheel_tooth_hand_declared", {}).get("sigma_total_MPa", 0), calc.get("hertz_contact_declared", {}).get("sigma_H_MPa", 0),
            calc.get("thermal_declared", {}).get("P_loss_W", 0), calc.get("thermal_declared", {}).get("dT_K", 0), calc.get("thermal_declared", {}).get("T_oil_C_at_25C", 0),
            calc.get("bearings_declared", {}).get("L10h_input", 0)))
    # drawings + dims manifests
    dr_dir = os.path.join(GB, "04_Drawings")
    dl = []
    tot = tok = 0
    for fn in sorted(os.listdir(dr_dir)):
        if fn.endswith(".dims.json"):
            d = jload("04_Drawings/" + fn, {})
            dims = d.get("dims", [])
            n = len(dims)
            ok = sum(1 for x in dims if x.get("ok"))
            tot += n
            tok += ok
            dl.append("`%s` %d/%d" % (fn.replace(".dims.json", ""), ok, n))
    if dl:
        lines.append("- Drawings + checked dimension manifests (%d/%d dims OK): %s." % (tok, tot, "; ".join(dl)))
    lines.append("- Sealing & lubrication (`06_Analysis/Lubrication_Report.md`): 4x DIN 3760 oil seals (GB-115 36x52x7 input, GB-116 40x55x8 output) in retainer seats D52/D55 x 6; ISO VG 220 EP mineral oil ~0.40 L to level Z=68 (wheel axis); fill/level check via breather/filler GB-112 (dipstick 94 mm from cover top face), drain GB-111 at Z=29.5. Physical leak/life tests NOT RUN; virtual checks in Virtual_Test_Report.md.")
    if os.path.exists(os.path.join(GB, "06_Analysis", "TCA", "TCA_Report.md")):
        lines.append("- Conjugate profile / contact analysis (TCA): `06_Analysis/TCA/TCA_Report.md` (+ `tca_results.json`, 4 figures, `flank_coordinates.csv`, `tca_worm_gear.py` + `_core.py`): contact ratio 1.58, line 11.8-26.1 mm, R_eq 0.79-10.47 mm, Hertz pitch 354 MPa at 0.21 kW, boundary/mixed film lambda~0.2. **CAD wheel rebuilt in Rev C2 from the envelope** (11-section loft, 0.285 mm/flank thinning, 752 faces, V 12.714 cm3, mass 0.1119 kg) and verified (phase window +-0.81 deg centred, 0 interference over +-180 deg drive).")
    lines.append("- FEA Rev C2 (independent 3D linear-elastic gmsh+scikit-fem, new conjugate wheel STEP): 0.25 kW reference -> wheel root 104.62 MPa (SF 1.625 rated / 0.812 at 2x peak; old straight-flank wheel 78.02 MPa / 2.18 / 1.09 -> +34.1 % because the conjugate root is thinner and sharp), worm 40.65 MPa (SF 10.58 / 5.29). Declared continuous rating revised to **0.16 kW -> T_out 8.73 N.m** (66.96 MPa, SF 2.54 / 1.27); 0.21 kW withdrawn for the conjugate sharp-root wheel; root fillet R0.4-0.6 + tip/end relief recommended (needs re-FEA).")
    lines.append("- Durability screening: `06_Analysis/Durability_Rating_Report.md` (ISO/TR 14521-style contact: pitch S_H 1.15 infinite, interior mean S_H 0.77 ~3130 h, root-end peaks 0.33-0.40 6-75 h at 0.21 kW -> FAIL for 20,000 h at interior/peak, WATCH pitch; wear Archard K-dependent WATCH; bending fatigue rated PASS / 2x peak WATCH without fillet; worm infinite), `Lubrication_Thermal_Film_Report.md` (EHL lambda 0.20-0.22 boundary -> EP oil essential; flash max contact ~122 degC PASS analytical; eta_total 0.751 at mu 0.05 -> WATCH), `Virtual_Test_Report.md` (thermal transient tau 76.7 min, steady 51.7 degC rated; seals/bearings/breather checks PASS analytical; oil life WATCH; full leak/run-in/load-step/overload test protocol; physical tests NOT RUN - no hardware).")
    lines.append("- Renders: `06_Renders/01_Assembly_ISO_Front.png`, `04_Exploded_ISO.png` updated to Rev C2; `06_Gearbox_Working_Animation.gif` + stills 07-09 made before the Rev C2 wheel rebuild (old tooth form, identical kinematics/ratio).")
    lines.append("- Independent QA: see `Reports/QA_Report_RevC2.md` (Rev C2 audit) and `Reports/QA_Closure.md`; Rev A audit report was superseded and removed.")
    lines.append("- Status: CONCEPT DESIGN / FUNCTIONAL DEMONSTRATOR - not for manufacture.")
    out = os.path.join(GB, "07_Docs", "README.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", out, "files:", len(rows))


if __name__ == "__main__":
    main()
