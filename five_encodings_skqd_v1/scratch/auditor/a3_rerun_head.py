"""Auditor M1: rerun scripts/m1_references.py from a clean 'git archive 8e2553d1' export (src, data/references.json,
study src/scripts/vendor src) and compare with the committed results/models/ks_references.json."""
import importlib.util, json, pathlib, sys
A = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/auditor")
E = pathlib.Path("/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/export_8e2553d1/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("m1_references", E / "scripts" / "m1_references.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
import fenc.paths, skqd; assert str(fenc.paths.STUDY) == str(E) and str(E.parent) in skqd.__file__, (fenc.paths.STUDY, skqd.__file__)
m.OUT = A / "a3_rerun_head.json"; rc = m.main()
new = json.load(open(m.OUT))["cells"]
old = json.load(open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/results/models/ks_references.json"))["cells"]
mx = {k: max([abs(a - b) for a, b in zip(new[k]["energies"], old[k]["energies"])] + [abs(new[k][q] - old[k][q]) for q in ("emax", "W", "dt")]) for k in old}
print("rc", rc, "skqd from", skqd.__file__, "dims equal", all(new[k]["dim"] == old[k]["dim"] for k in old), "max diff", max(mx.values()), json.dumps(mx))
