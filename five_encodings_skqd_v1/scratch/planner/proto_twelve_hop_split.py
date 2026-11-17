"""Prototype (research 001 section a): structure of the 12-qubit hopping generator K on the 80 valid local codes.
Tests the commuting splits K = K_+ + K_- (by the colour index at x, or at y) and the block-synthesis cost of the pieces."""
import sys, json, time, types
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp, scipy.linalg as sla
from skqd.circuits_ir import gate_counts, structured_term_gates, run_ir
from su2plaq.su2.algebra import paulo_U, PAULO_ORDER
from su2plaq.encodings.twelve import TwelveQubit
from skqd.fermions import PSI, PARITY

code3 = np.array([TwelveQubit.LINK_CODE[nm] for nm in PAULO_ORDER], dtype=np.int64)
U = paulo_U()
fock_bits = lambda c: (c >> 1) | ((c & 1) << 1)
states = [fock_bits(cx) | (fock_bits(cy) << 2) | (int(code3[p]) << 4) for cx in range(4) for cy in range(4) for p in range(5)]
cw = np.array([[(s >> q) & 1 for q in range(7)] for s in states], dtype=np.int8)
fake_model = types.SimpleNamespace(basis=types.SimpleNamespace(dim=80))
fake_codec = types.SimpleNamespace(n_qubits=7, all_codewords=lambda: cw)

def piece(eta, pairs):
    Tm = np.zeros((80, 80), dtype=complex)
    for a, b in pairs:
        Tm += np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b])
    K = -0.5 * eta * Tm
    return K + K.conj().T

def synth(K, theta=0.245):
    gates = structured_term_gates(fake_model, sp.csr_matrix(K), list(range(7)), theta, codec=fake_codec)
    V = sla.expm(-1j * theta * K); err = 0.0
    for i, s in enumerate(states):
        v = np.zeros(128, dtype=complex); v[s] = 1.0
        err = max(err, float(np.abs(run_ir(gates, 7, v)[states] - V[:, i]).max()))
    gc = gate_counts(gates)
    return int(gc.get("cx", 0)), int(sum(v for k, v in gc.items() if k in ("ry", "rz", "p", "unitary1q"))), err

res = {}
for eta in (1j, 1.0):
    K = piece(eta, [(a, b) for a in range(2) for b in range(2)])
    for label, split in (("by x colour a", [[(0, 0), (0, 1)], [(1, 0), (1, 1)]]), ("by y colour b", [[(0, 0), (1, 0)], [(0, 1), (1, 1)]]),
                         ("four terms (a,b)", [[(0, 0)], [(0, 1)], [(1, 0)], [(1, 1)]])):
        Ks = [piece(eta, pr) for pr in split]
        comm = max(float(np.abs(A @ B - B @ A).max()) for i, A in enumerate(Ks) for B in Ks[i + 1:])
        specs = [sorted({round(float(x), 6) + 0.0 for x in np.linalg.eigvalsh(A)}) for A in Ks]
        deg = [int((np.abs(A) > 1e-12).sum(1).max()) for A in Ks]
        costs = [synth(A) for A in Ks] if comm < 1e-12 else None
        print(f"eta={eta}: split {label}: max |[K_i, K_j]| = {comm:.1e}; spectra {specs}; max degree {deg}; "
              f"block synthesis (cx, rotations, error) per piece {costs}", flush=True)
        res[f"eta{eta}_{label}"] = dict(comm=comm, spectra=specs, degree=deg, costs=costs)
    print(f"eta={eta}: whole K max degree {int((np.abs(K) > 1e-12).sum(1).max())}, nnz {int((np.abs(K) > 1e-12).sum())}, "
          f"K^3 = K restricted? spectrum {sorted({round(float(x), 6) + 0.0 for x in np.linalg.eigvalsh(K)})}")
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1, default=str)
