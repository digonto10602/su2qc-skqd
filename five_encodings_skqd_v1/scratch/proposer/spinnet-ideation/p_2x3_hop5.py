"""SUMMARY: probe (scratch only, not a candidate)
"""
import numpy as np
FAMILY = "probe"
PARENT = None
TARGET = "2x3-hop5"

def build(ctx):
    h = np.asarray(ctx.h)
    st = np.asarray(ctx.states)
    lines = [f"CASE {ctx.case} n_data={ctx.n_data} support={list(ctx.support)} roles={ctx.roles} nstates={len(st)} hshape={h.shape}"]
    # components
    n = len(st)
    adj = (np.abs(h) > 1e-12)
    seen = [False]*n
    comps = []
    for i in range(n):
        if seen[i]: continue
        stack=[i]; seen[i]=True; c=[]
        while stack:
            j=stack.pop(); c.append(j)
            for k in np.nonzero(adj[j])[0]:
                if not seen[k]: seen[k]=True; stack.append(k)
        comps.append(sorted(c))
    from collections import Counter
    lines.append("comp sizes " + str(sorted(Counter(len(c) for c in comps).items())))
    lines.append("diag nonzero: %d" % int(np.sum(np.abs(np.diag(h))>1e-12)))
    vals = sorted(set(np.round(np.abs(h[adj]),10)))
    lines.append("moduli " + str(vals))
    lines.append("phases " + str(sorted(set(np.round(np.angle(h[adj])/np.pi,6)))))
    ev = sorted(set(np.round(np.linalg.eigvalsh(h),8)))
    lines.append("eigs " + str(ev))
    for c in comps:
        if len(c) > 1:
            sub = h[np.ix_(c,c)]
            lines.append("  comp " + " ".join(format(int(st[j]), f"0{ctx.n_data}b") for j in c) + " eig " + str(np.round(np.linalg.eigvalsh(sub),6)))
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    if ctx.case == TARGET:
        raise RuntimeError("\n".join(lines))
    return b
