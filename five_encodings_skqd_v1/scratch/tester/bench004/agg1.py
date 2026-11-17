import json, glob, re, os, subprocess
B = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/bench004"
SP = "/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad"
COMM = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/results/skqd"
OUT = B + "/out_seq/skqd"
rows = []
for l in open(B + "/raw/seq_status.txt"):
    m = re.match(r"(\w+) (\d) (\d) \[peakrun\] exit (\d+) wall ([\d.]+)s peak_rss ([\d.]+) GiB", l)
    if not m: continue
    e, L, g, rc, w, rss = m.groups(); g = float(g)
    f = f"{OUT}/{e}_2x{L}_g{g:g}.json"; d = json.load(open(f)); c = json.load(open(f"{COMM}/{e}_2x{L}_g{g:g}.json"))
    recs = d["records"]; crecs = {(r["twoB"], r["shots"], r["seed"]): r for r in c["records"]}
    diff = 0; maxdiff_ER = 0.0
    for r in recs:
        o = crecs[(r["twoB"], r["shots"], r["seed"])]
        for k in r:
            if k in ("wall_s",): continue
            if r[k] != o[k]: diff += 1
    mx = max(recs, key=lambda r: r["wall_s"])
    rows.append(dict(enc=e, Lx=int(L), g2=g, rc=int(rc), wall_peakrun_s=float(w), peak_rss_GiB=float(rss), job_wall_s_total=d["wall_s_total"],
                     sum_record_wall_s=sum(r["wall_s"] for r in recs), n_records=len(recs), status=d["status"],
                     longest_record_s=mx["wall_s"], longest_record=(mx["twoB"], mx["shots"], mx["seed"], mx["size"], mx["route"]),
                     committed_job_wall_s_total=c["wall_s_total"], committed_sum_record_wall_s=sum(r["wall_s"] for r in c["records"]),
                     field_mismatches_vs_committed=diff, routes={k: sum(1 for r in recs if r["route"] == k) for k in {r["route"] for r in recs}}))
prod = {}
for l in open(SP + "/../scratchpad/m5prod_status.txt") if os.path.exists(SP + "/m5prod_status.txt") else []:
    pass
json.dump(rows, open(B + "/item1_sequential.json", "w"), indent=1)
tot = sum(r["wall_peakrun_s"] for r in rows)
print(f"{'job':18s} {'wall':>7s} {'rss':>5s} {'rec_sum':>8s} {'commit_rec_sum':>8s} longest")
for r in rows:
    print(f"{r['enc']:8s}2x{r['Lx']} g{r['g2']:g}  {r['wall_peakrun_s']:7.1f} {r['peak_rss_GiB']:5.2f} {r['sum_record_wall_s']:8.1f} {r['committed_sum_record_wall_s']:8.1f}  {r['longest_record_s']} {r['longest_record']} mism={r['field_mismatches_vs_committed']} {r['routes']}")
print("total peakrun wall", tot, "s =", tot / 60, "min; max job", max(r["wall_peakrun_s"] for r in rows), "mismatches", sum(r["field_mismatches_vs_committed"] for r in rows), "rc", [r["rc"] for r in rows if r["rc"]])
