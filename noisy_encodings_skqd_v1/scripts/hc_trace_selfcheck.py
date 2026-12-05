"""Workstream HC, step HC3 done-check of the trace checker (plan section 7 row HC3): src/hc_trace.py accepts a replay
of the finishing pass pp2 on one 2x3 layer and rejects a planted illegal swap.

  python scripts/hc_trace_selfcheck.py [--encoding dupflux] [--variant HPD] [--seed S]

The layer: the H3 duplicated-flux term circuits of one 2x3 layer (hc_units.layer_seq) at seeded angles uniform in
[-pi, pi], concatenated without finishing (the parent); the candidate is the H3 builder's own finishing pass
(h_circuits builder.finish = c2x4.family.finish, peephole 'pp2') of that parent.  hc_trace.record_pp2 writes the
steps; hc_trace.check replays them.  Planted faults: (a) a swap of two adjacent gates that commute by no rule
(the first such pair of two CX gates with a control-target conflict, else the first such pair), put in front of the
recorded steps; (b) the correct steps against a candidate in which two such gates are exchanged.
Writes results/hc/trace/selfcheck.json and the recorded trace results/hc/trace/pp2_<enc>_2x3_<variant>.trace.json.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_common as C                                             # noqa: E402
import hc_trace as T                                              # noqa: E402
import hc_units as U                                              # noqa: E402

OUT = pathlib.Path(C.RESULTS) / "trace"
SEED = 20261203


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--encoding", default="dupflux")
    ap.add_argument("--variant", default="HPD")
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args(argv)
    import h_circuits as HC
    t0 = time.time()
    b = HC.get_builder(a.encoding, 3)
    seq = list(U.layer_seq(3, a.variant))
    th = np.random.default_rng(a.seed).uniform(-np.pi, np.pi, len(seq))
    parent = []
    for nm, t in zip(seq, th):
        parent += b.term_ir(nm, float(t))
    candidate = b.finish(parent)
    replay, steps = T.record_pp2(parent)
    recorder_equals_pp2 = T.check(replay, candidate, [])["accepted"]
    good = T.check(parent, candidate, steps)
    P = T._norm(parent)
    bad_pairs = [i for i in range(len(P) - 1) if T.commute_rule(P[i], P[i + 1]) is None]
    k = next((i for i in bad_pairs if P[i][0] == P[i + 1][0] == "cx"), bad_pairs[0] if bad_pairs else None)
    if k is None:
        raise RuntimeError("no adjacent pair without a commutation rule in the parent; no swap can be planted")
    bad_a = T.check(parent, candidate, [{"op": "swap", "i": k}] + steps)
    Cn = T._norm(candidate)
    bad_c = [i for i in range(len(Cn) - 1) if T.commute_rule(Cn[i], Cn[i + 1]) is None]
    m = next((i for i in bad_c if Cn[i][0] == Cn[i + 1][0] == "cx"), bad_c[0] if bad_c else None)
    if m is None:
        raise RuntimeError("no adjacent pair without a commutation rule in the candidate")
    swapped = list(Cn)
    swapped[m], swapped[m + 1] = swapped[m + 1], swapped[m]
    bad_b = T.check(parent, swapped, steps)
    ok = bool(recorder_equals_pp2 and good["accepted"] and not bad_a["accepted"] and not bad_b["accepted"])
    tr = OUT / f"pp2_{a.encoding}_2x3_{a.variant}.trace.json"
    C.dump({"parent": f"H3 {a.encoding} 2x3 {a.variant} layer, unfinished, seed {a.seed}",
            "candidate": "builder.finish(parent) (pp2)", "steps": steps, "provenance": C.provenance(seed=a.seed)}, tr)
    out = {"encoding": a.encoding, "lattice": "2x3", "variant": a.variant, "layer": seq, "seed": a.seed,
           "angles": [float(x) for x in th], "parent_n_gates": len(parent), "parent_n_2q": HC.n2q(parent),
           "candidate_n_gates": len(candidate), "candidate_n_2q": HC.n2q(candidate),
           "recorder_equals_pp2": recorder_equals_pp2, "replay": good, "trace_file": C.rel(tr),
           "planted_swap_in_steps": {"i": k, "gates": [list(P[k][:2]), list(P[k + 1][:2])], "result": bad_a},
           "planted_swap_in_candidate": {"i": m, "gates": [list(Cn[m][:2]), list(Cn[m + 1][:2])], "result": bad_b},
           "status": "PASS" if ok else "FAIL", "wall_s": time.time() - t0, "provenance": C.provenance(seed=a.seed)}
    p = OUT / "selfcheck.json"
    C.dump(out, p)
    print(f"replay accepted {good['accepted']} ({good['n_steps']} steps, rules {good['rules_used']}); recorder = pp2 "
          f"{recorder_equals_pp2}; planted swap rejected {not bad_a['accepted']} ({bad_a['reason'][:100]}), "
          f"swapped candidate rejected {not bad_b['accepted']} ({bad_b['reason'][:100]})")
    print(f"trace self-check: {out['status']} -> {C.rel(p)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
