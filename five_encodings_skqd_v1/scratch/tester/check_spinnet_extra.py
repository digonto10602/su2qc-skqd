import sys, time, json
import numpy as np
S = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
sys.path.insert(0, S + "/src")
from fenc.codecs import get_codec
from fenc import ks
from skqd.codec import Reject as PR
from skqd.codec_dedup import DedupCodec
c = get_codec("spinnet", 4); ref = DedupCodec(ks.model(4).basis)
allk = np.arange(1 << 18, dtype=np.int64)
res = {}
for tgt in (None, 0, 2):
    acc = c.accepts(allk, tgt)
    pk = np.zeros(len(allk), bool); rs = {}
    for key in range(1 << 18):
        bits = tuple((key >> q) & 1 for q in range(18))
        try:
            ref.decode(bits, tgt); pk[key] = True
        except PR as e:
            pass
    # decode reasons for a seeded 20000 subset
    rng = np.random.default_rng(20261116); sub = rng.integers(0, 1 << 18, 20000)
    from fenc.codecs import Reject
    bad = 0
    for key in sub:
        bits = tuple((int(key) >> q) & 1 for q in range(18))
        try: ref.decode(bits, tgt); pr = None
        except PR as e: pr = str(e)
        try: c.decode(int(key), tgt); mr = None
        except Reject as e: mr = str(e)
        bad += pr != mr
    res[str(tgt)] = {"exhaustive_2^18_mismatch": int((acc != pk).sum()), "n_acc": int(pk.sum()), "reason_mismatch_20000": int(bad)}
t = time.time(); big = np.random.default_rng(1).integers(0, 1 << 24, 1 << 24, dtype=np.int64)
a = c.accepts(big, 0); res["2^24_time_s"] = time.time() - t; res["2^24_accepted"] = int(a.sum())
print(json.dumps(res, indent=1)); json.dump(res, open(S + "/scratch/tester/check_spinnet_extra.json", "w"), indent=1)
