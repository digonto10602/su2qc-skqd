"""Planner probe: does the duplicated-flux finishing pass pp2 keep one skeleton at tiny / special angles?
Layers HPD and HD (2x3; 2x4 if asked), all three tied angles equal to t, or one of them tiny and the others generic."""
import json, math, os, sys, time
import numpy as np
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, os.path.join(STUDY, "src")); sys.path.insert(0, os.path.join(STUDY, "scripts"))
import hc_units as U, h_circuits as HC
OUT = sys.argv[1]
res = {"rows": []}
sk = lambda ir: HC.skeleton_sha256(ir)
for Lx in [int(a) for a in sys.argv[2:]]:
    b = HC.get_builder("dupflux", Lx)
    for V in ("HPD", "HD"):
        seq = U.layer_seq(Lx, V)
        def build(ang):
            ir = []
            for nm in seq:
                ir += b.term_ir(nm, ang[U.kind_of(nm)])
            return b.finish(ir)
        gen = {"diag": 0.37, "hop": -1.21, "plaq": 0.83}
        ref = build(gen); sref = sk(ref)
        row = {"lattice": f"2x{Lx}", "variant": V, "n_gates": len(ref), "n_2q": HC.n2q(ref), "differs": []}
        tests = []
        for t in (1e-2, 1e-4, 1e-6, 1e-8, 1e-10, 1e-12, 1e-14, 0.0, math.pi, 2 * math.pi, 4 * math.pi, math.pi / 2):
            tests.append((f"all={t!r}", {"diag": t, "hop": t, "plaq": t}))
            for k in ("diag", "hop", "plaq"):
                tests.append((f"{k}={t!r}", {**gen, k: t}))
        for tag, ang in tests:
            ir = build(ang)
            if sk(ir) != sref:
                row["differs"].append({"set": tag, "n_gates": len(ir), "n_2q": HC.n2q(ir)})
        row["n_tests"] = len(tests)
        res["rows"].append(row)
        print(json.dumps(row)[:1500], flush=True)
json.dump(res, open(OUT, "w"), indent=1)
