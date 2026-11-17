"""CLI of the proposer's inner loop (plan 003 section 4.3, plan 004 section 4):

  python -m fenc.compress.run_candidate <program.py> --task <id> [--trial | --full] [--json out.json]

Evaluates the program with `fenc.compress.evaluate.evaluate_program` (default mode: trial; the program is built in a worker subprocess with
a wall limit `evaluate.BUILD_TIMEOUT_S`, verdict `timeout` beyond it; a SystemExit / exception of the program is a `build_error`) and prints the verdict, the cost key and one line per
case.  Exit code 0 iff the program is valid; 1 if it is not; 2 (message on stderr) for an unknown task id, a missing program file or conflicting
options.  Run it from the study folder with PYTHONPATH=src, one BLAS thread."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys


def _parser():
    ap = argparse.ArgumentParser(prog="python -m fenc.compress.run_candidate", description=__doc__.split("\n")[0])
    ap.add_argument("program", type=pathlib.Path, help="program file compress/programs/<task>/<family>/NNN-slug.py")
    ap.add_argument("--task", required=True, help="task id (fenc.compress.tasks.TASKS)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--trial", action="store_true", help="mode trial: first two angles, a subset of the cases, no lattice run (default)")
    g.add_argument("--full", action="store_true", help="mode full: all cases, three angles, the lattice terms on the pattern-complete cover")
    ap.add_argument("--json", type=pathlib.Path, default=None, help="also write the evaluation dict to this file")
    return ap


def main(argv=None) -> int:
    from . import evaluate, tasks

    args = _parser().parse_args(argv)
    mode = "full" if args.full else "trial"
    if args.task not in tasks.TASKS:
        print(f"error: unknown task id {args.task!r}; known: {', '.join(tasks.TASKS)}", file=sys.stderr)
        return 2
    if not args.program.is_file():
        print(f"error: program file {args.program} does not exist", file=sys.stderr)
        return 2
    r = evaluate.evaluate_program(args.program, args.task, mode)
    if args.json is not None:
        args.json.write_text(json.dumps(r, indent=1, default=str) + "\n")
    print(f"task {r['task']}  mode {r['mode']}  program {args.program.name}  sha256 {r['program_sha256'][:12]}")
    print(f"valid {r['valid']}  reason {r['reason']}" + (f"  error {r['error']:.3e}" if r["error"] is not None else "") +
          (f"  -- {r['message']}" if r["message"] else ""))
    if r["key"] is not None:
        print("key (cx, t_eps, depth, qubits) = " + str(tuple(r["key"])))
    for c in r["cases"]:
        f = lambda k, w: f"{'-' if c[k] is None else c[k]:>{w}}"          # the cost fields are None for a case with a non-finite circuit
        print(f"  {c['key']:14s} error {c['error']:.2e}  cx {f('cx', 5)}  t_eps {f('t_eps', 7)}  depth {f('depth', 5)}  qubits {c['qubits']}")
    for row in r["lattice"]:
        print(f"  lattice {row['case']:12s} {row['encoding']} 2x{row['Lx']} {row['term']:5s} cols {row['n_columns']:5d} "
              f"(label {row['n_label_cover']:5d}) error {row['error']:.2e}")
    print(f"wall {r['wall_s']:.1f} s")
    return 0 if r["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
