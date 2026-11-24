#!/usr/bin/env python3
"""Gate structure (names + qubits, parameters ignored) of the compressed circuits: is it the same for every k of a
reference?  And which qubits does the reference preparation touch?  Loads circuits only (no simulation).
Run: cd /home/digimonk/Projects/su2qc-skqd && PYTHONPATH=$PWD/src ~/miniforge3/envs/skqd-gpu/bin/python -B \
       aer_readback_bug_v1/scripts/circuit_structure.py 3 classA   (or 4 classA_v2 / 4 classB_v2)"""
import hashlib
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "compressed_noiseless_v1", "scripts"))
import noiseless_compressed as NC  # noqa: E402


def structure(circ):
    return [(i.operation.name, tuple(circ.find_bit(b).index for b in i.qubits)) for i in circ.data]


def main():
    L, which = int(sys.argv[1]), sys.argv[2]
    fam = NC.family_names(L, which)[0]
    ids4, ids5 = NC.id_order(L)
    by_ref = {}
    for cid in ids4 + ids5:
        twoB, ref, k = NC.parse(cid)
        circ, md = NC.get_circuit(L, fam, cid)
        st = structure(circ)
        h = hashlib.sha256(json.dumps(st).encode()).hexdigest()[:12]
        by_ref.setdefault((twoB, ref), {})[k] = (h, len(st), st)
    out = {}
    for (twoB, ref), d in sorted(by_ref.items()):
        ks = sorted(d)
        hs = {k: d[k][0] for k in ks}
        st1 = d[ks[0]][2]
        # first differing position between k's
        diffs = {}
        for k in ks[1:]:
            stk = d[k][2]
            pos = next((i for i, (a, b) in enumerate(zip(st1, stk)) if a != b), None)
            diffs[k] = None if (pos is None and len(st1) == len(stk)) else {"first_diff_pos": pos, "len": len(stk),
                                                                             "ops": [st1[pos] if pos is not None and pos < len(st1) else None,
                                                                                     stk[pos] if pos is not None and pos < len(stk) else None]}
        out[f"B{twoB}_ref{ref}"] = {"hash_by_k": hs, "n_ops_by_k": {k: d[k][1] for k in ks},
                                    "first_ops_k1": [f"{n}{list(q)}" for n, q in st1[:12]], "diff_vs_first_k": diffs}
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
