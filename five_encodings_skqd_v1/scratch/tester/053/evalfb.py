import fenc, sys, time, json
from fenc.compress import evaluate as E
t0=time.time(); r=E.evaluate_program(sys.argv[1],"twelve-hop","full"); dt=time.time()-t0
print({k:r[k] for k in ("valid","reason","error","key","metrics") if k in r}, "wall_s", round(dt,2), "build_timeout_s", E.build_timeout_s(9))
r2=E.evaluate_program(sys.argv[1],"twelve-hop","trial"); print("trial", r2.get("valid"), r2.get("reason"))
