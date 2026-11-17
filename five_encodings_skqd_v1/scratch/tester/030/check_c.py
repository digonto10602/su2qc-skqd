from common import *
res = {"threshold": 1e-9, "cases": []}
bad = 0
for name in ("twelve","spinnet","lsh"):
    psi = state(2, 0, 1)
    for d in (+0.5e-9, +0.9e-9, +0.99e-9, +1.01e-9, +1.1e-9, +2e-9, -0.5e-9, -0.9e-9, -0.99e-9, -1.01e-9, -1.1e-9, -2e-9, 1e-3):
        x = psi*np.sqrt(1+d); tot = float(np.sum(np.abs(x)**2))
        try:
            skqd_run.sample(name, 2, x, 20, np.random.default_rng(0)); raised = False
        except ValueError: raised = True
        expect = abs(tot-1) > 1e-9
        ok = raised == expect; bad += (not ok)
        res["cases"].append(dict(codec=name, delta=d, actual_sum_minus_1=tot-1, raised=raised, expected_raise=expect, ok=ok))
        if not ok: print("MISMATCH", name, d, tot-1, raised)
    # other malformed
    for lab, x in (("inf", np.where(np.arange(psi.size)==0, np.inf, psi)), ("nan", np.where(np.arange(psi.size)==0, np.nan, psi)), ("zero", 0*psi), ("short", psi[:-1]), ("2D", psi[None,:])):
        try: skqd_run.sample(name, 2, x, 5, np.random.default_rng(0)); r=False
        except ValueError: r=True
        bad += (not r); res["cases"].append(dict(codec=name, delta=lab, raised=r, expected_raise=True, ok=r))
res["mismatches"] = bad
print("mismatches", bad, "of", len(res["cases"]))
json.dump(res, open("check_c.json","w"), indent=1)
