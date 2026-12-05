"""Workstream H, step H6: Perlmutter package for the noisy VQE cells the desktop does not run.

Plan in force: notes/PLAN-H-vqe.md, section 4 (table: dupflux 2x4 L = 2 at 400 faulty trajectories on Perlmutter, L = 3
by owner decision D5), section 5 ("Must go to Perlmutter"), H6 row of section 6.  Coordinator placement (2026-12-02):
the groups of results/h/noisy/timing.json with where = perlmutter, i.e. dupflux 2x4 HPD L=2 and L=3 (both sectors,
both devices); the group dupflux 2x4 HD L=3 is added (command `remaining`) only if the desktop stops it at 6 core-hours.
Owner decision D4: every number is OPTIMISTIC FOR VQE.  Nothing here submits anything and nothing here edits
perlmutter/auto/requests.json: the proposed entry goes to results/h/perlmutter/request_entry.json (enabled false).

Commands (desktop, one core, one thread):
  export     src/h_chunk.export_circuit for every Perlmutter cell (idempotent; H2 noiseless optima, no random angles)
  manifest   results/h/export/<cell>/manifest.json: code sha256 (h_chunk.CODE_FILES), noise spec sha256 + params per
             device, sha256 of every exported file (checked by scripts/h_run_chunks.py before any chunk runs)
  parts      perlmutter/parts/h_vqe_<cell-tail>__<device>__p01.json (run_chunks.py part schema; chunks
             [cid, chunk, start, trajectories, predicted desktop s]); the canary block is filled by `canary`
  canary     the canary chunk twice on the desktop: run A = src/h_chunk.run_chunk directly (fresh process), run B =
             scripts/h_run_chunks.py --canary-only (the Perlmutter runner's own code path, run_chunks.run_canary, with
             A's array hashes as the expected values); both must be identical array by array -> canary.json, and the
             hashes are written into the part as its canary.expected_arrays
  entry      results/h/perlmutter/request_entry.json + the proposed sbatch results/h/perlmutter/h_vqe_cpu.sbatch;
             validated with the autopilot's own perlmutter/auto/g_autopilot.validate_request and planned_chunks
  remaining  --group dupflux__4__HD__3: the desktop chunks of that group that are missing -> part p02 per device and a
             second proposed entry (called by scripts/h_queue.py when it stops the group at 6 core-hours)
  all        export, manifest, parts, canary, entry
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDY)
TMP = os.path.join(STUDY, "results", "h", "noisy", "tmp")
os.makedirs(TMP, exist_ok=True)
os.environ["TMPDIR"] = TMP

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import h_chunk as HK  # noqa: E402

OUTD = os.path.join(STUDY, "results", "h", "perlmutter")
PARTS_DIR = os.path.join(STUDY, "perlmutter", "parts")
TIMING = os.path.join(STUDY, "results", "h", "noisy", "timing.json")
QPLAN = os.path.join(STUDY, "results", "h", "noisy", "queue", "plan.json")
CANARY_JSON = os.path.join(OUTD, "canary.json")
ENTRY_JSON = os.path.join(OUTD, "request_entry.json")
SBATCH_PROPOSED = os.path.join(OUTD, "h_vqe_cpu.sbatch")
SBATCH_REPO = "noisy_encodings_skqd_v1/perlmutter/sbatch/h_vqe_cpu.sbatch"      # where the coordinator puts it
RUNNER = "noisy_encodings_skqd_v1/scripts/h_run_chunks.py"
MANIFEST_FORMAT = "noisy_encodings_skqd_v1 H VQE Perlmutter manifest v1"
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
ENC, LX = "dupflux", 4
CELL = HK.cell_name(ENC, LX)
# trajectories per chunk (Perlmutter load balance: 128 workers; heavy-tailed trajectory times, timing.json max 132 s)
CHUNK_TRAJ = {2: 10, 3: 5}
INIT_S = 5.0                                    # per chunk: export load + engine init (timing.json engine_init <= 4 s)
CANARY = {"device": "quantinuum_h2_2", "twoB": 2, "var": "HPD", "L": 2, "chunk": 0, "shots": 4}
WORKERS_ASSUMED = 128
WALLTIME = "03:00:00"
# Perlmutter-over-desktop rate priors (NOT measured for these circuits; the canary measures it):
RATE_MEASURED_DUPFLUX_A = None                  # read from results/g/perlmutter_status.json at run time
RATE_TWELVE_P90 = 2.9                           # perlmutter/parts/twelve_m7_2x4__quantinuum_h2_2__p01.json slowdown_source


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def rel(p, base=STUDY):
    return os.path.relpath(p, base)


def dump(obj, path):
    import h_ansatz as HA
    HA.dump(obj, path)


def load(path):
    with open(path) as fh:
        return json.load(fh)


def perl_cells():
    """[(twoB, var, L)] of the Perlmutter groups of timing.json (where = perlmutter)."""
    T = load(TIMING)
    out = []
    for c in T["cells"]:
        if c["where"] == "perlmutter":
            if (c["encoding"], int(c["lattice"][2:])) != (ENC, LX):
                raise ValueError(f"unexpected Perlmutter group {c['encoding']} {c['lattice']}")
            for twoB in (0, 2):
                out.append((twoB, c["variant"], int(c["L"]), c))
    return out


def sub_rate(c, twoB, dev):
    part = load(os.path.join(STUDY, c["part"]))
    s = next(s for s in part["subs"] if s["twoB"] == twoB and s["device"] == dev)
    return float(s["s_per_trajectory"]), int(s["trajectories_timed"]), float(s["s_per_trajectory_max"])


# ------------------------------------------------------------------------------------------------ commands
def cmd_export(cells=None):
    import h_ansatz as HA
    recs = []
    for twoB, var, L, _ in (cells or perl_cells()):
        t0 = time.time()
        r = HK.export_circuit(ENC, LX, twoB, var, L)
        recs.append({"cid": r["cid"], "files": r["files"], "bytes": r["bytes"], "n_2q": r["circuit"]["n_2q"],
                     "E_ansatz": r["E_ansatz"], "E0": r["E0"], "angles_source": r["angles"]["source"],
                     "wall_s": time.time() - t0})
        log(f"export {r['cid']}: {r['bytes']} n_2q {r['circuit']['n_2q']}")
    return recs


def cmd_manifest():
    import h_ansatz as HA
    nm, _ = HK._imports()
    cdir = os.path.join(HK.EXPORT_ROOT, CELL)
    cids = {}
    for cid in sorted(os.listdir(cdir)):
        p = os.path.join(cdir, cid, "export.json")
        if not os.path.exists(p):
            continue
        e = load(p)
        if e["engine"] != "fast":
            raise ValueError(f"{cid}: engine {e['engine']}")
        cids[cid] = {"files": dict(e["files"], **{"export.json": HK.sha256_file(p)}), "n_2q": e["circuit"]["n_2q"],
                     "E_ansatz": e["E_ansatz"], "E0": e["E0"], "angles_source": e["angles"]["source"]}
    man = {"format": MANIFEST_FORMAT, "cell": CELL, "engine": "fast",
           "what": "H VQE cell export for the Perlmutter runner scripts/h_run_chunks.py (checked before any chunk)",
           "code_sha256": HK.code_hashes(),
           "noise": {d: {"file": rel(nm.spec_path(d), ROOT), "spec_sha256": nm.spec_sha256(d),
                         "params": json.loads(json.dumps(nm.params(d)))} for d in DEVICES},
           "cids": cids, "label": HK.LABEL, "provenance": HA.provenance()}
    dump(man, os.path.join(cdir, "manifest.json"))
    log(f"manifest: {len(cids)} cids")
    return man


def part_path(dev, tag="p01"):
    return os.path.join(PARTS_DIR, f"h_vqe_{ENC}_2x{LX}__{dev}__{tag}.json")


def _rate_dupflux():
    p = os.path.join(STUDY, "results", "g", "perlmutter_status.json")
    if not os.path.exists(p):
        return None, None
    d = load(p)
    r = d.get("requests", {}).get("dupflux_2x4", {}).get("rate_ratio_latest")
    return r, "results/g/perlmutter_status.json requests.dupflux_2x4.rate_ratio_latest (A's dupflux class A/B 2x4 " \
              "chunks, Perlmutter thread-s over A's own desktop prediction; another prediction model)"


def build_part(dev, chunks, tag, extra):
    import h_noisy as HN
    import h_ansatz as HA
    man_p = os.path.join(HK.EXPORT_ROOT, CELL, "manifest.json")
    pred = sum(c[4] for c in chunks)
    r_df, r_src = _rate_dupflux()
    part = {"cell": CELL, "device": dev, "tag": "", "engine": "fast",
            "what": "H VQE noisy cells (PLAN-H-vqe.md section 4): faulty trajectories conditioned on >= 1 fault, "
                    "per trajectory w, e, a_s, b_s (src/h_chunk.run_chunk); 'shots' = trajectories",
            "label": HK.LABEL, "runner": RUNNER, "slowdown_prior": 1.5,
            "slowdown_source": ("run_chunks.py default 1.5 (no Perlmutter measurement of these circuits; the canary "
                                "measures it).  For scale: %s = %s; twelve block engine p90 %s" %
                                (r_src, r_df, RATE_TWELVE_P90)),
            "workers_assumed": WORKERS_ASSUMED, "max_workers": WORKERS_ASSUMED,
            "mem_per_worker_GB_measured_peak": None, "chunks_schema": "[cid, chunk index, start, trajectories, "
                                                                       "predicted desktop seconds]",
            "manifest": rel(man_p), "manifest_sha256": HK.sha256_file(man_p),
            "written_by": "scripts/h_perlmutter.py", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "part_id": os.path.basename(part_path(dev, tag))[:-5], "optional": False, "calibration": False,
            "solo_first": False, "budget_s": 3 * 3600 - 600, "qos": "regular", "walltime": WALLTIME,
            "predicted_desktop_thread_s": pred, "shots": int(sum(c[3] for c in chunks)), "n_chunks": len(chunks),
            "chunks": chunks, "canary": None}
    part.update(extra)
    return part


def cmd_parts():
    import h_noisy as HN
    T = load(TIMING)
    parts = {}
    peaks = []
    for dev in DEVICES:
        chunks = []
        pred_rows = []
        for twoB, var, L, c in perl_cells():
            nf = HN.N_F[(ENC, LX)][L]
            spt, ntimed, smax = sub_rate(c, twoB, dev)
            size = CHUNK_TRAJ[L]
            cid = HK.cid_name(twoB, var, L)
            k = 0
            for start in range(0, nf, size):
                n = min(size, nf - start)
                chunks.append([cid, k, start, n, n * spt + INIT_S])
                k += 1
            pred_rows.append({"cid": cid, "N_f": nf, "chunk_trajectories": size, "n_chunks": k,
                              "s_per_trajectory_desktop": spt, "trajectories_timed": ntimed,
                              "s_per_trajectory_max_timed": smax, "timing_part": c["part"]})
            peaks.append(c["peak_rss_MiB"])
        mem = max(peaks) / 1024
        part = build_part(dev, chunks, "p01", {
            "prediction": {"rule": "per chunk: trajectories x desktop s per trajectory of (sector, device) from the H4 "
                                   "timing pass + %g s" % INIT_S, "rows": pred_rows,
                           "caveat": "timing.json rests on 2 to 4 trajectories per (sector, device) for these cells; "
                                     "heavy-tailed; predicted_core_h_se in timing.json"},
            "mem_per_worker_GB_measured_peak": mem,
            "mem_note": "desktop H4 timing peak RSS (whole unit) %.2f GB; 128 workers ~ %.0f GB of a 512 GB node"
                        % (mem, 128 * mem)})
        parts[dev] = part
    return parts


def write_parts(parts, canary_block=None):
    for dev, part in parts.items():
        if canary_block is not None and dev == CANARY["device"]:
            part["canary"] = canary_block
        dump(part, part_path(dev))
        log(f"part {rel(part_path(dev))}: {part['n_chunks']} chunks, {part['shots']} trajectories, predicted "
            f"{part['predicted_desktop_thread_s'] / 3600:.2f} desktop core-h")


def canary_spec():
    cid = HK.cid_name(CANARY["twoB"], CANARY["var"], CANARY["L"])
    return {"cell": CELL, "device": CANARY["device"], "cid": cid, "chunk": CANARY["chunk"], "start": 0,
            "shots": CANARY["shots"], "tag": "canary"}


def cmd_canary(parts):
    """Run A (h_chunk direct, fresh process) and run B (runner path) on the desktop; both identical -> PASS."""
    import h_ansatz as HA
    spec = canary_spec()
    outA = os.path.join(OUTD, "canary_desktop", "runA")
    outB = os.path.join(OUTD, "canary_desktop", "runB")
    fA = HK.chunk_file(outA, spec["cell"], spec["device"], spec["cid"], spec["chunk"], "canary")
    fB = HK.chunk_file(outB, spec["cell"], spec["device"], spec["cid"], spec["chunk"], "canary")
    for f in (fA, fB):
        for ext in (".npz", ".json"):
            if os.path.exists(f[:-4] + ext):
                os.remove(f[:-4] + ext)
    py = sys.executable
    t0 = time.time()
    code = ("import sys; sys.path.insert(0, %r); import h_chunk as HK; "
            "m = HK.run_chunk(%r, %r, %r, %d, %d, %d, %r, tag='canary'); print(m['timing_s']['total'])"
            % (os.path.join(STUDY, "src"), spec["cell"], spec["device"], spec["cid"], spec["chunk"], spec["start"],
               spec["shots"], outA))
    pA = subprocess.run([py, "-c", code], capture_output=True, text=True, cwd=STUDY)
    tA = time.time() - t0
    if pA.returncode != 0:
        raise RuntimeError(f"canary run A failed:\n{pA.stderr[-3000:]}")
    hA = HK.array_hashes(fA)
    block = dict(spec, expected_arrays=hA, expected_from=rel(CANARY_JSON))
    write_parts(parts, block)
    t0 = time.time()
    pB = subprocess.run([py, os.path.join(HERE, "h_run_chunks.py"), "--canary-only", part_path(spec["device"]),
                         "--out", outB], capture_output=True, text=True, cwd=ROOT)
    tB = time.time() - t0
    if pB.returncode not in (0, 1):
        raise RuntimeError(f"canary run B failed (rc {pB.returncode}):\n{pB.stderr[-3000:]}")
    resB = json.loads(pB.stdout)
    hB = HK.array_hashes(fB)
    mA, mB = load(fA[:-4] + ".json"), load(fB[:-4] + ".json")
    per = {k: hA[k]["sha256"] == hB.get(k, {}).get("sha256") for k in hA}
    ok = bool(per) and all(per.values()) and set(hA) == set(hB) and all(r["all_identical"] for r in resB)
    out = {"what": "H6 canary: one chunk run twice on the desktop, bit for bit (PLAN-H-vqe.md H6 row)",
           "label": HK.LABEL, "canary": spec,
           "run_A": {"how": "src/h_chunk.run_chunk in a fresh python process", "wall_s": tA,
                     "chunk_total_s": mA["timing_s"]["total"], "s_per_trajectory": mA["timing_s"]["per_shot"],
                     "init_s": mA["timing_s"]["init"], "peak_rss_MiB": mA["peak_rss_MiB"],
                     "seed_simulator": mA["seed_simulator"], "file": rel(fA), "arrays": hA},
           "run_B": {"how": "scripts/h_run_chunks.py --canary-only <part> (perlmutter/run_chunks.run_canary through "
                            "the patched cpu_chunk, spawned worker)", "wall_s": tB,
                     "chunk_total_s": mB["timing_s"]["total"], "s_per_trajectory": mB["timing_s"]["per_shot"],
                     "init_s": mB["timing_s"]["init"], "peak_rss_MiB": mB["peak_rss_MiB"],
                     "seed_simulator": mB["seed_simulator"], "file": rel(fB), "arrays": hB,
                     "runner_report": resB},
           "arrays_identical": per, "status": "PASS" if ok else "FAIL",
           "rule": "every array of the chunk .npz (w, e, a, b, nf, support, bound) has the same sha256 in both runs",
           "values": {"P0": mA["P0"], "clean_E": mA["clean_E"], "E_ansatz": mA["E_ansatz"],
                      "trajectories": mA["shots"]},
           "machine_note": "desktop cores 13-17 shared with the running H5 queue (ctl workers 4 during the canary)",
           "provenance": HA.provenance()}
    dump(out, CANARY_JSON)
    log(f"canary: {out['status']} ({per}); run A {tA:.1f} s, run B {tB:.1f} s")
    return out


SBATCH_TEXT = r"""#!/bin/bash
# Workstream H (noisy_encodings_skqd_v1), step H6: the noisy VQE cells h_vqe_* on ONE Perlmutter CPU node.
# PROPOSED by scripts/h_perlmutter.py; the coordinator copies it to noisy_encodings_skqd_v1/perlmutter/sbatch/h_vqe_cpu.sbatch
# and the owner adds its sha256 to ALLOWED_SBATCH_SHA256 in ~/skqd-auto/config.
# Same body as noisy_cpu.sbatch except this header and: the runner is scripts/h_run_chunks.py (run_chunks.py with the H
# chunk unit src/h_chunk.py patched in for cells h_vqe_*), job name h-vqe-cpu, log h-vqe-cpu-<jobid>.out.
#SBATCH -A m4135
#SBATCH -C cpu
#SBATCH -q regular
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 256
#SBATCH --exclusive
#SBATCH -t 03:00:00
#SBATCH -J h-vqe-cpu
#SBATCH -o h-vqe-cpu-%j.out
set -uo pipefail
module load python
conda activate "${CONDA_ENV:-skqd}"          # numpy + scipy are enough; qiskit is never imported by the runner
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONUNBUFFERED=1
export SLURM_CPU_BIND=cores OMP_PROC_BIND=spread OMP_PLACES=threads

: "${PARTS:?set PARTS to one or more part files (globs allowed)}"
OUT="${OUT:-$SCRATCH/h_vqe_out}"
RUNDIR="${RUNDIR:-$SCRATCH/noisy_cpu_runs/$SLURM_JOB_ID}"
WORKERS="${WORKERS:-128}"                    # physical cores
DEADLINE="${DEADLINE:-slurm-600}"            # start no chunk predicted to end later than walltime - 600 s
HARD_STOP="${HARD_STOP:-}"                    # abandon in-flight chunks then (default: half the DEADLINE margin)
mkdir -p "$OUT" "$RUNDIR"
echo "[h_vqe_cpu.sbatch $(date -u +%FT%TZ)] job $SLURM_JOB_ID on $(hostname), qos ${SLURM_JOB_QOS:-?}, cpus ${SLURM_CPUS_PER_TASK:-?}," \
     "time left $(squeue -h -j "$SLURM_JOB_ID" -o %L 2>/dev/null || echo '?'), workers $WORKERS, DEADLINE $DEADLINE," \
     "HARD_STOP ${HARD_STOP:-default}, OUT $OUT, RUNDIR $RUNDIR, PARTS $PARTS, commit $(git rev-parse --short HEAD 2>/dev/null || echo '?')"
python -c "import numpy, scipy; print('numpy', numpy.__version__, 'scipy', scipy.__version__)"
# shellcheck disable=SC2086
srun --cpus-per-task="${SLURM_CPUS_PER_TASK:-256}" python -u noisy_encodings_skqd_v1/scripts/h_run_chunks.py $PARTS \
  --out "$OUT" --workers "$WORKERS" --deadline-s "$DEADLINE" ${HARD_STOP:+--hard-stop-s "$HARD_STOP"} \
  --telemetry "$RUNDIR/telemetry.json" --bundle-dir "$RUNDIR/bundles" --run-label "$SLURM_JOB_ID"
RC=$?
echo "h_run_chunks exit code $RC (0 complete, 2 incomplete without failures, 1 failures); outputs:"
echo "  telemetry $RUNDIR/telemetry.json"
echo "  bundles   $RUNDIR/bundles/*.tar.gz"
exit $RC
"""


def node_hour_estimate(parts):
    """Prediction only (plan section 5: node-hours are quoted only after the canary on Perlmutter)."""
    chunks = [c for p in parts.values() for c in p["chunks"]]
    T = sum(c[4] for c in chunks)
    longest = max(c[4] for c in chunks)
    r_df, r_src = _rate_dupflux()
    rows = {}
    for name, r in (("rate_1.0", 1.0), ("rate_dupflux_2x4_measured", r_df), ("rate_twelve_p90", RATE_TWELVE_P90)):
        if r is None:
            continue
        ideal = T * r / (WORKERS_ASSUMED * 3600)
        tail = longest * r / 3600
        rows[name] = {"rate": r, "ideal_parallel_h": ideal, "longest_chunk_h": tail,
                      "node_hours_estimate": max(ideal, tail) + 10 / 60,
                      "rule": "max(total desktop thread-s x rate / (128 x 3600), longest chunk x rate / 3600) + 10 min "
                              "(pool start, canary, stragglers)"}
    canary_scale = None
    if os.path.exists(CANARY_JSON):
        cj = load(CANARY_JSON)
        cell_t = next(c for twoB, var, L, c in perl_cells()
                      if (twoB, var, L) == (CANARY["twoB"], CANARY["var"], CANARY["L"]))
        spt, ntimed, _ = sub_rate(cell_t, CANARY["twoB"], CANARY["device"])
        meas = [cj["run_A"]["s_per_trajectory"], cj["run_B"]["s_per_trajectory"]]
        f = float(np.mean(meas)) / spt
        canary_scale = {"factor": f, "canary_s_per_trajectory_desktop": meas, "timing_json_s_per_trajectory": spt,
                        "timing_json_trajectories_timed": ntimed, "canary_trajectories": cj["values"]["trajectories"],
                        "note": "the desktop canary's trajectories (same cell, other seed) took this factor times the "
                                "H4 timing mean; both rest on 4 trajectories, so it says only that the prediction can "
                                "be several times too low",
                        "per_rate_scaled": {k: {"node_hours_estimate": max(v["ideal_parallel_h"], v["longest_chunk_h"])
                                                * f + 10 / 60} for k, v in rows.items()}}
    return {"desktop_thread_h": T / 3600, "chunks": len(chunks), "longest_chunk_desktop_s": longest,
            "per_rate": rows, "desktop_canary_scaled": canary_scale, "rate_sources": {"rate_dupflux_2x4_measured": r_src,
                                               "rate_twelve_p90": "twelve block engine p90 (parts/twelve...p01)"},
            "caveat": "the desktop seconds rest on 2 to 4 timed trajectories per (sector, device) "
                      "(results/h/noisy/timing.json, heavy-tailed: up to 132 s for one L=3 trajectory); plan section "
                      "5: the canary's measured rate replaces this before the main request is enabled"}


def validate_entry(entry):
    """The autopilot's own checks, run here read-only: validate_request (twice: with the installed driver's
    ALLOWED_RUNNERS, and with this runner added as it must be on Perlmutter), planned_chunks on the parts files, and
    the submit-time check that the sbatch text names the runner."""
    sys.path.insert(0, os.path.join(STUDY, "perlmutter", "auto"))
    import g_autopilot as G
    cfg = dict(G.DEFAULTS)
    cfg.update({"SCRATCH": "/pscratch/sd/d/digonto", "OUT_PREFIX": "/pscratch/sd/d/digonto"})
    res = {"cfg_used": {"SCRATCH": cfg["SCRATCH"], "OUT_PREFIX": cfg["OUT_PREFIX"],
                        "note": "SCRATCH / OUT_PREFIX placeholders for the owner's Perlmutter values"}}
    try:
        G.validate_request(cfg, entry)
        res["with_installed_driver"] = {"valid": True}
    except ValueError as exc:
        res["with_installed_driver"] = {"valid": False, "error": str(exc)}
    saved = G.ALLOWED_RUNNERS
    try:
        G.ALLOWED_RUNNERS = tuple(saved) + (RUNNER,)
        G.validate_request(cfg, entry)
        res["with_runner_allowed"] = {"valid": True, "ALLOWED_RUNNERS": list(G.ALLOWED_RUNNERS)}
    except ValueError as exc:
        res["with_runner_allowed"] = {"valid": False, "error": str(exc)}
    finally:
        G.ALLOWED_RUNNERS = saved
    keys = G.planned_chunks(ROOT, entry)
    res["planned_chunks"] = len(keys)
    with open(SBATCH_PROPOSED) as fh:
        txt = fh.read()
    res["sbatch_names_runner"] = entry["runner"] in txt
    res["sbatch_nodes"] = G.sbatch_nodes(txt)
    res["sbatch_walltime_matches_entry"] = f"-t {entry['walltime']}" in txt
    try:
        txt2 = open(os.path.join(STUDY, "perlmutter", "auto", "requests.json")).read()
        reqs = json.loads(txt2)["requests"]
        ids = [r["id"] for r in reqs]
        res["id_unique_in_current_requests"] = entry["id"] not in ids
        res["fields_used_by_existing_entries"] = sorted({k for r in reqs for k in r})
        res["fields_of_entry_not_in_existing"] = sorted(set(entry) - {k for r in reqs for k in r})
    except (OSError, ValueError) as exc:
        res["requests_json_error"] = repr(exc)
    res["valid_after_runner_allowlisted"] = bool(res["with_runner_allowed"]["valid"] and res["sbatch_names_runner"]
                                                 and res["sbatch_walltime_matches_entry"]
                                                 and res.get("id_unique_in_current_requests", False))
    return res


def git_head():
    return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()


def cmd_entry(parts, entry_id="h_vqe_dupflux_2x4", part_tag="p01", path=ENTRY_JSON, note_extra=""):
    import h_ansatz as HA
    with open(SBATCH_PROPOSED + ".tmp", "w") as fh:
        fh.write(SBATCH_TEXT)
    os.replace(SBATCH_PROPOSED + ".tmp", SBATCH_PROPOSED)
    est = node_hour_estimate(parts)
    head = git_head()
    entry = {"id": entry_id, "enabled": False, "mode": "submit", "commit": head, "runner": RUNNER,
             "sbatch": SBATCH_REPO,
             "parts": [rel(part_path(d, part_tag), ROOT) for d in DEVICES if d in parts],
             "out": "$SCRATCH/h_vqe_out", "walltime": WALLTIME, "max_followups": 2, "followup_mode": "reactive",
             "export_name": entry_id + "_out",
             "note": ("Workstream H step H6 (PLAN-H-vqe.md): noisy VQE, dupflux 2x4 class A v2 "
                      + ", ".join(sorted({c[0] for p in parts.values() for c in p["chunks"]}))
                      + f" on H2-2 and Helios-1, {sum(p['n_chunks'] for p in parts.values())} chunks, "
                      f"{sum(p['shots'] for p in parts.values())} faulty trajectories; predicted "
                      f"{est['desktop_thread_h']:.1f} desktop thread-hours; node-hours only after the canary "
                      "(plan section 5).  OPTIMISTIC FOR VQE.  Disabled until the owner enables it." + note_extra)}
    sb_sha = HK.sha256_file(SBATCH_PROPOSED)
    val = validate_entry(entry)
    out = {"what": "H6 proposed request entry for perlmutter/auto/requests.json (NOT applied; enabled false)",
           "label": HK.LABEL, "entry": entry, "validation": val, "node_hour_estimate": est,
           "proposed_sbatch": {"file": rel(SBATCH_PROPOSED), "sha256": sb_sha, "must_be_copied_to": SBATCH_REPO},
           "actions_before_enabling": [
               "commit the H files (src/h_chunk.py, scripts/h_run_chunks.py, scripts/h_perlmutter.py, "
               "results/h/export/%s/, perlmutter/parts/h_vqe_*.json) and set entry.commit to that full sha (the "
               "current value is HEAD at writing, which does not contain them)" % CELL,
               "copy %s to %s (sha256 %s) and have the owner append that sha256 to ALLOWED_SBATCH_SHA256 in "
               "~/skqd-auto/config on Perlmutter" % (rel(SBATCH_PROPOSED), SBATCH_REPO, sb_sha),
               "the installed driver allows only the runners %s: add %s to ALLOWED_RUNNERS in "
               "perlmutter/auto/g_autopilot.py and re-run install_autopilot.sh (owner); until then "
               "validate_request refuses the entry (validation.with_installed_driver)" % (
                   ", ".join(__import__('g_autopilot').ALLOWED_RUNNERS), RUNNER),
               "owner sets enabled true and pushes; the canary on Perlmutter must be identical "
               "(stopped_canary otherwise); its measured rate replaces the node-hour prediction"],
           "provenance": HA.provenance()}
    dump(out, path)
    log(f"entry {rel(path)}: valid after runner allowlisted {val['valid_after_runner_allowlisted']}; installed "
        f"driver: {val['with_installed_driver']}; planned chunks {val['planned_chunks']}; node-h estimate "
        f"{ {k: round(v['node_hours_estimate'], 2) for k, v in est['per_rate'].items()} }")
    return out


def cmd_remaining(group):
    """Missing desktop chunks of `group` (coordinator: dupflux__4__HD__3 stopped at 6 core-hours) -> part p02 per device
    and a second proposed entry.  Chunk indices, starts and sizes are the desktop plan's (same seeds)."""
    import h_queue as Q
    plan = load(QPLAN)
    state = load(Q.STATE) if os.path.exists(Q.STATE) else {"cells": {}, "groups": {}}
    enc, Lx, var, L = group.split("__")
    if (enc, int(Lx)) != (ENC, LX):
        raise ValueError(f"remaining: only {ENC} 2x{LX} groups go to this package, not {group}")
    man_p = os.path.join(HK.EXPORT_ROOT, CELL, "manifest.json")
    man = load(man_p) if os.path.exists(man_p) else None
    need = {HK.cid_name(tb, var, int(L)) for tb in (0, 2)}
    if man is None or not need <= set(man["cids"]) or man["code_sha256"] != HK.code_hashes():
        cmd_manifest()                              # only when the committed manifest does not cover the group
    parts = {}
    for dev in DEVICES:
        chunks = []
        for c in plan["cells"]:
            if c["group"] != group or c["device"] != dev:
                continue
            for k, start, n, pred in Q.cell_chunks(c, state):
                if not Q.chunk_done(c, k):
                    chunks.append([c["cid"], k, start, n, pred])
        if chunks:
            parts[dev] = build_part(dev, chunks, "p02", {
                "prediction": {"rule": "the desktop queue plan's prediction (results/h/noisy/queue/plan.json)"},
                "desktop_done_note": "chunks of this group finished on the desktop are not listed (same seed rule, "
                                    "merged from both trees)"})
    for dev, p in parts.items():
        dump(p, part_path(dev, "p02"))
        log(f"part {rel(part_path(dev, 'p02'))}: {p['n_chunks']} chunks")
    return cmd_entry(parts, entry_id="h_vqe_dupflux_2x4_hd_l3", part_tag="p02",
                     path=os.path.join(OUTD, "request_entry_hd_l3.json"),
                     note_extra=" Group %s stopped on the desktop at 6 core-hours (coordinator rule)." % group)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["export", "manifest", "parts", "canary", "entry", "remaining", "all"])
    ap.add_argument("--group", default=None)
    a = ap.parse_args()
    os.makedirs(OUTD, exist_ok=True)
    if a.cmd == "remaining":
        cmd_remaining(a.group)
        return 0
    if a.cmd in ("export", "all"):
        cmd_export()
    if a.cmd in ("manifest", "all"):
        cmd_manifest()
    parts = cmd_parts()
    if a.cmd == "parts":
        write_parts(parts)
        return 0
    if a.cmd in ("canary", "all"):
        c = cmd_canary(parts)
        if c["status"] != "PASS":
            return 1
    else:
        for dev in parts:                          # keep a canary block already written
            if os.path.exists(part_path(dev)):
                old = load(part_path(dev))
                if old.get("canary"):
                    parts[dev]["canary"] = old["canary"]
        write_parts(parts)
    if a.cmd in ("entry", "all"):
        cmd_entry(parts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
