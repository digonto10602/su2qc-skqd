"""Tester 050 check 5a: instrument the program's own hint / fallback path without editing it.
usage: python check5a.py <program> <out.json> [angles]. Per angle a FRESH module (cold caches). Wraps mod.choose and mod._fallback_descs
(module globals that build() calls), records per case: signature, whether HINTS has the signature, which hints were non-None under strict
exact verification, whether the fallback generator was entered, wall time of choose, and the CX of the final circuit."""
import sys, json, time, pathlib
import fenc
from su2plaq.compress.evaluate import load_program
from fenc import counts
from fenc.compress import tasks as T
prog = pathlib.Path(sys.argv[1]); out = sys.argv[2]
ANG = [float(a) for a in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.37, -0.91, 1.7, 0.123, -2.9]
task = T.get("spinnet-hop"); cases = task.cases("full")
rows = []
for th in ANG:
    mod = load_program(prog)
    st = dict(fb=0, tchoose=0.0)
    orig_fb = mod._fallback_descs; orig_choose = mod.choose
    def fb(case, _o=orig_fb):
        st["fb"] += 1
        return _o(case)
    def ch(case, budget=400, _o=orig_choose):
        t0 = time.time(); r = _o(case, budget); st["tchoose"] = time.time() - t0; return r
    mod._fallback_descs = fb; mod.choose = ch
    for c in cases:
        ctx = c.context(th)
        case = mod.Case(int(ctx.n_data), ctx.roles, [int(s) for s in ctx.states], ctx.h)
        sig = case.signature(); hl = mod.HINTS.get(sig, [])
        hres = []
        for desc, sup in hl:
            r = case.evaluate(desc, support_labels=sup, strict=sup is not None)
            hres.append(None if r is None else dict(cx_walk=r[0][0], nterms=r[0][1]))
        st["fb"] = 0; st["tchoose"] = 0.0
        t0 = time.time(); qc = mod.build(ctx).circuit(); tb = time.time() - t0
        lg = counts.logical(qc)
        row = dict(theta=th, case=c.key, sig=[list(x) if isinstance(x, tuple) else x for x in sig], n_hint_entries=len(hl),
                   hint_results=hres, n_hints_accepted=sum(x is not None for x in hres), n_hints_rejected=sum(x is None for x in hres),
                   fallback_entered=st["fb"] > 0, t_choose=st["tchoose"], t_build_total=tb, cx=lg["cx"], depth=lg["depth"], wires=qc.num_qubits)
        rows.append(row)
        print(f'th {th} {c.key} sig {sig} hints {len(hl)} acc {row["n_hints_accepted"]} rej {row["n_hints_rejected"]} fb {row["fallback_entered"]} '
              f't_choose {st["tchoose"]:.2f} t_build {tb:.2f} cx {lg["cx"]}', flush=True)
    json.dump(rows, open(out, "w"), indent=1)
print("total build time per angle:", {th: round(sum(r["t_build_total"] for r in rows if r["theta"] == th), 1) for th in ANG})
print("any fallback:", any(r["fallback_entered"] for r in rows), "| any rejected hint:", any(r["n_hints_rejected"] for r in rows),
      "| cases with no hints entry:", sorted({r["case"] for r in rows if r["n_hint_entries"] == 0}))
