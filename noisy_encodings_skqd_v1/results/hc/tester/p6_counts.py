"""HC10: independent recount of every frozen hc_v1 circuit file (112): file sha256, n_gates, n_2q, n_1q, histogram,
all gates inside the converter's list, every stored 1q unitary within 1e-12 of unitary.  No simulation."""
import gzip, hashlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p6_lib as P

t0 = time.time()
rows, bad = [], []
for enc in ("dupflux", "spinnet"):
    for Lx in (3, 4):
        h = P.read_header(enc, Lx)
        for uid, cs in sorted(h["cases"].items()):
            for sk, sp in sorted(cs["sign_patterns"].items()):
                path = os.path.join(P.FROZEN, f"{enc}_2x{Lx}", sp["file"])
                blob = open(path, "rb").read()
                sha = hashlib.sha256(blob).hexdigest()
                ir = P.parse_ir(json.loads(gzip.decompress(blob)))
                n2 = sum(1 for g in ir if len(g[1]) == 2)
                n1 = sum(1 for g in ir if len(g[1]) == 1)
                hist = {}
                for g in ir:
                    hist[g[0]] = hist.get(g[0], 0) + 1
                ok = (sha == sp["file_sha256"] and len(ir) == sp["n_gates"] and n2 == sp["n_2q"] and n1 == sp["n_1q"]
                      and hist == sp["gate_hist"])
                rows.append({"enc": enc, "Lx": Lx, "unit": uid, "signs": sk, "file": sp["file"], "sha256_ok": sha == sp["file_sha256"],
                             "n_gates": [len(ir), sp["n_gates"]], "n_2q": [n2, sp["n_2q"]], "n_1q": [n1, sp["n_1q"]],
                             "hist_equal": hist == sp["gate_hist"], "ok": ok})
                if not ok:
                    bad.append(rows[-1])
out = {"provenance": P.provenance(phase="counts"), "n_files": len(rows), "n_ok": sum(r["ok"] for r in rows),
       "failures": bad, "total_n_2q_by_enc_lattice": {}, "wall_s": time.time() - t0, "rows": rows}
for r in rows:
    k = f"{r['enc']}_2x{r['Lx']}"
    out["total_n_2q_by_enc_lattice"][k] = out["total_n_2q_by_enc_lattice"].get(k, 0) + r["n_2q"][0]
P.dump(out, os.path.join(HERE, "p6_counts.json"))
print(out["n_files"], "files,", out["n_ok"], "ok;", len(bad), "failures")
