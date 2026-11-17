"""Prototype (research 001 section a): 12-qubit ladder codec with quarks -- validation at 2x2 / 2x3 against the
skqd term matrices, sizes of the physical vectors at 2x2 / 2x3 / 2x4."""
import sys, json, time
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from twelve_proto_lib import *
from twelve_proto_lib import _coalesce

res = {}
for Lx in (2, 3):
    M = model(Lx); T = Twelve(M)
    rng = np.random.default_rng(20261116)
    idx = np.arange(M.basis.dim) if Lx == 2 else rng.choice(M.basis.dim, 60, replace=False)
    vecs = {int(k): T.vector(M.basis.labels[k]) for k in (np.arange(M.basis.dim) if Lx == 2 else idx)}
    # normalisation
    nrm = max(abs(np.sum(a ** 2) - 1) for _, a in vecs.values())
    worst = {}
    def check(name, O, apply):
        Oc = O.tocsc(); err = 0.0; leak = 0.0
        for k in idx:
            kk, aa = vecs[int(k)]
            ko, ao = apply(kk, aa)
            # expected: sum_k' O[k', k] |k'>
            col = Oc[:, int(k)].tocoo()
            ek, ea = [], []
            for kp, v in zip(col.row, col.data):
                kv, av = vecs[int(kp)] if int(kp) in vecs else T.vector(M.basis.labels[int(kp)])
                ek.append(kv); ea.append(v * av)
            if ek:
                ek, ea = _coalesce(np.concatenate(ek), np.concatenate(ea).astype(complex))
            else:
                ek, ea = np.zeros(0, dtype=np.int64), np.zeros(0, dtype=complex)
            dk, da = _coalesce(np.concatenate([ko, ek]), np.concatenate([ao, -ea]))
            err = max(err, float(np.sqrt(np.sum(np.abs(da) ** 2))) if len(da) else 0.0)
        worst[name] = err
    for l in range(M.lat.n_links):
        check(f"hop{l}", M.terms.hop[l], lambda k, a, l=l: apply_hop(T, l, k, a))
    for P in range(len(M.lat.plaquettes)):
        check(f"plaq{P}", M.terms.plaq[P], lambda k, a, P=P: apply_plaq(T, P, k, a))
    if Lx == 2:
        G = np.array([[overlap(*vecs[i], *vecs[j]) for j in range(M.basis.dim)] for i in range(M.basis.dim)])
        gram = float(np.abs(G - np.eye(M.basis.dim)).max())
    else:
        gram = None
    print(f"2x{Lx}: n_qubits {T.n_qubits}; states checked {len(idx)}; max |norm-1| {nrm:.1e}; Gram dev {gram}; "
          f"max || O_enc |b> - sum_b' O[b',b] |b'> ||_2 per term: { {k: float(f'{v:.1e}') for k, v in worst.items()} }", flush=True)
    res[f"2x{Lx}"] = dict(n_qubits=T.n_qubits, norm_dev=nrm, gram_dev=gram, term_err=worst)

for Lx in (2, 3, 4):
    M = model(Lx); T = Twelve(M)
    t0 = time.time()
    sz = np.array([T.support_size(b) for b in M.basis.labels])
    row = {}
    for twoB in (0, 2):
        s = sz[M.basis.sector(twoB)]
        row[f"B={twoB//2}"] = dict(dim=int(len(s)), max=int(s.max()), mean=float(s.mean()), total=int(s.sum()))
    print(f"2x{Lx}: components per physical vector", row, f"({time.time()-t0:.1f}s)", flush=True)
    res[f"sizes_2x{Lx}"] = row
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
