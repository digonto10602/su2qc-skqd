"""Prototype (plan 003 M4): compressed plaquette circuits of the su2qc archive on the ladder, through the locked helpers of
tests/acceptance/conftest.py and the overlay scratch/planner/fenc_proto3 (FENC_SRC is set HERE, deliberately).
Usage: proto_m4.py [Lx ...]   -> proto_m4.json"""
import json, os, sys, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent
os.environ["FENC_SRC"] = str(HERE / "fenc_proto3")
sys.path.insert(0, str(HERE.parents[1] / "tests" / "acceptance"))
import numpy as np
import conftest as C

G2, MASS = C.POINTS[0]
out = {}
LXS = [int(a) for a in sys.argv[1:]] or [2, 3, 4]
terms = C.fenc("terms"); counts = C.fenc("counts")
for Lx in LXS:
    M = C.skqd_model(Lx)
    theta = float(C.exact_reference(Lx, G2, 0).dt)
    cap = 400 if Lx == 4 else None
    for P in range(len(M.lat.plaquettes)):
        cols = C.local_cover(Lx, "plaq", P, cap=cap)
        for name in C.ENCODINGS:
            codec = C.fenc("codecs").get_codec(name, Lx)
            row = {}
            for variant in ("general", "compressed"):
                t0 = time.time()
                tc = terms.build_term(name, Lx, "plaq", P, theta, G2, variant=variant)
                err, _ = C.term_error(codec, tc, Lx, "plaq", P, theta, G2, MASS, cols)
                lg = counts.logical(tc.circuit)
                row[variant] = dict(err=err, cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], wires=tc.circuit.num_qubits,
                                    n_anc=tc.n_anc, t_1e6=counts.t_count(tc.circuit), sec=round(time.time() - t0, 2))
            # negative controls on the compressed circuit
            tc = terms.build_term(name, Lx, "plaq", P, theta, G2, variant="compressed")
            row["neg_wrong_angle"] = C.term_error(codec, tc, Lx, "plaq", P, 1.5 * theta, G2, MASS, cols)[0]
            row["neg_sign"] = C.term_error(codec, tc, Lx, "plaq", P, -theta, G2, MASS, cols)[0]
            out[f"2x{Lx}|plaq{P}|{name}"] = row
            print(f"2x{Lx} plaq{P} {name:8s} cover {len(cols):4d}: " + " | ".join(
                f"{v}: err {row[v]['err']:.1e} CX {row[v]['cx']} rot {row[v]['n_rot']} Tfix {row[v]['t_fixed']} T1e-6 {row[v]['t_1e6']} wires {row[v]['wires']} anc {row[v]['n_anc']} ({row[v]['sec']}s)"
                for v in ("general", "compressed")) + f" | neg {row['neg_wrong_angle']:.3f} {row['neg_sign']:.3f}", flush=True)
        # r05-F2-005 verdicts (twelve)
        codec = C.fenc("codecs").get_codec("twelve", Lx)
        pa = C.fenc("terms.twelve").plaquette_archive
        row = {}
        for outer in ("zero", "gauss"):
            tc = pa(Lx, P, theta, G2, entry_id="r05-F2-005", outer=outer)
            err, _ = C.term_error(codec, tc, Lx, "plaq", P, theta, G2, MASS, cols)
            row[outer] = dict(err=err, cx=counts.logical(tc.circuit)["cx"], wires=tc.circuit.num_qubits, n_data=len(tc.qubits))
        try:
            pa(Lx, P, theta, G2, entry_id="r05-F2-005", outer="none"); row["none"] = "built (unexpected)"
        except ValueError as e:
            row["none"] = "ValueError: " + str(e)[:60]
        out[f"2x{Lx}|plaq{P}|twelve|r05-F2-005"] = row
        print(f"2x{Lx} plaq{P} twelve r05-F2-005: " + json.dumps(row), flush=True)
    # compressed step
    from skqd.krylov import references, apply_groups, basis_vector, term_groups
    for name in C.ENCODINGS:
        codec = C.fenc("codecs").get_codec(name, Lx)
        worst = 0.0; cx = {}
        for variant in ("general", "compressed"):
            step = terms.build_step(name, Lx, theta, G2, variant=variant)
            cx[variant] = sum(counts.logical(tc.circuit)["cx"] for tc in step)
        for twoB in (0, 2):
            refs = [int(r) for r in references(M.basis, twoB)][: (1 if Lx == 4 else None)]
            dt = float(C.exact_reference(Lx, G2, twoB).dt)
            step = terms.build_step(name, Lx, dt, G2, variant="compressed")
            K, Cc, A = C.encode_columns(codec, refs); slack = np.zeros(len(refs))
            for tc in step:
                K, Cc, A, s = C.apply_term_circuit(tc, K, Cc, A, len(refs)); slack += s
            groups = term_groups(M.terms, G2, MASS)
            V = np.stack([apply_groups(groups, basis_vector(M.basis.dim, r), dt) for r in refs], axis=1); V[np.abs(V) < 1e-15] = 0
            err, _ = C.column_errors((K, Cc, A), C.encode_superpositions(codec, V), len(refs), slack)
            worst = max(worst, err)
        out[f"2x{Lx}|step|{name}"] = dict(err=worst, cx=cx)
        print(f"2x{Lx} step {name}: compressed step err {worst:.1e}; CX/step general {cx['general']} compressed {cx['compressed']}", flush=True)
json.dump(out, open(HERE / ("proto_m4_" + "_".join(map(str, LXS)) + ".json"), "w"), indent=1)
