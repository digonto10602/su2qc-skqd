"""bench.py: run each command N times as a fresh child, record wall, user+sys CPU, peak RSS (wait4 rusage of that child), exit code; JSON out."""
import json, os, subprocess, sys, time, hashlib, pathlib, shutil
S = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
OUT = pathlib.Path(S) / "scratch/tester/bench005"
PY = os.path.expanduser("~/miniforge3/envs/coding/bin/python")
def run(cmd):
    t = time.perf_counter()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=S)
    out = p.communicate()[0]
    _, st, ru = os.wait4(p.pid, 0) if False else (None, None, None)
    return time.perf_counter() - t, p.returncode, out.decode()
def run4(cmd):
    t = time.perf_counter()
    r, w = os.pipe()
    p = subprocess.Popen(cmd, stdout=w, stderr=subprocess.STDOUT, cwd=S); os.close(w)
    buf = b""
    while True:
        c = os.read(r, 65536)
        if not c: break
        buf += c
    _, st, ru = os.wait4(p.pid, 0)
    dt = time.perf_counter() - t
    return dict(wall_s=dt, rc=os.waitstatus_to_exitcode(st), user_s=ru.ru_utime, sys_s=ru.ru_stime, peak_rss_gib=ru.ru_maxrss/1048576, stdout=buf.decode().strip())
def tree_hash(d):
    d = pathlib.Path(d)
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}
N = 5
res = {"commit": subprocess.check_output(["git","rev-parse","--short","HEAD"],cwd=S,text=True).strip(), "n": N, "render": [], "check": [], "tests": []}
hashes = []
for i in range(N):
    d = OUT / f"render_{i}"
    if d.exists(): shutil.rmtree(d)
    r = run4([PY, "scripts/m6_report.py", "--out", str(d)]); r["i"] = i; res["render"].append(r); hashes.append(tree_hash(d))
res["render_identical_across_repeats"] = all(h == hashes[0] for h in hashes)
res["n_files"] = len(hashes[0])
for i in range(N):
    r = run4([PY, "scripts/m6_report.py", "--check", "--out", str(pathlib.Path(S)/"results/report")]); r["i"] = i; res["check"].append(r)
# committed report vs fresh render
com = tree_hash(pathlib.Path(S)/"results/report")
res["render_equals_committed"] = com == hashes[0]
res["render_hashes"] = hashes[0]
json.dump(res, open(OUT/"bench005_m6.json","w"), indent=1)
import statistics as s
for k in ("render","check"):
    w=[r["wall_s"] for r in res[k]]; m=[r["peak_rss_gib"] for r in res[k]]
    print(k, "median %.3f min %.3f max %.3f s; peak rss max %.3f GiB; rc %s" % (s.median(w),min(w),max(w),max(m),[r["rc"] for r in res[k]]))
print("identical across repeats:", res["render_identical_across_repeats"], "files", res["n_files"], "equals committed:", res["render_equals_committed"])
print(res["check"][0]["stdout"])
