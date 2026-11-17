#!/usr/bin/env python
"""Step 2.5: decoder strength of the three codecs -> results/decoder/<enc>_2x<L>.json (9 files).

Single-flip detection: exhaustive for every (encoding, lattice) except `twelve` at 2x4 (2.7e6 and 1.8e6 support strings), which is
a seeded sample of 2000 strings per sector with string-level standard errors (METHODS section 10, audit 002 N2).
Every number is computed here from the codecs; nothing is typed in.   Run (study folder):  python scripts/m2_decoder.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))

import fenc  # noqa: E402,F401
from fenc.decoder_stats import single_flip  # noqa: E402
from fenc.params import ENCODINGS, LATTICES, SECTORS, SEED  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402

OUT = STUDY / "results" / "decoder"
SAMPLE_AT_2x4 = 2000


def main() -> int:
    # provenance is captured ONCE, before any output exists, and reused for all 9 files (git dirty flags = state at start)
    prov0 = provenance(command="python scripts/m2_decoder.py",
                       parameters={"encodings": list(ENCODINGS), "lattices": list(LATTICES), "sectors_twoB": list(SECTORS),
                                   "sample_at_2x4_twelve_only": SAMPLE_AT_2x4},
                       seeds=[SEED], files=[pathlib.Path(__file__)])
    OUT.mkdir(parents=True, exist_ok=True)
    rc = 1 if prov0["provenance_errors"] else 0
    for name in ENCODINGS:
        for Lx in LATTICES:
            sample = SAMPLE_AT_2x4 if (name == "twelve" and Lx == 4) else None
            t0 = time.time()
            rows = {}
            for twoB in SECTORS:
                tc = time.time()
                r = single_flip(name, Lx, twoB, sample=sample, seed=SEED)
                r["wall_s"] = round(time.time() - tc, 3)
                rows[f"B={twoB // 2}"] = r
                print(f"{name} 2x{Lx} 2B={twoB}: n_qubits {r['n_qubits']} strings {r['strings_tested']} flips {r['flips']} "
                      f"detected {r['detected']} ({r['detected_fraction']:.6f}) a={r['random_acceptance']:.3e} "
                      f"by {r['detected_by']}  [{r['wall_s']} s]", flush=True)
            prov = derive(prov0, parameters={"encoding": name, "Lx": Lx, "sectors_twoB": list(SECTORS),
                                             "mode": "exhaustive" if sample is None else "sampled",
                                             "sample_per_sector": sample})
            doc = {"provenance": prov, "encoding": name, "lattice": f"2x{Lx}", "mode": "exhaustive" if sample is None else "sampled",
                   "sectors": rows,
                   "status": "FAIL" if prov["provenance_errors"] else "DONE", "wall_s_total": round(time.time() - t0, 2)}
            with open(OUT / f"{name}_2x{Lx}.json", "w") as fh:
                json.dump(doc, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
