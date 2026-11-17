"""Tester 015 item 5: gate set, wires, qubits of every twelve hop/plaq circuit, 2x2..2x4, both points, several angles."""
import json, pathlib, sys, collections
STUDY = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc.codecs import get_codec
from fenc.terms import build_term
ALLOWED = {"cx","h","s","sdg","t","tdg","x","z","rz","p","ry","cz","cp","cry","crz","crx","ch","ccx","rccx","ccz","swap"}
FORBID = {"unitary","mcx","c3x","c4x","measure","reset","barrier"}
ops = collections.Counter(); maxw = 0; n = 0; bad = []
for Lx in (2,3,4):
    codec = get_codec("twelve", Lx)
    for g2 in (4.0, 2.0):
        for th in (0.0, 0.11, -0.5, 2.9):
            for kind, idxs in (("hop", range(codec.n_links)), ("plaq", range(len(codec.lat.plaquettes)))):
                for i in idxs:
                    tc = build_term("twelve", Lx, kind, i, th, g2); n += 1
                    c = tc.circuit.count_ops(); ops.update(c)
                    maxw = max(maxw, tc.circuit.num_qubits)
                    if set(c) - ALLOWED or set(c) & FORBID: bad.append((Lx,kind,i,sorted(set(c)-ALLOWED)))
                    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits and len(set(tc.qubits)) == len(tc.qubits) and max(tc.qubits) < codec.n_qubits
print("circuits", n, "max wires", maxw, "ops", dict(ops), "bad", bad[:5])
json.dump(dict(n=n, max_wires=maxw, ops=dict(ops), bad=bad), open(STUDY/"scratch/tester/twelve_015_review.json","w"))
