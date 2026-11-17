from common import *
res = []
for name in ("twelve","spinnet","lsh"):
    for Lx in (2,3):
        codec = get_codec(name, Lx)
        for twoB, seed in ((0, 31), (2, 32), (None, 33)):
            psi = state(Lx, twoB, seed); sup_labels = set(np.nonzero(psi)[0].tolist())
            got = skqd_run.sample(name, Lx, psi, 300_000, np.random.default_rng(seed))
            keys = np.array(sorted(got), dtype=np.int64)
            # (1) key in exact support of the encoded state
            if codec.unit:
                allowed = {int(codec.encode(b)[0][0]) for b in sup_labels}
                outside = [k for k in got if k not in allowed]
            else:
                A = exact_sparse(codec, psi); outside = [k for k in got if abs(A.get(k,0))**2 <= 1e-14]
            # (2) codec.accepts (with sector when sector-state) and decode returns support labels
            acc = codec.accepts(keys, twoB)
            dec_out = 0; rej = 0
            for k in keys.tolist():
                try:
                    d = codec.decode(k, twoB)
                except Exception: rej += 1; continue
                if not (set(d.indices) & sup_labels): dec_out += 1
            # (3) key range
            rng_bad = int(np.sum((keys < 0) | (keys >= 2**codec.n_qubits)))
            r = dict(codec=name, Lx=Lx, twoB=twoB, shots=300000, distinct_strings=len(got), outside_exact_support=len(outside),
                     accepts_false=int((~acc).sum()), decode_rejects=rej, decode_without_support_label=dec_out, key_out_of_range=rng_bad,
                     total=sum(got.values()))
            res.append(r); print(r, flush=True)
json.dump(res, open("check_d.json","w"), indent=1)
