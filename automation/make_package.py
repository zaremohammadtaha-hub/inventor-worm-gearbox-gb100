# -*- coding: utf-8 -*-
"""make_package.py - merge drawing PDFs (+ report) into 05_Exports/Gearbox_Package.pdf and validate files.
Run: python output/gearbox/scripts/make_package.py
"""
import os, sys, json, re
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
GB = os.path.dirname(HERE)
DRAW = os.path.join(GB, "04_Drawings")
EXPORT = os.path.join(GB, "05_Exports")
DOCS = os.path.join(GB, "07_Docs")

ORDER = [
    ("00_Main_Assembly_Drawing.pdf", "Assembly drawing (2 sheets A2, Rev C BOM 19 items / 45 occurrences)"),
    ("01_Housing_Drawing.pdf", "Housing GB-101 A2"),
    ("02_Top_Cover_Drawing.pdf", "Top cover GB-102 A3"),
    ("03_Bearing_Retainer_Drawing.pdf", "Retainers GB-103A/B A3 (Rev C: oil seal seats D52 / D55)"),
    ("04_Gasket_Drawing.pdf", "Gasket GB-104 A3"),
    ("05a_Input_Shaft_Drawing.pdf", "Worm shaft GB-105A A3 (Rev C)"),
    ("05b_Output_Shaft_Drawing.pdf", "Output shaft GB-105B A3 (Rev C)"),
    ("08_Worm_Wheel_Drawing.pdf", "Worm wheel GB-113 A3 (Rev C)"),
    ("HW16_Key_Drawing.pdf", "Parallel key GB-114 A3 (Rev C)"),
    ("09_Oil_Seals_Drawing.pdf", "Oil seals GB-115 / GB-116 data sheet A3 (Rev C)"),
    ("REPORT:Design_Report.pdf", "Design report Rev A (Persian, 2 pages A4)"),
    ("REPORT:RevC_Addendum.pdf", "Rev C2 addendum: defect closure, conjugate wheel, durability, virtual tests, FEA & rating (Persian)"),
]


def _resolve(rel):
    if rel.startswith("REPORT:"):
        return os.path.join(GB, "07_Docs", rel.split(":", 1)[1])
    return os.path.join(DRAW, rel)


def main():
    out = pymupdf.open()
    toc = []
    info = []
    for i, (rel, label) in enumerate(ORDER, 1):
        # report paths handled via REPORT: prefix
        p = os.path.abspath(_resolve(rel))
        if not os.path.exists(p):
            print("MISSING", p)
            continue
        src = pymupdf.open(p)
        start = out.page_count + 1
        out.insert_pdf(src)
        pages = src.page_count
        sizes = [(round(pg.rect.width, 1), round(pg.rect.height, 1)) for pg in src]
        toc.append([1, "%02d %s" % (i, label), start])
        info.append({"file": os.path.basename(p), "pages": pages, "sizes_pt": sizes, "start_page": start})
        src.close()
    out.set_toc(toc)
    outp = os.path.join(EXPORT, "Gearbox_Package.pdf")
    out.save(outp, garbage=3, deflate=True)
    print("wrote", outp, "pages:", out.page_count, "size:", os.path.getsize(outp))
    out.close()
    with open(os.path.join(GB, "work", "package_info.json"), "w", encoding="utf-8") as f:
        json.dump({"package": outp, "pages": sum(x["pages"] for x in info), "items": info}, f, indent=1)

    # quick validation of STEP header
    step = os.path.join(EXPORT, "00_Main_Assembly.step")
    if os.path.exists(step):
        with open(step, "r", errors="ignore") as f:
            head = f.read(4000)
        has = ("ISO-10303-21" in head)
        print("STEP header ISO-10303-21:", has, "| size:", os.path.getsize(step))
    # dims manifests
    for fn in sorted(os.listdir(DRAW)):
        if fn.endswith(".dims.json"):
            with open(os.path.join(DRAW, fn), "r", encoding="utf-8") as f:
                d = json.load(f)
            dims = d.get("dims", d if isinstance(d, list) else [])
            n = len(dims)
            ok = sum(1 for x in dims if x.get("ok"))
            print("manifest %-36s dims=%3d ok=%3d all_ok=%s" % (fn, n, ok, d.get("all_ok", ok == n)))


if __name__ == "__main__":
    main()
