# -*- coding: utf-8 -*-
"""set_cameras.py - save an isometric 'current view' camera into model/assembly docs for drawing views."""
import sys, os
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *
import gb_dims as D

CAM = [
    (os.path.join(MODELS, "01_Housing.ipt"), (0.9, -1.1, 0.75), (0, 0, 1)),
    (os.path.join(MODELS, "02_Top_Cover.ipt"), (0.75, -1.0, 0.95), (0, 0, 1)),
    (os.path.join(MODELS, "04_Gasket.ipt"), (0.75, -1.0, 1.0), (0, 0, 1)),
    (os.path.join(MODELS, "03a_Bearing_Retainer_Input.ipt"), (0.8, -1.0, -0.85), (0, 1, 0)),
    (os.path.join(MODELS, "03b_Bearing_Retainer_Output.ipt"), (0.8, -1.0, -0.85), (0, 1, 0)),
    (os.path.join(MODELS, "05a_Input_Shaft.ipt"), (0.85, -1.0, 0.55), (0, 0, 1)),
    (os.path.join(MODELS, "05b_Output_Shaft.ipt"), (0.85, -1.0, 0.55), (0, 0, 1)),
    (os.path.join(ASSY, "00_Main_Assembly.iam"), (0.9, -1.1, 0.75), (0, 0, 1)),
]

for path, cam, up in CAM:
    if not os.path.exists(path):
        print("missing", path)
        continue
    close_doc_if_open(app, path)
    doc = open_doc(app, path, True)
    try:
        iso_view(app, cam, up=up)
        try:
            doc.Save()
        except Exception as e:
            print("  save warn", os.path.basename(path), repr(e)[:90])
        print("camera saved", os.path.basename(path))
    except Exception as e:
        print("  camera warn", os.path.basename(path), repr(e)[:120])
    try:
        doc.Close(True)
    except Exception:
        pass
print("CAMERAS DONE")
