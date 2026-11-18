import fenc
import sys, pathlib
from su2plaq.compress.evaluate import load_program, skeleton
from fenc.compress import tasks as T
p = pathlib.Path(sys.argv[1]); mod = load_program(p); task = T.get("spinnet-hop")
bad = 0; n = 0
for c in task.cases("full"):
    ref = None
    for th in [0.37, -0.91, 1.7, 0.123, -2.9, 1e-3, 3.1]:
        qc = mod.build(c.context(th)).circuit(); sk = skeleton(qc); n += 1
        if ref is None: ref = sk
        elif sk != ref: bad += 1; print("skeleton differs", c.key, th)
print(sys.argv[1], "skeleton mismatches over 7 angles x", len(task.cases("full")), "cases:", bad, "(builds", n, ")")
