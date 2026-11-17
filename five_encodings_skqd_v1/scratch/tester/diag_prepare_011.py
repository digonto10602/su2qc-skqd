"""Tester 011: independent check of step 3.2 (diag terms and reference preparation, twelve + spinnet).
(a) circuit applied with fenc.sim.apply to every encoded basis state vs exp(-i theta H_diag) from fenc.ks.groups()[0] mapped through encode;
(b) negative controls (mass sign flipped, g2 + 0.1); (c) preparation of every reference vs encode(b), overlap with sign, ancilla slack.
Seeds: np.random.default_rng(11_000_000 + 10*Lx + point). Writes scratch/tester/diag_prepare_011.json."""
import json, pathlib, subprocess, sys, time
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, sim
from fenc.codecs import get_codec
from fenc.terms import build_term, build_prepare
from skqd.krylov import references

POINTS = [(4.0, 0.75), (2.0, 0.375)]
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "rows": [], "prep": [], "neg": []}


def expected_columns(codec, dvec, theta, ks_idx):
    """list of dict key->amp for exp(-i theta d_k) enc(k) (own reconstruction from the stored diagonal)."""
    exp = []
    for k in ks_idx:
        keys, amps = codec.encode(int(k))
        ph = np.exp(-1j * theta * dvec[k])
        exp.append(dict(zip(np.asarray(keys).tolist(), (np.asarray(amps) * ph).tolist())))
    return exp


def inputs(codec, ks_idx):
    K, C, A = [], [], []
    for c, k in enumerate(ks_idx):
        keys, amps = codec.encode(int(k))
        K += list(np.asarray(keys).tolist()); C += [c] * len(keys); A += list(np.asarray(amps).tolist())
    return np.array(K, dtype=np.int64), np.array(C, dtype=np.int64), np.array(A, dtype=np.complex128)


def errors(exp, K, C, A, slack, strip_phase=False):
    n = len(exp); errs = np.zeros(n)
    by = [dict() for _ in range(n)]
    for k, c, a in zip(K.tolist(), C.tolist(), A.tolist()):
        by[c][k] = by[c].get(k, 0) + a
    phs = []
    for c in range(n):
        ks_ = set(by[c]) | set(exp[c])
        v = np.array([by[c].get(k, 0) for k in ks_]); e = np.array([exp[c].get(k, 0) for k in ks_])
        errs[c] = np.linalg.norm(v - e) + slack[c]
        phs.append(np.vdot(e, v))
    return errs, np.array(phs)


def run(name, Lx, g2, m, theta, dvec, ks_idx, circuit_theta=None, circuit_g2=None):
    codec = get_codec(name, Lx)
    tc = build_term(name, Lx, "diag", 0, theta if circuit_theta is None else circuit_theta, g2 if circuit_g2 is None else circuit_g2)
    exp = expected_columns(codec, dvec, theta, ks_idx)
    K, C, A = inputs(codec, ks_idx)
    K2, C2, A2, slack = sim.apply(tc, K, C, A, len(ks_idx))
    errs, phs = errors(exp, K2, C2, A2, slack)
    # best single global phase over all columns (the locked T1 allows one)
    z = np.sum(phs)
    z = z / abs(z)
    errs_gp = errors([{k: v * z for k, v in e.items()} for e in exp], K2, C2, A2, slack)[0]
    return errs.max(), errs_gp.max(), float(np.max(slack)), tc


t0 = time.time()
for name in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        M = ks.model(Lx)
        dim = M.basis.dim
        allk = np.arange(dim)
        for pi, (g2, m) in enumerate(POINTS):
            dvec = ks.groups(Lx, g2, m)[0].diagonal().real
            # check: group 0 really is diagonal
            G0 = ks.groups(Lx, g2, m)[0]
            assert abs(G0 - __import__("scipy.sparse", fromlist=["diags"]).diags(G0.diagonal())).max() < 1e-14
            rng = np.random.default_rng(11_000_000 + 10 * Lx + pi)
            dt = ks.reference(Lx, g2, 0, m)["dt"]
            thetas = [dt, float(rng.uniform(0.05, 3.0))]
            sub = allk if dim <= 4000 else np.sort(rng.choice(dim, 4000, replace=False))
            for theta in thetas:
                e_strict, e_gp, sl, tc = run(name, Lx, g2, m, theta, dvec, sub)
                out["rows"].append(dict(enc=name, Lx=Lx, g2=g2, m=m, theta=theta, ncols=int(len(sub)), dim=int(dim), err_strict=float(e_strict), err_global_phase=float(e_gp), max_slack=sl,
                                        n_wires=int(tc.circuit.num_qubits)))
                print(f"{name} 2x{Lx} g2={g2} theta={theta:.5f} cols={len(sub)}/{dim} err_strict={e_strict:.2e} err_gp={e_gp:.2e} slack={sl:.1e}", flush=True)
            # negative controls on the first (theta = dt) column set
            theta = thetas[0]
            for label, kw, dv in (("mass_sign_flipped", dict(circuit_g2=None), ks.groups(Lx, g2, -m)[0].diagonal().real),
                                  ("g2_plus_0.1", dict(), ks.groups(Lx, g2 + 0.1, m)[0].diagonal().real)):
                # circuit built at the true point; reference reconstructed wrongly
                e_strict, e_gp, sl, _ = run(name, Lx, g2, m, theta, dv, sub[:min(len(sub), 400)])
                out["neg"].append(dict(enc=name, Lx=Lx, g2=g2, control=label, err_strict=float(e_strict), err_global_phase=float(e_gp)))
                print(f"   NEG {label}: strict {e_strict:.2e}  after global phase {e_gp:.2e}", flush=True)
            # wrong circuit angle control (circuit built with theta*1.5, reference at theta)
            e_strict, e_gp, sl, _ = run(name, Lx, g2, m, theta, dvec, sub[:min(len(sub), 400)], circuit_theta=1.5 * theta)
            out["neg"].append(dict(enc=name, Lx=Lx, g2=g2, control="circuit_angle_x1.5", err_strict=float(e_strict), err_global_phase=float(e_gp)))
            print(f"   NEG circuit_angle_x1.5: strict {e_strict:.2e}  after global phase {e_gp:.2e}", flush=True)

# (c) preparation
for name in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        M = ks.model(Lx); codec = get_codec(name, Lx)
        for twoB in (0, 2):
            for r in references(M.basis, twoB):
                tc = build_prepare(name, Lx, int(r))
                K, C, A, slack = sim.apply(tc, np.zeros(1, dtype=np.int64), np.zeros(1, dtype=np.int64), np.ones(1, dtype=np.complex128), 1)
                keys, amps = codec.encode(int(r))
                exp = dict(zip(np.asarray(keys).tolist(), np.asarray(amps).tolist()))
                got = dict(zip(K.tolist(), A.tolist()))
                ks_ = set(exp) | set(got)
                v = np.array([got.get(k, 0) for k in ks_]); e = np.array([exp.get(k, 0) for k in ks_])
                ov = np.vdot(e, v)
                out["prep"].append(dict(enc=name, Lx=Lx, twoB=twoB, ref=int(r), overlap_re=float(ov.real), overlap_im=float(ov.imag), one_minus_abs=float(1 - abs(ov)),
                                        vec_err=float(np.linalg.norm(v - e)), norm_exp=float(np.linalg.norm(e)), norm_got=float(np.linalg.norm(v)), slack=float(slack[0]), nkeys=len(exp), n_anc=int(tc.n_anc)))
rows = out["prep"]
print("PREP n =", len(rows), "max |1-|ov||", max(r["one_minus_abs"] for r in rows), "max |ov-1|", max(abs(complex(r["overlap_re"], r["overlap_im"]) - 1) for r in rows),
      "max vec_err", max(r["vec_err"] for r in rows), "max slack", max(r["slack"] for r in rows), "min overlap re", min(r["overlap_re"] for r in rows))
for name in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        rr = [r for r in rows if r["enc"] == name and r["Lx"] == Lx]
        print(f"  {name} 2x{Lx}: n_refs={len(rr)} max vec_err={max(r['vec_err'] for r in rr):.2e} max |ov-1|={max(abs(complex(r['overlap_re'], r['overlap_im']) - 1) for r in rr):.2e} max slack={max(r['slack'] for r in rr):.1e}")
out["wall_s"] = time.time() - t0
(STUDY / "scratch/tester/diag_prepare_011.json").write_text(json.dumps(out, indent=1))
