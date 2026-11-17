import sys, time, pathlib
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "src"))
import numpy as np, fenc
from fenc import ks
from fenc.codecs import get_codec
Lx = int(sys.argv[1]); codec = get_codec("twelve", Lx); M = ks.model(Lx)
idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
t0 = time.time(); n = 0; mx = 0
qs = list(range(codec.mode0, codec.mode0 + 6)) + [0, 1, 2]
pats = set()
for i, k in enumerate(idx):
    keys, _ = codec.encode(k); n += len(keys); mx = max(mx, len(keys))
    p = np.zeros(len(keys), dtype=np.int64)
    for j, q in enumerate(qs):
        p |= ((keys >> q) & 1) << j
    pats.update(np.unique(p).tolist())
    if i == 2000: print("2000 labels", round(time.time() - t0, 1), "s", flush=True)
print(Lx, len(idx), "labels", n, "keys total, max", mx, "per label;", round(time.time() - t0, 1), "s; patterns", len(pats))
