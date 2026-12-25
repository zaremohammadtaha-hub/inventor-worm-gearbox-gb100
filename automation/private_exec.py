# -*- coding: utf-8 -*-
"""private_exec.py <script.py> [args...] - run a gearbox script in a private Inventor (DispatchEx) and quit."""
import sys, os, time, math, traceback
sys.path.insert(0, r"<WORKSPACE>")
sys.path.insert(0, r"<REPO_ROOT>\scripts")
import win32com.client, pythoncom
from win32com.client import constants as C

target = sys.argv[1]
args = sys.argv[2:]
print("launching private Inventor ...", flush=True)
app = win32com.client.DispatchEx("Inventor.Application")
for _ in range(120):
    try:
        if app.Ready:
            break
    except Exception:
        pass
    time.sleep(1.0)
print("ready", flush=True)
ns = {"__name__": "__main__", "__file__": target, "app": app, "C": C, "tg": app.TransientGeometry, "cast": win32com.client.CastTo,
      "math": math, "win32com": win32com, "pythoncom": pythoncom, "os": os, "time": time, "sys": sys}
old_argv = sys.argv
sys.argv = [target] + args
try:
    code = open(target, encoding="utf-8").read()
    exec(compile(code, target, "exec"), ns)
    print("SCRIPT OK", flush=True)
except SystemExit as e:
    print("SCRIPT EXIT", e, flush=True)
except Exception:
    traceback.print_exc()
    print("SCRIPT FAILED", flush=True)
sys.argv = old_argv
try:
    app.Quit()
except Exception:
    pass
os._exit(0)
