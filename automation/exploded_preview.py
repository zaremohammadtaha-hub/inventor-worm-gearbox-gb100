# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, r"<REPO_ROOT>\scripts")
from inv_helpers import *
from gb_common import *

EXP = os.path.join(ASSY, "Exploded_Display.iam")
close_doc_if_open(app, EXP)
d = open_doc(app, EXP, True)
toggled = False
try:
    app.CommandManager.ControlDefinitions.Item("AppAllWorkfeaturesCmd").Execute()
    toggled = True
except Exception as e:
    print("toggle warn", repr(e)[:100])
iso_view(app, (1.0, -1.15, 0.85), up=(0, 0, 1))
try:
    d.Update()
    d.Save()
except Exception as e:
    print("save warn", repr(e)[:100])
save_view_image(app, os.path.join(WORK, "exploded_preview_iso.png"), 1600, 1100)
print("preview saved, workfeat toggled =", toggled)
d.Close(True)
print("DONE")
