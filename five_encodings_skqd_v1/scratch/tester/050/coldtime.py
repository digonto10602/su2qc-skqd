import fenc, time, sys, pathlib
from su2plaq.compress.evaluate import load_program
from fenc.compress import tasks as T
mod = load_program(pathlib.Path(sys.argv[1])); task = T.get("spinnet-hop")
tot = 0; mx = (0, None)
for c in task.cases("full"):
    t0 = time.time(); mod.build(c.context(0.37)); dt = time.time() - t0; tot += dt
    if dt > mx[0]: mx = (dt, c.key)
print("cold total build time, hints on, 21 cases, 1 angle:", round(tot, 2), "s; slowest case", mx)
