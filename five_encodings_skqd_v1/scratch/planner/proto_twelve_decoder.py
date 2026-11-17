"""Prototype (research 001 section a): decoder strength of the 12-qubit ladder encoding.
Support strings of a sector = computational strings with non-zero overlap with a physical state of the sector.
random acceptance = #support strings / 2^N;  single-flip detection = fraction of (support string, qubit) pairs whose
flipped string is rejected (reasons: code = invalid link code 001/010/011, sector, gauss = zero overlap with every physical state)."""
import sys, json, time, itertools
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
from twelve_proto_lib import Twelve
from skqd.vertex import vertex_tensors

res = {}
for Lx in (2, 3):
    M = model(Lx); T = Twelve(M); lat = M.lat; ends = lat.ends(); t0 = time.time()
    classes = sorted({(j2, n) for (j2, n, io) in M.basis.labels})
    for twoB in (0, 2):
        strings = []
        for (j2, n) in classes:
            if sum(n[s] - lat.n_vac(s) for s in range(lat.n_sites)) != twoB: continue
            base = sum(1 << T.qj(l) for l in range(lat.n_links) if j2[l])
            per = []
            for s in range(lat.n_sites):
                flux = tuple(j2[l] for l, _ in ends[s])
                sig = tuple((f / 2, role) for f, (_, role) in zip(flux, ends[s]))
                keys = set()
                for io in range(len(vertex_tensors(sig, n[s], False))):
                    keys.update(T.vertex_vector(s, (flux, n[s], io))[0].tolist())
                per.append(sorted(keys))
            for combo in itertools.product(*per):
                k = base
                for c in combo: k |= c
                strings.append(k)
        assert len(set(strings)) == len(strings)
        det = 0; tot = 0; by = {}; multi = 0
        for k in strings:
            idx, _ = T.decode(k, twoB); assert idx is not None
            multi += len(idx) > 1
            for q in range(T.n_qubits):
                r, why = T.decode(k ^ (1 << q), twoB); tot += 1
                if r is None: det += 1; by[why] = by.get(why, 0) + 1
        row = dict(n_qubits=T.n_qubits, dim=int(len(M.basis.sector(twoB))), support_strings=len(strings),
                   random_acceptance=len(strings) / 2 ** T.n_qubits, single_flip_detected=det / tot, by=by,
                   strings_with_more_than_one_label=multi)
        print(f"2x{Lx} B={twoB//2}:", row, f"({time.time()-t0:.0f}s)", flush=True)
        res[f"2x{Lx}_B{twoB//2}"] = row
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
