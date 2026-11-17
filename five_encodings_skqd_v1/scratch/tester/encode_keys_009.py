import sys, pathlib, collections, json
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np, conftest as cf
from fenc import codecs
out = {}
for name in cf.ENCODINGS:
    for Lx in (2, 3):
        codec = codecs.get_codec(name, Lx)
        M = cf.skqd_model(Lx)
        n = collections.Counter()
        for k in M.basis.sector(0)[:3000]:
            keys, amps = codec.encode(int(k)); n[len(keys)] += 1
        out[f"{name}-2x{Lx}"] = dict(n)
        print(name, Lx, dict(n))
json.dump(out, open(STUDY / "scratch/tester/encode_keys_009.json", "w"))
