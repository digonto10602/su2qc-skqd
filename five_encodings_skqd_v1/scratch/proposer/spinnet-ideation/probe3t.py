"""SUMMARY: probe2 (scratch only, not a candidate)
"""
import numpy as np
FAMILY = "probe"
PARENT = None
TARGETS = ("2x2-hop0", "2x2-hop1", "2x3-hop0", "2x3-hop2", "2x3-hop4", "2x3-hop5")
ACC = []

def analyse(ctx):
    h = np.asarray(ctx.h); st = [int(s) for s in ctx.states]; n = ctx.n_data
    r = ctx.roles; L = r["link"]; vx = r['x']['vertex']; vy = r['y']['vertex']
    tg = [L, vx, vy]; ctl = [w for w in range(n) if w not in tg]
    groups = {}
    for i, s in enumerate(st):
        c = tuple((s >> w) & 1 for w in ctl)
        groups.setdefault(c, []).append(i)
    blocks = {}
    nfull = 0
    for c, ids in groups.items():
        # cross-group coupling check
        for i in ids:
            for j in np.nonzero(np.abs(h[i]) > 1e-12)[0]:
                assert j in ids
        B = np.full((8, 8), np.nan, complex)
        loc = [sum(((st[i] >> w) & 1) << k for k, w in enumerate(tg)) for i in ids]
        for a, i in zip(loc, ids):
            for b2, j in zip(loc, ids):
                B[a, b2] = h[i, j]
        mask = tuple(sorted(loc))
        key = (mask, tuple(np.round(np.abs(np.nan_to_num(B)), 6).ravel()))
        blocks.setdefault(key, []).append(c)
    sizes = sorted(len(g) for g in groups.values())
    return (f"CASE {ctx.case}: target wires {tg}, control wires {ctl}: {len(groups)} control configs (codes per config {sorted(set(sizes))}); "
            f"distinct |blocks| incl. code mask: {len(blocks)}; distinct |blocks| ignoring mask: "
            f"{len(set(k[1] for k in blocks))}")

def build(ctx):
    if ctx.case in TARGETS:
        ACC.append(analyse(ctx))
    if ctx.case == TARGETS[-1] or (ctx.case == "2x3-hop6" and "2x4-hop3" not in TARGETS):
        raise RuntimeError("\n".join(ACC[::2]))
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
