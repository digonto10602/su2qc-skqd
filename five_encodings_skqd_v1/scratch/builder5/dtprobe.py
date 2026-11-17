import sys, struct, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import ks
from fenc.params import POINTS
out = {}
for Lx in (2, 3, 4):
    for g2 in POINTS:
        for twoB in (0, 2):
            r = ks.reference(Lx, g2, twoB)
            out[f"{Lx}|{g2}|{twoB}"] = [struct.pack(">d", r[k]).hex() for k in ("E0", "emax", "dt")]
json.dump(out, open(sys.argv[1], "w"))
