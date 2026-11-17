"""Tester 018 (step 3.8): independent check of fenc.terms.build_step.
For each encoding, lattice, sector (B=0,1), point (g2,m)=(4,.75),(2,.375):
  (A) single step of angle k*dt, k in KS (2x2,2x3: 1..4; 2x4: 1) applied to the encoded references (skqd.krylov.references)
      with fenc.sim.apply (own loop, not the conftest helper) vs encode(fenc.ks.step(Lx,g2,e_ref,k*dt)) -- no phase removed
  (B) k repeated steps of angle dt vs encode(ks.step^k)   (2x2, 2x3)
Error = ||out - target||_2 over the union of keys (+ simulator slack); leak = weight of out on keys outside the code space
(union of supports of encode(b) over ALL basis labels b of the full basis) + dirty-ancilla slack.
Negative controls (2x2, 2x3, point 0, B=0 and B=1, k=1): reversed order; plaq0 dropped; LSH: final T^dagger omitted.
Usage: python step_018.py <Lx> [nref_cap]
"""
import json, pathlib, subprocess, sys, time
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, sim, counts
from fenc.codecs import get_codec
from fenc.terms import build_step

Lx = int(sys.argv[1]); CAP = int(sys.argv[2]) if len(sys.argv) > 2 else None
POINTS = [(4.0, 0.75), (2.0, 0.375)]
ENC = ("twelve", "spinnet", "lsh")
KS = (1, 2, 3, 4) if Lx < 4 else (1,)
from skqd.krylov import references, basis_vector
M = ks.model(Lx)
out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "Lx": Lx, "points": POINTS,
       "rows": [], "neg": [], "cap": CAP, "seed": "none (deterministic; references from skqd.krylov.references)"}


def enc_state(codec, v):
    d = {}
    for b in np.nonzero(np.abs(v) > 1e-15)[0]:
        keys, amps = codec.encode(int(b))
        for kk, aa in zip(keys, amps):
            d[int(kk)] = d.get(int(kk), 0) + v[b] * aa
    k = np.array(sorted(d), dtype=np.int64)
    return k, np.array([d[int(x)] for x in k], dtype=complex)


def run_list(tcs, keys, amps):
    """apply the TermCircuit list to ONE column; returns keys, amps, accumulated slack"""
    K = np.asarray(keys, dtype=np.int64); A = np.asarray(amps, dtype=complex); slack = 0.0
    for tc in tcs:
        C = np.zeros(len(K), dtype=np.int64)
        K, C, A, s = sim.apply(tc, K, C, A, 1)
        slack += float(s[0])
    return K, A, slack


def compare(K, A, slack, tk, ta, codespace):
    ia = dict(zip(K.tolist(), A))
    ib = dict(zip(tk.tolist(), ta))
    allk = set(ia) | set(ib)
    err = np.sqrt(sum(abs(ia.get(x, 0) - ib.get(x, 0)) ** 2 for x in allk))
    leak = float(np.sqrt(sum(abs(a) ** 2 for x, a in ia.items() if x not in codespace)))
    return float(err), leak + slack, float(slack), float(np.sqrt(sum(abs(a) ** 2 for a in A)))


t0 = time.time()
for name in ENC:
    codec = get_codec(name, Lx)
    codespace = set()
    for b in range(M.basis.dim):
        codespace.update(int(x) for x in codec.encode(b)[0])
    for g2, mm in POINTS:
        for twoB in (0, 2):
            refs = [int(r) for r in references(M.basis, twoB)]
            if CAP: refs = refs[:CAP]
            dt = ks.reference(Lx, g2, twoB, mm)["dt"]
            # (A)
            for k in KS:
                theta = k * dt
                step = build_step(name, Lx, theta, g2, mm)
                worst = (0.0, 0.0, 0.0, 0.0)
                for r in refs:
                    tgt = ks.step(Lx, g2, basis_vector(M.basis.dim, r), theta, mm)
                    sk, sa = enc_state(codec, basis_vector(M.basis.dim, r))
                    K, A, sl = run_list(step, sk, sa)
                    tk, ta = enc_state(codec, tgt)
                    e, lk, s, nrm = compare(K, A, sl, tk, ta, codespace)
                    worst = (max(worst[0], e), max(worst[1], lk), max(worst[2], s), max(worst[3], abs(nrm - 1)))
                out["rows"].append(dict(kind="A_single_step_k_dt", enc=name, Lx=Lx, g2=g2, m=mm, twoB=twoB, k=k, nref=len(refs), err=worst[0], leak=worst[1],
                                        slack=worst[2], norm_dev=worst[3], n_steps_list=len(step)))
                print(f"A {name} 2x{Lx} g2={g2} B={twoB//2} k={k} nref={len(refs)}: err {worst[0]:.2e} leak {worst[1]:.2e} slack {worst[2]:.1e} |norm-1| {worst[3]:.1e}  [{time.time()-t0:.0f}s]", flush=True)
            # (B) repeated steps of theta=dt
            if Lx < 4:
                step = build_step(name, Lx, dt, g2, mm)
                for r in refs:
                    pass
                worstk = {k: (0.0, 0.0) for k in KS}
                for r in refs:
                    sk, sa = enc_state(codec, basis_vector(M.basis.dim, r))
                    K, A, sl = sk, sa, 0.0
                    psi = basis_vector(M.basis.dim, r)
                    for k in KS:
                        K, A, s2 = run_list(step, K, A); sl += s2
                        psi = ks.step(Lx, g2, psi, dt, mm)
                        tk, ta = enc_state(codec, psi)
                        e, lk, s, nrm = compare(K, A, sl, tk, ta, codespace)
                        worstk[k] = (max(worstk[k][0], e), max(worstk[k][1], lk))
                for k in KS:
                    out["rows"].append(dict(kind="B_repeated_steps_dt", enc=name, Lx=Lx, g2=g2, m=mm, twoB=twoB, k=k, nref=len(refs), err=worstk[k][0], leak=worstk[k][1]))
                print(f"B {name} 2x{Lx} g2={g2} B={twoB//2} repeated k=1..4: " + ", ".join(f"{worstk[k][0]:.1e}" for k in KS) + f"  [{time.time()-t0:.0f}s]", flush=True)
    # negative controls
    if Lx < 4:
        g2, mm = POINTS[0]
        for twoB in (0, 2):
            refs = [int(r) for r in references(M.basis, twoB)]
            dt = ks.reference(Lx, g2, twoB, mm)["dt"]
            step = build_step(name, Lx, dt, g2, mm)
            body = step[1:-1] if name == "lsh" else step
            hd, tl = (step[:1], step[-1:]) if name == "lsh" else ([], [])
            # plaq0 position in the body
            kinds = [(t.meta["kind"], t.meta["index"]) for t in body]
            ip = kinds.index(("plaq", 0))
            variants = {"reversed_order": hd + body[::-1] + tl,
                        "dropped_plaq0": hd + body[:ip] + body[ip + 1:] + tl}
            if name == "lsh":
                variants["omit_final_Tdagger"] = hd + body
            for vn, lst in variants.items():
                worst = (0.0, 0.0)
                for r in refs:
                    tgt = ks.step(Lx, g2, basis_vector(M.basis.dim, r), dt, mm)
                    sk, sa = enc_state(codec, basis_vector(M.basis.dim, r))
                    K, A, sl = run_list(lst, sk, sa)
                    tk, ta = enc_state(codec, tgt)
                    e, lk, s, nrm = compare(K, A, sl, tk, ta, codespace)
                    worst = (max(worst[0], e), max(worst[1], lk))
                out["neg"].append(dict(enc=name, Lx=Lx, twoB=twoB, control=vn, err=worst[0], leak=worst[1]))
                print(f"NEG {name} 2x{Lx} B={twoB//2} {vn}: err {worst[0]:.3e} leak {worst[1]:.3e}", flush=True)
out["wall_s"] = time.time() - t0
(STUDY / f"scratch/tester/018/step_018_2x{Lx}.json").write_text(json.dumps(out, indent=1))
print("max err", max(r["err"] for r in out["rows"]), "max leak", max(r["leak"] for r in out["rows"]))
