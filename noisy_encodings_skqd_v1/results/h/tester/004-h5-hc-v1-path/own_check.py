import os, sys, json, math, time
os.environ["HC_FROZEN_CACHE"] = "/tmp/claude-1000/s/777463290331/scratchpad/cache"
S = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, S + "/src"); sys.path.insert(0, S + "/scripts")
import numpy as np
import h_noisy as HN, h_hcv1 as HV, h_ansatz as HA, h_circuits as HC
import hc_circuits as HCC
import d_block as DB
import traj_sparse as ts

DEV = "quantinuum_h2_2"
def dense_apply(psi, n, name, qs, par):
    """own gate application on a dense vector, little-endian: qubit k = bit k"""
    if name == "gphase":
        return psi * np.exp(1j * par)
    t = psi.reshape([2] * n)               # axis (n-1-k) is qubit k
    ax = lambda q: n - 1 - q
    if len(qs) == 1:
        c, s = math.cos, math.sin
        if name == "x": U = np.array([[0,1],[1,0]],complex)
        elif name == "h": U = np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
        elif name == "sx": U = 0.5*np.array([[1+1j,1-1j],[1-1j,1+1j]])
        elif name == "ry": U = np.array([[c(par/2),-s(par/2)],[s(par/2),c(par/2)]],complex)
        elif name == "rx": U = np.array([[c(par/2),-1j*s(par/2)],[-1j*s(par/2),c(par/2)]])
        elif name == "rz": U = np.diag([np.exp(-0.5j*par), np.exp(0.5j*par)])
        elif name == "p": U = np.diag([1, np.exp(1j*par)])
        elif name == "z": U = np.diag([1,-1]).astype(complex)
        elif name == "y": U = np.array([[0,-1j],[1j,0]])
        elif name == "unitary": U = np.asarray(par, complex)
        else: raise ValueError(name)
        a = ax(qs[0])
        t = np.moveaxis(np.tensordot(U, t, axes=([1],[a])), 0, a)
        return t.reshape(-1)
    # 2q diagonal / cx
    a0, a1 = ax(qs[0]), ax(qs[1])
    if name == "cx":
        idx = [slice(None)]*n
        t = t.copy()
        i1 = list(idx); i1[a0] = 1
        sub = t[tuple(i1)]                      # axis a1 shifts if a1>a0
        b = a1 - (1 if a1 > a0 else 0)
        t[tuple(i1)] = np.flip(sub, axis=b)
        return t.reshape(-1)
    ph = {"cz": lambda b0,b1: (-1)**(b0&b1),
          "cp": lambda b0,b1: np.exp(1j*par*(b0&b1)),
          "rzz": lambda b0,b1: np.exp(-0.5j*par*(1-2*b0)*(1-2*b1))}[name]
    D = np.array([[ph(b0,b1) for b1 in (0,1)] for b0 in (0,1)], complex)
    shp = [1]*n; shp[a0] = 2; shp[a1] = 2
    Dm = D if a0 < a1 else D.T
    return (t * Dm.reshape(shp)).reshape(-1)

PAU = {"X": ("x", None), "Y": ("y", None), "Z": ("z", None)}
def run_dense(ir, n, faults):
    psi = np.zeros(2**n, complex); psi[0] = 1
    byg = {}
    pre = []
    for pos, qs, kind, lab in faults:
        g = math.floor(pos + 1e-9) if False else math.floor(pos)
        byg.setdefault(g, []).append((qs, lab))
    def ins(g):
        nonlocal psi
        for qs, lab in byg.get(g, []):
            for i, q in enumerate(qs):
                ch = lab[len(qs)-1-i]
                if ch != "I":
                    psi = dense_apply(psi, n, PAU[ch][0], [q], None)
    ins(-1)
    for i, (name, qs, par) in enumerate(ir):
        psi = dense_apply(psi, n, name, qs, par)
        ins(i)
    return psi

def own_measure(psi, keys, H):
    v = psi[keys]
    return float(np.vdot(v, v).real), float(np.vdot(v, H @ v).real)

def cell(enc, Lx, twoB, var, L, nfaults=6, seed=12345):
    t0 = time.time()
    ch = HN.angles_for(Lx, twoB, var, L)
    b = HC.get_builder(enc, Lx); sec = HA.Sector(Lx, twoB, eig=False)
    st = HN.start_of(sec, ch["start_spec"]); ans = HA.Ansatz(sec, var, "tied", L, st)
    x = np.asarray(ch["x"], float)
    ir, info = HCC.ansatz_ir(b, ans, x, finish=True)          # own call to the frozen builder
    n = b.n_wires
    print(enc, "wires", n, "gates", len(ir), "gate set", sorted({g[0] for g in ir}), "build %.1fs" % (time.time()-t0), flush=True)
    keys = np.asarray(b.codes[sec.idx], dtype=np.int64)
    H = sec.H
    Ech = float(ans.energy(x))
    # noiseless own dense
    psi0 = run_dense(ir, n, [])
    w0, e0 = own_measure(psi0, keys, H)
    # noiseless H2 energy from stored file
    E_h2 = ch["E_stored"]
    print("  noiseless own dense: w=%.15f E=%.12f | ans.energy=%.12f | stored H2=%.12f | diff(dense-stored)=%.2e diff(dense-ans)=%.2e" % (w0, e0, Ech, E_h2, e0-E_h2, e0-Ech))
    # engines
    c = HN.Circuit(enc, Lx, twoB, var, L, ch, circuits="hc_v1")
    assert c.ir_sha if False else True
    print("  ir_sha own vs Circuit:", info["ir_sha256"] == c.info["ir_sha256"], "n blocks", len(c.blocks), "wmax", c.block_rule["wmax"])
    EF = HN.make_engine("fast", c, DEV); EB = HN.make_engine("block", c, DEV)
    P = HN.Projector(c)
    rng = np.random.default_rng(seed)
    out = {"cell": f"{enc}_2x{Lx}_B{twoB//2}_{var}_L{L}", "n_wires": n, "n_gates": len(ir), "n_blocks": len(c.blocks),
           "E_dense_noiseless": e0, "E_stored_H2": E_h2, "E_ans": Ech, "rows": [], "P0_fast": HN.engine_P0(EF), "P0_block": HN.engine_P0(EB)}
    # fault lists: sampled given >=1 fault, plus forced multi-fault lists
    fl = [EF.sample_faults_given_one(rng) for _ in range(nfaults)]
    # a heavier list: pick 6 random events, random Pauli
    ev = EF.events
    for _ in range(3):
        sel = rng.choice(len(ev), size=8, replace=False)
        lst = []
        for k in sel:
            pos, qs, kind, pl = ev[k]
            lab = pl[rng.integers(len(pl))][0]
            lst.append((pos, qs, kind, lab))
        fl.append(lst)
    for _ in range(6):     # Z-type faults keep the weight: informative lists (many Z faults on data wires)
        zs = [e for e in ev if any('Z' in lab and set(lab) <= set('IZ') for lab, _ in e[3])]
        sel = rng.choice(len(zs), size=int(rng.integers(3, 12)), replace=False)
        lst = []
        for k in sel:
            pos, qs, kind, pl = zs[k]
            labs = [lab for lab, _ in pl if 'Z' in lab and set(lab) <= set('IZ')]
            lst.append((pos, qs, kind, labs[rng.integers(len(labs))]))
        fl.append(lst)
    for _ in range(4):     # mixed: Z faults plus one X-type on a random event (weight may drop)
        zs = [e for e in ev if any('Z' in lab and set(lab) <= set('IZ') for lab, _ in e[3])]
        sel = rng.choice(len(zs), size=4, replace=False)
        lst = []
        for k in sel:
            pos, qs, kind, pl = zs[k]
            labs = [lab for lab, _ in pl if 'Z' in lab and set(lab) <= set('IZ')]
            lst.append((pos, qs, kind, labs[rng.integers(len(labs))]))
        pos, qs, kind, pl = ev[int(rng.integers(len(ev)))]
        lst.append((pos, qs, kind, pl[int(rng.integers(len(pl)))][0]))
        fl.append(lst)
    for k, f in enumerate(fl):
        psi = run_dense(ir, n, f)
        w, e = own_measure(psi, keys, H)
        ib, ab, bb, nb = HN.trajectory(EB, f)
        wb, eb, _, _ = P.measure(ib, ab)
        iF, aF, bF, nF = HN.trajectory(EF, f)
        wf, ef, _, _ = P.measure(iF, aF)
        r = {"nf": len(f), "kinds": sorted({x[2] for x in f}), "w_dense": w, "e_dense": e, "dw_block": abs(wb-w), "de_block": abs(eb-e),
             "dw_fast": abs(wf-w), "de_fast": abs(ef-e), "bound_block": float(bb)}
        out["rows"].append(r)
        print("  traj %d nf=%d w=%.6g e=%.6g |dw_blk|=%.1e |de_blk|=%.1e |dw_fast|=%.1e |de_fast|=%.1e bound=%.1e" % (k, len(f), w, e, r["dw_block"], r["de_block"], r["dw_fast"], r["de_fast"], bb), flush=True)
    out["max_dw_block"] = max(r["dw_block"] for r in out["rows"]); out["max_de_block"] = max(r["de_block"] for r in out["rows"])
    # N1: zero-noise on the block and fast engines
    for kind in ("fast", "block"):
        E = HN.zero_noise(HN.make_engine(kind, c, DEV))
        P0 = HN.engine_P0(E); idx, amp, bnd = HN.engine_clean(E); m = P.measure(idx, amp)
        est = HN.stratified(P0, m, [], [], np.zeros((0, len(m[2]))), np.zeros((0, len(m[3]))), nboot=0)
        out["N1_" + kind] = {"P0": P0, "Y": est["Y"], "E_PS": est["E_PS"], "dE_vs_stored": est["E_PS"] - E_h2, "dE_vs_dense": est["E_PS"] - e0, "bound": float(bnd)}
        print("  N1", kind, out["N1_" + kind], flush=True)
    # item 4: noise locations from IR
    out["noise"] = noise_count(ir, n, EF, EB)
    out["wall_s"] = time.time() - t0
    return out

H_ = np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
def noise_count(ir, n, EF, EB):
    """own count of noise locations for quantinuum (p2 angle dependent) from the IR; compare with engine P0."""
    P = __import__("noise_models").params(DEV)
    import noise_models as nm
    active = sorted({q for g in ir for q in g[1]})
    half = max(1, len(active)//2)
    # 1q runs: own merge with matrices
    U1 = {}
    n1q = 0; n2q = 0; log_p = 0.0; sum_rate = 0.0
    def u1(g):
        return dense_apply_1q(g)
    def close(q):
        nonlocal n1q, log_p, sum_rate
        if q in U1:
            U = U1.pop(q)
            a = abs(U[0,0])
            th = 2*math.acos(min(1.0,a)) if a < 1 else 0.0
            if th > 1e-12:
                n1q += 1
                p = 1.5*P["p1"]
                log_p += math.log1p(-p); sum_rate += p
    n2 = 0; nmem = 0; mem_p = P["mem_depth1"]
    for name, qs, par in ir:
        if name in ("gphase", "barrier"): continue
        if len(qs) == 1:
            U = u1((name, qs, par))
            U1[qs[0]] = U @ U1[qs[0]] if qs[0] in U1 else U
            continue
        assert name in ("cz","cp","rzz","cx"), name
        if name == "cx":      # native cx = H(t) RZZ(pi/2) H(t): the target's 1q run gets an H before and after
            t_ = qs[1]
            U1[t_] = H_ @ U1[t_] if t_ in U1 else H_.copy()
        for q in qs: close(q)
        if name == "cx":
            U1[qs[1]] = H_.copy()
        th = math.pi/2 if name in ("cx","cz") else (abs(float(par))/2 if name=="cp" else float(par))
        s = P["rzz_angle_scaling"]
        r2 = P["p2"]*(s["a"]*(nm.rzz_angle(th)/math.pi)**s["power"] + s["b"])
        p = 1.25*r2
        log_p += math.log1p(-p); sum_rate += p; n2q += 1
        n2 += 1
        if n2 % half == 0:
            nmem += len(active)
            log_p += len(active)*math.log1p(-mem_p); sum_rate += len(active)*mem_p
    for q in list(U1): close(q)
    P0_own = math.exp(log_p)
    r = {"n_2q": n2q, "n_1q_runs": n1q, "n_memory_events": nmem, "n_events_own": n2q+n1q+nmem, "n_events_fast": len(EF.events),
         "n_events_block": int(len(EB.ev_p)) if hasattr(EB,'ev_p') else None,
         "P0_own": P0_own, "P0_fast": HN.engine_P0(EF), "P0_block": HN.engine_P0(EB),
         "rel_diff_own_vs_fast": abs(P0_own-HN.engine_P0(EF))/HN.engine_P0(EF),
         "rel_diff_own_vs_block": abs(P0_own-HN.engine_P0(EB))/HN.engine_P0(EB),
         "sum_rate_own": sum_rate, "sum_rate_engine": float(np.sum(EF.ev_p))}
    print("  noise:", r, flush=True)
    return r

def dense_apply_1q(g):
    name, qs, par = g
    c, s = math.cos, math.sin
    return {"x": lambda: np.array([[0,1],[1,0]],complex), "h": lambda: H_, "sx": lambda: 0.5*np.array([[1+1j,1-1j],[1-1j,1+1j]]),
            "ry": lambda: np.array([[c(par/2),-s(par/2)],[s(par/2),c(par/2)]],complex),
            "rx": lambda: np.array([[c(par/2),-1j*s(par/2)],[-1j*s(par/2),c(par/2)]]),
            "rz": lambda: np.diag([np.exp(-0.5j*par), np.exp(0.5j*par)]), "p": lambda: np.diag([1, np.exp(1j*par)]),
            "unitary": lambda: np.asarray(par, complex)}[name]()

if __name__ == "__main__":
    enc = sys.argv[1]; Lx = int(sys.argv[2]); twoB = int(sys.argv[3]); var = sys.argv[4]; L = int(sys.argv[5])
    out = cell(enc, Lx, twoB, var, L)
    outp = f"/tmp/claude-1000/s/777463290331/scratchpad/own_{enc}_{Lx}_{twoB}_{var}_{L}.json"
    json.dump(out, open(outp, "w"), indent=1, default=float)
    print("wrote", outp)
