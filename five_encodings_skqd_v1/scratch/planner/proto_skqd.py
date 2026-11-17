"""Prototype (research 001 sections a, g): decoder statistics of the 12-qubit encoding and noiseless SKQD
(multi-reference coarse circuits k = 1..4, dt = pi/W, term order of krylov.term_groups) with three sampling/decoding rules:
  unit     : one codeword per label (spin network, LSH) -> the sampled label itself
  overlap  : 12-qubit strings; add every label with non-zero overlap with the measured string  (plan 001 default)
  class    : 12-qubit strings; add every label with the measured (j2, n)                       (alternative)
Usage: proto_skqd.py Lx [g2]"""
import sys, json, time, itertools
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from twelve_proto_lib import Twelve
from skqd.krylov import basis_vector, coarse_states, references, term_groups
from skqd.skqd import ritz, support_metrics
from skqd.exact import mass_default

Lx = int(sys.argv[1]); g2 = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
SHOTS = [int(x) for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else "10,30,100,300,1000,3000,10000".split(","))]
SEEDS = [20261116 + i for i in range(3)]
M = model(Lx); T = Twelve(M); basis = M.basis; lat = M.lat
m = mass_default(g2)
H = M.H(g2, m)
groups = term_groups(M.terms, g2, m)
out = {"Lx": Lx, "g2": g2, "m": m, "shots_per_circuit": SHOTS, "seeds": SEEDS, "sectors": {}}

# ---- class structure of the 12-qubit strings
classes = {}
for k, (j2, n, io) in enumerate(basis.labels):
    classes.setdefault((j2, n), []).append(k)
class_of = np.zeros(basis.dim, dtype=np.int64)
class_list = list(classes)
for ci, c in enumerate(class_list):
    class_of[classes[c]] = ci

def local_patterns(s, flux, n):
    """union support of the vertex tensors of (flux, n) and, per pattern, the tuple of iota with non-zero amplitude."""
    from skqd.vertex import vertex_tensors
    sig = tuple((f / 2, role) for f, (_, role) in zip(flux, lat.ends()[s]))
    k = len(vertex_tensors(sig, n, False))
    pats = {}
    for io in range(k):
        kk, aa = T.vertex_vector(s, (flux, n, io))
        for key, a in zip(kk.tolist(), aa.tolist()):
            pats.setdefault(key, {})[io] = a
    return pats

def class_strings(c):
    j2, n = c
    return [local_patterns(s, tuple(j2[l] for l, _ in lat.ends()[s]), n[s]) for s in range(lat.n_sites)]

def sample_twelve(psi, shots, rng):
    """Exact sampling of 12-qubit strings from psi (label basis): returns {(class index, tuple of local patterns): count}."""
    p = np.abs(psi) ** 2
    wc = np.bincount(class_of, weights=p, minlength=len(class_list)); wc = wc / wc.sum()
    draws = rng.multinomial(shots, wc)
    res = {}
    for ci in np.nonzero(draws)[0]:
        c = class_list[ci]; pats = class_strings(c)
        keys = [list(pp) for pp in pats]
        members = classes[c]
        # amplitude of every string of the class
        amp = np.zeros([len(k) for k in keys], dtype=complex)
        for kb in members:
            io = basis.labels[kb][2]
            fac = [np.array([pp[key].get(io[s], 0.0) for key in keys[s]]) for s, pp in enumerate(pats)]
            a = psi[kb]
            t = np.array(a)
            for f in fac: t = np.multiply.outer(t, f)
            amp += t
        pr = (np.abs(amp) ** 2).reshape(-1); tot = pr.sum()
        assert abs(tot - p[members].sum()) < 1e-9 * max(1, tot), (tot, p[members].sum())
        d = rng.multinomial(draws[ci], pr / tot)
        for flat in np.nonzero(d)[0]:
            mi = np.unravel_index(flat, amp.shape)
            res[(int(ci), tuple(int(x) for x in mi))] = int(d[flat])
    return res

def decode_twelve(sample, rule):
    B = set()
    for (ci, mi) in sample:
        c = class_list[ci]
        if rule == "class":
            B.update(classes[c]); continue
        pats = class_strings(c)
        opts = [tuple(pp[list(pp)[i]].keys()) for pp, i in zip(pats, mi)]
        for io in itertools.product(*opts):
            B.add(basis.index[(c[0], c[1], io)])
    return B

for twoB in (0, 2):
    t0 = time.time()
    r = M.reference(g2, twoB, k=4)
    idx = r.indices; sec = set(idx.tolist())
    prob = np.zeros(basis.dim); prob[idx] = np.abs(r.ground) ** 2
    refs = references(basis, twoB)
    states = [s for rr in refs for s in coarse_states(groups, basis_vector(basis.dim, rr), r.dt, 4)[1:]]
    # decoder statistics of the 12-qubit code in this sector
    n_strings = 0; n_classes = 0
    for c in class_list:
        if sum(c[1][s] - lat.n_vac(s) for s in range(lat.n_sites)) != twoB: continue
        n_classes += 1
        n_strings += int(np.prod([len(pp) for pp in class_strings(c)]))
    dec = dict(dim=int(len(idx)), n_classes=n_classes, n_support_strings=n_strings, n_qubits=T.n_qubits,
               random_acceptance=n_strings / 2 ** T.n_qubits, unit_dedup=len(idx) / 2 ** (lat.n_links + lat.n_sites))
    rows = {}
    for shots in SHOTS:
        for rule in ("unit", "overlap", "class"):
            errs, sizes, recs = [], [], []
            for seed in SEEDS:
                rng = np.random.default_rng(seed)
                B = set(refs)
                for st in states:
                    if rule == "unit":
                        p = np.abs(st) ** 2; p = p / p.sum()
                        d = rng.multinomial(shots, p)
                        B.update(int(k) for k in np.nonzero(d)[0])
                    else:
                        B |= decode_twelve(sample_twelve(st, shots, rng), rule)
                assert B <= sec | set(refs)
                res = ritz(H, sorted(B))
                met = support_metrics(sorted(B), prob, 1e-3)
                errs.append(res.ER - r.E0); sizes.append(len(B)); recs.append(met["recall"])
            rows[f"{shots}|{rule}"] = dict(err_mean=float(np.mean(errs)), err_max=float(np.max(errs)), err_min=float(np.min(errs)),
                                           size=float(np.mean(sizes)), recall=float(np.mean(recs)))
        print(f"2x{Lx} g2={g2} B={twoB//2} shots/circuit {shots:6d} ({len(states)} circuits): " + " | ".join(
            f"{rule}: err {rows[f'{shots}|{rule}']['err_mean']:.2e} |B| {rows[f'{shots}|{rule}']['size']:.0f} rec {rows[f'{shots}|{rule}']['recall']:.2f}"
            for rule in ("unit", "overlap", "class")), flush=True)
    out["sectors"][f"B={twoB//2}"] = dict(E0=r.E0, dt=r.dt, n_circuits=len(states), decoder=dec, rows=rows, seconds=time.time() - t0)
    print("   decoder:", dec, f"E0 {r.E0:.10f} ({time.time()-t0:.1f}s)", flush=True)
json.dump(out, open(__file__.replace(".py", f"_2x{Lx}_g{g2:g}.json"), "w"), indent=1)
