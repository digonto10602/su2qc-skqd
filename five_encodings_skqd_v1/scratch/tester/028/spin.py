import sys, json, pathlib, numpy as np
S = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path[:0] = [str(S/"vendor/su2qc-encoding-0eb4b72/src"), "/home/digimonk/Projects/su2qc-skqd/src", str(S/"src")]
from fenc.codecs import get_codec
from fenc.codecs.base import Reject
from skqd.exact import Model
for L in (2, 3):
    c = get_codec("spinnet", L); M = Model(L)
    for t in (0, 2):
        strs = [int(c.encode(int(k))[0][0]) for k in M.basis.sector(t)]
        n = c.n_qubits
        det = {"known": 0, "none": 0}; tot = 0
        for s in strs:
            for q in range(n):
                tot += 1
                for lab, tg in (("known", t), ("none", None)):
                    try: c.decode(s ^ (1 << q), tg)
                    except Reject: det[lab] += 1
        print(f"spinnet 2x{L} 2B={t}: flips {tot} detected known {det['known']} ({det['known']/tot:.6f}) no-sector {det['none']} ({det['none']/tot:.6f})")
S2 = S/"scratch/tester/028/out"
for f in sorted(S2.glob("*.json")):
    d = json.load(open(f))
    for b, r in d["sectors"].items():
        w = r["with_sector"]
        print(f.name, b, "mode", d["mode"], "nosec det_frac", round(r["detected_fraction"], 6), "known det_frac", round(w["detected_fraction"], 6), "a_nosec %.3e a_known %.3e" % (r["random_acceptance"], w["random_acceptance"]), "sector_reasons", r["detected_by"].get("sector"),
              "stderr", r.get("detected_fraction_stderr"))
