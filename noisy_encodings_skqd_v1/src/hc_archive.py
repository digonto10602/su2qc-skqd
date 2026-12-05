"""Workstream HC, step HC1: archive of evaluated programs (plan section 3, "Archive layout"; design of
five_encodings_skqd_v1 fenc.compress.archive).

Layout under <root>/compress_h/ (root = the study folder, or a test folder):
  programs/<task>/<family>/NNN-slug.py            the programs (made read-only once archived; sha256 in the entry)
  archive/<task>/entries/r<NN>-<family>-<NNN>.json  one evaluation per program (valid or not), never overwritten
  archive/<task>/index.json                      one row per entry
  archive/<task>/loop.json                       written by the round script of step HC3 / HC5 (not here)

CLI:
  python src/hc_archive.py --task T --add <program.py> --round N [--jobs N --cores LIST] [--root DIR]   full-mode entry
  python src/hc_archive.py --task T --check [--root DIR]                        integrity (exit 0 iff consistent)
  python src/hc_archive.py --task T --best [--root DIR]                         best entry per case

Parent chains.  The circuit of an entry on a case is the fold of its chain: the chain it was evaluated with (its
parent's circuit) followed by the entry's own program (hc_context.Ctx.parent_ir).  PARENT of a program: None -> the H3
baseline; "best" -> for every case the best valid entry of that case (smallest cost key, then the earliest id); an
entry id -> that entry (it must hold the case).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

ENTRY_RE = re.compile(r"^(\d{3,})-[A-Za-z0-9_.+-]+\.py$")
_WRITE_BITS = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


class ArchiveError(Exception):
    pass


def _root(root=None) -> pathlib.Path:
    return pathlib.Path(C.STUDY if root is None else root).resolve()


def archive_dir(task, root=None) -> pathlib.Path:
    return _root(root) / "compress_h" / "archive" / task


def programs_dir(task, root=None) -> pathlib.Path:
    return _root(root) / "compress_h" / "programs" / task


def entries(task, root=None) -> list:
    d = archive_dir(task, root) / "entries"
    return [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))] if d.is_dir() else []


def _read_index(task, root=None) -> list:
    p = archive_dir(task, root) / "index.json"
    return json.loads(p.read_text()) if p.exists() else []


def _index_row(e, rel_entry) -> dict:
    return {"id": e["id"], "round": e["round"], "family": e["family"], "parent": e["parent"], "kind": e["kind"],
            "valid": e["valid"], "reason": e["reason"], "program": e["program"],
            "program_sha256": e["program_sha256"], "summary": e["summary"], "keys": e.get("keys"),
            "entry": rel_entry}


def entry_element(e, root=None) -> dict:
    return {"path": str(_root(root) / e["program"]), "sha256": e["program_sha256"], "kind": e["kind"]}


def case_chain(e, case_key, root=None) -> list:
    """Chain whose fold is the circuit of entry e on the case."""
    row = next((r for r in e["cases"] if r["key"] == case_key), None)
    if row is None:
        raise ArchiveError(f"entry {e['id']} has no case {case_key}")
    return list(row.get("chain") or []) + [entry_element(e, root)]


def loop_state(task, root=None) -> dict:
    """archive/<task>/loop.json (written by scripts/hc_round.py), or {} before the first round."""
    p = archive_dir(task, root) / "loop.json"
    return json.loads(p.read_text()) if p.exists() else {}


def best_per_case(task, root=None) -> dict:
    """{case key: (entry, cost key)} over the program-valid entries (plan A1), smallest key then earliest id.  Once
    the round script has written loop.json, only the entries ADOPTED on a case count for it (acceptance rules A1-A6:
    an entry that is pending-proof, failed the P0 guard or was revoked by A6 is never a parent)."""
    adopted = loop_state(task, root).get("adopted")
    out = {}
    for e in entries(task, root):
        if not e["valid"]:
            continue
        for r in e["cases"]:
            if not r.get("valid") or r.get("cost_key") is None:
                continue
            k = r["key"]
            if adopted is not None and e["id"] not in adopted.get(k, []):
                continue
            cand = (list(r["cost_key"]), e["id"])
            if k not in out or cand < (out[k][1], out[k][0]["id"]):
                out[k] = (e, list(r["cost_key"]))
    return out


def chains_for(task, program, mode, root=None) -> dict:
    """{case key: chain} of a program's cases from its PARENT (see the module docstring)."""
    head = E.scan_source(pathlib.Path(program).read_text())
    cases = U.cases_for(task, mode, head["segments"])
    par = head["parent"]
    if par is None:
        return {}
    if par == "best":
        best = best_per_case(task, root)
        return {c.key: case_chain(best[c.key][0], c.key, root) for c in cases if c.key in best}
    ent = {e["id"]: e for e in entries(task, root)}
    if par not in ent:
        raise ArchiveError(f"PARENT {par!r} is not an entry of {task}")
    return {c.key: case_chain(ent[par], c.key, root) for c in cases}


def add(task, program, round_, root=None, mode="full", evaluate=None, eval_kw=None) -> dict:
    """Evaluate `program` (full mode by default) and archive it; returns the entry (written valid or not)."""
    root = _root(root)
    program = pathlib.Path(program).resolve()
    pdir = programs_dir(task, root).resolve()
    if not program.is_file() or program.parent.parent != pdir:
        raise ArchiveError(f"{program}: a program must be compress_h/programs/{task}/<family>/NNN-slug.py under {root}")
    m = ENTRY_RE.match(program.name)
    if not m:
        raise ArchiveError(f"{program.name}: the file name must be NNN-slug.py")
    sha = C.sha256_file(program)
    for row in _read_index(task, root):
        if row["program_sha256"] == sha:
            raise ArchiveError(f"the program (sha256 {sha[:12]}) is already archived as {row['id']}")
    head = E.scan_source(program.read_text())
    if head["family"] != program.parent.name:
        raise ArchiveError(f"FAMILY = {head['family']!r} but the folder is {program.parent.name!r}")
    eid = f"r{int(round_):02d}-{head['family']}-{m.group(1)}"
    ad = archive_dir(task, root)
    ent_path = ad / "entries" / f"{eid}.json"
    if ent_path.exists():
        raise ArchiveError(f"entry {eid} exists; entries are never overwritten")
    chains = chains_for(task, program, mode, root)
    res = (evaluate or E.evaluate_program)(program, task, mode, chains=chains, **(eval_kw or {}))
    if res.get("only_segments") or res.get("only_lattices"):
        raise ArchiveError("a partial evaluation (only_segments / only_lattices) is never archived")
    if res.get("program_sha256") != sha:
        raise ArchiveError("the program changed during its evaluation; nothing archived")
    entry = dict(res)
    entry.update(id=eid, round=int(round_), program=str(program.relative_to(root)), program_sha256=sha,
                 provenance=C.provenance(round=int(round_), mode=mode))
    (ad / "entries").mkdir(parents=True, exist_ok=True)
    C.dump(entry, ent_path)
    entry = json.loads(ent_path.read_text())
    idx = [r for r in _read_index(task, root)] + [_index_row(entry, str(ent_path.relative_to(root)))]
    C.dump(sorted(idx, key=lambda r: r["id"]), ad / "index.json")
    program.chmod(program.stat().st_mode & ~_WRITE_BITS)
    return entry


def check(task, root=None) -> list:
    root = _root(root)
    problems = []
    ents = {e["id"]: e for e in entries(task, root)}
    raw = _read_index(task, root)
    index = {r["id"]: r for r in (raw if isinstance(raw, list) else [])}
    for eid in sorted(set(ents) | set(index)):
        if eid not in ents:
            problems.append(f"{eid}: in index.json but no entry file")
            continue
        if eid not in index:
            problems.append(f"{eid}: entry not listed in index.json")
            continue
        if index[eid] != _index_row(ents[eid], index[eid]["entry"]):
            problems.append(f"{eid}: index row differs from the entry")
        prog = root / ents[eid]["program"]
        if not prog.is_file():
            problems.append(f"{eid}: program {ents[eid]['program']} is missing")
        elif C.sha256_file(prog) != ents[eid]["program_sha256"]:
            problems.append(f"{eid}: program changed after archiving (sha256)")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--task", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--add")
    g.add_argument("--check", action="store_true")
    g.add_argument("--best", action="store_true")
    ap.add_argument("--round", type=int)
    ap.add_argument("--root", default=None)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cores", nargs="*", type=int, default=None)
    a = ap.parse_args(argv)
    if a.task not in U.TASKS:
        print(f"error: unknown task {a.task!r}", file=sys.stderr)
        return 2
    try:
        if a.add:
            if a.round is None:
                print("error: --add needs --round", file=sys.stderr)
                return 2
            e = add(a.task, a.add, a.round, a.root, eval_kw={"jobs": a.jobs, "cores": a.cores})
            print(f"{e['id']}: valid {e['valid']}  reason {e['reason']}  {e['message'][:300]}")
            return 0
        if a.check:
            p = check(a.task, a.root)
            print("\n".join(p) if p else f"archive of {a.task}: consistent ({len(entries(a.task, a.root))} entries)")
            return 1 if p else 0
        for k, (e, key) in sorted(best_per_case(a.task, a.root).items()):
            print(f"{k:45s} {e['id']:28s} {key}")
        return 0
    except ArchiveError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
