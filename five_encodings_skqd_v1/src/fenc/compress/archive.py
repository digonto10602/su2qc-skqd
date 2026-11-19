"""Archive of evaluated programs (plan 003 sections 4.3, 5 rows 7.2-7.5; plan 004 section 4).

  python -m fenc.compress.archive --task T --add <program.py> --round N [--root DIR]
      full-mode evaluation of the program -> compress/archive/<T>/entries/r<NN>-<family>-<NNN>.json and index.json.  The entry is written whether
      the program is valid or not; a program file is archived once (an existing entry id or an already archived sha256 is refused), made
      read-only, and never edited again (a change needs a new NNN).
  python -m fenc.compress.archive --task T --check [--root DIR]
      integrity: every entry's program exists with the recorded sha256, index.json lists exactly the entries (exit 0 iff consistent).
  python -m fenc.compress.archive --task T --lock [--root DIR]
      plan 005 section 3.4: removes the write bits of every archived program (git stores only the executable bit, so a fresh clone has the
      programs writable; the guarantee is the sha256, the mode a local barrier against accidental edits).  Refuses (exit 2, nothing changed)
      unless `--check` would pass.  `--check` additionally prints the number of writable archived programs (the exit code is unchanged).
  python -m fenc.compress.archive --task T --close --reason a|b|c --runs N [--root DIR]
      step 7.5: writes compress/archive/<T>/loop.json {stop_reason, proposer_runs, rounds, families}.

Entry = the evaluation dict of `evaluate_program(program, T, "full")` plus: id, round, program (path relative to the study folder), program_sha256,
provenance (git commit, dirty flags, machine, command), `error_finite` and `nonfinite_fields` (STRICT JSON: a non-finite number is stored as null and
its json path listed -- never the literal NaN), `build_timeout_s` / `n_build_jobs` (the wall limit the evaluation ran under).  Programs must live
in compress/programs/<T>/<family>/NNN-slug.py with the folder name equal to the program's FAMILY."""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import stat
import sys

import numpy as np

from .. import paths
from . import tasks as T

ENTRY_RE = re.compile(r"^(\d{3,})-[A-Za-z0-9_.+-]+\.py$")
STOP_REASONS = {"a": "two consecutive rounds without improvement of the best key",
                "b": "round maximum reached", "c": "proposer-run maximum reached"}


class ArchiveError(Exception):
    """A refusal of the archive (bad location, duplicate entry, inconsistent index ...): exit code 2 of the CLI."""


# ------------------------------------------------------------------------------------------------ layout
def _root(root=None) -> pathlib.Path:
    return pathlib.Path(paths.STUDY if root is None else root)


def archive_dir(task_id: str, root=None) -> pathlib.Path:
    return _root(root) / "compress" / "archive" / task_id


def programs_dir(task_id: str, root=None) -> pathlib.Path:
    return _root(root) / "compress" / "programs" / task_id


def strictify(obj, _path="$", _bad=None):
    """(copy of `obj` with every non-finite float replaced by None and numpy scalars / tuples converted, list of the json paths replaced)."""
    bad = [] if _bad is None else _bad
    if isinstance(obj, dict):
        out = {str(k): strictify(v, f"{_path}.{k}", bad)[0] for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        out = [strictify(v, f"{_path}[{i}]", bad)[0] for i, v in enumerate(obj)]
    elif isinstance(obj, np.ndarray):
        out = strictify(obj.tolist(), _path, bad)[0]
    elif isinstance(obj, (np.floating, float)):
        out = float(obj)
        if not math.isfinite(out):
            bad.append(_path)
            out = None
    elif isinstance(obj, (np.integer, np.bool_)):
        out = obj.item()
    else:
        out = obj
    return out, bad


def dump_strict(path, obj):
    """Write `obj` as strict JSON (allow_nan=False: raises ValueError instead of writing NaN / Infinity)."""
    pathlib.Path(path).write_text(json.dumps(obj, indent=1, sort_keys=False, allow_nan=False) + "\n")


def _read_index(task_id, root=None) -> list:
    p = archive_dir(task_id, root) / "index.json"
    return json.loads(p.read_text()) if p.exists() else []


def entries(task_id: str, root=None) -> list:
    """Every entry dict of the task, sorted by id."""
    d = archive_dir(task_id, root) / "entries"
    return [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))] if d.is_dir() else []


def _index_row(e: dict, rel_entry: str) -> dict:
    return dict(id=e["id"], round=e["round"], family=e["family"], parent=e["parent"], valid=e["valid"], reason=e["reason"], error=e["error"],
                error_finite=e["error_finite"], key=e["key"], program=e["program"], program_sha256=e["program_sha256"], summary=e["summary"],
                entry=rel_entry)


def best(task_id: str, family=None, root=None):
    """The valid entry with the smallest key (lexicographic) -- of `family` if given -- or None."""
    ok = [e for e in entries(task_id, root) if e["valid"] and e["key"] is not None and (family is None or e["family"] == family)]
    return min(ok, key=lambda e: (e["key"], e["id"])) if ok else None


# ------------------------------------------------------------------------------------------------ add
def add(task_id: str, program, round_: int, root=None, evaluate=None) -> dict:
    """Evaluate `program` in full mode and archive it (see the module docstring); returns the entry.  `evaluate` (tests): replaces
    `evaluate.evaluate_program(path, task_id, "full")`."""
    from . import evaluate as E
    from ..provenance import provenance

    if task_id not in T.TASKS:
        T.get(task_id)
    root = _root(root).resolve()
    program = pathlib.Path(program).resolve()
    pdir = programs_dir(task_id, root).resolve()
    if not program.is_file() or pdir not in program.parents or program.parent.parent != pdir:
        raise ArchiveError(f"{program}: a program must be an existing file compress/programs/{task_id}/<family>/NNN-slug.py under {root}")
    m = ENTRY_RE.match(program.name)
    if not m:
        raise ArchiveError(f"{program.name}: the file name must be NNN-slug.py (NNN = three or more digits)")
    nnn = m.group(1)
    sha = E.hashlib.sha256(program.read_bytes()).hexdigest()
    ad = archive_dir(task_id, root)
    for row in _read_index(task_id, root):
        if row["program_sha256"] == sha:
            raise ArchiveError(f"the program (sha256 {sha[:12]}) is already archived as {row['id']}; a changed program needs a new NNN")
    prov = provenance(command=f"python -m fenc.compress.archive --task {task_id} --add {program.relative_to(root)} --round {int(round_)}",
                      parameters={"task": task_id, "mode": "full", "round": int(round_)}, files=[program])
    res = (evaluate or (lambda p, t, mode: E.evaluate_program(p, t, mode)))(program, task_id, "full")
    if res.get("program_sha256") != sha:
        raise ArchiveError(f"{program.name}: the evaluation is of a different file (sha256 {str(res.get('program_sha256'))[:12]}) than the one hashed "
                           f"before it ({sha[:12]}): the program changed during the evaluation; nothing was archived")
    family = res.get("family") or program.parent.name
    if res.get("family") and res["family"] != program.parent.name:
        raise ArchiveError(f"{program.name}: FAMILY = {res['family']!r} but the folder is {program.parent.name!r}")
    eid = f"r{int(round_):02d}-{family}-{nnn}"
    ent_path = ad / "entries" / f"{eid}.json"
    if ent_path.exists():
        raise ArchiveError(f"entry {eid} exists; entries are never overwritten")
    entry = dict(res)
    entry.update(id=eid, round=int(round_), family=family, program=str(program.relative_to(root)), program_sha256=sha,
                 provenance=prov)
    err = entry.get("error")
    entry["error_finite"] = err is not None and math.isfinite(float(err))
    entry, bad = strictify(entry)
    entry["nonfinite_fields"] = bad
    (ad / "entries").mkdir(parents=True, exist_ok=True)
    dump_strict(ent_path, entry)
    idx = _read_index(task_id, root) + [_index_row(entry, str(ent_path.relative_to(root)))]
    dump_strict(ad / "index.json", sorted(idx, key=lambda r: r["id"]))
    program.chmod(program.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))          # immutable from now on
    return entry


# ------------------------------------------------------------------------------------------------ check, close
def check(task_id: str, root=None) -> list:
    """Problems of the archive of `task_id` (empty list = consistent): a program that changed or vanished, an entry missing from the index or the
    other way round, an index row that differs from its entry."""
    root = _root(root)
    problems = []
    ents = {e["id"]: e for e in entries(task_id, root)}
    index = {r["id"]: r for r in _read_index(task_id, root)}
    for eid in sorted(set(ents) | set(index)):
        if eid not in ents:
            problems.append(f"{eid}: in index.json but no entry file")
            continue
        if eid not in index:
            problems.append(f"{eid}: entry file not listed in index.json")
            continue
        e = ents[eid]
        if index[eid] != _index_row(e, index[eid]["entry"]):
            problems.append(f"{eid}: index row differs from the entry")
        prog = root / e["program"]
        if not prog.is_file():
            problems.append(f"{eid}: program {e['program']} is missing")
        elif _sha(prog) != e["program_sha256"]:
            problems.append(f"{eid}: program {e['program']} changed after archiving (sha256 differs)")
    return problems


_WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def _archived_programs(task_id: str, root=None) -> list:
    """Absolute paths of the program files named by the entries of `task_id` (ValueError for an unknown task)."""
    if task_id not in T.TASKS:
        T.get(task_id)
    root = _root(root)
    return [root / e["program"] for e in entries(task_id, root)]


def writable(task_id: str, root=None) -> list:
    """The archived programs of `task_id` that have a write bit (user, group or other), as paths relative to the study folder, sorted."""
    root = _root(root)
    return sorted(str(p.relative_to(root)) for p in _archived_programs(task_id, root) if p.is_file() and p.stat().st_mode & _WRITE_BITS)


def lock(task_id: str, root=None) -> list:
    """Remove the write bits of every archived program of `task_id`; returns the paths changed (relative, sorted).  ArchiveError, with nothing
    changed, unless `check(task_id, root) == []`: a changed program is never sealed.  Idempotent."""
    root = _root(root)
    problems = check(task_id, root)
    if problems:
        raise ArchiveError(f"archive of {task_id} is not consistent, nothing was made read-only: " + "; ".join(problems))
    done = writable(task_id, root)
    for rel in done:
        p = root / rel
        p.chmod(p.stat().st_mode & ~_WRITE_BITS)
    return done


def _sha(path) -> str:
    import hashlib

    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def close(task_id: str, reason: str, runs: int, root=None) -> dict:
    """Write compress/archive/<task>/loop.json: {stop_reason, proposer_runs, rounds, families} (plan 004 section 4, step 7.5)."""
    if reason not in STOP_REASONS:
        raise ArchiveError(f"--reason must be one of {sorted(STOP_REASONS)}")
    ents = entries(task_id, root)
    loop = dict(task=task_id, stop_reason=reason, stop_reason_text=STOP_REASONS[reason], proposer_runs=int(runs),
                rounds=max([e["round"] for e in ents] + [0]), families=sorted({e["family"] for e in ents if e["family"] != "seed"}))
    dump_strict(archive_dir(task_id, root) / "loop.json", loop)
    return loop


# ------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m fenc.compress.archive", description=__doc__.split("\n")[0])
    ap.add_argument("--task", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--add", type=pathlib.Path, metavar="PROGRAM")
    g.add_argument("--check", action="store_true")
    g.add_argument("--lock", action="store_true")
    g.add_argument("--close", action="store_true")
    ap.add_argument("--round", type=int)
    ap.add_argument("--reason", choices=sorted(STOP_REASONS))
    ap.add_argument("--runs", type=int)
    ap.add_argument("--root", type=pathlib.Path, default=None, help="study folder (default: this study; for tests)")
    a = ap.parse_args(argv)
    if a.task not in T.TASKS:
        print(f"error: unknown task id {a.task!r}; known: {', '.join(T.TASKS)}", file=sys.stderr)
        return 2
    try:
        if a.add is not None:
            if a.round is None:
                print("error: --add needs --round", file=sys.stderr)
                return 2
            e = add(a.task, a.add, a.round, a.root)
            print(f"{e['id']}: valid {e['valid']}  reason {e['reason']}  error {e['error']}  key {e['key']}")
            return 0
        if a.check:
            problems = check(a.task, a.root)
            print("\n".join(problems) if problems else f"archive of {a.task}: consistent ({len(entries(a.task, a.root))} entries)")
            print(f"archive of {a.task}: {len(writable(a.task, a.root))} archived program(s) writable")
            return 1 if problems else 0
        if a.lock:
            done = lock(a.task, a.root)
            print(f"archive of {a.task}: {len(done)} program(s) made read-only")
            return 0
        if a.reason is None or a.runs is None:
            print("error: --close needs --reason and --runs", file=sys.stderr)
            return 2
        print(json.dumps(close(a.task, a.reason, a.runs, a.root)))
        return 0
    except ArchiveError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
