"""Prototype (plan 003 T14): Pearson statistics of the two-stage 12-qubit string sampler (overlay implementation) against
the exact string distribution and against the incoherent one; the numbers quoted in plan 003 section 7.  -> proto_m5_chi2.json"""
import json, os, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
os.environ["FENC_SRC"] = str(HERE / "fenc_proto3")
sys.path.insert(0, str(HERE.parents[1] / "tests" / "acceptance"))
sys.path.insert(0, str(HERE.parents[1] / "tests" / "acceptance" / "m5"))
import numpy as np
from scipy.stats import chi2
import conftest as C
import test_skqd as T
out = {}
for Lx, shots in ((2, 200_000), (3, 1_000_000)):
    codec = C.fenc("codecs").get_codec("twelve", Lx)
    psi = T._random_state(Lx, 0, 31 + Lx)
    probs = C.string_probabilities(codec, psi)
    for seed in (41 + Lx, 1, 2, 3):
        got = {int(k): int(v) for k, v in C.fenc("skqd_run").sample("twelve", Lx, psi, shots, np.random.default_rng(seed)).items()}
        stat, dof = T._chi2(got, probs, shots)
        inc = {}
        for b in np.nonzero(np.abs(psi) > 0)[0]:
            keys, amps = codec.encode(int(b)); w = abs(psi[b]) ** 2
            for k, a in zip(np.asarray(keys).tolist(), np.asarray(amps).tolist()):
                inc[k] = inc.get(k, 0.0) + w * abs(a) ** 2
        si, di = T._chi2(got, inc, shots)
        row = dict(n_strings=len(probs), stat=stat, dof=dof, z=(stat - dof) / np.sqrt(2 * dof), quantile_1e9=float(chi2.isf(1e-9, dof)),
                   stat_incoherent=si, dof_incoherent=di, quantile_incoherent=float(chi2.isf(1e-9, di)))
        out[f"2x{Lx}|seed={seed}"] = row
        print(f"2x{Lx} seed {seed}: strings {len(probs)} chi2 {stat:.0f} dof {dof} (z = {row['z']:+.2f}) quantile(1e-9) {row['quantile_1e9']:.0f}; "
              f"incoherent chi2 {si:.0f} dof {di} quantile {row['quantile_incoherent']:.0f} ratio {si / row['quantile_incoherent']:.2f}", flush=True)
json.dump(out, open(HERE / "proto_m5_chi2.json", "w"), indent=1)
