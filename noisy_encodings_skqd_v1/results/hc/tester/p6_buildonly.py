"""Build-only helper: python p6_buildonly.py u1-2x3 | 2x4 <enc...> ; jobs as in p6_run."""
import sys, os, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p6_lib as P, p6_run as R
which = sys.argv[1]
workers = int(sys.argv[2])
encs = sys.argv[3:] or list(R.ENCS)
jobs = R.u1_jobs(3) if which == "u1-2x3" else R.jobs_2x4(encs)
t0 = time.time()
r = P.build_many(jobs, workers)
P.dump({"provenance": P.provenance(phase="build-" + which), "n_jobs": len(jobs), "wall_s": time.time() - t0, "jobs": [{k: v for k, v in j.items()} for j in jobs], "builds": r},
       os.path.join(HERE, f"p6_build_{which}_{'_'.join(encs) if which != 'u1-2x3' else 'all'}.json"))
print("built", len(r), "in", round(time.time() - t0), "s")
