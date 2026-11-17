"""Tester 032: independent check of fenc.skqd_run.solve (step 5.3).  usage: indep.py Lx out.json"""
import sys, os, json, hashlib, time
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks, paths
from skqd.krylov import references

Lx = int(sys.argv[1]); out = sys.argv[2]
POINTS = ((4.0, 0.75), (2.0, 0.375))
M = ks.model(Lx)

def Hindep(g2, m):
    T = M.terms
    H = (m * T.mass + 0.5 * g2 * T.electric)
    for l in range(M.lat.n_links):
        H = H + T.hop[l]
    for p in range(len(M.lat.plaquettes)):
        H = H + (-T.plaq[p] / (2.0 * g2))
    return sp.csr_matrix(H)

def sector_exact(H, idx):
    h = H[idx][:, idx]
    if len(idx) <= 4000:
        hd = h.toarray(); w, v = np.linalg.eigh((hd + hd.conj().T) / 2)
        return w[:6], v[:, 0]
    v0 = np.random.default_rng(777).standard_normal(len(idx))   # different from fenc.params.SEED
    w, v = spl.eigsh(h, k=6, which="SA", tol=1e-13, v0=v0)
    o = np.argsort(w); return w[o], v[:, o[0]]

def recall_range(B, prob, eps=1e-3):
    order = np.argsort(prob)[::-1]; cs = np.cumsum(prob[order])
    k = int(np.searchsorted(cs, 1 - eps, side="left") + 1)
    pc = prob[order[k - 1]]
    strict = np.nonzero(prob > pc * (1 + 1e-6))[0]; tie = np.nonzero(np.abs(prob - pc) <= 1e-6 * pc)[0]
    Bs = set(int(b) for b in B); hit = len(Bs & set(strict.tolist())); free = k - len(strict); tie_in = len(Bs & set(tie.tolist()))
    return k, hit + max(0, free - (len(tie) - tie_in)), hit + min(free, tie_in)

rows = []; worst = {}
def upd(key, val):
    worst[key] = max(worst.get(key, 0.0), float(val))

sizes = {2: [0, 10, 50, 150], 3: [0, 100, 500, 1500, 3000], 4: [0, 300, 1000, 2000, 3000]}[Lx]
rng = np.random.default_rng(20261201 + Lx)
for g2, m in POINTS:
    H = Hindep(g2, m)
    Hpkg = ks.model(Lx).H(g2, m)
    upd("H_pkg_minus_indep_maxabs", abs(Hpkg - H).max())
    for twoB in (0, 2):
        idx = np.asarray(M.basis.sector(twoB))
        t0 = time.time()
        w, v = sector_exact(H, idx)
        E0, E1 = float(w[0]), float(w[1])
        prob = np.zeros(M.basis.dim); prob[idx] = np.abs(v) ** 2
        refs = [int(r) for r in references(M.basis, twoB)]
        for n_extra in sizes:
            for with_refs in (True, False):
                if n_extra == 0 and not with_refs: continue
                if n_extra > len(idx) - 5: continue
                extra = rng.choice(idx, n_extra, replace=False)
                B = np.array(sorted(set(int(i) for i in extra) | (set(refs) if with_refs else set())), dtype=np.int64)
                t1 = time.time(); o = skqd_run.solve(Lx, g2, twoB, B, m=m); tsolve = time.time() - t1
                hb = H[B][:, B].toarray(); hb = (hb + hb.conj().T) / 2
                wb, vb = np.linalg.eigh(hb)
                ER, alpha = float(wb[0]), float(wb[1])
                psi = np.zeros(M.basis.dim, complex); psi[B] = vb[:, 0]
                rH = float(np.linalg.norm(H @ psi - ER * psi))
                kt_i = ER - rH**2 / (alpha - ER) if alpha - ER > 1e-6 else None
                kt1_i = ER - rH**2 / (E1 - ER) if E1 - ER > 1e-6 else None
                k, lo, hi = recall_range(B, prob)
                row = dict(Lx=Lx, g2=g2, twoB=twoB, size=len(B), with_refs=with_refs, tsolve=tsolve,
                           dER=o["ER"] - ER, drH=o["rH"] - rH, dE0=o["E0"] - E0, dE1=o["E1"] - E1,
                           ER=ER, rH=rH, E0=E0, E1=E1, alpha=alpha,
                           sha_ok=o["indices_sha256"] == hashlib.sha256(np.asarray(B, dtype="<i8").tobytes()).hexdigest(),
                           var_ok=(o["variational_ok"] == bool(ER >= E0 - 1e-10)),
                           wein_ok=(o["weinstein_contains_E0"] == bool(ER - rH <= E0 + 1e-10)),
                           gap_ok=(o["gap_assumption_holds"] == bool(rH < E1 - ER)),
                           wein_interval_ok=abs(o["weinstein"][0] - (ER - rH)) < 1e-8 and abs(o["weinstein"][1] - ER) < 1e-10,
                           kt_ok=(o["kato_temple"] is None) == (kt_i is None) and (kt_i is None or abs(o["kato_temple"][0] - kt_i) < 1e-8 * max(1.0, abs(kt_i))),
                           kt1_ok=(o["kato_temple_exact_E1"] is None) == (kt1_i is None) and (kt1_i is None or abs(o["kato_temple_exact_E1"][0] - kt1_i) < 1e-8 * max(1.0, abs(kt1_i))),
                           kt1_contains_E0=(None if kt1_i is None else bool(kt1_i - 1e-10 <= E0 <= ER + 1e-10)),
                           kt_ritz_contains_E0=(None if kt_i is None else bool(kt_i - 1e-10 <= E0 <= ER + 1e-10)),
                           gap_holds=bool(rH < E1 - ER), wein_contains=bool(ER - rH <= E0 + 1e-10),
                           interval_contains_E0=bool(ER - rH - 1e-10 <= E0 <= ER + 1e-10),
                           kt_le_wein=(kt1_i is None or kt1_i >= ER - rH - 1e-12) if E1 - ER > rH else True,
                           k_exact=o["exact_support_size"] == k, recall_ok=(lo - 1e-9 <= o["recall"] * k <= hi + 1e-9),
                           cw_diff=o["captured_weight"] - float(prob[B].sum()),
                           fp_ok=o["false_positives"] == int(np.sum(prob[B] < 1e-8)),
                           size_ok=o["size"] == len(B) and o["dim"] == len(idx))
                row['kt_o']=o['kato_temple']; row['kt_i']=kt_i; row['kt1_o']=o['kato_temple_exact_E1']; row['kt1_i']=kt1_i
                rows.append(row)
                for key in ("dER", "drH", "dE0", "dE1", "cw_diff"): upd(key, abs(row[key]))
                print(f"Lx={Lx} g2={g2} 2B={twoB} |B|={len(B)} refs={with_refs} dER={row['dER']:.1e} drH={row['drH']:.1e} E0err={ER-E0:.3e} rH={rH:.3e} wein={row['wein_contains']} gap={row['gap_holds']} "
                      f"ts={tsolve:.1f}s allok={all(row[k] for k in ('sha_ok','var_ok','wein_ok','gap_ok','wein_interval_ok','kt_ok','kt1_ok','k_exact','recall_ok','fp_ok','size_ok'))}", flush=True)
        # whole sector
        if len(idx) <= 4000:
            o = skqd_run.solve(Lx, g2, twoB, idx, m=m)
            row = dict(whole=True, Lx=Lx, g2=g2, twoB=twoB, size=len(idx), ER_minus_E0=o["ER"] - E0, rH=o["rH"], recall=o["recall"], cw=o["captured_weight"],
                       E0_fenc_minus_indep=o["E0"] - E0, E1_fenc_minus_indep=o["E1"] - E1)
            rows.append(row)
            print("WHOLE", row, flush=True)
        print(f"  [{time.time()-t0:.0f}s for cell]  E0={E0:.12f} E1-E0={E1-E0:.4f}", flush=True)
json.dump(dict(commit=os.popen("git rev-parse --short HEAD").read().strip(), seeds=[20261201 + Lx, 777], rows=rows, worst=worst), open(out, "w"), indent=1, default=str)
print("WORST", worst)
bad = [r for r in rows if not r.get("whole") and not all(r[k] for k in ("sha_ok","var_ok","wein_ok","gap_ok","wein_interval_ok","kt_ok","kt1_ok","k_exact","recall_ok","fp_ok","size_ok"))]
print("N rows", len(rows), "bad", len(bad))
