"""Workstream C: run work-unit files (lists of A-chunks) in parallel on one CPU node; numpy/scipy only.

  python perlmutter/run_chunks.py PART.json [PART.json ...] --out OUT [--workers N] [--deadline-s S]
                                  [--telemetry T.json] [--solo-first] [--bundle-dir D]

* Every chunk is run by perlmutter/cpu_chunk.run_chunk = A's a_sample.run with the exported circuit (bit for bit
  A's output for the same (cell, device, cid, chunk, start, shots)).  Output tree: OUT/<cell>/<device>/<cid>/cNNN.npz
  + .json, the layout of A's results/campaign/samples/ (scripts/c_merge.py copies it there).
* Resumable: a chunk whose .npz exists is skipped (A's own rule); re-running the same command continues.
* N worker processes (spawn), 1 BLAS/OpenMP thread each.  Chunks are started longest-predicted first (calibration
  mode: shortest first, and only --ramp of them until 3 have finished and the rate is measured); a chunk is started
  only if elapsed + predicted desktop seconds x rate x --safety <= --deadline-s (rate = measured Perlmutter/desktop
  ratio once 3 chunks are done, the part's slowdown_prior before that).
* Hard stop (--hard-stop-s, default deadline + half the slurm margin): in-flight chunks are abandoned and the workers
  terminated before Slurm kills the job; also earlier, when the queue is empty and every in-flight chunk is
  projected (at the measured rate) to end after the hard stop; also on SIGTERM / SIGINT.  Abandoned chunks leave no
  .npz (written last, atomically) and are listed in the telemetry ('killed'); a re-run redoes them.
* Logging: one flushed line per phase and per finished chunk (wall, predicted, rate, worker peak RSS).
  Telemetry is written after the canary, every --telemetry-every-s (60 s), on a stop and at the end.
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
    import resource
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
            "worker_maxrss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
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


def run_canary(canary, out, pool, timeout=None):
    job = {"cell": canary["cell"], "device": canary["device"], "cid": canary["cid"], "chunk": canary["chunk"],
           "start": canary["start"], "shots": canary["shots"], "tag": canary.get("tag", "canary"), "out": out}
    t0 = time.time()
    res = pool.submit(_work, job).result(timeout=timeout)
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


def _slurm_left_s():
    """Remaining walltime of $SLURM_JOB_ID in seconds (squeue %L: [D-]HH:MM:SS, MM:SS, ...)."""
    import subprocess
    left = subprocess.run(["squeue", "-h", "-j", os.environ["SLURM_JOB_ID"], "-o", "%L"], capture_output=True,
                          text=True, check=True, timeout=60).stdout.strip()
    days = 0
    if "-" in left:
        d, left = left.split("-", 1)
        days = int(d)
    f = [int(x) for x in left.split(":")]
    while len(f) < 3:
        f.insert(0, 0)
    return days * 86400 + f[0] * 3600 + f[1] * 60 + f[2]


def parse_deadline(v, left=None):
    """'1234' -> 1234.0 s after the runner's start; 'slurm-M' -> the job's remaining Slurm time minus M s."""
    v = str(v)
    if not v.startswith("slurm-"):
        return float(v)
    left = _slurm_left_s() if left is None else left
    return left - float(v.split("-", 1)[1])


T0 = time.time()


def log(msg):
    print(f"[run_chunks {time.time() - T0:8.1f} s] {msg}", flush=True)


class _Stop(Exception):
    pass


_SIGNAL = {"name": None}


def _on_signal(signum, frame):
    import signal as _s
    _SIGNAL["name"] = _s.Signals(signum).name
    raise _Stop(_SIGNAL["name"])


def _kill_pool(pool):
    """Terminate every worker process now (in-flight chunks are lost; their .npz is never written, so a re-run
    redoes them) and shut the executor down without waiting."""
    procs = list(getattr(pool, "_processes", {}).values())
    for p in procs:
        try:
            p.terminate()
        except Exception as exc:                      # recorded in the log, never silent
            log(f"terminate pid {getattr(p, 'pid', '?')}: {exc!r}")
    for p in procs:
        p.join(5)
    pool.shutdown(wait=False, cancel_futures=True)
    return len(procs)


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    global T0
    import signal
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=None,
                    help="default: physical cores in this process's affinity (128 on a Perlmutter CPU node)")
    ap.add_argument("--deadline-s", default=None,
                    help="no chunk is STARTED unless predicted to end before this: seconds after the start, or "
                         "'slurm-M' = remaining Slurm time minus M s; default: smallest budget_s of the parts")
    ap.add_argument("--hard-stop-s", default=None,
                    help="in-flight chunks are abandoned and the pool terminated at this time (same syntax); "
                         "default: deadline + half the margin to the walltime (slurm-M), else deadline + 300 s")
    ap.add_argument("--calibration", action="store_true",
                    help="shortest chunks first, ramp: start --ramp chunks, measure, then fill (implied by a part "
                         "with \"calibration\": true)")
    ap.add_argument("--ramp", type=int, default=8)
    ap.add_argument("--safety", type=float, default=1.25, help="start check uses predicted x rate x safety")
    ap.add_argument("--telemetry", default=None)
    ap.add_argument("--telemetry-every-s", type=float, default=60.0)
    ap.add_argument("--solo-first", action="store_true")
    ap.add_argument("--bundle-dir", default=None, help="write <part_id>.<run_label>.tar.gz of the chunks made now")
    ap.add_argument("--run-label", default=None)
    a = ap.parse_args(argv)
    T0 = time.time()
    log(f"start pid {os.getpid()} host {platform.node()} python {platform.python_version()} parts {len(a.parts)}")
    phases = {}
    parts = load_parts(a.parts)
    affinity = sorted(os.sched_getaffinity(0))
    n_phys = physical_cores(affinity)
    workers = a.workers or n_phys
    caps = [int(p["max_workers"]) for p in parts if p.get("max_workers")]
    if caps and workers > min(caps):
        log(f"workers {workers} -> {min(caps)} (part max_workers: memory cap)")
        workers = min(caps)
    left = None
    if any(str(x).startswith("slurm-") for x in (a.deadline_s, a.hard_stop_s) if x is not None):
        left = _slurm_left_s()
    deadline = (parse_deadline(a.deadline_s, left) if a.deadline_s is not None
                else min(float(p["budget_s"]) for p in parts))
    if a.hard_stop_s is not None:
        hard_stop = parse_deadline(a.hard_stop_s, left)
    elif a.deadline_s is not None and str(a.deadline_s).startswith("slurm-"):
        hard_stop = deadline + 0.5 * float(str(a.deadline_s).split("-", 1)[1])
    else:
        hard_stop = deadline + 300.0
    hard_stop = max(hard_stop, deadline)
    calib = a.calibration or any(p.get("calibration") for p in parts)
    solo_first = a.solo_first or any(p.get("solo_first") for p in parts)
    prior = max(float(p.get("slowdown_prior", 1.5)) for p in parts)
    label = a.run_label or os.environ.get("SLURM_JOB_ID") or time.strftime("%Y%m%dT%H%M%S")
    log(f"workers {workers} (affinity {len(affinity)} cpus, {n_phys} physical); slurm time left "
        f"{left if left is not None else 'n/a'} s; start-deadline {deadline:.0f} s, hard stop {hard_stop:.0f} s "
        f"after start; calibration mode {calib}; slowdown prior {prior}; safety {a.safety}")
    mem = MemSampler(10.0)
    mem.start()
    st = {"results": [], "failures": [], "not_started": [], "killed": [], "canaries": [], "solo": None,
          "stop_reason": None, "bundles": [], "inflight": {}}
    jobs, existing = [], []

    def snapshot(final=False):
        made = [r for r in st["results"] if not r.get("skipped")]
        shots = sum(r["shots"] for r in made)
        thread_s = sum(r["wall_s"] for r in made)
        pred_s = sum(r["job"]["pred_desktop_s"] for r in made)
        solo = st["solo"]
        pooled = [r for r in made if solo is None or r is not solo]
        rate_pool = (sum(r["wall_s"] for r in pooled) / sum(r["job"]["pred_desktop_s"] for r in pooled)
                     if pooled else None)
        rate_solo = solo["wall_s"] / solo["job"]["pred_desktop_s"] if solo and solo["ok"] else None
        per_part = {}
        for p in parts:
            ids = [(cid, int(ch)) for cid, ch, _, _, _ in p["chunks"]]
            have = [x for x in ids if os.path.exists(C.chunk_file(a.out, p["cell"], p["device"], x[0], x[1],
                                                                   p.get("tag", "")))]
            per_part[p["part_id"]] = {"file": p["_path"], "chunks": len(ids), "present": len(have),
                                      "complete": len(have) == len(ids)}
        now = time.time()
        wall = now - T0
        tel = {
            "what": "perlmutter/run_chunks.py telemetry (RUNBOOK 'Engine and HPC policy': wall, phases, layout, "
                    "s/shot, peak memory; GPU fields null because this is a CPU job); written every "
                    f"{a.telemetry_every_s:.0f} s, after the canary and at the end",
            "final": final, "stop_reason": st["stop_reason"],
            "status_complete": final and all(v["complete"] for v in per_part.values()) and not st["failures"],
            "parts": per_part, "wall_s": wall, "phases_s": dict(phases),
            "deadline_s": deadline, "hard_stop_s": hard_stop, "slurm_left_at_start_s": left,
            "calibration_mode": calib,
            "layout": {"workers": workers, "threads_per_worker": 1, "affinity_cpus": len(affinity),
                       "physical_cores": n_phys, "os_cpu_count": os.cpu_count(), "host": platform.node(),
                       "slurm": _slurm(), "start_method": "spawn"},
            "chunks": {"total": len(jobs), "already_present": len(existing), "run_now": len(made),
                       "skipped_in_worker": sum(1 for r in st["results"] if r.get("skipped")),
                       "failed": len(st["failures"]), "in_flight": len(st["inflight"]),
                       "killed_at_stop": len(st["killed"]), "not_started_deadline": len(st["not_started"])},
            "in_flight": [{"part_id": j["part_id"], "cid": j["cid"], "chunk": j["chunk"],
                           "running_s": now - t_start, "pred_desktop_s": j["pred_desktop_s"]}
                          for j, t_start in st["inflight"].values()],
            "shots_run_now": shots, "thread_seconds": thread_s,
            "simulate_seconds": sum(r["simulate_s"] for r in made),
            "s_per_shot_thread": thread_s / shots if shots else None,
            "s_per_shot_node": wall / shots if shots else None,
            "predicted_desktop_thread_seconds_of_run_chunks": pred_s,
            "rate_perlmutter_over_desktop_prediction": thread_s / pred_s if pred_s else None,
            "slowdown_prior_used": prior,
            "efficiency": {"rate_solo": rate_solo, "rate_pool": rate_pool,
                           "E_p_estimate": (rate_solo / rate_pool) if (rate_solo and rate_pool) else None,
                           "p": workers,
                           "definition": "E(p) = T1 / (p Tp) for independent chunks = (solo seconds per predicted "
                                         "unit) / (pooled seconds per predicted unit)"},
            "memory": {"peak_rss_total_bytes": mem.peak_total, "peak_single_process_hwm_bytes": mem.peak_single_hwm,
                       "min_mem_available_bytes": mem.min_mem_available, "samples": mem.samples, "every_s": 10,
                       "max_worker_maxrss_bytes": max([r.get("worker_maxrss_bytes", 0) for r in made] or [0])},
            "gpu": {"gpus": 0, "peak_gpu_memory": None, "mean_gpu_utilization": None, "reason": "CPU-only job"},
            "canaries": st["canaries"], "bundles": st["bundles"],
            "failures": [{"job": {k: v for k, v in r["job"].items() if k != "out"}, "error": r.get("error")}
                         for r in st["failures"]],
            "killed": [[j["part_id"], j["cid"], j["chunk"], round(run_s, 1)] for j, run_s in st["killed"]],
            "not_started": [[j["part_id"], j["cid"], j["chunk"]] for j in st["not_started"]],
            "per_chunk": [{"part_id": r["job"]["part_id"], "cid": r["job"]["cid"], "chunk": r["job"]["chunk"],
                           "start": r["job"]["start"], "shots": r["shots"], "wall_s": r["wall_s"],
                           "init_s": r["init_s"], "simulate_s": r["simulate_s"], "s_per_shot": r["s_per_shot"],
                           "pred_desktop_s": r["job"]["pred_desktop_s"], "seed_simulator": r["seed_simulator"],
                           "seed_readout": r["seed_readout"], "clean_state_fidelity": r["clean_state_fidelity"],
                           "clean_state_max_abs_dpsi": r["clean_state_max_abs_dpsi"], "pid": r["pid"],
                           "worker_maxrss_bytes": r.get("worker_maxrss_bytes")} for r in made],
            "versions": _versions(), "code_sha256": C.code_hashes(),
            "command": " ".join([sys.executable] + sys.argv),
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if solo:
            tel["solo"] = {k: v for k, v in solo.items() if k != "job"} | {"cid": solo["job"]["cid"],
                                                                             "chunk": solo["job"]["chunk"]}
        return tel

    def write_tel(final=False, why=""):
        if not a.telemetry:
            return None
        tel = snapshot(final)
        os.makedirs(os.path.dirname(os.path.abspath(a.telemetry)), exist_ok=True)
        with open(a.telemetry + ".tmp", "w") as fh:
            json.dump(tel, fh, indent=1)
        os.replace(a.telemetry + ".tmp", a.telemetry)
        log(f"telemetry written ({why}): {tel['chunks']}")
        return tel

    old_handlers = {s_: signal.signal(s_, _on_signal) for s_ in (signal.SIGTERM, signal.SIGINT)}
    pool = None
    try:
        t = time.time()
        for p in parts:
            man = C.verify(p["cell"], p["device"])
            if p.get("engine") and p["engine"] != C.engine_of(man):
                raise RuntimeError(f"{p['part_id']}: part engine {p['engine']} != manifest {C.engine_of(man)}")
        phases["verify_s"] = time.time() - t
        log(f"verify done in {phases['verify_s']:.1f} s (code, spec and export hashes)")
        for p in parts:
            for cid, ch, st_, n, pred in p["chunks"]:
                jobs.append({"cell": p["cell"], "device": p["device"], "cid": cid, "chunk": int(ch),
                             "start": int(st_), "shots": int(n), "tag": p.get("tag", ""), "out": a.out,
                             "pred_desktop_s": float(pred), "part_id": p["part_id"]})
        seen, uniq = set(), []
        for j in jobs:                               # a chunk listed by two parts runs once
            k = (j["cell"], j["device"], j["cid"], j["chunk"], j["tag"])
            if k not in seen:
                seen.add(k)
                uniq.append(j)
        jobs[:] = uniq
        existing[:] = [j for j in jobs if os.path.exists(C.chunk_file(a.out, j["cell"], j["device"], j["cid"],
                                                                        j["chunk"], j["tag"]))]
        ex_keys = {id(j) for j in existing}
        pending = [j for j in jobs if id(j) not in ex_keys]
        pending.sort(key=lambda j: (j["pred_desktop_s"] if calib else -j["pred_desktop_s"]))
        log(f"{len(jobs)} chunks listed, {len(existing)} already present, {len(pending)} to run "
            f"({'shortest' if calib else 'longest'} first); predicted desktop thread-h "
            f"{sum(j['pred_desktop_s'] for j in pending) / 3600:.1f}")
        t = time.time()
        pool = cf.ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn"))
        warm = [pool.submit(os.getpid) for _ in range(workers)]
        cf.wait(warm, timeout=max(1.0, hard_stop - (time.time() - T0)))
        phases["pool_start_s"] = time.time() - t
        log(f"pool started in {phases['pool_start_s']:.1f} s ({len(getattr(pool, '_processes', {}))} processes)")
        t = time.time()
        for p in parts:
            if p.get("canary"):
                c = run_canary(p["canary"], a.out, pool, timeout=max(1.0, hard_stop - (time.time() - T0)))
                st["canaries"].append(c)
                log(f"canary {p['canary']['cid']} c{p['canary']['chunk']} {p['canary']['shots']} shots: "
                    f"{c['wall_s']:.1f} s, arrays identical to the desktop: {c['all_identical']} {c['arrays_identical']}")
        phases["canary_s"] = time.time() - t
        if st["canaries"]:
            write_tel(False, "after canary")
        if solo_first and pending:
            t = time.time()
            j = pending.pop(0)
            r = pool.submit(_work, j).result(timeout=max(1.0, hard_stop - (time.time() - T0)))
            st["solo"] = r
            (st["results"] if r["ok"] else st["failures"]).append(r)
            phases["solo_s"] = time.time() - t
            log(f"solo chunk {j['cid']} c{j['chunk']}: {r['wall_s']:.1f} s")
        t = time.time()
        done = {"pred": 0.0, "wall": 0.0, "n": 0}

        def rate():
            return done["wall"] / done["pred"] if done["n"] >= 3 and done["pred"] > 0 else prior

        queue = list(pending)
        ramp_open = not calib
        last_tel = time.time()
        while queue or st["inflight"]:
            now_rel = time.time() - T0
            limit = workers if ramp_open else min(workers, max(1, a.ramp))
            while queue and len(st["inflight"]) < limit:
                j = None
                for i, cand in enumerate(queue):
                    if now_rel + cand["pred_desktop_s"] * rate() * a.safety <= deadline:
                        j = queue.pop(i)
                        break
                if j is None:
                    st["not_started"] += queue
                    log(f"start-deadline: {len(queue)} chunks not started (rate {rate():.2f}, "
                        f"{deadline - now_rel:.0f} s to the start-deadline)")
                    queue = []
                    break
                st["inflight"][pool.submit(_work, j)] = (j, time.time())
            if not st["inflight"]:
                break
            fin, _ = cf.wait(list(st["inflight"]), timeout=5.0, return_when=cf.FIRST_COMPLETED)
            for f in fin:
                j, t_start = st["inflight"].pop(f)
                try:
                    r = f.result()
                except Exception as exc:              # e.g. BrokenProcessPool: recorded, never swallowed
                    r = {"job": j, "ok": False, "error": f"{type(exc).__name__}: {exc}", "wall_s": time.time() - t_start}
                if r["ok"]:
                    st["results"].append(r)
                    if not r.get("skipped"):
                        done["pred"] += j["pred_desktop_s"]
                        done["wall"] += r["wall_s"]
                        done["n"] += 1
                        log(f"done {j['cid']} c{j['chunk']:03d} {r['shots']} shots wall {r['wall_s']:.1f} s pred "
                            f"{j['pred_desktop_s']:.1f} s rate {r['wall_s'] / j['pred_desktop_s']:.2f} (running "
                            f"{rate():.2f}) worker peak RSS {r.get('worker_maxrss_bytes', 0) / 2**30:.2f} GB; "
                            f"{done['n']} done, {len(st['inflight'])} running, {len(queue)} queued")
                else:
                    st["failures"].append(r)
                    log(f"CHUNK FAILED {j['cid']} c{j['chunk']}: {r.get('error')}")
            if not ramp_open and (done["n"] >= 3 or (not st["inflight"] and queue)):
                ramp_open = True
                log(f"calibration ramp: measured rate {rate():.2f} after {done['n']} chunks; filling to {workers}")
            now_rel = time.time() - T0
            if st["inflight"] and now_rel >= hard_stop:
                st["stop_reason"] = "hard stop reached"
            elif st["inflight"] and not queue and done["n"] >= 3:
                # every in-flight chunk is projected (at the measured rate) to end after the hard stop: stop now
                if all((ts - T0) + jj["pred_desktop_s"] * rate() > hard_stop for jj, ts in st["inflight"].values()):
                    st["stop_reason"] = "all in-flight chunks projected past the hard stop"
            if st["stop_reason"]:
                run_s = time.time()
                st["killed"] = [(jj, run_s - ts) for jj, ts in st["inflight"].values()]
                st["inflight"].clear()
                st["not_started"] += queue
                queue = []
                n = _kill_pool(pool)
                log(f"STOP ({st['stop_reason']}): terminated {n} workers, {len(st['killed'])} chunks abandoned")
                break
            if time.time() - last_tel >= a.telemetry_every_s:
                write_tel(False, "periodic")
                last_tel = time.time()
        phases["pool_s"] = time.time() - t
    except _Stop as exc:
        st["stop_reason"] = f"signal {exc}"
        now = time.time()
        st["killed"] = [(jj, now - ts) for jj, ts in st["inflight"].values()]
        st["inflight"].clear()
        log(f"STOP on {exc}: abandoning {len(st['killed'])} in-flight chunks")
        if pool is not None:
            _kill_pool(pool)
    except cf.TimeoutError:
        st["stop_reason"] = "hard stop reached during pool start / canary / solo"
        log(f"STOP: {st['stop_reason']}")
        if pool is not None:
            _kill_pool(pool)
    except Exception as exc:                          # recorded in the telemetry, then re-raised (never swallowed)
        st["stop_reason"] = f"error {type(exc).__name__}: {exc}"
        log(f"ERROR: {traceback.format_exc()}")
        if pool is not None:
            _kill_pool(pool)
        mem.stop_ev.set()
        write_tel(True, "error")
        raise
    finally:
        for s_, h in old_handlers.items():
            signal.signal(s_, h)
        if pool is not None and st["stop_reason"] is None:
            pool.shutdown(wait=True)
    mem.stop_ev.set()
    mem.sample()
    t = time.time()
    made = [r for r in st["results"] if not r.get("skipped")]
    if a.bundle_dir and made:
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
            st["bundles"].append({"part_id": pid, "path": bp, "chunks": len(js), "sha256": C.sha256_file(bp),
                                  "bytes": os.path.getsize(bp)})
    phases["bundle_s"] = time.time() - t
    tel = write_tel(True, "final") or snapshot(True)
    log(f"end: {len(made)} chunks run, {sum(r['shots'] for r in made)} shots, {len(existing)} present before, "
        f"{len(st['failures'])} failed, {len(st['killed'])} abandoned, {len(st['not_started'])} not started; "
        f"stop reason {st['stop_reason']}; complete={tel['status_complete']}")
    return tel


if __name__ == "__main__":
    tel = main()
    sys.exit(0 if tel["status_complete"] else (2 if not tel["failures"] else 1))
