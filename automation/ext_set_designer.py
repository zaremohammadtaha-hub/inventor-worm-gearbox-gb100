# -*- coding: utf-8 -*-
"""ext_set_designer.py - set Author / Designer / Engineer = 'Taha Zare' in iProperties of all delivered CAD documents (Rev C)."""
import sys, os, glob, time, traceback
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *

NAME = "Taha Zare"
files = []
files += sorted(glob.glob(os.path.join(MODELS, "*.ipt")))
files += sorted(glob.glob(os.path.join(HW, "*.ipt")))
files += [os.path.join(ASSY, "00_Main_Assembly.iam"), os.path.join(ASSY, "Exploded_Display.iam")]
files += sorted(glob.glob(os.path.join(DRAW, "*.idw")))
files = [f for f in files if "backup" not in f.lower()]
print("files:", len(files))


def find_open(path):
    ap = os.path.normcase(os.path.abspath(path))
    for i in range(1, app.Documents.Count + 1):
        try:
            d = app.Documents.Item(i)
            fn = d.FullFileName or ""
            if fn and os.path.normcase(os.path.abspath(fn)) == ap:
                return d
        except Exception:
            pass
    return None


ok = fail = 0
for f in files:
    try:
        d = find_open(f)
        opened = False
        if d is None:
            d = app.Documents.Open(f, False)
            opened = True
            time.sleep(0.3)
        changed = False
        # Summary Information: Author
        try:
            si = d.PropertySets.Item("Inventor Summary Information")
            si.Item("Author").Value = NAME
            changed = True
        except Exception as e:
            print("  SI warn", os.path.basename(f), repr(e)[:80])
        # Design Tracking: Designer, Engineer
        try:
            dt = d.PropertySets.Item("Design Tracking Properties")
            for k in ("Designer", "Engineer"):
                try:
                    dt.Item(k).Value = NAME
                    changed = True
                except Exception as e:
                    print("  DT warn", k, os.path.basename(f), repr(e)[:80])
        except Exception as e:
            print("  DT warn", os.path.basename(f), repr(e)[:80])
        if changed:
            d.Save()
        if opened:
            d.Close(True)
        ok += 1
        print("OK", os.path.basename(f))
    except Exception as e:
        fail += 1
        print("FAIL", os.path.basename(f), repr(e)[:140])
print("DESIGNER DONE ok=%d fail=%d" % (ok, fail))
