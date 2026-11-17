import numpy as np, json
from fenc import ks, terms
from fenc.codecs import get_codec
from fenc.terms.twelve_hop_structured import _local_problem
codes, T = _local_problem()
codes = set(int(s) for s in codes)
print("n valid local codes", len(codes))
out = {}
for Lx in (2, 3, 4):
    M = ks.model(Lx); codec = get_codec("twelve", Lx); lay = codec.layout()
    allpat = 0; shown = set(); bad = 0
    for l in range(M.lat.n_links):
        x, y, _ = codec.lat.links[l]
        wires = lay["sites"][x]["modes"] + lay["sites"][y]["modes"] + [lay["links"][l][k] for k in ("qmp", "qm", "qj")]
        pats = set()
        for t in (0, 2):
            for k in M.basis.sector(t):
                for s in np.asarray(codec.encode(int(k))[0], dtype=np.int64):
                    pats.add(sum(((int(s) >> int(q)) & 1) << i for i, q in enumerate(wires)))
        extra = pats - codes
        shown |= pats
        bad += len(extra)
    out[Lx] = dict(n_links=M.lat.n_links, patterns_shown_union=len(shown), outside_codes=bad)
    print("2x%d" % Lx, out[Lx], flush=True)
json.dump(out, open("own_twelve_codes.json", "w"))
