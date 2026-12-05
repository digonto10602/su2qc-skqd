"""Workstream HC, step HC1: CLI of the evaluator (plan section 3).

  python scripts/hc_run_candidate.py <program.py> --task T [--trial | --full | --counts] [--json out.json]
                                     [--fail-fast] [--parent-chain PROG ...] [--no-archive]
                                     [--jobs N --cores LIST] [--heavy run|defer] [--count-gate] [--no-cache]
  python scripts/hc_run_candidate.py --run-queue [--jobs N --cores LIST]

Evaluates the program with hc_evaluate.evaluate_program (default mode: trial = the 2x3 cases; full = 2x3 and 2x4) and
prints the verdict, then one line per case: reason, cost key (n_2q, two-qubit depth, n_1q), largest X1 error, X5, -ln P0
on both devices, wall time.  The parent circuit of every case (what ctx.parent_ir() returns and what a KIND "pass"
program rewrites) is resolved from the program's PARENT through the archive (hc_archive.chains_for); --parent-chain
gives it explicitly (program files folded in order) and --no-archive uses the H3 baseline.
--counts: builds and build-only checks (gate set, wires, X2, X3, cost keys, -ln P0) at both lattices, no simulation
(proposer calls use --trial and --counts only; Amendment A1.3 item 7).  --jobs N --cores LIST: N build workers and N X1
workers, one per listed core, one thread each (Amendment A1.3 item 1).  --heavy defer: heavy X1 units (one angle set
above 300 core-s) go to the heavy queue (results/hc/queue/pending/), run later with --run-queue.  --count-gate: X1 in
full mode only on the cases where the key is strictly smaller than the archive's best (A1.3 item 4).
Exit code 0 iff the program is valid; 1 if it is not; 2 for an unknown task or a missing file.
Run inside a capped scope with one BLAS thread per process (desktop rule), e.g.
  OMP_NUM_THREADS=1 systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue --
      taskset -c 10-12 python scripts/hc_run_candidate.py P --task T --full --jobs 3 --cores 10 11 12
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("program", nargs="?")
    ap.add_argument("--task")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--trial", action="store_true")
    g.add_argument("--full", action="store_true")
    g.add_argument("--counts", action="store_true")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cores", nargs="*", type=int, default=None)
    ap.add_argument("--heavy", choices=("run", "defer"), default="run")
    ap.add_argument("--count-gate", action="store_true")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--run-queue", action="store_true")
    ap.add_argument("--json", default=None)
    ap.add_argument("--fail-fast", action="store_true")
    ap.add_argument("--parent-chain", nargs="*", default=None)
    ap.add_argument("--no-archive", action="store_true")
    a = ap.parse_args(argv)
    if a.run_queue:
        done = E.run_queue(a.jobs, a.cores, log=print)
        for d in done:
            print(f"  {d['case']:40s} X1 {d['max_error']:.2e}  key {d['key'][:12]}")
        print(f"heavy queue: {len(done)} entries run")
        return 0
    if a.task not in U.TASKS:
        print(f"error: unknown task {a.task!r}; tasks: {', '.join(sorted(U.TASKS))}", file=sys.stderr)
        return 2
    if not os.path.isfile(a.program):
        print(f"error: program file {a.program} does not exist", file=sys.stderr)
        return 2
    mode = "full" if a.full else ("counts" if a.counts else "trial")
    chains = None
    if a.parent_chain:
        els = [E.chain_element(p) for p in a.parent_chain]
        head = E.scan_source(open(a.program).read())
        chains = {c.key: els for c in U.cases_for(a.task, "full" if mode == "counts" else mode, head["segments"])}
    elif not a.no_archive:
        import hc_archive as A
        chains = A.chains_for(a.task, a.program, "full" if mode == "counts" else mode)
    best = None
    if a.count_gate:
        import hc_archive as A
        best = {k: v[1] for k, v in A.best_per_case(a.task).items()}
    r = E.evaluate_program(a.program, a.task, mode, chains=chains, fail_fast=a.fail_fast, jobs=a.jobs, cores=a.cores,
                           heavy=a.heavy, best_keys=best, use_cache=not a.no_cache)
    r["provenance"] = C.provenance(mode=mode)
    if a.json:
        C.dump(r, a.json)
    print(f"task {r['task']}  mode {mode}  program {os.path.basename(a.program)}  sha256 {r['program_sha256'][:12]}")
    print(f"valid {r['valid']}  reason {r['reason']}" + (f"  -- {r['message'][:400]}" if r["message"] else ""))
    for c in r["cases"]:
        x1 = c["checks"].get("X1", {})
        p0 = next(iter(c.get("costs", {}).values()), {}).get("P0", {})
        print(f"  {c['key']:40s} {c['reason']:9s} key {c.get('cost_key')}  X1 {x1.get('max_error', float('nan')):.2e}"
              f"  X5 {c['checks'].get('X5', {}).get('max_outside_weight')}  -lnP0 "
              + " ".join(f"{v['minus_ln_P0']:.4f}" for v in p0.values()) + f"  {c['wall_s']:.1f} s")
    print(f"wall {r['wall_s']:.1f} s (build {r.get('build_wall_s', 0):.1f} s), {r.get('core_s', 0):.1f} core-s"
          + (f"; {len(r['x1_pending'])} heavy X1 units queued (tentative)" if r.get("x1_pending") else ""))
    return 0 if r["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
