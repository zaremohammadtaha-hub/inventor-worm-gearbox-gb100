# -*- coding: utf-8 -*-
"""final_check.py - post-save health check (Rev C): assembly counts/health/drive, part count, designer iprops sample."""
import sys, os, json, time
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *

out = {}
path = os.path.join(ASSY, "00_Main_Assembly.iam")
d = find_open_doc = None
for i in range(1, app.Documents.Count + 1):
    try:
        dd = app.Documents.Item(i)
        if os.path.normcase(os.path.abspath(dd.FullFileName or "")) == os.path.normcase(os.path.abspath(path)):
            d = dd
            break
    except Exception:
        pass
was_open = d is not None
if d is None:
    d = app.Documents.Open(path, False)
try:
    asm = cast(d, "AssemblyDocument")
    ac = asm.ComponentDefinition
    occ = ac.Occurrences.Count
    cons = ac.Constraints
    unhealthy = []
    kinds = {}
    for i in range(1, cons.Count + 1):
        c = cons.Item(i)
        nm = c.Name
        healthy = (c.HealthStatus == 11778)  # kUpToDateConstraintHealth
        if not healthy:
            unhealthy.append(nm)
        try:
            kinds[c.Type] = kinds.get(c.Type, 0) + 1
        except Exception:
            pass
    # drive param
    p102 = None
    for i in range(1, ac.Parameters.Count + 1):
        p = ac.Parameters.Item(i)
        if p.Name in ("d102",):
            p102 = (p.Name, p.Expression)
    try:
        m = ac.MassProperties
        mass = m.Mass
        vol = m.Volume
    except Exception as e:
        mass = vol = None
    out = dict(occ=occ, constraints=cons.Count, unhealthy=unhealthy, mass_kg=mass, vol_cm3=vol, drive=p102)
    print("FINAL ASSEMBLY:", json.dumps(out, ensure_ascii=False))
    # designer iprops sample
    for f in [path, os.path.join(MODELS, "01_Housing.ipt"), os.path.join(DRAW, "00_Main_Assembly_Drawing.idw"),
              os.path.join(DRAW, "08_Worm_Wheel_Drawing.idw"), os.path.join(DRAW, "05a_Input_Shaft_Drawing.idw")]:
        try:
            if f == path:
                dd = asm
            else:
                dd = None
                for i in range(1, app.Documents.Count + 1):
                    q = app.Documents.Item(i)
                    if os.path.normcase(os.path.abspath(q.FullFileName or "")) == os.path.normcase(os.path.abspath(f)):
                        dd = q; break
                if dd is None:
                    dd = app.Documents.Open(f, True)
            dt = dd.PropertySets.Item("Design Tracking Properties")
            si = dd.PropertySets.Item("Inventor Summary Information")
            print("  IPROPS", os.path.basename(f), "| Author:", si.Item("Author").Value, "| Designer:", dt.Item("Designer").Value, "| Engineer:", dt.Item("Engineer").Value)
        except Exception as e:
            print("  IPROPS warn", os.path.basename(f), repr(e)[:110])
finally:
    if not was_open:
        try:
            d.Close(True)
        except Exception:
            pass
with open(os.path.join(WORK, "final_check.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
print("FINAL CHECK DONE")
