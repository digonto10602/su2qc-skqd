"""Tester 016 (a),(c),(d-core): 7-wire structured hop core vs expm(-i theta K) on the 80 valid local codes.
K is assembled here independently (own kron construction from skqd.fermions + paulo_U + TwelveQubit.LINK_CODE).
Writes scratch/tester/hop_016_core.json"""
import json, pathlib, subprocess, sys, itertools
import numpy as np
from scipy.linalg import expm
from qiskit.quantum_info import Statevector

STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc.terms import twelve_hop_structured as S
from fenc import counts
from skqd.fermions import PARITY, PSI
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER, paulo_U

commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip()
code3 = [int(TwelveQubit.LINK_CODE[n]) for n in PAULO_ORDER]
U = paulo_U()
# own valid-code list: independent of S._local_problem (compared below)
fb = lambda c: (c >> 1) | ((c & 1) << 1)
states = np.array([fb(cx) | (fb(cy) << 2) | (code3[p] << 4) for cx in range(4) for cy in range(4) for p in range(5)])
assert len(set(states.tolist())) == 80
T = sum(np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b]) for a in range(2) for b in range(2))
sS, TS = S._local_problem()
same_states = bool(np.array_equal(np.sort(sS), np.sort(states)))
def Kof(eta):
    K = -0.5 * eta * T
    return K + K.conj().T
def Wof(eta, th):
    return expm(-1j * th * Kof(eta))
valid_set = set(int(s) for s in states)
invalid = [s for s in range(128) if s not in valid_set]

def analyse(qc, eta, th, tag):
    n = qc.num_qubits
    M = np.zeros((80, 80), complex); dirty = 0.0; leak = 0.0; amp_on_valid_total = 0.0
    for j, s in enumerate(states):
        sv = Statevector.from_int(int(s), 2 ** n).evolve(qc).data
        M[:, j] = sv[states]
        idx = np.arange(2 ** n)
        anc_dirty = (idx >> 7) != 0
        dirty = max(dirty, float(np.sqrt(np.sum(np.abs(sv[anc_dirty]) ** 2))))
        inv_mask = ((idx >> 7) == 0) & ~np.isin(idx & 127, states)
        leak = max(leak, float(np.sqrt(np.sum(np.abs(sv[inv_mask]) ** 2))))
    W = Wof(eta, th)
    ph = np.trace(W.conj().T @ M) / 80
    strict = float(np.abs(M - W).max()); glob = float(np.abs(M - ph * W).max())
    return dict(tag=tag, eta=str(eta), theta=th, n_wires=n, n_anc=n - 7, max_strict=strict, max_after_global_phase=glob,
                phase=[float(ph.real), float(ph.imag)], phase_abs=float(abs(ph)), phase_angle=float(np.angle(ph)),
                max_dirty_ancilla_amp_per_key=dirty, max_leak_valid_to_invalid=leak)

out = dict(commit=commit, same_valid_codes_as_builder=same_states, K_diff_vs_builder=float(np.abs(Kof(1j) - (lambda K: K + K.conj().T)(-0.5j * TS)).max()
           if same_states and np.array_equal(sS, states) else -1.0), rows=[], controls=[], invalid=[])
rng = np.random.default_rng(16_000_001)
thetas = [0.245, -0.7, 1.3, 3.9, -4.4, 6.9, float(rng.uniform(-3, 3)), float(rng.uniform(-8, 8)), 0.0]
for eta in (1j, 1.0, -1.0):
    for th in thetas:
        qc = S.hop_core(eta, th)
        r = analyse(qc, eta, th, "core"); c = counts.logical(qc); r["cx"] = c["cx"]; r["n_rot"] = c["n_rot"]
        out["rows"].append(r)
        print(f"eta={eta} th={th:+.4f} strict {r['max_strict']:.2e} glob {r['max_after_global_phase']:.2e} phase {r['phase_angle']:+.3e} |ph|-1 {r['phase_abs']-1:+.1e} dirty {r['max_dirty_ancilla_amp_per_key']:.1e} leak {r['max_leak_valid_to_invalid']:.1e} anc {r['n_anc']}", flush=True)
# (c) invalid local codes, th = 0.7, eta=i
qc = S.hop_core(1j, 0.7); n = qc.num_qubits
rows = []
for s in invalid:
    sv = Statevector.from_int(s, 2 ** n).evolve(qc).data
    idx = np.arange(2 ** n)
    to_valid = float(np.sqrt(np.sum(np.abs(sv[((idx >> 7) == 0) & np.isin(idx & 127, states)]) ** 2)))
    unchanged = float(abs(sv[s]))
    dirty = float(np.sqrt(np.sum(np.abs(sv[(idx >> 7) != 0]) ** 2)))
    rows.append((to_valid, unchanged, dirty))
out["invalid"] = dict(n_invalid=len(invalid), max_weight_to_valid=max(r[0] for r in rows), min_amp_unchanged=min(r[1] for r in rows),
                      max_dirty_ancilla=max(r[2] for r in rows))
print("invalid:", out["invalid"])
# (d) core negative controls against expm(-i th K), eta=i, th=0.245 and 1.3
def lat_err(qc, eta, th):
    n = qc.num_qubits; M = np.zeros((80, 80), complex)
    for j, s in enumerate(states):
        M[:, j] = Statevector.from_int(int(s), 2 ** n).evolve(qc).data[states]
    W = Wof(eta, th); ph = np.trace(W.conj().T @ M) / 80
    return float(np.abs(M - ph * W).max()), float(np.abs(M - W).max())
import fenc.terms.twelve_hop_structured as SS
orig_emit = SS._emit_stage
def with_skip(which):
    cnt = {"i": 0}
    def emit(qc, plan, anc0):
        i = cnt["i"]; cnt["i"] += 1
        if i == which:
            return
        return orig_emit(qc, plan, anc0)
    return emit
for th in (0.245, 1.3):
    ctrls = {
        "baseline": lambda: S.hop_core(1j, th),
        "theta->1.5 theta": lambda: S.hop_core(1j, 1.5 * th),
        "theta->-theta": lambda: S.hop_core(1j, -th),
        "eta->-eta": lambda: S.hop_core(-1j, th),
        "eta i->1": lambda: S.hop_core(1.0, th),
    }
    for nm, f in ctrls.items():
        e, es = lat_err(f(), 1j, th)
        out["controls"].append(dict(control=nm, theta=th, err_globalphase=e, err_strict=es)); print(nm, th, f"{e:.3e}", flush=True)
    # drop one frame stage: calls 0,1,2 are forward F_x, F_y, F_3 (forward F first); the last three are F^dag (reversed order: F_3^dag, F_y^dag, F_x^dag)
    # total calls = 3 + n_mid + 3; find n_mid by dry run
    cnt = {"i": 0}
    def dry(qc, plan, anc0):
        cnt["i"] += 1; return orig_emit(qc, plan, anc0)
    SS._emit_stage = dry; S.hop_core(1j, th); ncalls = cnt["i"]
    for nm, which in (("drop forward F_x", 0), ("drop forward F_y", 1), ("drop forward F_3", 2), ("drop final F_x^dag", ncalls - 1)):
        SS._emit_stage = with_skip(which)
        e, es = lat_err(S.hop_core(1j, th), 1j, th)
        out["controls"].append(dict(control=nm, theta=th, err_globalphase=e, err_strict=es, ncalls=ncalls)); print(nm, th, f"{e:.3e}", flush=True)
    SS._emit_stage = orig_emit
json.dump(out, open(STUDY / "scratch/tester/hop_016_core.json", "w"), indent=1)
