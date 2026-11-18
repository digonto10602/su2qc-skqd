import fenc, pathlib, collections
from su2plaq.compress.evaluate import load_program
mod = load_program(pathlib.Path("compress/programs/spinnet-hop/F4/002-phasepoly-sign-classframe.py"))
types = collections.Counter(); floats = []
def walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): walk(k, path + "K"); walk(v, path + "V")
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x): walk(v, path)
    else:
        types[type(x).__name__] += 1
        if isinstance(x, float): floats.append(x)
walk(mod.HINTS)
print("leaf types in HINTS:", dict(types), "floats:", floats)
print("signatures:", len(mod.HINTS), "entries:", sum(len(v) for v in mod.HINTS.values()), "support lists:", sum(1 for v in mod.HINTS.values() for d, s in v if s is not None))
print("strings that are not wire labels / mode names:", sorted({x for v in mod.HINTS.values() for d, s in v for t in (s or []) for x in t if not (x[:2] in ("vx","vy","xo","yo") or x[0] in "ba" and x[1:].isdigit())}))
