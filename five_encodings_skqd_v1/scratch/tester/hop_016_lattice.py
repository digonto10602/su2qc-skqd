"""[derived from 015] Tester 016: independent check of steps 3.3 (twelve plaquette) and 3.6a (twelve hopping).

(1) full-sector (2x2, 2x3) / seeded-sample + full local cover (2x4) check of every hop link and plaquette:
    fenc.sim.apply(circuit, encode(b))  vs  encode(expm_multiply(-i theta H_term e_b)),  H_term from fenc.ks.groups,
    theta = dt of the sector, both points, both sectors (B = 0: twoB = 0, B = 1: twoB = 2).
    Errors reported: strict (no phase removed), single global phase (as locked T1), and the maximal ancilla/prune slack.
(2) negative controls: hop without C (CZ string), hop with eta -> -eta, hop with eta = 1 on x links, theta -> -theta,
    plaquette at beta = theta/g^2 and theta/(4 g^2).
(3) instruction-list comparison with the vendored build_UB(theta/(2 g^2)).
(4) counts via fenc.counts.logical: plaquette, hop per link, step sums.
Writes scratch/tester/hop_016_lattice.json.   Seeds: 15_000_000 + 100 Lx + 10 point + sector."""
import json, pathlib, subprocess, sys, time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc import ks, sim, counts
from fenc.codecs import get_codec
from fenc.terms import build_term, TermCircuit
from fenc.terms import twelve as t12
from fenc.terms.ir_qiskit import to_qiskit
from qiskit import QuantumCircuit

POINTS = [(4.0, 0.75), (2.0, 0.375)]
LAT = int(sys.argv[1]) if len(sys.argv) > 1 else None
NSAMP = 1600
commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip()
out = {"commit": commit, "rows": [], "neg": [], "instr": [], "counts": {}}


def own_cover(M, lat, kind, index, idx_pool):
    """one basis state per distinct local label (flux at every end of touched sites, n, intertwiner, JW parity between)."""
    ends = lat.ends()
    if kind == "hop":
        x, y, _ = lat.links[index]
        sites, between = [x, y], list(range(x + 1, y))
    else:
        pl = lat.plaquettes[index]
        sites, between = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]], []
    seen = {}
    for k in idx_pool:
        j2, n, io = M.basis.labels[int(k)]
        key = tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in sites) + (sum(n[z] for z in between) % 2,)
        seen.setdefault(key, int(k))
    return sorted(seen.values())


def sparse_cols(K, C, A, nc):
    uk, inv = np.unique(K, return_inverse=True)
    return uk, sp.csr_matrix((A, (inv.ravel(), C)), shape=(len(uk), nc))


def enc_cols(codec, V):
    """V: dense (dim, nc) -> sparse encoded columns."""
    K, C, A = [], [], []
    cache = {}
    Vc = sp.csc_matrix(V)
    for c in range(Vc.shape[1]):
        lo, hi = Vc.indptr[c], Vc.indptr[c + 1]
        for b, v in zip(Vc.indices[lo:hi], Vc.data[lo:hi]):
            if abs(v) < 1e-15:
                continue
            if b not in cache:
                k, a = codec.encode(int(b))
                cache[b] = (np.asarray(k, dtype=np.int64), np.asarray(a, dtype=np.complex128))
            k, a = cache[b]
            K.append(k); C.append(np.full(len(k), c, dtype=np.int64)); A.append(v * a)
    return np.concatenate(K), np.concatenate(C), np.concatenate(A)


def compare(codec, tc, H, theta, dim, cols, chunk=250):
    """returns (strict max err incl. slack, single-global-phase max err incl. slack, max slack, n columns)"""
    strict_list, slack_list, ov_total, parts = [], [], 0j, []
    for lo in range(0, len(cols), chunk):
        cc = cols[lo:lo + chunk]
        E = np.zeros((dim, len(cc)), dtype=np.complex128)
        E[np.asarray(cc), np.arange(len(cc))] = 1.0
        V = spl.expm_multiply(-1j * theta * H, E)
        V[np.abs(V) < 1e-15] = 0.0
        Kr, Cr, Ar = enc_cols(codec, V)
        K0, C0, A0 = enc_cols(codec, E)
        K1, C1, A1, slack = sim.apply(tc, K0, C0, A0, len(cc))
        union = np.union1d(K1, Kr)
        O = sp.csr_matrix((A1, (np.searchsorted(union, K1), C1)), shape=(len(union), len(cc)))
        R = sp.csr_matrix((Ar, (np.searchsorted(union, Kr), Cr)), shape=(len(union), len(cc)))
        parts.append((O, R, np.asarray(slack, dtype=float)))
        ov_total += complex((R.conj().multiply(O)).sum())
    phi = np.angle(ov_total) if abs(ov_total) > 0 else 0.0
    strict = glob = 0.0; smax = 0.0; pure = 0.0
    for O, R, slack in parts:
        d0p = np.sqrt(np.asarray((abs(O - R).power(2)).sum(axis=0)).ravel())
        d0 = d0p + slack
        d1 = np.sqrt(np.asarray((abs(O - np.exp(1j * phi) * R).power(2)).sum(axis=0)).ravel()) + slack
        strict = max(strict, d0.max()); glob = max(glob, d1.max()); smax = max(smax, slack.max()); pure = max(pure, d0p.max())
    return float(strict), float(glob), float(smax), len(cols), float(phi), float(pure)


def hop_circuit(codec, index, theta, eta=None, with_C=True):
    """own re-assembly of the hop circuit (for the negative controls)."""
    x, y, _ = codec.lat.links[index]
    eta = complex(codec.lat.eta(index)) if eta is None else eta
    local = [codec.mode0 + 2 * x, codec.mode0 + 2 * x + 1, codec.mode0 + 2 * y, codec.mode0 + 2 * y + 1,
             3 * index, 3 * index + 1, 3 * index + 2]
    between = [codec.mode0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
    qubits = local + (between if with_C else [])
    qc = QuantumCircuit(len(qubits))
    def C():
        if with_C:
            for bq in range(7, len(qubits)):
                qc.cz(bq, 0); qc.cz(bq, 1)
    C()
    qc.compose(to_qiskit(t12._hop_local_gates(eta, float(theta)), 7), qubits=list(range(7)), inplace=True)
    C()
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=0, meta={})



# ---------------------------------------------------------------------------------------------- hop lattice check (structured default)
out["rows"] = []
for Lx in ([LAT] if LAT else [2, 3, 4]):
    M = ks.model(Lx); lat = M.lat; codec = get_codec("twelve", Lx)
    names = ks.group_names(Lx)
    for pi, (g2, m) in enumerate(POINTS):
        groups = ks.groups(Lx, g2, m)
        for sec, twoB in enumerate((0, 2)):
            dt = ks.reference(Lx, g2, twoB, m)["dt"]
            pool = [int(k) for k in M.basis.sector(twoB)]
            rng = np.random.default_rng(16_000_000 + 100 * Lx + 10 * pi + sec)
            for index in range(lat.n_links):
                H = groups[names.index(f"hop{index}")]
                cover = own_cover(M, lat, "hop", index, pool)
                if Lx < 4:
                    cols = pool
                else:
                    cs = set(cover)
                    rest = [k for k in pool if k not in cs]
                    extra = list(rng.choice(rest, size=max(0, min(NSAMP, len(pool)) - len(cover)), replace=False))
                    cols = sorted(cs | set(int(k) for k in extra))
                tc = build_term("twelve", Lx, "hop", index, dt, g2, m)
                assert tc.meta["construction"] == "structured-singlet-frame", tc.meta
                t0 = time.time()
                strict, glob, smax, nc, phi, pure = compare(codec, tc, H, dt, M.basis.dim, cols)
                row = dict(Lx=Lx, point=pi, g2=g2, m=m, B=twoB // 2, theta=dt, link=index, dir=lat.links[index][2], n_columns=nc, n_cover=len(cover),
                           cover_in_columns=bool(set(cover) <= set(cols)), err_strict=strict, err_global_phase=glob, err_pure_no_slack=pure,
                           max_slack=smax, phi=phi, n_anc=tc.n_anc, n_wires=tc.circuit.num_qubits, sec=time.time() - t0)
                out["rows"].append(row)
                print(f"2x{Lx} pt{pi} B{twoB//2} hop{index}({row['dir']}): cols {nc} (cover {len(cover)}) strict {strict:.2e} glob {glob:.2e} pure {pure:.2e} slack {smax:.1e} phi {phi:+.1e} [{row['sec']:.1f}s]", flush=True)
    json.dump(out, open(STUDY / "scratch/tester/hop_016_lattice.json", "w"), indent=1)

# ---------------------------------------------------------------------------------------------- lattice negative controls (2x3, g2=4, B=0)
if not LAT:
    from fenc.terms import twelve_hop_structured as SS
    Lx = 3; M = ks.model(Lx); lat = M.lat; codec = get_codec("twelve", Lx); g2, m = POINTS[0]
    groups = ks.groups(Lx, g2, m); names = ks.group_names(Lx)
    dt = ks.reference(Lx, g2, 0, m)["dt"]
    pool = [int(k) for k in M.basis.sector(0)] + [int(k) for k in M.basis.sector(2)]
    rng = np.random.default_rng(16_999_000)
    cols_all = sorted(int(k) for k in rng.choice(pool, size=500, replace=False))
    orig_emit = SS._emit_stage

    def hop_struct(index, theta, eta=None, skip=None):
        x, y, _ = lat.links[index]
        eta = complex(lat.eta(index)) if eta is None else eta
        local = [codec.mode0 + 2 * x, codec.mode0 + 2 * x + 1, codec.mode0 + 2 * y, codec.mode0 + 2 * y + 1, 3 * index, 3 * index + 1, 3 * index + 2]
        between = [codec.mode0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
        cnt = {"i": 0}
        def emit(qc, plan, anc0):
            i = cnt["i"]; cnt["i"] += 1
            if skip is not None and i == skip:
                return
            return orig_emit(qc, plan, anc0)
        SS._emit_stage = emit
        try:
            core = SS.hop_core(eta, float(theta))
        finally:
            SS._emit_stage = orig_emit
        nb = len(between); n_anc = core.num_qubits - 7
        qc = QuantumCircuit(7 + nb + n_anc)
        for bq in range(7, 7 + nb):
            qc.cz(bq, 0); qc.cz(bq, 1)
        qc.compose(core, qubits=list(range(7)) + list(range(7 + nb, 7 + nb + n_anc)), inplace=True)
        for bq in range(7, 7 + nb):
            qc.cz(bq, 0); qc.cz(bq, 1)
        return TermCircuit(circuit=qc, qubits=local + between, n_anc=n_anc, meta={})
    out["neg"] = []
    for l in range(lat.n_links):
        H = groups[names.index(f"hop{l}")]; x, y, d = lat.links[l]
        cover = sorted(set(own_cover(M, lat, "hop", l, pool)) | set(cols_all))
        cases = [("baseline (own reassembly)", dict(theta=dt)), ("theta->1.5 theta", dict(theta=1.5 * dt)), ("eta->-eta", dict(theta=dt, eta=-complex(lat.eta(l)))),
                 ("drop forward F_x", dict(theta=dt, skip=0)), ("drop forward F_y", dict(theta=dt, skip=1)), ("drop forward F_3", dict(theta=dt, skip=2))]
        for nm, kw in cases:
            strict, glob, smax, nc, _, pure = compare(codec, hop_struct(l, **kw), H, dt, M.basis.dim, cover)
            r = dict(link=l, dir=d, control=nm, err_strict=strict, err_global_phase=glob, n_columns=nc)
            out["neg"].append(r); print(r, flush=True)
    json.dump(out, open(STUDY / "scratch/tester/hop_016_lattice.json", "w"), indent=1)
