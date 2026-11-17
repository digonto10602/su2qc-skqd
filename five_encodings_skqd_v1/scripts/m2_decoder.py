#!/usr/bin/env python
"""Steps 2.5 and 5.1: decoder strength of the three codecs.

  results/decoder/<enc>_2x<L>.json           (9 files)  flips decoded WITH the target sector (METHODS section 10, M2)
  results/decoder/<enc>_2x<L>_nosector.json  (9 files)  flips decoded WITHOUT the sector (target_twoB=None, plan 003 step 5.1);
                                                         each row also carries "with_sector": the numbers of the first file

Single-flip detection: exhaustive for every (encoding, lattice) except `twelve` at 2x4 (2.7e6 and 1.8e6 support strings), which is
a seeded sample of 2000 strings per sector with string-level standard errors (METHODS section 10, audit 002 N2).
Every number is computed here from the codecs; nothing is typed in.

Run (study folder):
  python scripts/m2_decoder.py                            both statistics, all 18 files into results/decoder
  python scripts/m2_decoder.py --statistic nosector       only the 9 *_nosector.json files (the existing 9 are not rewritten)
  python scripts/m2_decoder.py --out DIR --only twelve,4  restrict to (encoding, L) pairs (repeatable); write into DIR
"""
from __future__ import annotations

import argparse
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
STATISTICS = ("both", "known", "nosector")
_WITH = ("detected", "detected_fraction", "detected_by", "random_acceptance", "n_strings")


def _parse_only(items):
    if not items:
        return None
    pairs = set()
    for it in items:
        for part in it.replace(";", " ").split():
            enc, _, L = part.partition(",")
            if enc not in ENCODINGS or not L.isdigit() or int(L) not in LATTICES:
                raise SystemExit(f"--only expects enc,L with enc in {ENCODINGS} and L in {LATTICES}; got {part!r}")
            pairs.add((enc, int(L)))
    return pairs


def _line(tag, name, Lx, twoB, r):
    print(f"{name} 2x{Lx} 2B={twoB} [{tag}]: n_qubits {r['n_qubits']} strings {r['strings_tested']} flips {r['flips']} "
          f"detected {r['detected']} ({r['detected_fraction']:.6f}) a={r['random_acceptance']:.3e} "
          f"by {r['detected_by']}  [{r['wall_s']} s]", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--statistic", choices=STATISTICS, default="both",
                    help="known: the 9 files with the sector; nosector: the 9 *_nosector.json files; both (default): all 18")
    ap.add_argument("--out", default=None, help="output directory (default: results/decoder of the study)")
    ap.add_argument("--only", action="append", default=None, metavar="ENC,L", help="restrict to this (encoding, L); repeatable")
    args = ap.parse_args([] if argv is None else argv)
    out_dir = pathlib.Path(args.out) if args.out else OUT
    only = _parse_only(args.only)
    want_known = args.statistic in ("both", "known")
    want_nosec = args.statistic in ("both", "nosector")
    pairs = [(n, L) for n in ENCODINGS for L in LATTICES if only is None or (n, L) in only]

    # provenance is captured ONCE, before any output exists, and reused for all files (git dirty flags = state at start)
    cmd = "python scripts/m2_decoder.py" + ("" if argv is None else "".join(" " + a for a in argv))
    prov0 = provenance(command=cmd,
                       parameters={"encodings": list(ENCODINGS), "lattices": list(LATTICES), "sectors_twoB": list(SECTORS),
                                   "sample_at_2x4_twelve_only": SAMPLE_AT_2x4, "statistic": args.statistic,
                                   "pairs": [f"{n},{L}" for n, L in pairs]},
                       seeds=[SEED], files=[pathlib.Path(__file__)])
    out_dir.mkdir(parents=True, exist_ok=True)
    rc = 1 if prov0["provenance_errors"] else 0
    for name, Lx in pairs:
        sample = SAMPLE_AT_2x4 if (name == "twelve" and Lx == 4) else None
        mode = "exhaustive" if sample is None else "sampled"
        t0 = time.time()
        rows_known, rows_nosec = {}, {}
        for twoB in SECTORS:
            tc = time.time()
            r = single_flip(name, Lx, twoB, sample=sample, seed=SEED)          # the committed (sector_known=True) statistic
            r["wall_s"] = round(time.time() - tc, 3)
            rows_known[f"B={twoB // 2}"] = r
            _line("sector", name, Lx, twoB, r)
            if want_nosec:
                tn = time.time()
                rn = single_flip(name, Lx, twoB, sample=sample, seed=SEED, sector_known=False)
                rn["wall_s"] = round(time.time() - tn, 3)
                rn["with_sector"] = {k: r[k] for k in _WITH}
                rows_nosec[f"B={twoB // 2}"] = rn
                _line("no sector", name, Lx, twoB, rn)
        for tag, rows, want in (("", rows_known, want_known), ("_nosector", rows_nosec, want_nosec)):
            if not want:
                continue
            prov = derive(prov0, parameters={"encoding": name, "Lx": Lx, "sectors_twoB": list(SECTORS), "mode": mode,
                                             "sample_per_sector": sample, "sector_known": tag == ""})
            doc = {"provenance": prov, "encoding": name, "lattice": f"2x{Lx}", "mode": mode,
                   "sector_known": tag == "", "sectors": rows,
                   "status": "FAIL" if prov["provenance_errors"] else "DONE", "wall_s_total": round(time.time() - t0, 2)}
            with open(out_dir / f"{name}_2x{Lx}{tag}.json", "w") as fh:
                json.dump(doc, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
