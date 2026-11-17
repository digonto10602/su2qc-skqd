"""Briefs for the proposer (plan 003 sections 4.3, 5 rows 7.3-7.4; plan 004 sections 8.1, 8.2):

  python -m fenc.compress.brief --task T --ideation                     -> compress/briefs/<T>/ideation.md
  python -m fenc.compress.brief --task T --round N --family F           -> compress/briefs/<T>/r<NN>-<F>.md
  (both: --root DIR for another study folder, --out DIR for the folder of the brief)

Every brief starts with the section "This study's contract", which OVERRIDES the su2qc-encoding instructions of the proposer agent definition
(`su2plaq.compress.run_candidate --encoding`, `build(spec)`, `compress/specs/<enc>.md`, the oracle, Lean): the command line, the program interface, the
three folders the proposer may write (absolute paths), the folders it must never touch, and the validity statement.  The rest is data from the archive:
the task spec, the seed and its evaluation, the parent (the family's best valid program, or the seed), 2-3 other entries with their keys, the last 5
attempts of the family and every DISCOVERY line so far.  Nothing is typed by hand: numbers come from the archive entries and the spec."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

from .. import paths
from . import archive as A
from . import tasks as T

STUDY_ENV = ("env PATH=$HOME/miniforge3/envs/coding/bin:$PATH OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 "
             "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src")
NEVER = ("src/", "tests/", "prompts/", "reports/", "results/", "docs/", "notes/", "vendor/", "compress/archive/", "compress/specs/",
         "compress/briefs/", "the other tasks' programs", "git (no add, commit, checkout, stash)")
FORBIDDEN_NAMES = ("su2plaq.compress.run_candidate", "--encoding", "build(spec)", "compress/specs/<enc>.md", "the oracle", "Lean")


def next_number(task_id: str, family: str, root=None) -> str:
    """The next free NNN of programs/<task>/<family>/ (also counting archived entries): three digits."""
    root = A._root(root)
    used = [int(m.group(1)) for p in (A.programs_dir(task_id, root) / family).glob("*.py") if (m := A.ENTRY_RE.match(p.name))]
    used += [int(e["id"].rsplit("-", 1)[1]) for e in A.entries(task_id, root) if e["family"] == family]
    return f"{max(used, default=-1) + 1:03d}"


def _entry_path(root, task_id, e):
    return A.archive_dir(task_id, root) / "entries" / f"{e['id']}.json"


def _key(e):
    return "-" if e["key"] is None else "(" + ", ".join(str(x) for x in e["key"]) + ")"


def _err(e):
    return "non-finite" if not e.get("error_finite") else f"{e['error']:.2e}"


def contract_section(task_id: str, family, root=None) -> list:
    """The section "This study's contract" (plan 004 section 8.2)."""
    root = A._root(root)
    fam = family or "<family>"
    nnn = next_number(task_id, family, root) if family else "NNN"
    prog = root / "compress" / "programs" / task_id / fam / f"{nnn}-<slug>.py"
    folders = [root / "compress" / "programs" / task_id / fam, root / "compress" / "ideation", root / "scratch" / "proposer"]
    out = ["## This study's contract (overrides the instructions of your agent definition)", "",
           "This study is `five_encodings_skqd_v1` and has NO su2plaq oracle, NO Lean files and NO `spec`-based programs.  Where your agent definition "
           "names " + ", ".join(f"`{n}`" for n in FORBIDDEN_NAMES) + ", use the following instead.", "",
           f"- **Task**: `{task_id}`.  Specification: `{root}/compress/specs/{task_id}.md` -- read it first (gate set with costs, `ctx` fields, validity, the "
           f"cost key).  The problem is given to your program only through `ctx`.",
           f"- **Program path** (write exactly one file): `{prog}`; NNN is the next free number{'' if family else ' of your family folder'}; never overwrite an "
           f"existing program (evaluated programs are immutable).  `FAMILY` in the file equals the folder name `{fam}`.",
           "- **Program interface**: a module docstring `SUMMARY: <one line>` (+ at most three `DISCOVERY: <line>`), `FAMILY = \"...\"`, "
           "`PARENT = \"<NNN of the program you build on>\"` or `None`, and `def build(ctx)` returning the Builder `ctx.new_builder()` "
           "(`su2plaq.compress.builder.Builder`; gates and `alloc` / `free` as in the spec).  Allowed imports are listed in the spec.",
           f"- **Run it** (from `{root}`; one thread; seconds per run): `{STUDY_ENV} python -m fenc.compress.run_candidate <program.py> --task {task_id} --trial`.  "
           "Exit code 0 iff valid; read the reason (`contract`, `build_error`, `timeout`, `gate_set`, `wires`, `skeleton`, `inexact`) and the per-case "
           "errors; fix and repeat.  The coordinator runs the full mode and archives; do not run `--full` unless the brief says so.",
           "- **Validity in one sentence**: exact (up to one global phase, error at most the tolerance of the spec) on every local basis state -- and they "
           "include every bit pattern a physical state can show on your wires --, at every angle, with the same entangling skeleton and clean ancillas.",
           "- **You may write only**: " + "; ".join(f"`{f}/`" for f in folders) + ".",
           "- **You never write to or edit**: " + ", ".join(f"`{n}`" for n in NEVER) + ", the run-time files of the evaluator, any hook or setting.  If "
           "something outside your folders seems to need a change, say so in your return message instead.",
           f"- **Orientation**: if `{paths.REPO}/graphify-out/graph.json` exists, orient with `graphify query \"<question>\"` / `graphify explain \"<symbol>\"` "
           "before reading source files; read raw files only where needed.  Do not read `src/` or `tests/` (the evaluator is ground truth and the spec "
           "is the interface); read only the files this brief links.",
           "- **Return** (short): the program path, its `SUMMARY:` line, the last `run_candidate` output (valid or not, reason, error, key), which "
           "archive entry you built on and why, what you tried that failed (one line each), your `DISCOVERY:` lines.", ""]
    return out


def _entry_lines(ents, with_summary=True):
    return [f"- `{e['id']}` (family `{e['family']}`, parent `{e['parent']}`): valid {e['valid']}, reason `{e['reason']}`, error {_err(e)}, key {_key(e)}"
            + (f" -- {e['summary']}" if with_summary else "") for e in ents]


def render(task_id: str, round_=None, family=None, ideation=False, root=None) -> str:
    """The text of the brief (see the module docstring)."""
    root = A._root(root)
    task = T.get(task_id)
    ents = A.entries(task_id, root)
    seed = next((e for e in ents if e["family"] == "seed"), None)
    title = f"# Brief: `{task_id}` -- " + ("ideation" if ideation else f"round {round_}, family `{family}`")
    out = [title, "", f"Encoding `{task.encoding}`; cost key (CX, T(eps), depth, wires), CX first.  Task specification: "
           f"`{root}/compress/specs/{task_id}.md`.", ""]
    out += contract_section(task_id, None if ideation else family, root)
    out += ["## The seed", ""]
    if seed is None:
        out += ["No seed entry is archived yet."]
    else:
        out += [f"Program `{root / seed['program']}` (the production circuit, `ctx.baseline()` re-emitted); evaluation `{_entry_path(root, task_id, seed)}`.",
                *_entry_lines([seed], with_summary=False)]
    out += [""]
    if ideation:
        res = root / "reports" / "research" / "002-skqd-protocol-and-hopping-compression.md"
        out += ["## What to do (ideation mode)", "",
                f"From the specification alone, propose up to five distinct circuit architectures (families) that reduce the cost key; one implementable "
                f"datapath per family; merge families with the same main datapath.  Write them to `{root}/compress/ideation/{task_id}.md`: for each "
                f"family a name `F1`, `F2`, ..., the idea in a few sentences, why it should save CX (and what it costs in T gates).  No program in this mode.",
                "", f"Background (context only, not verified): `{res}` sections c.2 (the targets today) and c.4 (ideas to hand to the proposer).", ""]
    else:
        fam = [e for e in ents if e["family"] == family]
        parent = A.best(task_id, family, root) or A.best(task_id, "seed", root)
        others = sorted((e for e in ents if e["valid"] and e["family"] != family and e["family"] != "seed" and e["key"] is not None),
                        key=lambda e: (e["key"], e["id"]))[:3]
        last = sorted(fam, key=lambda e: e["id"])[-5:]
        out += ["## Parent program", ""]
        if parent is None:
            out += ["No valid parent exists yet (build from the seed program or from scratch)."]
        else:
            out += [f"Build on `{root / parent['program']}` ({'the best valid program of the family' if parent['family'] == family else 'the seed'}); "
                    f"its evaluation: `{_entry_path(root, task_id, parent)}`.", *_entry_lines([parent])]
        out += ["", "## Other archive entries (best valid keys of other families)", ""]
        out += _entry_lines(others) if others else ["None yet."]
        out += ["", f"## Last attempts of family `{family}`", ""]
        out += _entry_lines(last) if last else ["None yet."]
        disc = [(e["id"], d) for e in sorted(ents, key=lambda e: e["id"]) for d in e.get("discoveries", [])]
        out += ["", "## DISCOVERY lines so far", ""]
        out += [f"- `{i}`: {d}" for i, d in disc] if disc else ["None yet."]
        out += [""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m fenc.compress.brief", description=__doc__.split("\n")[0])
    ap.add_argument("--task", required=True)
    ap.add_argument("--ideation", action="store_true")
    ap.add_argument("--round", type=int)
    ap.add_argument("--family")
    ap.add_argument("--root", type=pathlib.Path, default=None)
    ap.add_argument("--out", type=pathlib.Path, default=None, help="folder of the brief (default: compress/briefs/<task> of the study)")
    a = ap.parse_args(argv)
    if a.task not in T.TASKS:
        print(f"error: unknown task id {a.task!r}; known: {', '.join(T.TASKS)}", file=sys.stderr)
        return 2
    if a.ideation == (a.round is not None or a.family is not None) or (not a.ideation and (a.round is None or a.family is None)):
        print("error: give either --ideation or both --round and --family", file=sys.stderr)
        return 2
    if a.family is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", a.family):
        print("error: --family must be letters, digits, - or _", file=sys.stderr)
        return 2
    root = A._root(a.root)
    out = (root / "compress" / "briefs" / a.task) if a.out is None else a.out
    out.mkdir(parents=True, exist_ok=True)
    path = out / ("ideation.md" if a.ideation else f"r{a.round:02d}-{a.family}.md")
    path.write_text(render(a.task, a.round, a.family, a.ideation, root))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
