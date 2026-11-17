"""Renders compress/specs/<id>.md from the task object (plan 003 section 4.3, step 7.2):

  python -m fenc.compress.spec --task T [--out DIR] [--check]

Nothing is typed by hand: every number in the file -- angles, tolerances, wire counts, local problem sizes, gate costs, the baseline key of every
case -- is read from the task object, the vendored Builder and the production circuits (`ctx.baseline()`); the prose has no numbers of its own.
The file carries no date and no machine name, so rendering twice gives identical bytes (`--check` re-renders and compares with the committed file;
exit 0 iff identical)."""
from __future__ import annotations

import argparse
import pathlib
import sys

from .. import counts, paths
from . import evaluate as E
from . import tasks as T

PROSE = {
    "twelve-hop": ("the hopping core of the 12-qubit encoding: exp(-i theta K) on the local wires of one link, for the three values of eta",
                   "The Jordan-Wigner CZ layers over the sites strictly between the link ends are added OUTSIDE your program by the evaluator "
                   "(C . core . C); the program never sees the mode qubits of those sites.  Anything is allowed on local bit strings that are not "
                   "valid codes (they cannot occur in a physical state)."),
    "spinnet-hop": ("the hopping term of one link of the spin-network encoding: exp(-i theta h_l) on the support of the link, for every link of the "
                    "ladders", "One program builds every link (the case key names lattice and link); the cost key is summed over the cases.  Anything is "
                    "allowed on bit patterns that are not code words."),
    "lsh-transcoder": ("the site maps of the loop-string-hadron transcoder: a reversible circuit that sends every site-valid local code to the 'flux "
                       "form' (phase-free up to one global phase per case)",
                       "Two cases: the corner site map and the interior site map.  The lattice transcoder is assembled by the evaluator from your two "
                       "circuits (every site map, then one CX per link copy) and checked on every code word of both sectors; every LSH hopping and "
                       "plaquette term is rebuilt with it and checked too.  The task has no angle: the evaluator still builds each case at every angle of the "
                       "mode, the builds are identical duplicates, and the skeleton check is trivially satisfied."),
    "lsh-diag": ("the diagonal term of the loop-string-hadron encoding as a stand-alone circuit on the whole register: exp(-i theta (m M + g^2/2 E)) "
                 "on every code word of the sectors 2B = 0 and 2", "One case per lattice.  The three 'angles' are triples (theta, g^2, m); ctx.g2 and "
                 "ctx.m give the triple of the current build, and the circuit must be exact for each of them with the same entangling skeleton."),
}
CTX_FIELDS = {
    "twelve-hop": ["`ctx.eta` (complex: the hopping phase of the link)", "`ctx.wires` (dict: local wire of each of the 7 data qubits)",
                   "`ctx.states` (int64: the valid local codes; integer = bit w is wire w) and `ctx.h` (complex matrix: the exact generator, "
                   "target exp(-i theta h) on `ctx.states`)"],
    "spinnet-hop": ["`ctx.Lx`, `ctx.link`, `ctx.support` (the register qubits of the link; local wire i = support[i])",
                    "`ctx.roles` (dict: link wire, direction, the vertex and link wires of both ends, the link wires of the sites in between)",
                    "`ctx.states` (int64: the local code patterns; integer = bit w is wire w) and `ctx.h` (complex matrix: the exact generator)"],
    "lsh-transcoder": ["`ctx.kind` (`corner` or `interior`)", "`ctx.codes` (list of (site-valid code, flux-form code); integer = bit w is wire w)",
                       "`ctx.states` (the inputs), `ctx.outputs` (their flux-form codes), `ctx.amps` (all 1: target |input> -> amps |output>)"],
    "lsh-diag": ["`ctx.Lx`, `ctx.g2`, `ctx.m`, `ctx.layout` (the register layout of the LSH codec)",
                 "`ctx.states` (the code words of both sectors), `ctx.outputs` (equal to the inputs), `ctx.amps` (the diagonal exp(-i theta H_bb))"],
}


def _row(cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def _baseline_row(case, theta):
    qc = case.context(theta).baseline()
    lg = counts.logical(qc)
    return dict(cx=lg["cx"], t_eps=counts.t_count(qc, T.EPS_T), depth=lg["depth"], qubits=qc.num_qubits), qc


def render(task_id: str) -> str:
    """The text of the spec of `task_id`."""
    from su2plaq.compress import builder as B
    from su2plaq.compress.evaluate import ALLOWED_IMPORTS, ALLOWED_PROJECT_IMPORTS

    task = T.get(task_id)
    theta0 = task.thetas[0]
    what, note = PROSE[task_id]
    out = [f"# Task `{task_id}` -- specification (rendered by `python -m fenc.compress.spec --task {task_id}`; do not edit)", ""]
    out += [f"Encoding: `{task.encoding}`.  A program builds {what}.", "", note, ""]

    out += ["## Contract", ""]
    out += ["- One file `compress/programs/%s/<family>/NNN-<slug>.py`: the module docstring starts with one `SUMMARY:` line and has at most %d "
            "`DISCOVERY:` lines; module constants `FAMILY` (equal to the folder name) and `PARENT` (the program it builds on, or `None`); "
            "`def build(ctx)` returning the Builder `ctx.new_builder()`." % (task_id, B.MAX_DISCOVERIES),
            "- Imports: only %s and %s; no `open`, `exec`, `eval`, `compile`, `__import__`.  Everything about the problem comes through `ctx`." %
            (", ".join(f"`{m}`" for m in sorted(ALLOWED_IMPORTS - {"__future__"})), ", ".join(f"`{m}`" for m in sorted(ALLOWED_PROJECT_IMPORTS))),
            "- Gates: `%s` (basic) and the macros `%s`; qubits are little-endian, data wires first (wires 0..n_data-1), clean ancillas by "
            "`alloc` / `free` after them, at most %d wires in all; `rz(t) = diag(e^{-it/2}, e^{it/2})`, `p(l) = diag(1, e^{il})`; "
            "`append_qiskit` accepts genuine Qiskit gates of this set.  Gates outside it, in any way, are a `gate_set` failure." %
            (" ".join(sorted(B.BASIS)), " ".join(sorted(B.MACROS)), task.max_wires),
            "- Cost of a macro after the level-0 lowering (CX, fixed T, rotations): " + "; ".join(
                f"`{k}` {v[0]}, {v[1]}, {v[2]}" for k, v in sorted(B.MACRO_COST.items())) + ".", ""]

    out += ["## What `ctx` carries", ""]
    out += ["- `ctx.theta`, `ctx.n_data`, `ctx.task`, `ctx.case`; `ctx.new_builder()` (a Builder with `ctx.n_data` fixed qubits); "
            "`ctx.baseline(theta=None)` (the production circuit of the case, lowered to cx h s sdg t tdg x z rz; data wires first)."]
    out += [f"- {f}" for f in CTX_FIELDS[task_id]]
    if task_id == "twelve-hop":
        out += ["- Wires: " + ", ".join(f"`{k}` = {v}" for k, v in T.TWELVE_WIRES.items()) + "."]
    out += [""]

    out += ["## Validity", ""]
    out += [f"A program is valid iff, for every case of the mode and every angle of the mode, its circuit equals the target on the case's basis states "
            f"up to ONE global phase, with error (distance + exact dirty-ancilla norm + pruning bound) at most {task.tol:g}; the entangling skeleton "
            f"(the sequence of multi-qubit gates with their qubits) is the same at every angle (one-qubit gates may differ); the data wires are exactly "
            f"`ctx.n_data`; at most {task.max_wires} wires in all; every ancilla returns to |0>; every error is finite.  The basis states are pattern "
            f"complete: they include every bit pattern a physical state of the sectors 2B = 0, 2 can show on your wires, so a circuit that is wrong on "
            f"one such pattern is invalid already in trial mode.  Angles: " + ", ".join(f"{t:g}" for t in task.thetas) +
            f" (trial mode: the first {E.TRIAL_ANGLES}).", ""]
    if task_id == "lsh-diag":
        out += ["Coupling and mass per angle: " + "; ".join(f"theta = {t:g}: g^2 = {T.DIAG_POINTS[t][0]:g}, m = {T.DIAG_POINTS[t][1]:g}"
                                                             for t in task.thetas) + ".", ""]
    out += [f"Mode `trial` (seconds): the first {E.TRIAL_ANGLES} angles, the cases listed under trial below, no lattice run.  Mode `full`: every case, all angles, "
            "and the lattice run: the circuit is embedded in the lattice term it stands for and checked on the pattern-complete cover of both sectors "
            "(`fenc.verify.pattern_cover`, never on the label cover) at the first angle.  The verdict is necessary, not sufficient: an adopted circuit "
            "must pass the locked lattice tests of the study.", ""]

    out += ["## Cases and the cost of the production circuit (the seed)", ""]
    out += [f"Cost key (lexicographic): (CX, T(eps = {task.eps:g}), depth, wires) of the level-0 lowering at theta = {theta0:g}; "
            f"aggregate over the cases: `{task.aggregate}` of CX and T, maximum of depth and wires.", ""]
    cases = {c.key: c for c in task.cases("full")}
    trial = [c.key for c in task.cases("trial")]
    out += [_row(["case", "trial", "data wires", "local basis states", "lattice terms (Lx, index)", "CX", "T(eps)", "depth", "wires"]),
            _row(["---"] * 9)]
    rows = []
    for key, c in cases.items():
        cost, _qc = _baseline_row(c, theta0)
        rows.append(cost)
        n = len(c.context(theta0).states)
        out.append(_row([f"`{key}`", "yes" if key in trial else "no", c.n_data, n, ", ".join(f"({a}, {b})" for a, b in c.lattice) or "-",
                         cost["cx"], cost["t_eps"], cost["depth"], cost["qubits"]]))
    agg = (lambda k: sum(r[k] for r in rows)) if task.aggregate == "sum" else (lambda k: max(r[k] for r in rows))
    out += ["", f"Baseline key over the full-mode cases: ({agg('cx')}, {agg('t_eps')}, {max(r['depth'] for r in rows)}, "
                f"{max(r['qubits'] for r in rows)}).", ""]
    if task.task_level_lattice:
        out += ["Lattices of the lattice run (`full` mode): " + ", ".join(f"2x{L}" for L in T.transcoder_lattices("full")) +
                "; the terms `evaluate.embedded_terms(..., \"trial\")` builds for an independent re-check: " +
                ", ".join(f"2x{L}" for L in T.transcoder_lattices("trial")) + ".", ""]

    out += ["## Commands", "",
            "```",
            "cd <study folder>   # five_encodings_skqd_v1",
            f"env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 "
            f"PYTHONPATH=src python -m fenc.compress.run_candidate compress/programs/{task_id}/<family>/NNN-<slug>.py --task {task_id} --trial",
            "```", "",
            "Exit code 0 iff the program is valid; the output names the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, "
            "`inexact`), the error, the key and one line per case.  The seed program is "
            f"`compress/programs/{task_id}/seed/000-general.py` (`ctx.baseline()` re-emitted through the Builder).", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m fenc.compress.spec", description=__doc__.split("\n")[0])
    ap.add_argument("--task", required=True)
    ap.add_argument("--out", type=pathlib.Path, default=None, help="folder of the spec files (default: compress/specs of the study)")
    ap.add_argument("--check", action="store_true", help="re-render and compare with the file on disk; exit 0 iff identical")
    a = ap.parse_args(argv)
    if a.task not in T.TASKS:
        print(f"error: unknown task id {a.task!r}; known: {', '.join(T.TASKS)}", file=sys.stderr)
        return 2
    out = (paths.STUDY / "compress" / "specs") if a.out is None else a.out
    path = out / f"{a.task}.md"
    text = render(a.task)
    if a.check:
        same = path.is_file() and path.read_text() == text
        print(f"{path}: {'identical' if same else 'DIFFERS or missing'}")
        return 0 if same else 1
    out.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
