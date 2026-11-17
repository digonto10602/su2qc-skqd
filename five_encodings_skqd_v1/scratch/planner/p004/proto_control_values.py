"""Planner prototype (plan 004): size of the error that the pattern cover reports for the sign-flip negative control, for EVERY
data pattern the label cover misses (2x2, 2x3; all hops over a site; the three encodings).  Locked helpers only.
  python proto_control_values.py out.json
"""
import json, sys, pathlib
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np
import conftest as C

G2, MASS = C.POINTS[0]
rows = []
for name in C.ENCODINGS:
    for Lx in (2, 3):
        codec = C.fenc("codecs").get_codec(name, Lx)
        theta = float(C.exact_reference(Lx, G2, 0).dt)
        for kind, index in C.term_list(Lx):
            if kind != "hop":
                continue
            x, y, _ = C.skqd_model(Lx).lat.links[index]
            if y - x < 2:
                continue
            tc = C.fenc("terms").build_term(name, Lx, "hop", index, theta, G2)
            label = C.local_cover(Lx, "hop", index); cover = C.pattern_cover(codec, tc.qubits, Lx, "hop", index)
            missed = sorted(C.data_patterns(codec, tc.qubits, cover) - C.data_patterns(codec, tc.qubits, label))
            el, ep = [], []
            for p in missed:
                bad = C.corrupt_on_pattern(tc, p)
                el.append(C.term_error(codec, bad, Lx, "hop", index, theta, G2, MASS, label)[0])
                ep.append(C.term_error(codec, bad, Lx, "hop", index, theta, G2, MASS, cover)[0])
            rows.append(dict(enc=name, Lx=Lx, term=f"hop{index}", n_missed=len(missed), label_cover_max=max(el, default=None),
                             pattern_cover_min=min(ep, default=None), pattern_cover_max=max(ep, default=None)))
            print(rows[-1], flush=True)
json.dump(rows, open(sys.argv[1], "w"), indent=1)
