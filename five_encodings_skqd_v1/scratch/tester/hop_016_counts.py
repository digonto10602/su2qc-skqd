"""Tester 016: counts of structured vs block twelve hopping per link, all sectors/points. Writes hop_016_counts.json"""
import json, pathlib, subprocess, sys
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import counts, ks
from fenc.terms import build_term
from fenc.terms import twelve as t12
commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip()
out = dict(commit=commit, rows=[], sums=[])
for Lx in (2, 3, 4):
    for (g2, m) in ((4.0, 0.75), (2.0, 0.375)):
        for twoB in (0, 2):
            dt = ks.reference(Lx, g2, twoB, m)["dt"]
            M = ks.model(Lx)
            for cons in ("structured", "block"):
                tot = dict(cx=0, n_rot=0, T=0)
                for l in range(M.lat.n_links):
                    tc = t12.build_term(Lx, "hop", l, dt, g2, m, hop_construction=cons)
                    c = counts.logical(tc.circuit); T = counts.t_count(tc.circuit, 1e-6)
                    r = dict(Lx=Lx, g2=g2, B=twoB // 2, cons=cons, link=l, dir=M.lat.links[l][2], cx=c["cx"], n_rot=c["n_rot"], t_fixed=c["t_fixed"], T1e6=T,
                             n_anc=tc.n_anc, wires=tc.circuit.num_qubits, qubits=c["qubits"], theta=dt, construction=tc.meta["construction"])
                    out["rows"].append(r)
                    tot["cx"] += c["cx"]; tot["n_rot"] += c["n_rot"]; tot["T"] += T
                out["sums"].append(dict(Lx=Lx, g2=g2, B=twoB // 2, cons=cons, **tot))
                print(Lx, g2, twoB // 2, cons, tot, flush=True)
# default-construction check
for Lx in (2,3):
    tc = build_term("twelve", Lx, "hop", 0, 0.2, 4.0); print("default meta construction:", tc.meta["construction"])
    out.setdefault("default", {})[Lx] = tc.meta["construction"]
from collections import defaultdict
agg = defaultdict(set)
for r in out["rows"]:
    agg[(r["cons"], r["dir"])].add((r["cx"], r["n_rot"], r["t_fixed"], r["n_anc"]))
print({str(k): sorted(v) for k, v in agg.items()})
agg2 = defaultdict(list)
for r in out["rows"]:
    agg2[(r["cons"], r["dir"])].append(r["T1e6"])
print({str(k): (min(v), max(v)) for k, v in agg2.items()})
json.dump(out, open(STUDY / "scratch/tester/hop_016_counts.json", "w"), indent=1)
