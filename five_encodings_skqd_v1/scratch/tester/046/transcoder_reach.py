import numpy as np, json
import fenc
from fenc import ks
from fenc.codecs import get_codec
from fenc.terms import lsh
from fenc.compress import tasks as T
res = {}
valid = {k: set(int(c) for c, _ in lsh.site_map_targets(k)) for k in ("corner", "interior")}
res["n_valid_codes"] = {k: len(v) for k, v in valid.items()}
seen = {"corner": set(), "interior": set()}
outside = 0
for Lx in (2, 3, 4):
    M = ks.model(Lx); codec = get_codec("lsh", Lx)
    p = lsh._plan(Lx, None, True)
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    for k in idx:
        s_ = int(codec.encode(k)[0][0])
        for s, (kind, o) in p["site_kind"].items():
            nw = lsh.SITE_WIRES[kind]
            pat = (s_ >> o) & ((1 << nw) - 1)
            seen[kind].add(pat)
            if pat not in valid[kind]:
                outside += 1
res["patterns_shown"] = {k: len(v) for k, v in seen.items()}
res["pattern_occurrences_outside_valid_codes"] = outside
res["valid_codes_never_shown_in_sectors"] = {k: len(valid[k] - seen[k]) for k in valid}
print(res); json.dump(res, open("transcoder_reach.json", "w"))
