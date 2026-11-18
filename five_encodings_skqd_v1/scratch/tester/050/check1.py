"""Tester 048 check 1: independent lattice check of a spinnet-hop program with the LOCKED helpers (conftest.pattern_cover, term_error /
term_error_chunked for 2x4), uncapped cover, 2x2 2x3 2x4, many angles.
usage: python check1.py <program> <out.json> [angles comma list]"""
import sys, json, time, pathlib, importlib.util, subprocess
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("conftest_locked", STUDY / "tests/acceptance/conftest.py")
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
from fenc.compress import evaluate as E
from fenc.codecs import get_codec
prog = pathlib.Path(sys.argv[1]); out = sys.argv[2]
ANGLES = [float(a) for a in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.37, -0.91, 1.7, 0.123, -2.9]
rows = []
for th in ANGLES:
    t0 = time.time()
    terms = E.embedded_terms(prog, "spinnet-hop", "full", theta=th)
    for t in terms:
        codec = get_codec(t["encoding"], t["Lx"])
        cols = C.pattern_cover(codec, t["tc"].qubits, t["Lx"], t["kind"], t["index"], (0, 2))
        if t["Lx"] == 4:
            err, phis = C.term_error_chunked(codec, t["tc"], t["Lx"], t["kind"], t["index"], t["theta"], t["g2"], t["m"], tuple(cols))
            import numpy as np
            ph = [float(np.angle(np.exp(1j * p))) for p in phis]
            spread = float(max(abs(np.angle(np.exp(1j * (p - ph[0])))) for p in ph))
        else:
            err, phi = C.term_error(codec, t["tc"], t["Lx"], t["kind"], t["index"], t["theta"], t["g2"], t["m"], tuple(cols))
            spread = 0.0
        rows.append(dict(theta=th, case=t["case"], Lx=t["Lx"], term=f'{t["kind"]}{t["index"]}', g2=t["g2"], m=t["m"], n_columns=len(cols),
                         n_label_cover=len(C.local_cover(t["Lx"], t["kind"], t["index"], (0, 2))), error=float(err), phase_spread_chunks=spread,
                         n_wires=t["tc"].circuit.num_qubits, n_anc=t["tc"].n_anc))
        print(f'  theta {th} {t["case"]} Lx{t["Lx"]} cols {len(cols)} err {float(err):.3e} phspread {spread:.1e}', flush=True)
    print("theta", th, "done", round(time.time() - t0, 1), "s; worst", max(r["error"] for r in rows if r["theta"] == th), flush=True)
    json.dump(dict(program=str(prog), angles=ANGLES, tol=1e-10, rows=rows), open(out, "w"), indent=1)
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=STUDY).stdout.strip()
json.dump(dict(program=str(prog), commit=commit, dirty=True, angles=ANGLES, tol=1e-10, rows=rows), open(out, "w"), indent=1)
for Lx in (2, 3, 4):
    w = max(r["error"] for r in rows if r["Lx"] == Lx)
    print("worst Lx", Lx, w)
print("worst all", max(r["error"] for r in rows))
