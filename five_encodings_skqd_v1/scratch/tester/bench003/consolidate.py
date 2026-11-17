import json, re, os, glob, statistics as st
B = os.path.dirname(os.path.abspath(__file__))
out = dict(commit="2ef0b50f", commit_note="HEAD of master at measurement time (src/scripts identical to d3ff0eff; later commits add reports only)", date="2026-11-17",
           machine=dict(host="omnicommander", cpu="12th Gen Intel Core i7-12700KF, 20 logical CPUs", pinned="taskset -c 9-14 (items 3, M1/M2 regress), single cores 10 / 12 / 14 (items 1, 2, 4, proxy)",
                        threads="OMP/OPENBLAS/MKL=1", python="3.12.16 (conda env coding)", gpu="none"),
           seeds=dict(study_SEED=20261116, proxy="numpy default_rng([20261116, shots, c]) for circuit c = 4 i + (k-1); build/sim items deterministic"))
out["item1"] = json.load(open(B + "/bench003_item1_build.json"))["rows"]
out["item2"] = json.load(open(B + "/bench003_item2_scripts.json"))["rows"]
def pt(m):
    t = open(f"{B}/raw/pytest_{m}.log").read()
    dur = re.findall(r"^([\d.]+)s call\s+(\S+)", t, re.M)
    s = re.search(r"(\d+) passed in ([\d.]+)s", t); p = re.search(r"\[peakrun\] exit (\d+) wall ([\d.]+)s peak_rss ([\d.]+) GiB", t)
    return dict(passed=int(s.group(1)), pytest_s=float(s.group(2)), wall_s=float(p.group(2)), peak_rss_GiB=float(p.group(3)), exit=int(p.group(1)), slowest10=[dict(s=float(a), id=b) for a, b in dur])
out["item3"] = dict(cmd='taskset -c 9-14 python peakrun.py tools/pytest-safe -n 3 -q -rfE --durations=10 -m "slow or not slow" tests/acceptance/<m>', m3=pt("m3"), m4=pt("m4"))
rg = []
for r in (1, 2, 3):
    t = open(f"{B}/raw/pytest_m1m2_ns_{r}.log").read(); rg.append(dict(passed=int(re.search(r"(\d+) passed", t).group(1)), wall_s=float(re.search(r"wall ([\d.]+)s", t).group(1)), peak_rss_GiB=float(re.search(r"peak_rss ([\d.]+) GiB", t).group(1))))
out["regress_m1m2_nonslow_n4"] = rg
out["regress_m2_decoder"] = {k: re.findall(r"wall ([\d.]+)s peak_rss ([\d.]+)", open(f"{B}/raw/dec_{k}.txt").read()) for k in ("known", "nosector")}
out["item4"] = json.load(open(B + "/bench003_item4_sim.json"))["rows"]
out["proxy_m5"] = [json.loads(l[5:]) for f in sorted(glob.glob(B + "/raw/proxy_*.out")) for l in open(f) if l.startswith("JSON ")]
out["item5"] = json.load(open(B + "/bench003_item5_projection.json"))
out["phase_probe_2x4"] = [json.loads(l[5:]) for f in sorted(glob.glob(B + "/raw/phase_*.out")) for l in open(f) if l.startswith("JSON ")]
rows = [l.split() for l in open(B + "/busy.log")]
def col(i): return [float(r[i]) for r in rows]
out["busy_log"] = dict(file="busy.log", samples=len(rows), interval_s=4, first=rows[0][0], last=rows[-1][0],
                       **{n: dict(mean=st.mean(col(i)), median=st.median(col(i)), max=max(col(i))) for n, i in (("busy9_14", 2), ("busy15_17", 4), ("busy0_8", 6), ("busy18_19", 8), ("load1", 10))})
json.dump(out, open(B + "/bench003.json", "w"), indent=1)
print("ok", len(json.dumps(out)))
