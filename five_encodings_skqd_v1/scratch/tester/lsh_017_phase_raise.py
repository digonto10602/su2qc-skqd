"""Tester 017 review item 4: _profile must RAISE (not silently pass) when rccx phases are not a one-qubit diagonal function.  Control: turn the interior
map's final ccx into rccx (a relative-phase Toffoli where the phase is NOT removable) and each rccx of both maps one at a time into ccx / other order."""
import sys, pathlib, copy
STUDY = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc.terms import lsh
orig = copy.deepcopy((lsh._CORNER, lsh._INTERIOR))
def reset():
    lsh._CORNER.update(copy.deepcopy(orig[0])); lsh._INTERIOR.update(copy.deepcopy(orig[1])); lsh._profile.cache_clear()
for kind, d in (("corner", lsh._CORNER), ("interior", lsh._INTERIOR)):
    for i, (nm, q) in enumerate(list(d["gates"])):
        if nm not in ("rccx", "ccx"): continue
        new = "ccx" if nm == "rccx" else "rccx"
        g = list(d["gates"]); g[i] = (new, q); d["gates"] = g; lsh._profile.cache_clear()
        try:
            res = lsh._profile(kind); print(f"{kind} gate {i} {nm}->{new}: profile OK {res}")
        except RuntimeError as e:
            print(f"{kind} gate {i} {nm}->{new}: RAISED RuntimeError: {str(e)[:110]}")
        reset()
print("unchanged:", lsh._profile("corner"), lsh._profile("interior"))
