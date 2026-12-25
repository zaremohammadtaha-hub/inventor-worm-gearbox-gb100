# -*- coding: utf-8 -*-
"""make_progress.py - write 08_Reports/progress.json and progress.html (live progress dashboard)."""
import os, json, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
TPL = r"<WORKSPACE>\.opencode\skills\inventor-engineering-workflow\assets\progress-dashboard-template.html"
OUT_DIR = os.path.join(GB, "08_Reports")
os.makedirs(OUT_DIR, exist_ok=True)

data = {
    "project": "GB-100 Right-Angle Worm Gearbox — Rev C2 (conjugate wheel + durability + virtual validation)",
    "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    "phases": [
        {"name": "Rev C — materials + seals + retainer seats + assembly", "weight": 12, "status": "done",
         "note": "7 custom materials; GB-115/116 seals; 45 occ / 19 BOM / 99 constraints; mass 10.510 kg"},
        {"name": "Rev C — drawings (assembly, retainers, shafts, wheel, key, seals)", "weight": 12, "status": "done",
         "note": "10 sets; 156/156 checked dims OK"},
        {"name": "Rev C2 — TCA + conjugate wheel CAD rebuild + assembly verification", "weight": 20, "status": "done",
         "note": "envelope wheel 11 sections, V 12.714 cm3, 752 faces; 0 interference; ratio 0.1000; phase window +-0.81 deg; mass 10.5176 kg; STEP 7.15 MB"},
        {"name": "Rev C2 — wheel FEA re-run + rating revision", "weight": 14, "status": "done",
         "note": "new wheel 104.62 MPa @0.25 kW (SF 1.625/0.812) -> declared 0.16 kW / T_out 8.73 N.m (SF 2.54/1.27); 0.21 kW withdrawn"},
        {"name": "Durability screening: EHL, flash, pitting, wear, fatigue", "weight": 14, "status": "done",
         "note": "lambda~0.2 boundary; flash 122 degC; pitting S_H 1.15 pitch / 0.77 interior mean / 0.33-0.40 peaks; wear K-dependent; tests NOT VERIFIED"},
        {"name": "Virtual tests: thermal transient, seals, bearings, breather, oil life + protocol", "weight": 8, "status": "done",
         "note": "tau 76.7 min; rated 51.7 degC; seals/bearings PASS analytical; leak/run-in/life protocol ready; physical tests NOT RUN"},
        {"name": "Docs, addendum PDF, package, manifest, cleanup", "weight": 10, "status": "done",
         "note": "Torque/Stress/Motion/FEA/TCA/Lubrication + addendum Rev C2; package regenerated; 713 obsolete files removed (133 MB)"},
        {"name": "Independent QA audit of Rev C2", "weight": 5, "status": "active",
         "note": "QA_Report_RevC2.md final: PASS WITH MINOR OBSERVATIONS (73 gates: 67 PASS / 0 FAIL / 6 OBS / 0 NOT CHECKED; 77/77 recomputations reproduced)"},
        {"name": "Root fillet/relief redesign + re-FEA", "weight": 3, "status": "pending",
         "note": "needed to restore >=0.21 kW and remove TCA root-end pressure peaks"},
        {"name": "Physical rig tests (leak / run-in / endurance)", "weight": 2, "status": "pending",
         "note": "protocol in Virtual_Test_Report.md; requires first built unit"},
    ],
    "checkpoints": [
        {"time": "19:45", "phase": "TCA", "msg": "Envelope TCA report corrected (tooth-centre frame) + 4 figures + JSON", "status": "done"},
        {"time": "19:51", "phase": "Conjugate CAD", "msg": "New 08_Worm_Wheel.ipt built from envelope: V 12.714 cm3, 0.1119 kg, 752 faces", "status": "done"},
        {"time": "19:52", "phase": "Assembly", "msg": "Rebuilt with conjugate wheel: 45 occ / 19 BOM / 99 constraints, 0 interference, ratio 0.1000, mass 10.5176 kg", "status": "done"},
        {"time": "20:05", "phase": "FEA", "msg": "Wheel FEA re-run: 104.62 MPa @0.25 kW (SF 1.625/0.812); declared rating revised to 0.16 kW", "status": "done"},
        {"time": "20:06", "phase": "Durability", "msg": "EHL lambda 0.2; flash 122 degC; pitting/wear/fatigue screening reports written", "status": "done"},
        {"time": "20:10", "phase": "Virtual tests", "msg": "Virtual_Test_Report: thermal transient, seals, bearings, breather, oil life, test protocol", "status": "done"},
        {"time": "20:55", "phase": "Docs", "msg": "Torque/Stress/Motion/FEA/TCA/Torque reports, RevC_Addendum PDF, DESIGN_SPEC updated; assembly drawing regenerated", "status": "done"},
        {"time": "21:05", "phase": "Cleanup", "msg": "713 obsolete files removed (133 MB); only final Rev C2 deliverables kept", "status": "done"},
        {"time": "21:10", "phase": "QA", "msg": "Independent QA audit report QA_Report_RevC2.md written (first pass FAIL: doc/config only; engineering data verified)", "status": "done"},
        {"time": "21:55", "phase": "QA fixes", "msg": "Designer Taha Zare in all PDFs/CAD docs; qa_parts/custom_materials refreshed; virtual/durability/film/TCA/Lubrication docs rebased to 0.16 kW; assumption register rewritten; manifest/package regenerated; OldVersions removed", "status": "done"},
        {"time": "22:00", "phase": "QA re-audit", "msg": "Independent QA re-audits after fixes: 16 -> 4 -> 0 FAIL; final verdict PASS WITH MINOR OBSERVATIONS (Reports/QA_Report_RevC2.md)", "status": "done"},
    ],
}
with open(os.path.join(OUT_DIR, "progress.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
tpl = open(TPL, encoding="utf-8").read()
html = tpl.replace("{{DATA_JSON}}", json.dumps(data, ensure_ascii=False))
with open(os.path.join(GB, "progress.html"), "w", encoding="utf-8") as f:
    f.write(html)
import shutil
shutil.copyfile(os.path.join(OUT_DIR, "progress.json"), os.path.join(GB, "Reports", "progress.json"))
print("wrote progress.json and progress.html")
