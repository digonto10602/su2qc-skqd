"""Prototype (research 001 sections a, e): 12-qubit plaquette circuits of su2qc-encoding on the FULL inner code space
(all 625 codes of four links), which is what makes them valid on ladder plaquettes:
  general      : su2plaq.circuits.twelve.build_UB(beta)                           (outer-blind)
  r05-F4-005   : best outer-blind archive entry (step program at alpha = 0)
  r05-F2-005   : archive best; reads 4 outer q_j bits only through t0 = j(o0)^j(o1), t2 = j(o4)^j(o5)
                 -> on the ladder these are the parities of the inner pair at corners c00 and c11 (Gauss law)."""
import sys, json, importlib.util, time
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from scipy.linalg import expm
from su2plaq.exact.operators import plaquette_W
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER
from su2plaq.evaluate.sparse_sim import run_batch, encoded_block
from su2plaq.circuits import twelve as c12
from su2plaq.compress.spec import default_spec
from su2plaq.metrics.logical import logical_metrics

code3 = np.array([TwelveQubit.LINK_CODE[nm] for nm in PAULO_ORDER], dtype=np.int64)
idx = np.arange(625)
codes = np.zeros(625, dtype=np.int64)
jbit = np.zeros((625, 4), dtype=np.int64)
for l in range(4):
    s = (idx // 5 ** l) % 5
    codes |= code3[s] << (3 * l)
    jbit[:, l] = (s > 0)
W = plaquette_W(convention="paulo")
HB = W + W.conj().T

def load_program(rel):
    path = os.path.join(VENDOR, rel)
    spec = importlib.util.spec_from_file_location("prog_" + os.path.basename(rel).replace("-", "_").replace(".py", ""), path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def block_error(qc, inputs, beta, n_data_mask=(1 << 12) - 1, extra=None):
    t0 = time.time()
    batch = run_batch(qc, inputs)
    # output keys: data bits must be a valid code, every other bit must equal the input's (outer) bits / ancilla 0
    out_extra = batch.keys & ~np.int64(n_data_mask)
    in_extra = (inputs & ~np.int64(n_data_mask))[batch.cols]
    bad = out_extra != in_extra
    order = np.argsort(codes); sc = codes[order]
    d = batch.keys & n_data_mask
    pos = np.minimum(np.searchsorted(sc, d), 624)
    ok = (~bad) & (sc[pos] == d)
    M = np.zeros((625, 625), dtype=complex)
    np.add.at(M, (order[pos[ok]], batch.cols[ok]), batch.amps[ok])
    leak = float(np.sqrt(np.max(np.bincount(batch.cols[~ok], weights=np.abs(batch.amps[~ok]) ** 2, minlength=625)))) if (~ok).any() else 0.0
    V = expm(1j * beta * HB)
    ph = np.trace(V.conj().T @ M); ph = ph / abs(ph)
    err = float(np.linalg.norm(M - ph * V, 2))
    return err, leak, time.time() - t0

res = {}
for beta in (0.61, 0.0153):       # nominal su2qc angle; a ladder-size angle dt/(2 g^2) ~ 0.245/8 * ... (order of magnitude)
    qc = c12.build_UB(beta)
    err, leak, sec = block_error(qc, codes, beta)
    lm = logical_metrics(qc)
    print(f"general build_UB beta={beta}: op-norm error on ALL 625 inner codes {err:.2e}, leak amplitude {leak:.1e}, "
          f"{qc.num_qubits} qubits, CX {lm['cx']} rot {lm['n_rot']} T_fixed {lm['t_fixed']} depth {lm['depth']} ({sec:.1f}s)", flush=True)
    res[f"general_beta{beta}"] = dict(err=err, leak=leak, metrics={k: lm[k] for k in ("cx", "n_rot", "t_fixed", "depth", "qubits", "ancilla") if k in lm})

for name, rel, reads in (("r05-F4-005", "compress/programs/twelve/F4/005-sched-heads-under-electric.py", None),
                         ("r04-F4-004", "compress/programs/twelve/F4/004-clean-frame-inwalk-pa.py", None),
                         ("r05-F2-005", "compress/programs/twelve/F2/005-outer-t2-peephole.py", "t")):
    mod = load_program(rel)
    for (alpha, beta) in ((0.0, 0.61), (0.0, 0.0153)):
        spec = default_spec("twelve", "step").with_angles(alpha, beta)
        b = mod.build(spec); qc = b.circuit()
        inputs = codes.copy()
        if reads == "t":
            # link order b, r, t, l = 0..3; corner 0 = (l, b), corner 2 = (r, t); outer q_j qubits: o0 -> 13, o4 -> 21
            t0b = jbit[:, 3] ^ jbit[:, 0]; t2b = jbit[:, 1] ^ jbit[:, 2]
            inputs = inputs | (t0b << 13) | (t2b << 21)
        err, leak, sec = block_error(qc, inputs, beta)
        lm = logical_metrics(qc)
        print(f"{name} alpha={alpha} beta={beta}: error on ALL 625 inner codes {err:.2e}, leak {leak:.1e}, {qc.num_qubits} qubits "
              f"(d12+o16+{qc.num_qubits-28} anc), CX {lm['cx']} rot {lm['n_rot']} T_fixed {lm['t_fixed']} ({sec:.1f}s)", flush=True)
        res[f"{name}_a{alpha}_b{beta}"] = dict(err=err, leak=leak, cx=lm["cx"], n_rot=lm["n_rot"], t_fixed=lm["t_fixed"], qubits=qc.num_qubits)
        if reads == "t" and beta == 0.61:
            wrong = codes | ((1 - t0b) << 13) | (t2b << 21)
            e2, l2, _ = block_error(qc, wrong, beta)
            blind = codes.copy()
            e3, l3, _ = block_error(qc, blind, beta)
            print(f"   negative controls: wrong t0 -> error {e2:.3f} leak {l2:.3f}; outer bits all 0 -> error {e3:.3f} leak {l3:.3f}")
            res[f"{name}_negctl"] = dict(wrong_t0=e2, outer_zero=e3)
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
