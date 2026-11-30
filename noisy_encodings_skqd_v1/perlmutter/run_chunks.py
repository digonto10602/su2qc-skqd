"""Workstream C: run work-unit files (lists of A-chunks) in parallel on one CPU node; numpy/scipy only.

  python perlmutter/run_chunks.py PART.json [PART.json ...] --out OUT [--workers N] [--deadline-s S]
                                  [--telemetry T.json] [--solo-first] [--bundle-dir D]

* Every chunk is run by perlmutter/cpu_chunk.run_chunk = A's a_sample.run with the exported circuit (bit for bit
  A's output for the same (cell, device, cid, chunk, start, shots)).  Output tree: OUT/<cell>/<device>/<cid>/cNNN.npz
  + .json, the layout of A's results/campaign/samples/ (scripts/c_merge.py copies it there).
* Resumable: a chunk whose .npz exists is skipped (A's own rule); re-running the same command continues.
* N worker processes (spawn), 1 BLAS/OpenMP thread each.  Chunks are started longest-predicted first; a chunk is
  started only if elapsed + its estimated time <= --deadline-s (estimate = predicted desktop seconds x the measured
  Perlmutter/desktop rate once 3 chunks are done, x the part's slowdown_prior before that).  Chunks left out are
  listed as not_started; the part is then incomplete and a re-run finishes it.
* --solo-first runs the first pending chunk alone before the pool starts: its rate against the pooled rate gives the
  per-worker efficiency E(p) = rate_1 / rate_p (RUNBOOK "Measure before scaling"; p = workers on one node).
* A part may carry a canary: a short chunk under tag 'canary' whose desktop output hashes (A's own code path,
  scripts/c_bitcheck.py) are in the part file; it is run first and compared array by array.
* Telemetry JSON (RUNBOOK "Engine and HPC policy"): wall time, per-phase timings, cores / workers / Slurm layout,
  s/shot, peak memory (sum of RSS over the process tree, sampled every 10 s, and the largest single-process VmHWM),
  GPU fields null (CPU job), seeds, package versions, per-chunk timings, failures with tracebacks.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse  # noqa: E402
import concurrent.futures as cf  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import multiprocessing as mp  # noqa: E402
import platform  # noqa: E402
import sys  # noqa: E402
import tarfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import cpu_chunk as C  # noqa: E402


# ------------------------------------------------------------------------------------------------ worker
def _work(job):
    """job = dict(cell, device, cid, chunk, start, shots, tag, out).  Runs in a worker process."""
    t0 = time.time()
    try:
        meta = C.run_chunk(job["cell"], job["device"], job["cid"], job["chunk"], job["start"], job["shots"],
                           job["out"], tag=job.get("tag", ""))
    except Exception:
        return {"job": job, "ok": False, "error": traceback.format_exc(), "wall_s": time.time() - t0,
                "pid": os.getpid()}
    if meta is None:
        return {"job": job, "ok": True, "skipped": True, "wall_s": time.time() - t0, "pid": os.getpid()}
    return {"job": job, "ok": True, "skipped": False, "wall_s": time.time() - t0, "pid": os.getpid(),
            "shots": meta["shots"], "init_s": meta["timing_s"]["init"], "simulate_s": meta["timing_s"]["simulate"],
            "s_per_shot": meta["timing_s"]["per_shot"], "seed_simulator": meta["seed_simulator"],
            "seed_readout": meta["seed_readout"], "clean_state_fidelity": meta["clean_state_fidelity"],
            "clean_state_max_abs_dpsi": meta["clean_state_max_abs_dpsi"],
            "fault_free_fraction": meta["fault_free_fraction"], "prune_bound_max": meta["prune_bound_max"]}


# ------------------------------------------------------------------------------------------------ memory sampler
class MemSampler(threading.Thread):
    """Every `every` s: sum of VmRSS over this process and all its descendants; max VmHWM of any one of them."""

    def __init__(self, every=10.0):
        super().__init__(daemon=True)
        self.every, self.stop_ev = every, threading.Event()
        self.peak_total = 0
        self.peak_single_hwm = 0
        self.samples = 0
        self.min_mem_available = None

    @staticmethod
    def _tree(root):
        kids = {}
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                with open(f"/proc/{d}/stat") as fh:
                    st = fh.read()
                ppid = int(st.rsplit(")", 1)[1].split()[1])
                kids.setdefault(ppid, []).append(int(d))
            except (OSError, ValueError, IndexError):
                continue
        out, todo = [], [root]
        while todo:
            p = todo.pop()
            out.append(p)
            todo += kids.get(p, [])
        return out

    @staticmethod
    def _status(pid):
        rss = hwm = 0
        try:
            with open(f"/proc/{pid}/status") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        rss = int(line.split()[1]) * 1024
                    elif line.startswith("VmHWM:"):
                        hwm = int(line.split()[1]) * 1024
        except OSError:
            pass
        return rss, hwm

    def sample(self):
        tot = 0
        for p in self._tree(os.getpid()):
            rss, hwm = self._status(p)
            tot += rss
            self.peak_single_hwm = max(self.peak_single_hwm, hwm)
        self.peak_total = max(self.peak_total, tot)
        self.samples += 1
        try:
            with open("/proc/meminfo") as fh:
                for line in fh:
                    if line.startswith("MemAvailable:"):
                        v = int(line.split()[1]) * 1024
                        self.min_mem_available = v if self.min_mem_available is None else min(self.min_mem_available, v)
        except OSError:
            pass

    def run(self):
        while not self.stop_ev.is_set():
            self.sample()
            self.stop_ev.wait(self.every)


# ------------------------------------------------------------------------------------------------ helpers
def load_parts(paths):
    parts = []
    for p in paths:
        with open(p) as fh:
            d = json.load(fh)
        d["_path"] = p
        parts.append(d)
    return parts


def _versions():
    d = {"python": platform.python_version(), "executable": sys.executable}
    for m in ("numpy", "scipy", "qiskit"):
        try:
            d[m] = __import__(m).__version__
        except Exception as exc:
            d[m] = f"not importable: {type(exc).__name__}"
    return d


def _slurm():
    keys = ("SLURM_JOB_ID", "SLURM_JOB_NAME", "SLURM_JOB_PARTITION", "SLURM_JOB_QOS", "SLURM_JOB_ACCOUNT",
            "SLURM_NNODES", "SLURM_NTASKS", "SLURM_CPUS_PER_TASK", "SLURM_CPUS_ON_NODE", "SLURM_JOB_CPUS_PER_NODE",
            "SLURM_CPU_BIND", "SLURM_JOB_NODELIST", "SLURM_CLUSTER_NAME", "SLURM_CONSTRAINT")
    return {k: os.environ.get(k) for k in keys}


def array_hashes(npz_path):
    import numpy as np
    z = np.load(npz_path)
    return {k: {"dtype": str(z[k].dtype), "len": int(z[k].shape[0]),
                "sha256": hashlib.sha256(np.ascontiguousarray(z[k]).tobytes()).hexdigest()} for k in sorted(z.files)}


def run_canary(canary, out, pool):
    job = {"cell": canary["cell"], "device": canary["device"], "cid": canary["cid"], "chunk": canary["chunk"],
           "start": canary["start"], "shots": canary["shots"], "tag": canary.get("tag", "canary"), "out": out}
    t0 = time.time()
    res = pool.submit(_work, job).result()
    path = C.chunk_file(out, job["cell"], job["device"], job["cid"], job["chunk"], job["tag"])
    got = array_hashes(path) if os.path.exists(path) else {}
    exp = canary["expected_arrays"]
    per = {k: (got.get(k, {}).get("sha256") == v["sha256"]) for k, v in exp.items()}
    return {"job": {k: v for k, v in job.items() if k != "out"}, "worker": res, "wall_s": time.time() - t0,
            "arrays_identical": per, "all_identical": bool(per) and all(per.values()),
            "integer_arrays_identical": all(per[k] for k in ("post", "nf", "anc") if k in per),
            "expected_from": canary.get("expected_from")}


def physical_cores(cpus):
    """Number of distinct physical cores among the logical CPUs `cpus` (sysfs thread_siblings_list)."""
    seen = set()
    for c in cpus:
        try:
            with open(f"/sys/devices/system/cpu/cpu{c}/topology/thread_siblings_list") as fh:
                seen.add(fh.read().strip())
        except OSError:
            seen.add(str(c))
    return len(seen)


def parse_deadline(v):
    """'1234' -> 1234.0; 'slurm-600' -> remaining time of $SLURM_JOB_ID (squeue %L) minus 600 s."""
    v = str(v)
    if not v.startswith("slurm-"):
        return float(v)
    import subprocess
    left = subprocess.run(["squeue", "-h", "-j", os.environ["SLURM_JOB_ID"], "-o", "%L"], capture_output=True,
                          text=True, check=True).stdout.strip()
    days = 0
    if "-" in left:
        d, left = left.split("-", 1)
        days = int(d)
    f = [int(x) for x in left.split(":")]
    while len(f) < 3:
        f.insert(0, 0)
    return days * 86400 + f[0] * 3600 + f[1] * 60 + f[2] - float(v.split("-", 1)[1])


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=None,
                    help="default: physical cores in this process's affinity (128 on a Perlmutter CPU node)")
    ap.add_argument("--deadline-s", default=None,
                    help="seconds, or 'slurm-M' = the job's remaining Slurm time minus M s; default: smallest budget_s")
    ap.add_argument("--telemetry", default=None)
    ap.add_argument("--solo-first", action="store_true")
    ap.add_argument("--bundle-dir", default=None, help="write <part_id>.<run_label>.tar.gz of the chunks made now")
    ap.add_argument("--run-label", default=None)
    a = ap.parse_args(argv)
    T0 = time.time()
    phases = {}
    parts = load_parts(a.parts)
    affinity = sorted(os.sched_getaffinity(0))
    n_phys = physical_cores(affinity)
    workers = a.workers or n_phys
    caps = [int(p["max_workers"]) for p in parts if p.get("max_workers")]
    if caps and workers > min(caps):
        print(f"run_chunks: workers {workers} -> {min(caps)} (part max_workers: memory cap)", flush=True)
        workers = min(caps)
    deadline = parse_deadline(a.deadline_s) if a.deadline_s is not None else min(float(p["budget_s"]) for p in parts)
    solo_first = a.solo_first or any(p.get("solo_first") for p in parts)
    prior = max(float(p.get("slowdown_prior", 1.5)) for p in parts)
    label = a.run_label or os.environ.get("SLURM_JOB_ID") or time.strftime("%Y%m%dT%H%M%S")
    mem = MemSampler(10.0)
    mem.start()

    # phase verify: code / spec / circuit-file hashes against every manifest
    t = time.time()
    for p in parts:
        man = C.verify(p["cell"], p["device"])
        if p.get("engine") and p["engine"] != C.engine_of(man):
            raise RuntimeError(f"{p['part_id']}: part engine {p['engine']} != manifest engine {C.engine_of(man)}")
    phases["verify_s"] = time.time() - t

    jobs = []
    for p in parts:
        for cid, ch, st, n, pred in p["chunks"]:
            jobs.append({"cell": p["cell"], "device": p["device"], "cid": cid, "chunk": int(ch), "start": int(st),
                         "shots": int(n), "tag": p.get("tag", ""), "out": a.out, "pred_desktop_s": float(pred),
                         "part_id": p["part_id"]})
    existing = [j for j in jobs if os.path.exists(C.chunk_file(a.out, j["cell"], j["device"], j["cid"], j["chunk"],
                                                               j["tag"]))]
    pending = [j for j in jobs if j not in existing]
    pending.sort(key=lambda j: -j["pred_desktop_s"])
    results, failures, not_started = [], [], []
    canaries = []
    solo = None
    ctx = mp.get_context("spawn")
    with cf.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        t = time.time()
        warm = [pool.submit(os.getpid) for _ in range(workers)]     # start every worker before timing anything
        cf.wait(warm)
        phases["pool_start_s"] = time.time() - t
        t = time.time()
        for p in parts:
            if p.get("canary"):
                canaries.append(run_canary(p["canary"], a.out, pool))
        phases["canary_s"] = time.time() - t
        if solo_first and pending:
            t = time.time()
            j = pending.pop(0)
            r = pool.submit(_work, j).result()
            solo = r
            (results if r["ok"] else failures).append(r)
            phases["solo_s"] = time.time() - t
        t = time.time()
        inflight = {}
        done_pred = done_wall = 0.0
        n_done = 0

        def rate():
            return done_wall / done_pred if n_done >= 3 and done_pred > 0 else prior

        queue = list(pending)
        while queue or inflight:
            while queue and len(inflight) < workers:
                j = None
                for i, cand in enumerate(queue):
                    if (time.time() - T0) + cand["pred_desktop_s"] * rate() <= deadline:
                        j = queue.pop(i)
                        break
                if j is None:
                    not_started += queue
                    queue = []
                    break
                inflight[pool.submit(_work, j)] = j
            if not inflight:
                break
            fin, _ = cf.wait(list(inflight), return_when=cf.FIRST_COMPLETED)
            for f in fin:
                j = inflight.pop(f)
                r = f.result()
                if r["ok"]:
                    results.append(r)
                    if not r.get("skipped"):
                        done_pred += j["pred_desktop_s"]
                        done_wall += r["wall_s"]
                        n_done += 1
                else:
                    failures.append(r)
                    print("CHUNK FAILED", j["cell"], j["device"], j["cid"], j["chunk"], r["error"], flush=True)
        phases["pool_s"] = time.time() - t
    mem.stop_ev.set()
    mem.sample()

    made = [r for r in results if not r.get("skipped")]
    shots = sum(r["shots"] for r in made)
    thread_s = sum(r["wall_s"] for r in made)
    sim_s = sum(r["simulate_s"] for r in made)
    pred_s = sum(r["job"]["pred_desktop_s"] for r in made)
    pooled = [r for r in made if solo is None or r is not solo]
    rate_pool = (sum(r["wall_s"] for r in pooled) / sum(r["job"]["pred_desktop_s"] for r in pooled)
                 if pooled else None)
    rate_solo = solo["wall_s"] / solo["job"]["pred_desktop_s"] if solo and solo["ok"] else None
    t = time.time()
    bundles = []
    if a.bundle_dir:
        os.makedirs(a.bundle_dir, exist_ok=True)
        by_part = {}
        for r in made:
            by_part.setdefault(r["job"]["part_id"], []).append(r["job"])
        for pid, js in by_part.items():
            bp = os.path.join(a.bundle_dir, f"{pid}.{label}.tar.gz")
            with tarfile.open(bp + ".tmp", "w:gz") as tf:
                for j in sorted(js, key=lambda j: (j["cid"], j["chunk"])):
                    f = C.chunk_file(a.out, j["cell"], j["device"], j["cid"], j["chunk"], j["tag"])
                    for ext in (".npz", ".json"):
                        tf.add(f[:-4] + ext, arcname=os.path.relpath(f[:-4] + ext, a.out))
            os.replace(bp + ".tmp", bp)
            bundles.append({"part_id": pid, "path": bp, "chunks": len(js), "sha256": C.sha256_file(bp),
                            "bytes": os.path.getsize(bp)})
    phases["bundle_s"] = time.time() - t
    per_part = {}
    for p in parts:
        ids = [(cid, int(ch)) for cid, ch, _, _, _ in p["chunks"]]
        have = [x for x in ids if os.path.exists(C.chunk_file(a.out, p["cell"], p["device"], x[0], x[1],
                                                               p.get("tag", "")))]
        per_part[p["part_id"]] = {"file": p["_path"], "chunks": len(ids), "present_after_run": len(have),
                                  "complete": len(have) == len(ids)}
    wall = time.time() - T0
    tel = {
        "what": "perlmutter/run_chunks.py telemetry (RUNBOOK 'Engine and HPC policy': wall, phases, layout, s/shot, "
                "peak memory; GPU fields null because this is a CPU job)",
        "status_complete": all(v["complete"] for v in per_part.values()) and not failures,
        "parts": per_part,
        "wall_s": wall, "phases_s": phases, "deadline_s": deadline,
        "layout": {"workers": workers, "threads_per_worker": 1, "affinity_cpus": len(affinity), "physical_cores": n_phys,
                   "os_cpu_count": os.cpu_count(), "host": platform.node(), "slurm": _slurm(),
                   "start_method": "spawn"},
        "chunks": {"total": len(jobs), "already_present": len(existing), "run_now": len(made),
                   "skipped_in_worker": sum(1 for r in results if r.get("skipped")),
                   "failed": len(failures), "not_started_deadline": len(not_started)},
        "shots_run_now": shots,
        "thread_seconds": thread_s, "simulate_seconds": sim_s,
        "s_per_shot_thread": thread_s / shots if shots else None,
        "s_per_shot_node": wall / shots if shots else None,
        "shots_per_node_hour": shots / (phases.get("pool_s", wall) / 3600) if shots else None,
        "predicted_desktop_thread_seconds_of_run_chunks": pred_s,
        "rate_perlmutter_over_desktop_prediction": thread_s / pred_s if pred_s else None,
        "slowdown_prior_used": prior,
        "efficiency": {"rate_solo": rate_solo, "rate_pool": rate_pool,
                       "E_p_estimate": (rate_solo / rate_pool) if (rate_solo and rate_pool) else None,
                       "p": workers,
                       "definition": "E(p) = T1 / (p Tp) for independent chunks = (solo seconds per predicted unit) / "
                                     "(pooled seconds per predicted unit); prediction normalises chunk sizes"},
        "memory": {"peak_rss_total_bytes": mem.peak_total, "peak_single_process_hwm_bytes": mem.peak_single_hwm,
                   "min_mem_available_bytes": mem.min_mem_available, "samples": mem.samples, "every_s": 10},
        "gpu": {"gpus": 0, "peak_gpu_memory": None, "mean_gpu_utilization": None, "reason": "CPU-only job"},
        "canaries": canaries,
        "bundles": bundles,
        "failures": [{"job": {k: v for k, v in r["job"].items() if k != "out"}, "error": r["error"]}
                     for r in failures],
        "not_started": [[j["part_id"], j["cid"], j["chunk"]] for j in not_started],
        "per_chunk": [{"part_id": r["job"]["part_id"], "cid": r["job"]["cid"], "chunk": r["job"]["chunk"],
                       "start": r["job"]["start"], "shots": r["shots"], "wall_s": r["wall_s"], "init_s": r["init_s"],
                       "simulate_s": r["simulate_s"], "s_per_shot": r["s_per_shot"],
                       "pred_desktop_s": r["job"]["pred_desktop_s"], "seed_simulator": r["seed_simulator"],
                       "seed_readout": r["seed_readout"], "clean_state_fidelity": r["clean_state_fidelity"],
                       "clean_state_max_abs_dpsi": r["clean_state_max_abs_dpsi"], "pid": r["pid"]} for r in made],
        "versions": _versions(),
        "code_sha256": C.code_hashes(),
        "command": " ".join([sys.executable] + sys.argv),
        "utc_end": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if solo:
        tel["solo"] = {k: v for k, v in solo.items() if k != "job"} | {"cid": solo["job"]["cid"],
                                                                         "chunk": solo["job"]["chunk"]}
    if a.telemetry:
        os.makedirs(os.path.dirname(os.path.abspath(a.telemetry)), exist_ok=True)
        with open(a.telemetry + ".tmp", "w") as fh:
            json.dump(tel, fh, indent=1)
        os.replace(a.telemetry + ".tmp", a.telemetry)
    print(f"run_chunks: {len(made)} chunks run, {shots} shots, {len(existing)} present before, {len(failures)} failed, "
          f"{len(not_started)} not started; wall {wall:.0f} s; complete={tel['status_complete']}", flush=True)
    return tel


if __name__ == "__main__":
    tel = main()
    sys.exit(0 if tel["status_complete"] else (2 if not tel["failures"] else 1))
