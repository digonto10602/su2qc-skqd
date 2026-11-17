"""Prototype (research 001 sections a, b): cost of the hopping term by the package's exact block synthesis
(skqd.circuits_ir.structured_term_gates) -- spin network (DedupCodec) per link, and the 12-qubit encoding through a
duck-typed 'local problem' (the 80 valid local codes of 4 mode qubits + 3 link qubits; one circuit for every link)."""
import sys, json, time, types
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp, scipy.linalg as sla
from skqd.codec_dedup import DedupCodec
from skqd.circuits_ir import CircuitFactory, gate_counts, structured_term_gates, run_ir
from skqd.exact import mass_default
from su2plaq.su2.algebra import paulo_U
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER
from skqd.fermions import PSI, PARITY

res = {}
g2 = 4.0
for Lx in (2, 3, 4):
    M = model(Lx); C = DedupCodec(M.basis)
    F = CircuitFactory(M, g2, codec=C)
    dt = float(M.reference(g2, 0).dt)
    rows = {}
    for l in range(M.lat.n_links):
        t0 = time.time()
        g = F.hop_gates(l, dt); gc = gate_counts(g)
        rows[f"hop{l}"] = dict(cx=int(gc.get("cx", 0)), n=len(g), support=len(C.support("hop", l)), s=round(time.time() - t0, 1))
    print(f"spin network 2x{Lx} hop (block synthesis, IR counts):", {k: (v["cx"], v["support"]) for k, v in rows.items()},
          "sum cx", sum(v["cx"] for v in rows.values()), flush=True)
    res[f"spinnet_2x{Lx}"] = rows
    if Lx <= 3:
        rows = {}
        for P in range(len(M.lat.plaquettes)):
            g = F.plaq_gates(P, dt); gc = gate_counts(g)
            rows[f"plaq{P}"] = dict(cx=int(gc.get("cx", 0)), support=len(C.support("plaq", P)))
        print(f"spin network 2x{Lx} plaq (block synthesis, IR counts):", rows, flush=True)
        res[f"spinnet_plaq_2x{Lx}"] = rows

# ---- 12-qubit local hop problem: qubits 0,1 = modes (x,0),(x,1); 2,3 = modes (y,0),(y,1); 4,5,6 = link (q_m', q_m, q_j)
code3 = np.array([TwelveQubit.LINK_CODE[nm] for nm in PAULO_ORDER], dtype=np.int64)
U = paulo_U()
def fock_bits(c):   # Fock index c = 2 n_0 + n_1 -> bits (n_0 at bit 0, n_1 at bit 1)
    return (c >> 1) | ((c & 1) << 1)
states, idx = [], {}
for cx in range(4):
    for cy in range(4):
        for p in range(5):
            key = fock_bits(cx) | (fock_bits(cy) << 2) | (int(code3[p]) << 4)
            idx[(cx, cy, p)] = len(states); states.append(key)
I4 = np.eye(4)
for name, eta in (("x-link (eta = i)", 1j), ("y-link (eta = +1)", 1.0), ("y-link (eta = -1)", -1.0)):
    Tm = np.zeros((80, 80), dtype=complex)
    for a in range(2):
        for b in range(2):
            Fx = PSI[a].conj().T @ PARITY          # psi^dag_{x,a} P_x  (JW of the modes between (x,a) and (y,b) inside the two sites)
            Fy = PSI[b]
            op = np.kron(np.kron(Fx, Fy), U[a][b])   # index (cx, cy, p) with p least significant
            Tm += op
    K = -0.5 * eta * Tm; K = K + K.conj().T
    # reorder to our state list (cx, cy, p) -> kron index cx*20 + cy*5 + p  (same order as `states`)
    w = np.linalg.eigvalsh(K)
    spec = sorted({round(float(x), 6) for x in w})
    fake_model = types.SimpleNamespace(basis=types.SimpleNamespace(dim=80))
    cw = np.array([[(s >> q) & 1 for q in range(7)] for s in states], dtype=np.int8)
    fake_codec = types.SimpleNamespace(n_qubits=7, all_codewords=lambda cw=cw: cw)
    theta = 0.245
    st = []
    t0 = time.time()
    gates = structured_term_gates(fake_model, sp.csr_matrix(K), list(range(7)), theta, stats=st, codec=fake_codec)
    gc = gate_counts(gates)
    # exactness on the 80 codes by the package's own dense IR runner
    V = sla.expm(-1j * theta * K)
    err = 0.0; leak = 0.0
    for i, s in enumerate(states):
        v = np.zeros(128, dtype=complex); v[s] = 1.0
        out = run_ir(gates, 7, v)
        col = out[states]
        err = max(err, float(np.abs(col - V[:, i]).max())); leak = max(leak, float(1 - np.sum(np.abs(col) ** 2)))
    print(f"12-qubit hop {name}: spectrum of K on the 80 local codes {spec}; block synthesis: {gc} ; "
          f"max |U - exp(-i theta K)| on the 80 codes {err:.1e}, leak {leak:.1e} ({time.time()-t0:.1f}s); "
          f"real gauge {st[0].get('real_gauge_found') if st else None}", flush=True)
    res[f"twelve_hop_{name}"] = dict(spectrum=spec, counts={k: int(v) for k, v in gc.items()}, err=err, leak=leak)
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
