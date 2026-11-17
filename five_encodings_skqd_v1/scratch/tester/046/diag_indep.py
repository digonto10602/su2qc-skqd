"""Independent check of the lsh-diag target: (a) own diagonal from the labels (j2, n) with the formula of METHODS section 5 / skqd.hamiltonian docstring:
   H_bb = m sum_s (+1 if (x1+x2) even else -1) n_s + (g2/2) sum_l j(j+1), j = j2/2  -- compared with fenc.ks.groups diag and conftest.term_operator("diag");
(b) the target V of tasks.diag_target against exp(-i theta H_bb) of (a);
(c) end to end: the production LSH diag circuit applied to the code words of both sectors against (a) (one global phase)."""
import sys, json, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import fenc
from fenc import ks, terms
from fenc.compress import tasks as T, evaluate as E
from fenc.codecs import get_codec
import conftest as C
out = {}
for Lx in (2, 3, 4):
    M = ks.model(Lx); lat = M.lat
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    for (g2, m) in ((4.0, 0.75), (2.0, 0.375), (3.3, 0.21)):
        own = np.zeros(len(idx))
        for c, k in enumerate(idx):
            j2, n, io = M.basis.labels[k]
            Ly = 2
            mass = sum((1 if ((s // Ly) + (s % Ly)) % 2 == 0 else -1) * n[s] for s in range(lat.n_sites))
            el = sum((j / 2) * (j / 2 + 1) for j in j2)
            own[c] = m * mass + 0.5 * g2 * el
        d_ks = np.asarray(ks.groups(Lx, g2, m)[ks.group_names(Lx).index("diag")].diagonal()).real[idx]
        d_cf = np.asarray(C.term_operator(Lx, "diag", 0, g2, m).diagonal()).real[idx]
        _, _, V = T.diag_target(Lx, 0.37, g2, m)
        theta = 0.37
        out[f"2x{Lx} g2={g2} m={m}"] = dict(ks_vs_own=float(np.abs(d_ks - own).max()), conftest_vs_own=float(np.abs(d_cf - own).max()),
                                              target_vs_own=float(np.abs(V - np.exp(-1j * theta * own)).max()), n=len(idx))
    # (c) end to end for the two study points (the production circuit, lowered, applied to the code words)
    codec = get_codec("lsh", Lx)
    case = {c.key: c for c in T.get("lsh-diag").cases("full")}[f"2x{Lx}"]
    for th in T.THETAS:
        g2, m = T.diag_point(th)
        ctx = case.context(th)
        qc = ctx.baseline()
        ins = np.array([int(codec.encode(k)[0][0]) for k in idx], dtype=np.int64)
        own = np.zeros(len(idx))
        for c, k in enumerate(idx):
            j2, n, io = M.basis.labels[k]
            own[c] = m * sum((1 if ((s // 2) + (s % 2)) % 2 == 0 else -1) * n[s] for s in range(lat.n_sites)) + 0.5 * g2 * sum((j / 2) * (j / 2 + 1) for j in j2)
        err, _ = E.target_error(qc, case.n_data, ins, ins, np.exp(-1j * th * own))
        out[f"E2E 2x{Lx} theta={th} (g2={g2}, m={m})"] = dict(error=err)
for k, v in out.items(): print(k, v)
json.dump(out, open("diag_indep.json", "w"), indent=1)
