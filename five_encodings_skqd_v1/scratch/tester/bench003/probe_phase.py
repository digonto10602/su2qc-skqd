"""probe_phase.py ENC LX VARIANT : split the per-term cost of m3_counts/m4_counts rows into build / logical count / T count (pygridsynth, eps 1e-6) / CZ transpile (seeds 7,8,9)."""
import json, os, sys, time
sys.path.insert(0, os.environ["WT"] + "/src")
enc, Lx, var = sys.argv[1], int(sys.argv[2]), sys.argv[3]
import fenc
from fenc import ks, terms, counts
from fenc.terms import term_sequence
g2 = 4.0; theta = ks.reference(Lx, g2, 0)["dt"]
tot = dict(build=0.0, logical=0.0, T=0.0, cz=0.0); rows = []
for kind, idx in term_sequence(Lx):
    t = time.perf_counter(); tc = terms.build_term(enc, Lx, kind, idx, theta, g2, None, var); tb = time.perf_counter() - t
    t = time.perf_counter(); counts.logical(tc.circuit); tl = time.perf_counter() - t
    t = time.perf_counter(); counts.t_count(tc.circuit, 1e-6); tt = time.perf_counter() - t
    t = time.perf_counter()
    for s in (7, 8, 9): counts.cz_all_to_all(tc.circuit, s)
    tz = time.perf_counter() - t
    rows.append((kind, idx, tb, tl, tt, tz))
    for k, v in zip(tot, (tb, tl, tt, tz)): tot[k] += v
print("JSON " + json.dumps(dict(enc=enc, Lx=Lx, variant=var, totals=tot, rows=rows)))
