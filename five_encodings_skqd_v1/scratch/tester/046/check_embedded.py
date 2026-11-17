"""Plan 004 step 7.4 style independent check of the LSH seeds through evaluate.embedded_terms and the LOCKED helpers (conftest: term_error on
conftest.pattern_cover, uncapped).  Transcoder terms of kind 'transcoder' are checked with my own code (spin-network code word on the production
spin wires, locked apply_term_circuit as simulator, one global phase)."""
import sys, json, numpy as np, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import fenc
from fenc import ks
from fenc.codecs import get_codec
from fenc.terms import lsh
from fenc.compress import evaluate as E, tasks as T
import conftest as C
SEED = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/%s/seed/000-general.py"
rows = []
for task in ("lsh-diag", "lsh-transcoder"):
    t0 = time.time()
    terms = E.embedded_terms(SEED % task, task, "full")
    print(task, "embedded terms:", len(terms), "(%.1f s)" % (time.time() - t0), flush=True)
    worst = 0.0
    for t in terms:
        Lx, kind, i, tc, th, g2, m = t["Lx"], t["kind"], t["index"], t["tc"], t["theta"], t["g2"], t["m"]
        codec = get_codec("lsh", Lx)
        if kind == "transcoder":
            idx = C.sector_indices(Lx)
            spin = get_codec("spinnet", Lx)
            sw = lsh._plan(Lx, None, True)["spin"]
            keys = np.array([int(codec.encode(k)[0][0]) for k in idx], dtype=np.int64)
            n = len(idx)
            K, Cc, A, slack = C.apply_term_circuit(tc, keys, np.arange(n, dtype=np.int64), np.ones(n, dtype=complex), n)
            outs = []
            for k in idx:
                sk = int(spin.encode(k)[0][0]); o = 0
                for q in range(spin.n_qubits):
                    if (sk >> q) & 1: o |= 1 << sw[q]
                outs.append(o)
            ref = (np.array(outs, dtype=np.int64), np.arange(n, dtype=np.int64), np.ones(n, dtype=complex))
            err = float(C.column_errors((K, Cc, A), ref, n, slack)) if not isinstance(C.column_errors((K, Cc, A), ref, n, slack), tuple) else float(C.column_errors((K, Cc, A), ref, n, slack)[0])
            ncol = n
        else:
            cols = C.pattern_cover(codec, tc.qubits, Lx, kind, i)
            if Lx == 4:
                e, _ = C.term_error_chunked(codec, tc, Lx, kind, i, th, g2, m, cols)
            else:
                e = C.term_error(codec, tc, Lx, kind, i, th, g2, m, cols)
                e = float(e[0]) if isinstance(e, tuple) else float(e)
            err, ncol = float(e), len(cols)
        worst = max(worst, err)
        rows.append(dict(task=task, Lx=Lx, kind=kind, index=i, n_columns=ncol, error=err))
        print(f"  {task} 2x{Lx} {kind}{i}: columns {ncol}, locked-helper error {err:.2e}", flush=True)
    print(task, "WORST", worst, flush=True)
json.dump(rows, open("check_embedded.json", "w"), indent=1)
