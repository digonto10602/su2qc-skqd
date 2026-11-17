"""Auditor 002: exhaustive single-flip detection of the unit codecs at 2x4 (all codewords x all qubits) vs the
2000-string sample of results/decoder, with a string-level bootstrap standard error of the sample (seed 20261116)."""
import json, pathlib, sys
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc.decoder_stats import single_flip, _strings_sampled, _reason_counts
from fenc.codecs import get_codec
out = {}
for name in ("spinnet", "lsh"):
    c = get_codec(name, 4)
    for twoB in (0, 2):
        ex = single_flip(name, 4, twoB)
        smp = json.load(open(STUDY / "results" / "decoder" / f"{name}_2x4.json"))["sectors"][f"B={twoB//2}"]
        strings = _strings_sampled(c, twoB, 2000, 20261116)
        bits = np.int64(1) << np.arange(c.n_qubits, dtype=np.int64)
        per = np.array([c.n_qubits - int(np.count_nonzero(c.accepts(s ^ bits, twoB))) for s in strings]) / c.n_qubits
        rng = np.random.default_rng(1)
        boot = [per[rng.integers(0, len(per), len(per))].mean() for _ in range(2000)]
        out[f"{name}_B{twoB//2}"] = {"exhaustive": ex["detected_fraction"], "exhaustive_flips": ex["flips"],
                                     "sample": smp["detected_fraction"], "sample_recomputed": float(per.mean()),
                                     "bootstrap_se": float(np.std(boot)),
                                     "z": (smp["detected_fraction"] - ex["detected_fraction"]) / float(np.std(boot)) if np.std(boot) > 0 else 0.0}
        print(name, twoB, out[f"{name}_B{twoB//2}"], flush=True)
json.dump(out, open(STUDY / "scratch" / "auditor" / "a002_unit_2x4_exhaustive.json", "w"), indent=1)
