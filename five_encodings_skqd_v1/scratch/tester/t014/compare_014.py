import json, pathlib
S = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
new = S/"scratch/tester/t014/decoder_out"; old = S/"results/decoder"
SKIP = {"wall_s", "wall_s_total", "provenance"}
def strip(x):
    if isinstance(x, dict): return {k: strip(v) for k, v in x.items() if k not in SKIP}
    return x
res = {}
for f in sorted(new.glob("*.json")):
    n = json.load(open(f)); o = json.load(open(old/f.name))
    print(f.name, "mode", n["mode"], "status", n["status"], "old keys has mode:", "mode" in o, "provenance_errors:", n["provenance"].get("provenance_errors"))
    for sec in n["sectors"]:
        a, b = n["sectors"][sec], o["sectors"][sec]
        common = [k for k in ("n_qubits","dim","n_strings","strings_tested","flips","detected","detected_by","detected_fraction","random_acceptance") if k in a and k in b]
        diff = [k for k in common if a[k] != b[k]]
        print("  ", sec, a["mode"], "identical on core keys" if not diff else f"DIFF {diff}", "| new flips", a["flips"], "old flips", b["flips"], "| new det frac", a["detected_fraction"], "old", b["detected_fraction"], "| stderr", a.get("detected_fraction_stderr"))
