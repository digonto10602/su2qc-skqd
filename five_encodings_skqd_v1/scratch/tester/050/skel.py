import fenc, math
import sys, pathlib
from su2plaq.compress.evaluate import load_program, skeleton
from fenc.compress import tasks as T
p = pathlib.Path(sys.argv[1]); mod = load_program(p); task = T.get("spinnet-hop")
ANG = [0.37, -0.91, 1.7, 0.123, -2.9, 1e-3, 3.1, math.pi/8, math.pi/4, math.pi/2, 0.0]
bad = 0; n = 0; bad1 = 0; byang = {}
for c in task.cases("full"):
    ref = ref1 = None
    for th in ANG:
        qc = mod.build(c.context(th)).circuit(); sk1 = skeleton(qc); sk = [g for g in sk1 if len(g[1]) >= 2]; n += 1
        if ref is None: ref, ref1 = sk, sk1
        else:
            if sk != ref: bad += 1; print("ENTANGLING skeleton differs", c.key, th)
            if sk1 != ref1: bad1 += 1; byang[th] = byang.get(th, 0) + 1
print(sys.argv[1], "entangling-skeleton mismatches over", len(ANG), "angles x", len(task.cases("full")), "cases:", bad, "(builds", n, "); full-skeleton (incl 1q) mismatches:", bad1)
print("1q-only differences by angle:", byang)
