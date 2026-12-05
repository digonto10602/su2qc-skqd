#!/usr/bin/env python
"""Write results/h/PROVENANCE.json: provenance of the workstream-H artifact classes that must not be edited.

The classes (coordinator request after the H9 tester's check (c), 2026-12-03):
  src_h_chunk          src/h_chunk.py (its sha256 is in the Perlmutter manifest; not edited)
  export               results/h/export/<cell>/<cid>/export.json and results/h/export/<cell>/manifest.json
  chunk_meta           results/h/noisy/chunks/<cell>/<device>/<cid>/cNNN.json and .../<device>/n6/<cid>/cNNN.json
  opt_state            results/h/opt/state/*.json (H7 run 2)
  run1_stream_seed     results/h/opt/run1_stream_seed/** (H7 run 1, stopped and archived)
  opt_selection        results/h/opt/selection.json (H7 run 2 selection)
  noisy_queue          results/h/noisy/queue/{ctl,plan,state}.json
  probe                results/h/probe/*.json (planner probes, PLAN-H-vqe.md section 0)

For every class the file records (a) what each artifact itself carries, counted from the files, (b) what is known
about it from other files and logs, each with its source (file and line), and (c) the fields that are missing,
stated as missing.  Nothing is estimated: a wall time that no file or log line measured is listed as missing,
log timestamps are quoted as timestamps, and file modification times are labelled as filesystem times.

Read-only on everything except results/h/PROVENANCE.json.  Deterministic, draws no random numbers.
Usage:  OMP_NUM_THREADS=1 taskset -c 15-17 python scripts/h_provenance.py
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
REPO = os.path.dirname(STUDY)
H = os.path.join(STUDY, "results", "h")
OUT = os.path.join(H, "PROVENANCE.json")
sys.path.insert(0, HERE)
import h_compare  # noqa: E402  (provenance() helper: git commit + dirty flag, command, machine, cores, utc)

REQUIRED = ["git_commit", "command", "machine", "cores", "utc", "seed", "wall_time"]


def rel(p):
    return os.path.relpath(p, STUDY)


def load(p):
    with open(p) as f:
        return json.load(f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def mtime_utc(p):
    return datetime.fromtimestamp(os.path.getmtime(p), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mtime_range(paths):
    ts = sorted(mtime_utc(p) for p in paths)
    return {"first": ts[0], "last": ts[-1], "what": "filesystem modification times (not a recorded utc field)"}


def grep(path, pattern, first=False):
    """[(line number, line)] of a log/script for a regex; the line numbers are the source citations."""
    out = []
    with open(path, errors="replace") as f:
        for i, line in enumerate(f, 1):
            if re.search(pattern, line):
                out.append({"line": i, "text": line.rstrip("\n")})
                if first:
                    break
    return out


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()


def key_counts(records, keys):
    return {k: sum(1 for r in records if k in r) for k in keys}


def prov_from(path):
    p = load(path).get("provenance", {})
    return {"source": rel(path), "git": p.get("git"), "command": p.get("command"), "machine": p.get("machine"),
            "cores": p.get("cores"), "utc": p.get("utc"), "threads": p.get("threads")}


def main():
    t0, c0 = time.perf_counter(), time.process_time()
    logs = os.path.join(H, "logs")
    head = git("rev-parse", "--short=8", "HEAD")
    head_time = git("log", "-1", "--format=%cI", "HEAD")
    untracked = git("status", "--porcelain", "--", "noisy_encodings_skqd_v1/src/h_chunk.py",
                    "noisy_encodings_skqd_v1/results/h")
    git_note = {"head_commit": head, "head_commit_time": head_time,
                "h_code_and_results_status": sorted(set(l[:2].strip() for l in untracked.splitlines())),
                "meaning": "HEAD has been this commit since head_commit_time, which precedes every file listed here "
                           "(see each class's mtime range); the H code (src/h_*.py, scripts/h_*.py) and results/h/ are "
                           "untracked ('??'), so the commit alone does not identify the code: use the sha256 fields."}

    # ---------------- src/h_chunk.py
    hc = os.path.join(STUDY, "src", "h_chunk.py")
    hc_sha = sha256(hc)
    manifests = sorted(glob.glob(os.path.join(H, "export", "*", "manifest.json")))
    man_sha = {rel(m): load(m).get("code_sha256", {}).get("noisy_encodings_skqd_v1/src/h_chunk.py") for m in manifests}
    chunk_files = sorted(glob.glob(os.path.join(H, "noisy", "chunks", "*", "*", "*", "c*.json"))     # stratified
                         + glob.glob(os.path.join(H, "noisy", "chunks", "*", "*", "n6", "*", "c*.json")))  # N6 shots
    chunks = [(p, load(p)) for p in chunk_files]
    chunk_sha = sorted(set(d.get("code_sha256", {}).get("noisy_encodings_skqd_v1/src/h_chunk.py") for _, d in chunks))
    src_h_chunk = {
        "files": [rel(hc)], "sha256_now": hc_sha, "mtime": mtime_utc(hc),
        "sha256_in_manifests": man_sha,
        "manifest_sha_matches_now": all(v == hc_sha for v in man_sha.values()),
        "sha256_values_in_chunk_metas": chunk_sha,
        "chunk_meta_shas_match_now": chunk_sha == [hc_sha],
        "git": "untracked at HEAD " + head, "edited_by_this_script": False,
        "missing": ["git_commit (the file is untracked; identify it by sha256_now)"]}

    # ---------------- exports
    exp_files = sorted(glob.glob(os.path.join(H, "export", "*", "*", "export.json")))
    exps = [(p, load(p)) for p in exp_files]
    q_log, p_log, x_log = (os.path.join(logs, n) for n in ("h5_queue.log", "h6_perlmutter.log", "h6_export.log"))
    q_done = {m.group(1) + "|" + m.group(2): l for l in grep(q_log, r"done export\|")
              for m in [re.search(r"done export\|([^|]+)\|([^:]+):", l["text"])] if m}
    p_lines = {re.search(r"export (\S+):", l["text"]).group(1): l for l in grep(p_log, r"^\d\d:\d\d:\d\d export ")}
    per_export, by_producer = [], {"h_queue.py run (results/h/logs/h5_queue.log)": 0,
                                   "h_perlmutter.py all (results/h/logs/h6_perlmutter.log)": 0, "unmatched": 0}
    for p, d in exps:
        cell, cid = p.split(os.sep)[-3], p.split(os.sep)[-2]
        if f"{cell}|{cid}" in q_done:
            prod, src = "h_queue.py run (results/h/logs/h5_queue.log)", {"log": rel(q_log), **q_done[f"{cell}|{cid}"]}
        elif cell == "h_vqe_dupflux_2x4" and cid in p_lines \
                and str(d["bytes"]["sector.npz"]) in p_lines[cid]["text"]:
            prod, src = "h_perlmutter.py all (results/h/logs/h6_perlmutter.log)", {"log": rel(p_log), **p_lines[cid]}
        else:
            prod, src = "unmatched", None
        by_producer[prod] += 1
        per_export.append({"file": rel(p), "producer": prod, "log_line": src, "utc": d.get("utc"),
                           "export_wall_s": d.get("export_wall_s"), "build_s": d.get("build_s")})
    x_lines = grep(x_log, r"^B\d_")
    export = {
        "files": {"export_json": len(exps), "manifest_json": [rel(m) for m in manifests]},
        "written_by": sorted(set(d.get("written_by") for _, d in exps)),
        "recorded_in_each_export_json": key_counts([d for _, d in exps],
                                                   ["utc", "build_s", "export_wall_s", "peak_rss_MiB", "written_by",
                                                    "files", "bytes", "round_trip", "git", "command", "cores",
                                                    "machine", "seed", "provenance"]),
        "producer_by_log": by_producer,
        "per_export": per_export,
        "producers": {
            "h_queue.py run": {
                "command": prov_from(os.path.join(H, "noisy", "h5_summary.json")),
                "launch_line_in_script": {"file": "scripts/h_queue.py",
                                          **grep(os.path.join(HERE, "h_queue.py"), r"taskset -c 13-17", True)[0]},
                "systemd_scope": grep(q_log, r"Running as unit", True)[0]},
            "h_perlmutter.py all": {
                "command": {k: v for k, v in load(manifests[0]).get("provenance", {}).items()
                            if k in ("git", "command", "utc", "machine", "cores", "threads")} if manifests else None,
                "command_source": [rel(m) + " provenance" for m in manifests],
                "systemd_scope": grep(p_log, r"Running as unit", True)[0]}},
        "earlier_export_log_not_matching_current_files": {
            "log": rel(x_log), "systemd_scope": grep(x_log, r"Running as unit", True)[0], "lines": x_lines,
            "note": "per-cid seconds and sector.npz byte counts from an export run whose sector.npz sizes differ from "
                    "the files now on disk (export.json 'bytes'); its command line is not recorded in the log"},
        "seed": "none drawn: export_circuit builds the circuit at the H2 noiseless optimum (no random angles), "
                "per the docstrings " + "; ".join(f"src/h_chunk.py:{l['line']}" for l in
                                                  grep(hc, r"no random angles")) + "; scripts/h_perlmutter.py:"
                + str(grep(os.path.join(HERE, "h_perlmutter.py"), r"no random angles", True)[0]["line"]),
        "timing_lives_in": "export.json fields build_s and export_wall_s (per export); h5_queue.log 'done export' "
                           "lines; h6_perlmutter.log has timestamps only",
        "mtime_range": mtime_range(exp_files + manifests),
        "missing": ["git_commit (in export.json and manifest.json; HEAD was " + head + ", H code untracked)",
                    "command (in export.json; known only from the producing run, see producers)",
                    "machine (in export.json; known from the producing run's summary/manifest provenance)",
                    "cores (in export.json; known from the producing run)",
                    "seed (not applicable: no random numbers drawn; not stated in the files)",
                    "wall_time of manifest.json (not measured by any file or log line)"]}

    # ---------------- chunk metas
    metas = [d for _, d in chunks]
    utcs = sorted(d["utc"] for d in metas if "utc" in d)
    q_sum = load(os.path.join(H, "noisy", "h5_summary.json"))
    q_plan = load(os.path.join(H, "noisy", "queue", "plan.json"))
    q_end = q_sum["provenance"]["utc"]
    outside = [rel(p) for p, d in chunks if not (q_plan["utc"] <= d.get("utc", "") <= q_end)]
    chunk_meta = {
        "files": len(chunks),
        "recorded_in_each_meta": key_counts(metas, ["host", "python", "numpy", "scipy", "utc", "seed_simulator",
                                                    "seed_rule", "seed_readout", "timing_s", "peak_rss_MiB",
                                                    "code_sha256", "noise_spec_sha256", "export_files_sha256",
                                                    "git", "command", "cores", "provenance"]),
        "hosts": sorted(set(d.get("host") for d in metas)),
        "utc_range": {"first": utcs[0], "last": utcs[-1]} if utcs else None,
        "producer": "src/h_chunk.run_chunk / run_shot_chunk (tag n6), run by the worker pool of "
                    "'scripts/h_queue.py run --workers 5' (spawned processes, one task per child)",
        "producer_window": {"queue_plan_utc": q_plan["utc"], "queue_summary_utc": q_end,
                            "metas_outside_window": outside},
        "command": prov_from(os.path.join(H, "noisy", "h5_summary.json")),
        "cores_note": q_sum["provenance"].get("cores_note")
        or "h5_summary.json provenance.cores (the whole pool; which core ran which chunk is not recorded)",
        "seed_lives_in": "each meta: seed_simulator, seed_rule, seed_readout (N6 shot chunks only)",
        "timing_lives_in": "each meta: timing_s (init, simulate, per_shot, total, per_trajectory)",
        "git": git_note["meaning"],
        "missing": ["git_commit (not in any meta; HEAD was " + head + ", H code untracked; code identified by "
                    "code_sha256 in each meta)",
                    "command (not in any meta; known from h5_summary.json provenance)",
                    "cores (not in any meta; the pool's core set is known, the per-chunk core is not recorded)"]}

    # ---------------- H7 optimiser files
    h7_log = os.path.join(logs, "h7_opt.log")
    run1 = os.path.join(H, "opt", "run1_stream_seed")

    def state_class(paths, run_label, command_src):
        sts = [(p, load(p)) for p in paths]
        return {
            "files": [rel(p) for p, _ in sts],
            "recorded": {rel(p): {"sessions": d.get("sessions"), "wall_s_done": d.get("wall_s_done"),
                                  "cpu_s_done": d.get("cpu_s_done"),
                                  "base_seed": d.get("header", {}).get("base_seed"),
                                  "seeding": d.get("header", {}).get("seeding")} for p, d in sts},
            "producer": "scripts/h_noisy_opt.py run-all (" + run_label + ")",
            "command": prov_from(command_src),
            "seed_lives_in": "header.base_seed (+ header.seeding for run 2); per-iteration seeds follow "
                             "scripts/h_noisy_opt.py (seeds per iteration from the base seed)",
            "timing_lives_in": "wall_s_done, cpu_s_done, sessions[].utc_start/utc_end",
            "mtime_range": mtime_range(paths),
            "missing": ["git_commit (not in the state files; HEAD was " + head + ", H code untracked)",
                        "command (not in the state files; known from the cell file named in 'command.source')",
                        "machine (not in the state files; known from the same cell file)"]}

    opt_state = state_class(sorted(glob.glob(os.path.join(H, "opt", "state", "*.json"))), "run 2",
                            os.path.join(H, "opt", "quantinuum_h2_2_B0.json"))
    run2_marker = grep(h7_log, r"=== .*run 2", True)[0]["line"]
    opt_state["log_lines_run_2"] = [l for l in grep(h7_log, r"=== .*run 2|run-all: cells") if l["line"] >= run2_marker]

    sel = os.path.join(H, "opt", "selection.json")
    sel_p = load(sel)["provenance"]
    opt_selection = {
        "file": rel(sel), "provenance_keys": sorted(sel_p), "command": sel_p.get("command"), "utc": sel_p.get("utc"),
        "cores": sel_p.get("cores"), "machine": sel_p.get("machine"), "git": sel_p.get("git"),
        "seed": "none drawn by 'select' (scripts/h_noisy_opt.py select(), line "
                + str(grep(os.path.join(HERE, "h_noisy_opt.py"), r"^def select", True)[0]["line"])
                + "); the per-cell base_seed it assigns is stored in the file's cells",
        "log_lines_for_select": grep(h7_log, r"select"),
        "missing": ["wall_time (no wall time in the file and no log line measured it)"]}

    r1_state = state_class(sorted(glob.glob(os.path.join(run1, "state", "*.json"))), "run 1, one random stream "
                           "per evaluation, stopped", os.path.join(run1, "quantinuum_h2_2_B0.json"))
    r1_files = {}
    for name in ("selection.json", "h7_summary.json", "quantinuum_h2_2_B0.json"):
        p = os.path.join(run1, name)
        d = load(p)
        pr = d.get("provenance", {})
        miss = [k for k, alias in (("git_commit", "git"), ("command", "command"), ("machine", "machine"),
                                   ("cores", "cores"), ("utc", "utc")) if alias not in pr]
        has_wall = any(k in pr for k in ("wall_s", "wall_time", "merge_wall_s"))
        if not has_wall:
            miss.append("wall_time (not in the file; no log line measured it)")
        if name == "h7_summary.json":
            miss.append("seed (not in this file; the seeds live in the run-1 cell file 'base_seed' and the run-1 "
                        "state headers 'header.base_seed')")
        elif name == "selection.json":
            miss.append("seed (not applicable: 'select' draws no random numbers; per-cell base_seed is in 'cells')")
        r1_files[name] = {"provenance": {k: pr.get(k) for k in ("git", "command", "utc", "cores", "machine")},
                          "base_seed": d.get("base_seed"), "missing": miss}
    run1_stream_seed = {
        "dir": rel(run1),
        "files": r1_files, "state": r1_state,
        "run_1_log_timestamps": {
            "log": rel(h7_log),
            "start": grep(h7_log, r"run-all: cells", True),
            "results": grep(h7_log, r"result: \{")[:4],
            "note": "log timestamps (local time, UTC-05:00) of the run-1 start and result lines; these are timestamps, "
                    "not a measured wall-time field, and are not written into any file as a wall time"},
        "cpu_s_recorded_elsewhere": {"file": "results/h/opt/h7_summary.json",
                                     "field": "run1_stream_seed.cpu_s",
                                     "value": load(os.path.join(H, "opt", "h7_summary.json"))
                                     .get("run1_stream_seed", {}).get("cpu_s")}}

    # ---------------- queue files
    qdir = os.path.join(H, "noisy", "queue")
    qfiles = {n: load(os.path.join(qdir, n)) for n in ("ctl.json", "plan.json", "state.json")}
    noisy_queue = {
        "files": [rel(os.path.join(qdir, n)) for n in qfiles],
        "producer": "scripts/h_queue.py (ctl.json written at the first 'run' and read every loop; plan.json frozen "
                    "at the first run; state.json updated by the run loop)",
        "ctl_line_in_script": grep(os.path.join(HERE, "h_queue.py"), r"ctl\.json", True),
        "command": prov_from(os.path.join(H, "noisy", "h5_summary.json")),
        "recorded": {"plan.json utc": qfiles["plan.json"].get("utc"),
                     "state.json cells with merged_utc": sum(1 for v in qfiles["state.json"].get("cells", {}).values()
                                                             if isinstance(v, dict) and "merged_utc" in v),
                     "state.json events": len(qfiles["state.json"].get("events", [])),
                     "plan.json timing_source": qfiles["plan.json"].get("timing_source")},
        "seed": "none drawn by the queue itself; chunk seeds are in the chunk metas",
        "timing_lives_in": "h5_summary.json provenance.merge_wall_s (whole queue run); results/h/logs/h5_queue.log "
                           "status lines (timestamps)",
        "mtime_range": mtime_range([os.path.join(qdir, n) for n in qfiles]),
        "missing": ["git_commit, command, machine, cores in all three files (known from h5_summary.json provenance)",
                    "utc in ctl.json and state.json (filesystem mtime only; state.json has per-cell merged_utc)",
                    "wall_time in all three files (the run's merge_wall_s is in h5_summary.json)"]}

    # ---------------- probes
    pfiles = sorted(glob.glob(os.path.join(H, "probe", "*.json")))
    plan = os.path.join(STUDY, "notes", "PLAN-H-vqe.md")

    def probe_script(p):
        """the probe script whose stem is a prefix of the JSON name (p2_hva_orders_2x4_B1signs.json -> p2_hva_orders.py)"""
        cands = [s for s in glob.glob(os.path.join(H, "probe", "*.py"))
                 if os.path.basename(p).startswith(os.path.basename(s)[:-3])]
        if len(cands) != 1:
            raise RuntimeError(f"no unique probe script for {p}: {cands}")
        return cands[0]
    probe = {
        "files": {rel(p): {"seed": load(p).get("seed"), "wall_s": load(p).get("wall_s"),
                           "script": rel(probe_script(p)), "script_sha256": sha256(probe_script(p))} for p in pfiles},
        "producer": "planner probes results/h/probe/*.py",
        "commands_and_cores_from_plan": [{"file": rel(plan), **l} for l in
                                         grep(plan, r"seed 20261202; `OMP_NUM_THREADS=1 taskset -c 17`|"
                                                    r"^\| P\d ")],
        "seed_lives_in": "each probe JSON 'seed' (p0_structure has no seed field: its script draws no random "
                         "numbers)" if not grep(os.path.join(H, "probe", "p0_structure.py"), r"random|rng|seed")
        else "each probe JSON 'seed'",
        "timing_lives_in": "each probe JSON 'wall_s'",
        "mtime_range": mtime_range(pfiles),
        "missing": ["git_commit (not in any probe JSON; HEAD was " + head + ", probe scripts untracked)",
                    "machine (not in any probe JSON)",
                    "cores (not in any probe JSON; the plan states taskset -c 17)",
                    "utc (not in any probe JSON; filesystem mtime only)",
                    "exact command arguments for P2 and P3 runs (the plan table gives the argument pattern, env "
                    "H_PAIRS/H_SIGNS/H_ONLY/H_TAG values per file are not recorded)"]}

    out = {
        "what": "provenance of the workstream-H artifact classes that are not edited (coordinator request after "
                "the H9 tester check (c), results/h/tester/h9.json)",
        "rule": "values are copied from files and logs with their source; anything not measured or recorded is "
                "listed under 'missing'; no value is estimated",
        "required_fields": REQUIRED,
        "git": git_note,
        "classes": {"src_h_chunk": src_h_chunk, "export": export, "chunk_meta": chunk_meta,
                    "opt_state": opt_state, "opt_selection": opt_selection,
                    "run1_stream_seed": run1_stream_seed, "noisy_queue": noisy_queue, "probe": probe},
        "corrections_elsewhere": {
            "results/h/noisy/n6.json": "stratified_cell path corrected in place on 2026-12-03 "
                                       "(provenance.corrections in that file); bug fixed in scripts/h_queue.py"},
    }
    out["provenance"] = {**h_compare.provenance(), "seeds": "none: deterministic (reads files, draws no random numbers)",
                         "wall_s": time.perf_counter() - t0, "cpu_s": time.process_time() - c0}
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1)
    os.replace(tmp, OUT)
    print("wrote", rel(OUT), "| exports by producer", by_producer, "| chunk metas", len(chunks),
          "| outside queue window", len(outside), "| h_chunk sha matches manifest", src_h_chunk["manifest_sha_matches_now"],
          "| chunk metas", src_h_chunk["chunk_meta_shas_match_now"])


if __name__ == "__main__":
    main()
