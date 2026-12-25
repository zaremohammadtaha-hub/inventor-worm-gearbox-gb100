# -*- coding: utf-8 -*-
"""fa_md_render.py - render a simple Persian Markdown file (#, ##, -, paragraphs) to a 2-3 page RTL PDF.
Usage: python output/gearbox/scripts/fa_md_render.py input.md output.pdf
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_report as MR


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    R = MR.Report()
    with open(src, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n").strip()
            if not line:
                R.gap(3)
                continue
            if line.startswith("### "):
                R.b(line[4:])
            elif line.startswith("## "):
                R.h2(line[3:])
            elif line.startswith("# "):
                R.h1(line[2:])
            elif line.startswith("- "):
                R.b(line[2:])
            elif line.startswith("`") and line.endswith("`"):
                R.code(line.strip("`"))
            else:
                R.p(line)
    n = MR.render_pdf(R, dst)
    print("rendered", dst, "pages:", n)


if __name__ == "__main__":
    main()
