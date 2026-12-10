"""Round 4 (2026-12-08): remove the two spinnet-bulk entries that were rejected only because an X1 worker was
OOM-killed (signal 9) inside the 17 GiB scope, so that the resumed round re-evaluates them (owner request
2026-12-08 "restart those cases").  Backup of the archive first; the programs themselves are untouched."""
import json, pathlib, shutil, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
import hc_common as C
root = pathlib.Path(__file__).resolve().parents[3] / "compress_h" / "archive" / "spinnet-bulk"
ids = ["r04-finish-004", "r04-termresynth-004"]
bak = root.parent.parent.parent / "results" / "hc" / "archive_backup" / f"spinnet-bulk-pre-oom-rerun-{time.strftime('%Y%m%dT%H%M%S')}"
shutil.copytree(root, bak)
ix = json.loads((root / "index.json").read_text())
rows = {r["id"]: r for r in ix}
for i in ids:
    assert rows[i]["valid"] is False and rows[i]["reason"] == "build_error", rows[i]
    e = json.loads((root / "entries" / f"{i}.json").read_text())
    assert "signal 9" in json.dumps(e), f"{i}: no signal-9 message in the entry"
ix = [r for r in ix if r["id"] not in ids]
C.dump(ix, root / "index.json")
lp = json.loads((root / "loop.json").read_text())
r4 = next(r for r in lp["rounds"] if r["round"] == 4)
for i in ids:
    assert all(not d["decision"].startswith("adopted") for d in r4["decisions"][i])
    r4["entries"].remove(i); del r4["decisions"][i]
    lp["families"][i.split("-")[1]]["entries"].remove(i)
    lp["runs_used"] -= 1
    (root / "entries" / f"{i}.json").unlink()
assert not any(i in v for v in lp["adopted"].values() for i in ids)
C.dump(lp, root / "loop.json")
print("backup", bak); print("removed", ids, "runs_used", lp["runs_used"])
