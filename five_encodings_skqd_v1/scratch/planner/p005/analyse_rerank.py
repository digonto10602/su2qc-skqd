"""Planner prototype analysis (plan 005): multi-angle key, ranking, dominance, baseline record from rr/*.json."""
import glob, json, sys, collections
agg_of = {"twelve-hop": max, "spinnet-hop": sum, "lsh-transcoder": sum, "lsh-diag": sum}
out = {}
for task in ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag"):
    agg = agg_of[task]
    ents = {}
    for f in sorted(glob.glob(f"rr/{task}_*.json")):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        by = collections.OrderedDict()
        for r in d["rows"]:
            by.setdefault(r["case"], []).append(r)
        n = {len(v) for v in by.values()}
        assert len(n) == 1
        n = n.pop()
        slots = [agg(v[i]["T"] for v in by.values()) for i in range(n)]
        cxvar = sum(len({r["cx"] for r in v}) > 1 for v in by.values())
        depvar = sum(len({r["depth"] for r in v}) > 1 for v in by.values())
        qvar = sum(len({r["qubits"] for r in v}) > 1 for v in by.values())
        cx = agg(v[0]["cx"] for v in by.values())
        tsum = agg(sum(r["T"] for r in v) for v in by.values())
        depth = max(r["depth"] for r in d["rows"]); q = max(r["qubits"] for r in d["rows"])
        t037 = agg(v[0]["T"] for v in by.values())
        ents[d["entry"]] = dict(key=d["key"], cx=cx, tsum=tsum, n=n, mean=tsum / n, tmin=min(slots), tmax=max(slots), depth=depth, q=q, slots=slots, t037=t037,
                                d037=max(v[0]["depth"] for v in by.values()), q037=max(v[0]["qubits"] for v in by.values()),
                                cxvar=cxvar, depvar=depvar, qvar=qvar, bcalls=sum(1 for r in d["rows"] if r["baseline_calls"]),
                                bsame=sum(1 for r in d["rows"] if r["same_as_baseline"]), builds=len(d["rows"]), wall=d["wall_s"],
                                percase_cx=[v[0]["cx"] for v in by.values()])
    if not ents:
        continue
    single = sorted(ents, key=lambda i: (ents[i]["key"], i))
    multi = sorted(ents, key=lambda i: ([ents[i]["cx"], ents[i]["tsum"], ents[i]["depth"], ents[i]["q"]], i))
    print(f"\n=== {task}: {len(ents)} entries; best single {single[0]}  best multi {multi[0]}")
    print("entry          key(0.37)                  repro  cx   T_sum   n  T_mean    T_min  T_max  spread%  depth(max) depvar qvar cxvar  r_single r_multi  base(calls/same/builds) wall")
    for i in multi:
        e = ents[i]
        repro = [e["cx"], e["t037"], e["d037"], e["q037"]] == e["key"]
        print(f"{i:14s} {str(e['key']):26s} {str(repro):5s} {e['cx']:5d} {e['tsum']:8d} {e['n']:2d} {e['mean']:9.1f} {e['tmin']:6d} {e['tmax']:6d} {100*(e['tmax']-e['tmin'])/e['mean']:6.2f}  {e['depth']:5d} {e['depvar']:5d} {e['qvar']:4d} {e['cxvar']:4d}  {single.index(i)+1:5d} {multi.index(i)+1:6d}   {e['bcalls']}/{e['bsame']}/{e['builds']}  {e['wall']}")
    a = single[0]
    dom = [i for i in ents if i != a and ents[i]["cx"] <= ents[a]["cx"] and ents[i]["depth"] <= ents[a]["depth"] and ents[i]["q"] <= ents[a]["q"]
           and all(x <= y for x, y in zip(ents[i]["slots"], ents[a]["slots"]))
           and (ents[i]["cx"] < ents[a]["cx"] or ents[i]["depth"] < ents[a]["depth"] or ents[i]["q"] < ents[a]["q"] or any(x < y for x, y in zip(ents[i]["slots"], ents[a]["slots"])))]
    print("adopted (= best single)", a, "rank multi", multi.index(a) + 1, "dominated by", dom)
    for i in multi[:4]:
        if i == a:
            continue
        diff = [x - y for x, y in zip(ents[i]["slots"], ents[a]["slots"])]
        print(f"   {i} minus adopted, per point: lower at {sum(d < 0 for d in diff)}, equal at {sum(d == 0 for d in diff)}, higher at {sum(d > 0 for d in diff)}; "
              f"range {min(diff)}..{max(diff)}; sum {sum(diff)}; same per-case CX: {ents[i]['percase_cx'] == ents[a]['percase_cx']}")
    out[task] = {i: {k: v for k, v in e.items()} for i, e in ents.items()}
json.dump(out, open("rerank_summary.json", "w"), indent=1)
