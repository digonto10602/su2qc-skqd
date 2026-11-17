"""Tester 017 (a): transcoder T on ALL labels at 2x2, 2x3, 2x4.  T|lsh code>|0> = +|spinnet code>|0> with phase EXACTLY +1.
Spin-network codes are rebuilt here from skqd.codec_dedup.DedupCodec directly (not through fenc.codecs.spinnet); the LSH wire of spin-network qubit q is
taken from T.meta['spin_wire'].  Two independent simulations of T: (i) fenc.sim.apply (vendored sparse simulator); (ii) an own vectorised classical
reversible-circuit simulator reading the qiskit circuit (x, cx, ccx, rccx, s, sdg, z) with the rccx phases taken numerically from Operator(RCCXGate()).
Also: T^dagger T = 1 on those codes; T applied to labels vs 'all other wires 0'; the (d) leakage statement for T.  Output scratch/tester/lsh_017_T.json"""
import json, pathlib, subprocess, sys, time
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import sim, ks
from fenc.codecs import get_codec
from fenc.terms import lsh
from qiskit.circuit.library import RCCXGate
from qiskit.quantum_info import Operator
from skqd.codec_dedup import DedupCodec
from skqd.reference_sim import bits_to_int

# rccx table from Operator: basis index = c1 + 2 c2 + 4 t  (little-endian, qubits [c1,c2,t])
U = Operator(RCCXGate()).data
RC = {}
for col in range(8):
    row = int(np.nonzero(np.abs(U[:, col]) > 0.5)[0][0]); RC[col] = (row, complex(U[row, col]))
print("rccx table (in->out,phase):", {k: (v[0], np.round(v[1], 12)) for k, v in RC.items()}, flush=True)

def own_sim(qc, keys):
    """classical simulation of a gate list on int64 'keys' (bit w = wire w); returns (keys, amps). Raises on any unsupported gate."""
    s = keys.astype(np.int64).copy(); a = np.full(len(s), np.exp(1j * float(qc.global_phase)), dtype=np.complex128)
    for inst in qc.data:
        nm = inst.operation.name; q = [qc.find_bit(x).index for x in inst.qubits]
        bit = lambda w: (s >> w) & 1
        if nm == "x": s ^= (1 << q[0])
        elif nm == "cx": s ^= bit(q[0]) << q[1]
        elif nm == "ccx": s ^= (bit(q[0]) & bit(q[1])) << q[2]
        elif nm == "z": a *= np.where(bit(q[0]) == 1, -1.0, 1.0)
        elif nm == "s": a *= np.where(bit(q[0]) == 1, 1j, 1.0)
        elif nm == "sdg": a *= np.where(bit(q[0]) == 1, -1j, 1.0)
        elif nm == "rccx":
            loc = bit(q[0]) + 2 * bit(q[1]) + 4 * bit(q[2])
            out = np.array([RC[i][0] for i in range(8)])[loc]; ph = np.array([RC[i][1] for i in range(8)])[loc]
            a *= ph
            ol = out
            for j, w in enumerate(q):
                s = (s & ~(1 << w)) | (((ol >> j) & 1) << w)
        else: raise RuntimeError("unsupported gate " + nm)
    return s, a

out = {"commit": subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), "rows": []}
for Lx in (2, 3, 4):
    t0 = time.time()
    cl = get_codec("lsh", Lx); basis = cl.basis; dim = basis.dim
    dd = DedupCodec(basis)
    spin = np.array([bits_to_int(dd.encode(lab)) for lab in basis.labels], dtype=np.int64)
    lsh_codes = np.array([int(cl.encode(k)[0][0]) for k in range(dim)], dtype=np.int64)
    T = lsh.transcoder(Lx); Td = lsh.transcoder(Lx, dagger=True)
    sw = T.meta["spin_wire"]
    assert sorted(sw) == list(range(dd.n_qubits)), "spin_wire must cover every spin-network qubit exactly once"
    assert len(set(sw.values())) == len(sw)
    want = np.zeros(dim, dtype=np.int64)
    for q, w in sw.items():
        want |= ((spin >> q) & 1) << w
    # (ii) own simulation
    k2, a2 = own_sim(T.circuit, lsh_codes)
    ok_keys_own = bool((k2 == want).all()); phase_err_own = float(np.abs(a2 - 1.0).max())
    # inverse
    k3, a3 = own_sim(Td.circuit, k2)
    back_own = bool((k3 == lsh_codes).all()); back_phase = float(np.abs(a3 * a2 - 1.0).max())
    # (i) fenc.sim.apply
    cols = np.arange(dim)
    K, C, A, slack = sim.apply(T, lsh_codes, cols, np.ones(dim, dtype=np.complex128), dim)
    one_each = bool(len(K) == dim and (C == cols).all())
    ok_keys_sim = one_each and bool((K == want).all()); phase_err_sim = float(np.abs(A - 1.0).max()); slack_max = float(slack.max())
    # other wires 0: bits of image outside spin wires
    spin_mask = 0
    for w in sw.values(): spin_mask |= 1 << w
    other_zero = bool(((k2 & ~np.int64(spin_mask)) == 0).all())
    # injectivity of the images (T is a permutation on the code set)
    inj = len(np.unique(k2)) == dim
    # codes by sector
    r = dict(Lx=Lx, dim=int(dim), n_lsh_qubits=int(cl.n_qubits), n_spin_qubits=int(dd.n_qubits), keys_ok_own=ok_keys_own, keys_ok_sim=ok_keys_sim,
             phase_err_own=phase_err_own, phase_err_sim=phase_err_sim, sim_slack=slack_max, dagger_roundtrip_own=back_own, roundtrip_phase_err=back_phase,
             other_wires_zero=other_zero, injective=bool(inj), T_data_qubits=len(T.qubits), T_anc=int(T.n_anc), sec={int(t): int((basis.twoB == t).sum()) for t in np.unique(basis.twoB)},
             n_gates=len(T.circuit.data), seconds=time.time() - t0)
    out["rows"].append(r); print(r, flush=True)
(STUDY / "scratch/tester/lsh_017_T.json").write_text(json.dumps(out, indent=1))
