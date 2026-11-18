"""Tester 050 check 5b: forced fallback (hints disabled, scratch copy). Part 1: time each case cold in-process (choose + build), CX, program's own exactness check passed;
Part 2: INDEPENDENT lattice check of the nohint circuits with the LOCKED conftest helpers on selected cases.
usage: python check5b.py <nohint program> <out.json> theta case1,case2,..."""
import sys, json, time, pathlib, importlib.util
import fenc
from su2plaq.compress.evaluate import load_program
from fenc import counts
from fenc.compress import tasks as T
from fenc.codecs import get_codec
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("conftest_locked", STUDY / "tests/acceptance/conftest.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
from fenc.compress import evaluate as E
prog = pathlib.Path(sys.argv[1]); out = sys.argv[2]; th = float(sys.argv[3]); sel = sys.argv[4].split(",")
task = T.get("spinnet-hop"); cases = task.cases("full")
mod = load_program(prog); assert mod.HINTS == {}
rows = []; qcs = {}
for c in cases:
    t0 = time.time(); qc = mod.build(c.context(th)).circuit(); tb = time.time() - t0
    lg = counts.logical(qc); qcs[c.key] = qc
    rows.append(dict(case=c.key, t_build=tb, cx=lg["cx"], depth=lg["depth"], wires=qc.num_qubits))
    print(f"{c.key} build {tb:.2f}s cx {lg['cx']} wires {qc.num_qubits}", flush=True)
tot = sum(r["t_build"] for r in rows)
print("TOTAL build time (cold, hints off):", round(tot, 1), "s; evaluator budget", E.build_timeout_s(63 if False else len(cases)), "s (21 jobs) / ", E.build_timeout_s(63), "s (63 jobs)")
print("CX sum hints off:", sum(r["cx"] for r in rows))
# independent lattice check on selected cases (locked conftest helpers, uncapped pattern-complete cover, both sectors)
import numpy as np
lat = []
for c in cases:
    if c.key not in sel: continue
    for Lx, l in c.lattice:
        codec, tc = E.embed(task, c, qcs[c.key], Lx, l)
        cols = C.pattern_cover(codec, tc.qubits, Lx, "hop", l, (0, 2))
        if Lx == 4:
            err, _ = C.term_error_chunked(codec, tc, Lx, "hop", l, th, T.G2, T.MASS, tuple(cols))
        else:
            err, _ = C.term_error(codec, tc, Lx, "hop", l, th, T.G2, T.MASS, tuple(cols))
        lat.append(dict(case=c.key, Lx=Lx, index=l, n_columns=len(cols), error=float(err)))
        print(f"lattice {c.key} Lx{Lx} hop{l} cols {len(cols)} err {float(err):.3e}", flush=True)
print("worst lattice error (hints off):", max(r["error"] for r in lat))
json.dump(dict(theta=th, rows=rows, total=tot, lattice=lat), open(out, "w"), indent=1)
