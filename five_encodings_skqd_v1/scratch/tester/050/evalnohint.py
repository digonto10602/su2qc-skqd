import fenc, json, time, sys
from fenc.compress import evaluate as E
t0 = time.time()
r = E.evaluate_program(sys.argv[1], "spinnet-hop", "full")
print("valid", r["valid"], "reason", r["reason"], "error", r["error"], "key", r["key"], "build_timeout_s", r["build_timeout_s"], "wall_s", r["wall_s"], "total", time.time() - t0)
json.dump({k: r[k] for k in ("valid", "reason", "message", "error", "key", "build_timeout_s", "n_build_jobs", "wall_s")}, open(sys.argv[2], "w"), indent=1)
