"""bench_build.py ENC LX VARIANT MODE  (MODE term | step): fresh-process timing of build_term (every term of the step) or build_step.
Prints one JSON line.  Worktree src is put on sys.path (WT env)."""
import json, os, resource, sys, time
t0 = time.perf_counter()
WT = os.environ["WT"]
sys.path.insert(0, WT + "/src")
enc, Lx, variant, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
import fenc
from fenc import ks, terms
from fenc.terms import term_sequence
t_import = time.perf_counter() - t0
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
t = time.perf_counter(); M = ks.model(Lx); t_model = time.perf_counter() - t
g2 = 4.0
t = time.perf_counter(); theta = ks.reference(Lx, g2, 0)["dt"]; t_ref = time.perf_counter() - t
rss_pre = rss()
out = dict(enc=enc, Lx=Lx, variant=variant, mode=mode, g2=g2, theta=theta, t_import=t_import, t_model=t_model, t_reference=t_ref, rss_pre_MiB=rss_pre)
if mode == "term":
    rows = []
    for kind, idx in term_sequence(Lx):
        t = time.perf_counter(); tc = terms.build_term(enc, Lx, kind, idx, theta, g2, None, variant); dt = time.perf_counter() - t
        rows.append((kind, idx, dt, int(tc.circuit.num_qubits), tc.circuit.size()))
    out["terms"] = rows
    by = {}
    for k, i, dt, nq, sz in rows: by.setdefault(k, []).append(dt)
    out["by_kind"] = {k: dict(n=len(v), sum=sum(v), max=max(v), first=v[0]) for k, v in by.items()}
    out["total"] = sum(r[2] for r in rows)
else:
    t = time.perf_counter(); st = terms.build_step(enc, Lx, theta, g2, None, variant); out["total"] = time.perf_counter() - t
    out["n_circuits"] = len(st); out["max_wires"] = max(int(s.circuit.num_qubits) for s in st); out["gates"] = sum(s.circuit.size() for s in st)
out["rss_peak_MiB"] = rss()
print("JSON " + json.dumps(out))
