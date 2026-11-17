import json, sys, pathlib
S = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
IGN = ("wall", "provenance", "timestamp", "time_s", "_s")
def skip(k): return k == "provenance" or k.startswith("wall") or k.endswith("wall_s") or k in ("wall_s", "elapsed_s")
def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if skip(k): continue
            if k not in a or k not in b: out.append((path + "/" + k, "missing", None)); continue
            walk(a[k], b[k], path + "/" + k, out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, f"{path}[{i}]", out)
    else:
        if a != b:
            out.append((path, a, b))
for rel in ("counts/general_spinnet_2x4.json", "verify/general_spinnet_2x4.json", "counts/compressed_spinnet_2x4.json",
            "verify/compressed_spinnet_2x4.json"):
    a = json.load(open(S / "results" / rel)); b = json.load(open(S / "scratch/builder5/counts_2x4_out" / rel))
    out = []; walk(a, b, "", out)
    print(rel, "differences:", len(out))
    for p, x, y in out[:12]: print("   ", p, x, "->", y)
