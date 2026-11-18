"""Tester 053 check 2b: independent depth / CX / T count on the lowered circuit; equivalence lowered vs builder circuit (Operator, up to global phase)."""
import fenc, sys, pathlib, math, json
import numpy as np
from qiskit.quantum_info import Operator
from su2plaq.compress.evaluate import load_program
from su2plaq.metrics.logical import lower
from fenc import counts
from fenc.compress import tasks as T
p = pathlib.Path(sys.argv[1]); mod = load_program(p); task = T.get("twelve-hop")
out = {}
for c in task.cases("full"):
    qc = mod.build(c.context(task.thetas[0])).circuit()
    low = lower(qc)
    names = sorted(set(i.operation.name for i in low.data))
    lvl = {}                       # own ASAP: one layer per gate, any arity, per-wire level counter
    cnt = [0]*low.num_qubits
    ncx = 0; nT = 0; nrot = 0
    for i in low.data:
        q = [low.find_bit(x).index for x in i.qubits]
        l = max(cnt[k] for k in q) + 1
        for k in q: cnt[k] = l
        n = i.operation.name
        ncx += (n == "cx"); nT += n in ("t", "tdg")
        if n == "rz":
            th = float(i.operation.params[0]); k = th/(math.pi/4)
            if abs(k-round(k)) < 1e-9:
                nT += int(round(k)) % 2 != 0
            else: nrot += 1
    depth = max(cnt)
    # my own depth by longest path via explicit DAG relaxation (gate list order), as a cross-check of the counter above
    last = {}; L = []
    for gi, i in enumerate(low.data):
        q = [low.find_bit(x).index for x in i.qubits]
        L.append(1 + max([L[last[k]] for k in q if k in last], default=0))
        for k in q: last[k] = gi
    # equivalence up to global phase between builder circuit and lowered circuit
    U = Operator(qc).data; V = Operator(low).data
    idx = np.unravel_index(np.argmax(np.abs(U)), U.shape); ph = V[idx]/U[idx]
    dev = np.abs(V - ph*U).max()
    lg = counts.logical(qc)
    out[c.key] = dict(gate_names=names, cx=ncx, t_fixed_own=nT, n_rot=nrot, depth_own=depth, depth_dag=max(L), depth_fenc=lg["depth"], cx_fenc=lg["cx"], t_fixed_fenc=lg["t_fixed"], n_rot_fenc=lg["n_rot"], n_gates=len(low.data), lowered_vs_builder_maxdev=float(dev), abs_phase=float(abs(ph)))
    print(c.key, out[c.key], flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
