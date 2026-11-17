import sys, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms"); counts = C.fenc("counts")
want = {"twelve": {2: (2486, 2303), 3: (4428, 4062), 4: (6370, 5821)}, "spinnet": {2: (298, 275), 3: (1756, 1710), 4: (4370, 4301)}, "lsh": {2: (370, 347), 3: (1918, 1872), 4: (4622, 4553)}}
wantT = {"twelve": {2: (9340, 9332), 3: (16096, 16056), 4: (23464, 23410)}, "spinnet": {2: (7074, 7598), 3: (55408, 56496), 4: (158182, 159838)}, "lsh": {2: (7138, 7662), 3: (55548, 56636), 4: (158398, 160054)}}
per_plaq = {"twelve": 183, "spinnet": 23, "lsh": 23}
rows = []; ok = True
for enc in ("twelve", "spinnet", "lsh"):
    for Lx in (2, 3, 4):
        M = C.skqd_model(Lx); dt = float(C.exact_reference(Lx, 4.0, 0).dt); npl = len(M.lat.plaquettes)
        r = dict(enc=enc, Lx=Lx, n_plaq=npl)
        for var in ("general", "compressed"):
            st = terms.build_step(enc, Lx, dt, 4.0, 0.75, variant=var)
            r[var + "_cx"] = sum(counts.logical(t.circuit)["cx"] for t in st)
            r[var + "_T"] = sum(counts.t_count(t.circuit, 1e-6) for t in st)
            r[var + "_nterms"] = len(st)
            r[var + "_variants_meta"] = sorted({str(t.meta.get("variant")) for t in st})
        # saving vs per-plaquette saving: measured plaquette terms individually
        pcx = {}
        for var in ("general", "compressed"):
            pcx[var] = sum(counts.logical(terms.build_term(enc, Lx, "plaq", p, dt, 4.0, 0.75, variant=var).circuit)["cx"] for p in range(npl))
        r["plaq_term_cx_sum"] = pcx
        r["saving"] = r["general_cx"] - r["compressed_cx"]; r["saving_expected"] = per_plaq[enc] * npl
        r["plaq_saving_sum"] = pcx["general"] - pcx["compressed"]
        r["table_ok"] = (r["general_cx"], r["compressed_cx"]) == want[enc][Lx]
        r["T_ok"] = (r["general_T"], r["compressed_T"]) == wantT[enc][Lx]
        r["saving_ok"] = r["saving"] == r["saving_expected"] == r["plaq_saving_sum"]
        ok &= r["table_ok"] and r["T_ok"] and r["saving_ok"]
        rows.append(r); print(json.dumps(r))
print("ALL OK", ok)
json.dump(dict(theta="dt(B=0), g2=4, m=0.75", rows=rows), open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026/counts.json", "w"), indent=1)
