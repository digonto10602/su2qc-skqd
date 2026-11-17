import sys, importlib.util
sys.path.insert(0, "src")
import fenc
spec = importlib.util.spec_from_file_location("m4c", "scripts/m4_counts.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class O: dry_run=True
PROV={"git_dirty_study": False, "provenance_errors": []}
m.F2_ID = "r05-F2-NOPE"
try:
    doc = m.run_f2005(2, O, PROV); print("NOT RAISED", doc["rows"][0]["none"])
except ValueError as e:
    print("propagated ValueError:", str(e)[:100])
except Exception as e:
    print("other exception", type(e), str(e)[:100])
