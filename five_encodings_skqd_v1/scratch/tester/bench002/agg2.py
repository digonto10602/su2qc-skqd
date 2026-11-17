import json, glob, numpy as np, collections
D="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench002/raw2/"
med=lambda x: float(np.median(x))
out={}
for enc in ("twelve","spinnet","lsh"):
  for L in (2,3,4):
    R=[json.load(open(f)) for f in sorted(glob.glob(D+f"main_{enc}_{L}_*.json"))]
    assert len(R)==3
    g=lambda f:[f(r) for r in R]
    o={"n_qubits":R[0]["n_qubits"],"dim":R[0]["dim"],
     "t_model_s":g(lambda r:r["t_model_s"]),"t_codec_s":g(lambda r:r["t_codec_after_model_s"]),
     "encode_n":R[0]["encode"]["n_labels"],"encode_t_s":g(lambda r:r["encode"]["t_s"]),"encode_us":g(lambda r:r["encode"]["us_per_label"]),"encode_keys":R[0]["encode"]["n_keys_total"],
     "dec_valid_us":g(lambda r:r["decode_valid"]["us_per_string"]),"dec_valid_acc":R[0]["decode_valid"]["accepted"],"dec_valid_n":R[0]["decode_valid"]["n"],
     "dec_rand_us":g(lambda r:r["decode_random"]["us_per_string"]),
     "acc_cold":g(lambda r:r["accepts_2e20"]["t_cold_s"]),"acc_warm":g(lambda r:r["accepts_2e20"]["t_warm_median_s"]),"acc_kps":g(lambda r:r["accepts_2e20"]["keys_per_s_warm"]),
     "acc_n":R[0]["accepts_2e20"]["n_accepted"],"acc_n_all":[r["accepts_2e20"]["n_accepted"] for r in R],
     "sc":{k:[R[0]["support_count"][k]["value"],g(lambda r:r["support_count"][k]["t_cold_s"]),g(lambda r:r["support_count"][k]["t_warm_s"])] for k in ("2B=0","2B=2")},
     "rss":g(lambda r:r["rss_peak_MiB"]),"rss_codec":g(lambda r:r["rss_after_codec_MiB"])}
    out[f"{enc}_{L}"]=o
    print(f"{enc:8s} 2x{L} nq={o['n_qubits']:2d} dim={o['dim']:5d} model {med(o['t_model_s']):.3f}s codec {med(o['t_codec_s']):.4f}s rssCodec {med(o['rss_codec']):.0f} | enc {o['encode_n']} lab {med(o['encode_t_s']):.4f}s ({med(o['encode_us']):.1f}us, {o['encode_keys']} keys) | dec valid {med(o['dec_valid_us']):.1f}us rand {med(o['dec_rand_us']):.1f}us | acc cold {med(o['acc_cold']):.3f} warm {med(o['acc_warm']):.3f}s {med(o['acc_kps'])/1e6:.2f}Mk/s n_acc {o['acc_n_all']} | RSS {med(o['rss']):.0f} MiB")
    for k,v in o["sc"].items(): print(f"      support_count {k}: {v[0]}  cold {med(v[1]):.4f}s warm {med(v[2]):.6f}s")
for L in (2,3,4):
    R=[json.load(open(f)) for f in sorted(glob.glob(D+f"big24_twelve_{L}_*.json"))]
    t=[r["accepts_2e24"]["t_s"] for r in R]; out[f"big24_{L}"]={"t":t,"n_acc":[r["accepts_2e24"]["n_accepted"] for r in R],"rss":[r["rss_peak_MiB"] for r in R],"rss_before":[r["rss_before_accepts_MiB"] for r in R],"nq":R[0]["n_qubits"]}
    print(f"big24 twelve 2x{L} nq={R[0]['n_qubits']} t {t} med {med(t):.2f}s {2**24/med(t)/1e6:.2f}Mk/s n_acc {out[f'big24_{L}']['n_acc']} RSS before {med(out[f'big24_{L}']['rss_before']):.0f} peak {out[f'big24_{L}']['rss']} MiB")
out["env"]={k:R[0][k] for k in ("python","numpy","scipy","seed")}
json.dump(out,open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench_m2_002_micro_set2.json","w"),indent=1)
