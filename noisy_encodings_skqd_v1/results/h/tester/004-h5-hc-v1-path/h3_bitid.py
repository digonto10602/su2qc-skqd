import os, sys, json, subprocess, types, glob
S = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
SC = "/tmp/claude-1000/s/777463290331/scratchpad"
mode = sys.argv[1]
os.environ["H_NOISY_OUTD"] = f"{SC}/bit_{mode}"
for v in ("H_CIRCUITS",): os.environ.pop(v, None)
sys.path.insert(0, S + "/src"); sys.path.insert(0, S + "/scripts")
def load_old(name, relpath, real):
    src = subprocess.check_output(["git", "show", f"HEAD:noisy_encodings_skqd_v1/{relpath}"], cwd=S).decode()
    m = types.ModuleType(name); m.__file__ = real
    sys.modules[name] = m
    exec(compile(src, real, "exec"), m.__dict__)
    return m
if mode == "old":
    load_old("h_noisy", "src/h_noisy.py", S + "/src/h_noisy.py")
    ev = load_old("h_noisy_eval", "scripts/h_noisy_eval.py", S + "/scripts/h_noisy_eval.py")
else:
    import h_noisy_eval as ev
units = sys.argv[2:]
for u in units:
    print(mode, ev.run_unit(u)[:2], flush=True)
