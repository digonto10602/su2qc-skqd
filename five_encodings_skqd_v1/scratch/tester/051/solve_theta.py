"""(d) the Z/8 solve / config choice must not depend on theta; (b) timing. usage: solve_theta.py <program> <out.json>"""
import fenc, sys, pathlib, time, json
from su2plaq.compress.evaluate import load_program
from fenc.compress import tasks as T
p = pathlib.Path(sys.argv[1]); mod = load_program(p); task = T.get("twelve-hop")
calls = []
orig = mod.try_config
def spy(*a, **k):
    r = orig(*a, **k); calls.append(r is not None); return r
mod.try_config = spy
res = {}
for c in task.cases("full"):
    ref = None; times = []
    for th in [0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1]:
        calls.clear(); t0 = time.time()
        qc = mod.build(c.context(th)).circuit(); dt = time.time() - t0; times.append(dt)
        gates = [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), None if i.operation.name != "rz" else round(float(i.operation.params[0]) / th, 12) if False else (tuple(round(float(x), 12) for x in i.operation.params) if i.operation.name != "rz" else "rz")) for i in qc.data]
        # rz angle / theta ratios
        rat = [round(float(i.operation.params[0]) / th, 10) for i in qc.data if i.operation.name == "rz"]
        sig = (gates, rat, round(float(qc.global_phase), 12), qc.num_qubits)
        ncalls = len(calls)
        if ref is None: ref = sig; ref_calls = ncalls
        else:
            assert sig == ref, f"theta-dependent structure at {c.key} {th}"
            assert ncalls == ref_calls
    from fenc import counts
    lg = counts.logical(qc)
    res[c.key] = dict(try_config_calls=ref_calls, succeeded_last=calls[-1], build_s=times, max_build_s=max(times), cx=lg["cx"], depth=lg["depth"], wires=qc.num_qubits, n_rz=sum(1 for i in qc.data if i.operation.name == "rz"))
    print(c.key, res[c.key], flush=True)
print("total build time over 3 cases x 1 angle (first angle):", sum(v["build_s"][0] for v in res.values()))
json.dump(res, open(sys.argv[2], "w"), indent=1)
