"""bench_sim.py ENC LX TWOB K REFPOS  : fresh process; apply the compressed step S(K dt) (g2 = 4) to ONE encoded reference state with fenc.sim.apply.
Times: build_step, encode, per-term apply; sizes: sparse state keys after every term; peak RSS.  Prints one JSON line."""
import json, os, resource, sys, time
WT = os.environ["WT"]; sys.path.insert(0, WT + "/src")
enc, Lx, twoB, K, refpos = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
import numpy as np
import fenc
from fenc import ks, terms, sim, verify
from fenc.codecs import get_codec
from skqd.krylov import references
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
g2 = 4.0
M = ks.model(Lx); dt = ks.reference(Lx, g2, twoB)["dt"]
refs = [int(r) for r in references(M.basis, twoB)]
codec = get_codec(enc, Lx)
rss_pre = rss()
t = time.perf_counter(); step = terms.build_step(enc, Lx, K * dt, g2, None, "compressed"); t_build = time.perf_counter() - t
t = time.perf_counter(); Kk, C, A = verify.encode_columns(codec, [refs[refpos]]); t_enc = time.perf_counter() - t
rows = []; slack = 0.0
t_all = time.perf_counter()
for i, tc in enumerate(step):
    t = time.perf_counter(); Kk, C, A, s = sim.apply(tc, Kk, C, A, 1); dtt = time.perf_counter() - t
    slack += float(s[0]); rows.append(dict(i=i, wires=int(tc.circuit.num_qubits), secs=dtt, nkeys=int(len(Kk))))
t_apply = time.perf_counter() - t_all
out = dict(enc=enc, Lx=Lx, twoB=twoB, k=K, ref_position=refpos, n_refs=len(refs), g2=g2, dt=dt, n_circuits=len(step), t_build_step=t_build, t_encode=t_enc,
           keys_in=int(rows and 0) , t_apply_step=t_apply, keys_out=int(len(Kk)), norm2_out=float(np.sum(np.abs(A) ** 2)), slack=slack, terms=rows,
           rss_pre_MiB=rss_pre, rss_peak_MiB=rss(), qubits=int(codec.n_qubits) if hasattr(codec, "n_qubits") else None)
print("JSON " + json.dumps(out))
