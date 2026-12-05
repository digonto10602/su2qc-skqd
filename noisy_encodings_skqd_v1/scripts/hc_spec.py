"""Workstream HC, step HC3: the task specifications compress_h/specs/<task>.md, rendered from code (plan section 3,
"Tasks (one specification each, rendered from code, no number typed)"; Amendment A1.5 additions).

  python scripts/hc_spec.py [--task T ...]      render (all four tasks by default)
  python scripts/hc_spec.py --check             re-render in memory and compare byte for byte with the files (exit 1
                                                on any difference) -- the HC3 done-check "byte-identical on re-render"

Every number in a spec comes from the evaluator's constants (src/hc_evaluate.py, src/hc_units.py, src/hc_context.py)
or from the seed evaluation of the task (results/hc/selftest/seed_<task>_full.json: cost key, -ln P0 and the X1
error of the round-0 circuit per case).  Nothing is typed here.  The render contains no time stamp, so a re-render
of unchanged inputs is byte-identical; the inputs' sha256 are listed at the end.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))

import hc_common as C                                             # noqa: E402
import hc_context as HCX                                          # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

SPECS = pathlib.Path(C.COMPRESS) / "specs"
SEED_PART = pathlib.Path(C.RESULTS) / "selftest" / "seed_{task}_full.json"
INPUT_FILES = ("src/hc_evaluate.py", "src/hc_units.py", "src/hc_context.py", "scripts/hc_spec.py")


def _fmt(x, nd=4):
    return "--" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def render(task) -> str:
    enc, klass = U.TASKS[task]
    seg_seed = "000-h3-terms.py" if klass == "operator" else "000-h3-start.py"
    L = []
    L.append(f"# Task `{task}` -- specification (rendered by `python scripts/hc_spec.py --task {task}`; do not edit)")
    L.append("")
    what = ("operator-exact segments: a contiguous run of the cyclic HPD or HD factor sequence, at most two layers; the "
            "circuit must equal the ansatz unitary of the run on EVERY valid state of both sectors (B=0, B=1), for all "
            "angles, up to one global phase, and return every ancilla to |0>"
            if klass == "operator" else
            "start-exact segments: the start state (B=0 vacuum; B=1 fixed-symmetry start cos(a) u1 + sin(a) u, every "
            "sign pattern, free angle a) followed by the first n factors of layer 1; the circuit applied to |0...0> "
            "must equal the ansatz state for all angles, all sign patterns and all a, up to one global phase")
    L.append(f"Encoding: `{enc}`.  Class: {what}.")
    L.append("")
    L.append("## Contract (plan section 3)")
    L.append("")
    L.append(f"- One file `compress_h/programs/{task}/<family>/NNN-<slug>.py`; docstring with exactly one `SUMMARY:` "
             "line, one `WHY:` line (the correctness argument in one sentence) and at most 3 `DISCOVERY:` lines; "
             "literal constants `FAMILY`, `PARENT` (None, \"best\" or an archive entry id), `KIND` (\"segment\" or "
             "\"pass\"), `SEGMENTS` (list of segment aliases), `RULES` (ids of `compress_h/lean_rules.json`); "
             "`def build(ctx)` (segment) or `def rewrite(ir, ctx)` (pass).")
    L.append(f"- Imports only from: {', '.join(f'`{m}`' for m in sorted(E.IMPORT_WHITELIST))}.  Names not allowed: "
             f"{', '.join(f'`{m}`' for m in sorted(E.FORBIDDEN_NAMES))}; no dunder attributes.")
    L.append(f"- Gate list: `(name, qubits, parameter)` triples.  Two-qubit gates {', '.join(f'`{g}`' for g in E.TWO_Q)}"
             f"; one-qubit gates {', '.join(f'`{g}`' for g in E.ONE_Q)} (`unitary` = a constant 2x2 matrix); "
             f"`gphase`.  Rotation parameters and their periods: "
             + ", ".join(f"`{g}` {E.PARAM_GATES[g] / 3.141592653589793:g} pi" for g in sorted(E.PARAM_GATES)) + ".")
    L.append(f"- Wires: at most the H3 register of the case: "
             + ", ".join(f"{e} 2x{lx}: {w}" for (e, lx), w in sorted(U.WIRE_LIMIT.items()) if e == enc) + ".")
    L.append("- Forbidden: reading exact amplitudes, energies or the H2 angles; measuring; approximations; reordering "
             "terms that do not commute.  **A gate list that depends on the value of an angle is rejected (`skeleton`)**"
             ": the gate list must be the same at every angle set, 0 and the tiny sets included (Amendment A1.1).")
    L.append("")
    L.append("## What `ctx` carries (src/hc_context.py)")
    L.append("")
    doc = HCX.__doc__.split("Fields and methods:", 1)[1].split("Not offered", 1)[0]
    for line in doc.strip("\n").splitlines():
        L.append("    " + line.rstrip())
    L.append("")
    L.append(f"- `ctx.term_ir(name, theta)` is the circuit under test: for {', '.join(HCX.CONTINUED_ENCODINGS)} the "
             f"**affine continuation** of the H3 term circuit (one gate list for every angle, parameters a_j + b_j "
             f"theta fitted at {HCX.CONT_REF}, {HCX.CONT_CLOSE}, {HCX.CONT_FAR} and verified at "
             f"{', '.join(str(x) for x in HCX.CONT_VERIFY)} to {HCX.CONT_TOL:g} modulo the period); for the other "
             "encodings the raw builder output bit for bit.  `ctx.term_ir_raw` is the raw builder output, for "
             "diagnostics only: a program built on it, or on a direct call of `fenc.terms.build_term` at the actual "
             "angle, is rejected with reason `skeleton`.")
    L.append("- `ctx.affine_continuation(fn)`: give it `fn(angles {label: angle}) -> gate list` (your own numerical "
             "synthesis); it evaluates fn at reference points, fits affine parameters, verifies them at further "
             "points and returns the gate list at the case's angles (a failed verification is a `build_error`).  A "
             "family that synthesises numerically has no other way to pass X2 / X3.")
    L.append("")
    L.append("## Validity (src/hc_evaluate.py; plan section 2 and Amendment A1)")
    L.append("")
    L.append(f"- Reasons, in this order per case: {', '.join(f'`{r}`' for r in E.CASE_REASON_ORDER)} "
             f"(program level also {', '.join(f'`{r}`' for r in E.REASONS if r not in E.CASE_REASON_ORDER)}).")
    L.append(f"- X1 exactness: error <= {E.TOL_X1:g} (distance after ONE global phase per case and angle set, common "
             "to all checked states of both sectors, + norm outside the valid states + certified pruning bound + "
             f"rounding bound).  Checked states: all valid states at 2x3; at 2x4 {U.N_STATES_2X4} seeded valid states "
             f"per sector and {U.N_SUPER_2X4} seeded superpositions per sector.  Angle sets: "
             f"{U.N_RANDOM_SETS['full']} seeded random sets (trial: {U.N_RANDOM_SETS['trial']}), and in full mode the "
             f"tiny set s_{U.X1_SMALL_SCALE}.")
    L.append(f"- X2 skeleton: identical gate list at every built set (zero policy `{E.ZERO_POLICY}`: the X1 sets and "
             f"the sets x, y, z, 0, x+y, x+y-z, s_k and s_k+x-z for k = {', '.join(str(k) for k in U.CONT_SCALES)}).")
    L.append(f"- X3 affine-angle rule: p(x+y) + p(0) - p(x) - p(y), p(x) + p(y) - p(z) - p(x+y-z) and p(s_k) + p(x) - "
             f"p(z) - p(s_k+x-z) vanish modulo the period to {E.TOL_X3:g}; every `unitary` constant.")
    if klass == "start":
        L.append(f"- X4 coverage: every slot (reachable state before a factor) reaches >= {E.COVER_MIN:g} in at least "
                 f"one (angle set, sign pattern), and per sign pattern every slot is covered or a structural zero "
                 f"(<= {E.ZERO_MAX:g} in every set, at least {E.ZERO_MIN_SETS} sets); sets are added up to "
                 f"{U.MAX_SETS}.")
    L.append("- X5: weight outside the valid states, reported.  Guard: -ln P0 on "
             + " and ".join(f"`{d}`" for d in E.DEVICES) + " must not rise when n_2q falls (acceptance rule A5).")
    L.append("- Cost key per case (lexicographic): (n_2q, two-qubit depth, n_1q), worst sign pattern, at angle set 0.")
    L.append("")
    L.append("## How a proposal is evaluated (Amendment A1.3)")
    L.append("")
    L.append("- Proposer calls run `--trial` (X1 at 2x3) and `--counts` (builds and build-only checks at both "
             "lattices, no simulation) only; no full mode inside a proposer call.")
    L.append(f"- After the round, `scripts/hc_round.py` runs the count gate (X1 in full mode only where your key is "
             f"strictly smaller than the current best of the case), full mode on the light cases, and the heavy "
             f"queue (one X1 angle set above {E.HEAVY_S:g} core-seconds: the 2x4 segments of one layer or more), "
             "which is verified at the end of the round; an entry is tentative until then.")
    L.append("")
    L.append("## Cases and the round-0 circuit (seed)")
    L.append("")
    sp = pathlib.Path(str(SEED_PART).format(task=task))
    if sp.exists():
        d = json.loads(sp.read_text())
        seg = d["programs"]["segment"]
        L.append(f"From `{C.rel(sp)}` (seed `{seg['program']}`, sha256 `{seg['sha256'][:16]}`): cost key, largest X1 "
                 f"error over the sets.")
        L.append("")
        L.append("| case | n_2q | 2q depth | n_1q | largest X1 error |")
        L.append("| --- | --- | --- | --- | --- |")
        for c in seg["cases"]:
            k = c["cost_key"] or [None, None, None]
            L.append(f"| `{c['key']}` | {k[0]} | {k[1]} | {k[2]} | "
                     f"{'--' if c['X1_max_error'] is None else format(c['X1_max_error'], '.2e')} |")
        if "pass" in d["programs"]:
            ps = d["programs"]["pass"]
            L.append("")
            L.append(f"After the seed pass `{ps['program']}` (adopted finishing pass of round 0):")
            L.append("")
            L.append("| case | n_2q | 2q depth | n_1q |")
            L.append("| --- | --- | --- | --- |")
            for c in ps["cases"]:
                k = c["cost_key"] or [None, None, None]
                L.append(f"| `{c['key']}` | {k[0]} | {k[1]} | {k[2]} |")
    else:
        L.append(f"(not rendered: `{C.rel(sp)}` does not exist yet; run the self-test seed evaluation first)")
    L.append("")
    L.append("## Commands")
    L.append("")
    L.append("```")
    L.append("cd noisy_encodings_skqd_v1")
    L.append(f"OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c <core> "
             f"python scripts/hc_run_candidate.py compress_h/programs/{task}/<family>/NNN-<slug>.py --task {task} "
             "--trial")
    L.append(f"... --task {task} --counts")
    L.append("```")
    L.append("")
    L.append(f"The seed is `compress_h/programs/{task}/seed/{seg_seed}`.  Exit code 0 iff the program is valid.")
    L.append("")
    L.append("Inputs of this render (sha256): " + ", ".join(
        f"`{f}` {C.sha256_file(os.path.join(STUDY, f))[:12]}" for f in INPUT_FILES)
        + (f", `{C.rel(sp)}` {C.sha256_file(sp)[:12]}" if sp.exists() else "") + ".")
    L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--task", nargs="*", default=sorted(U.TASKS))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    bad = []
    for t in a.task:
        txt = render(t)
        p = SPECS / f"{t}.md"
        if a.check:
            same = p.exists() and p.read_text() == txt
            print(f"{t}: {'identical' if same else 'DIFFERS'}")
            if not same:
                bad.append(t)
        else:
            SPECS.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
            print(f"wrote {C.rel(p)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
