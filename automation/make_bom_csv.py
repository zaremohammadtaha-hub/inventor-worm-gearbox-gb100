# -*- coding: utf-8 -*-
"""make_bom_csv.py - write 07_Docs/BOM.csv from scripts/placements.json (single source of truth)."""
import os, sys, csv, json

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
PL = json.load(open(os.path.join(HERE, "placements.json"), encoding="utf-8"))
out = os.path.join(GB, "07_Docs", "BOM.csv")
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Item", "Part Number", "Description", "Qty", "Material", "Standard / Spec"])
    for b in PL["bom"]:
        w.writerow([b["item"], b["partno"], b["description"], b["qty"], b["material"], b.get("standard", "")])
print("wrote", out, "items:", len(PL["bom"]), "occurrences:", len(PL["occurrences"]))
