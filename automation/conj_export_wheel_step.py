# -*- coding: utf-8 -*-
"""conj_export_wheel_step.py - export 01_Models/08_Worm_Wheel.ipt (conjugate wheel) to work/fea/wheel.step
for the independent FEA (wheel_fea.py).  Read-only on the model; closes its own doc."""
import sys, os
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *

IPT = os.path.join(MODELS, "08_Worm_Wheel.ipt")
OUT = os.path.join(WORK, "fea", "wheel.step")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
close_doc_if_open(app, IPT)
d = None
for attempt in range(5):
    try:
        d = cast(app.Documents.Open(IPT, True), "PartDocument")
        break
    except Exception as e:
        print("open retry", attempt + 1, repr(e)[:90], flush=True)
        time.sleep(2.5)
if d is None:
    raise RuntimeError("cannot open " + IPT)
c = d.ComponentDefinition
print("wheel: vol=%.4f cm3 mass=%.4f kg bbox=%s" % (c.MassProperties.Volume, c.MassProperties.Mass, pbox(c)), flush=True)
export_file(app, d, OUT)
print("exported", OUT, os.path.getsize(OUT), "bytes", flush=True)
d.Close(True)
print("EXPORT WHEEL STEP DONE", flush=True)
