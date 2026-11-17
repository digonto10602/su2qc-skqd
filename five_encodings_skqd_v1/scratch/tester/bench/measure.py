"""usage: measure.py out.json logfile -- cmd...   wall time, peak sum-of-RSS of the process tree (psutil poll 0.1 s), peak single-process RSS, children CPU time."""
import sys, time, json, subprocess, psutil, resource, os
out, log = sys.argv[1], sys.argv[2]; cmd = sys.argv[sys.argv.index("--") + 1:]
t0 = time.perf_counter()
with open(log, "w") as fh:
    p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
    pp = psutil.Process(p.pid); peak_sum = 0; peak_one = 0; nproc = 0
    while p.poll() is None:
        try:
            procs = [pp] + pp.children(recursive=True)
            rs = []
            for q in procs:
                try: rs.append(q.memory_info().rss)
                except psutil.Error: pass
            if rs:
                peak_sum = max(peak_sum, sum(rs)); peak_one = max(peak_one, max(rs)); nproc = max(nproc, len(rs))
        except psutil.Error: pass
        time.sleep(0.1)
wall = time.perf_counter() - t0
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
res = {"cmd": cmd, "returncode": p.returncode, "wall_s": wall, "peak_tree_rss_sum_MiB": peak_sum / 2**20, "peak_single_rss_MiB": peak_one / 2**20,
       "max_procs": nproc, "children_cpu_user_s": ru.ru_utime, "children_cpu_sys_s": ru.ru_stime, "ru_maxrss_children_MiB": ru.ru_maxrss / 1024}
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res)); sys.exit(p.returncode)
