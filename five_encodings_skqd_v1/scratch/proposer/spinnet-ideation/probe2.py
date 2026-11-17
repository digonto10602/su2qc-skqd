"""SUMMARY: probe2 (scratch only, not a candidate)
"""
import numpy as np
FAMILY = "probe"
PARENT = None
TARGETS = ("2x2-hop0", "2x2-hop1", "2x3-hop0", "2x3-hop2", "2x3-hop4", "2x3-hop5", "2x4-hop3")
ACC = []

def analyse(ctx):
    h = np.asarray(ctx.h); st = [int(s) for s in ctx.states]; n = ctx.n_data
    r = ctx.roles; L = r["link"]
    out = [f"CASE {ctx.case} n={n} L={L} xv={r['x']['vertex']} xl={r['x']['links']} yv={r['y']['vertex']} yl={r['y']['links']} btw={r['between']}"]
    idx = {s: i for i, s in enumerate(st)}
    # every coupling flips link bit?
    diffs = {}
    for i in range(len(st)):
        for j in range(len(st)):
            if abs(h[i, j]) > 1e-12:
                d = st[i] ^ st[j]
                diffs[d] = diffs.get(d, 0) + 1
    out.append("all flip link: %s; diff patterns: %s" % (all((d >> L) & 1 for d in diffs), sorted(format(d, f"0{n}b") for d in diffs)))
    # A: rows link=1 rest, cols link=0 rest, full 2^(n-1) space
    rest = [w for w in range(n) if w != L]
    def rkey(s):
        return sum(((s >> w) & 1) << k for k, w in enumerate(rest))
    m = len(rest)
    A = np.zeros((2**m, 2**m), complex)
    for i, s in enumerate(st):
        if (s >> L) & 1:
            for j, t in enumerate(st):
                if not (t >> L) & 1 and abs(h[i, j]) > 1e-12:
                    A[rkey(s), rkey(t)] = h[i, j]
    sv = np.linalg.svd(A, compute_uv=False)
    out.append("A sv counts: " + str({v: int(np.sum(np.isclose(sv, v))) for v in (1.0, 0.5)}) + " nonzero %d" % int(np.sum(sv > 1e-9)))
    # Schmidt rank of A across x-group | others: x group = x vertex + x links (minus L)
    xg = [r['x']['vertex']] + [w for w in r['x']['links'] if w != L]
    yg = [w for w in rest if w not in xg]
    def resh(Amat, grpA, grpB):
        posA = [rest.index(w) for w in grpA]; posB = [rest.index(w) for w in grpB]
        T = Amat.reshape([2] * (2 * m))  # axes: row bits m-1..0, col bits m-1..0
        # axis for row bit k is m-1-k, col bit k is 2m-1-k
        ax = [m - 1 - k for k in posA] + [2 * m - 1 - k for k in posA] + [m - 1 - k for k in posB] + [2 * m - 1 - k for k in posB]
        T = T.transpose(ax).reshape(4 ** len(posA), 4 ** len(posB))
        s = np.linalg.svd(T, compute_uv=False)
        return int(np.sum(s > 1e-9 * s[0]))
    out.append(f"operator Schmidt rank x{xg} | rest{yg}: {resh(A, xg, yg)}")
    out.append(f"distinct |A| values: {sorted(set(np.round(np.abs(A[np.abs(A)>1e-12]),6)))}")
    out.append(f"#nonzero A entries {int(np.sum(np.abs(A)>1e-12))}")
    return "\n".join(out)

def build(ctx):
    if ctx.case in TARGETS:
        ACC.append(analyse(ctx))
    if ctx.case == TARGETS[-1] or (ctx.case == "2x3-hop6" and "2x4-hop3" not in TARGETS):
        raise RuntimeError("\n\n".join(ACC))
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
