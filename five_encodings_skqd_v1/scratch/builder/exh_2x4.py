import sys, time; sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc.decoder_stats import single_flip
for name in ("spinnet", "lsh"):
    for twoB in (0, 2):
        t = time.time(); s = single_flip(name, 4, twoB)
        print(name, f"B={twoB//2}", "strings", s["strings_tested"], "flips", s["flips"], "detected", s["detected"], "fraction", repr(s["detected_fraction"]), s["detected_by"], f"a={s['random_acceptance']:.4e}", f"{time.time()-t:.1f}s")
