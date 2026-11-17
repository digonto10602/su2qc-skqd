from common import *
out = {}
fails = 0
for name in ("spinnet","lsh"):
    for Lx in (2,3):
        codec = get_codec(name, Lx)
        n=0; ok=0
        for seed in range(100, 108):
            for twoB, shots in ((0,1),(0,1000),(2,50000),(None,7777)):
                psi = state(Lx, twoB, seed+Lx)
                g1 = np.random.default_rng([seed, shots, 3]); g2 = np.random.default_rng([seed, shots, 3])
                got = skqd_run.sample(name, Lx, psi, shots, g1)
                lab = sample_counts(psi, shots, g2)
                want = {int(codec.encode(k)[0][0]): v for k, v in lab.items()}
                same = (got == want) and (list(got.items()) == list(want.items()))
                # generator state after the call identical (no extra draws)
                same &= (g1.bit_generator.state == g2.bit_generator.state)
                n += 1; ok += bool(same)
        out[f"{name}-2x{Lx}"] = (ok, n); fails += n-ok
        print(name, Lx, ok, "/", n, flush=True)
json.dump({"identical_over_cases": out, "fails": fails, "seeds": list(range(100,108))}, open("check_a.json","w"), indent=1)
