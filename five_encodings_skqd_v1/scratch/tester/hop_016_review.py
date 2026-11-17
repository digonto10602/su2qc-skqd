"""Tester 016 item 4: gate set / wires / meta over all hop circuits, timing of hop_core, cache behaviour."""
import json, pathlib, sys, time, subprocess
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks
from fenc.terms import build_term
from fenc.terms import twelve_hop_structured as S
ops = {}; maxw = 0; n = 0; bad = []
for Lx in (2, 3, 4):
    lat = ks.model(Lx).lat
    for g2 in (4.0, 2.0):
        for th in (0.0, 0.11, -0.5, 2.9, 7.1):
            for l in range(lat.n_links):
                tc = build_term("twelve", Lx, "hop", l, th, g2)
                n += 1
                for k, v in tc.circuit.count_ops().items(): ops[k] = ops.get(k, 0) + v
                maxw = max(maxw, tc.circuit.num_qubits)
                nq = len(tc.qubits)
                if tc.circuit.num_qubits != nq + tc.n_anc or len(set(tc.qubits)) != nq or tc.meta["construction"] != "structured-singlet-frame":
                    bad.append((Lx, l, th))
                # CZ sandwich must never touch an ancilla: ancillas are wires >= nq
                for ins in tc.circuit.data:
                    if ins.operation.name == "cz" and any(tc.circuit.find_bit(q).index >= nq for q in ins.qubits):
                        bad.append(("cz on ancilla", Lx, l))
forbidden = {"unitary", "mcx", "c3x", "c4x", "measure", "reset", "mcphase", "mcrz"} & set(ops)
t0 = time.time()
for th in (0.1, 0.2, 0.3): S.hop_core(1j, th)
dt_core = (time.time() - t0) / 3
t0 = time.time(); [S.hop_core(1j, 0.4 + 0.01 * i) for i in range(5)]; dt5 = (time.time() - t0) / 5
rep = dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=STUDY).decode().strip(), n_circuits=n, gates=ops,
           forbidden=sorted(forbidden), max_wires=maxw, bad=bad, sec_per_core=dt5)
print(rep)
json.dump(rep, open(STUDY / "scratch/tester/hop_016_review.json", "w"), indent=1)
