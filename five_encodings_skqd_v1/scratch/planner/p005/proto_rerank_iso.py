"""Planner prototype (plan 005): the lsh-diag entries through the OVERLAY's rerank.entry_rows (one fresh guarded worker per build, 8 at a time).
  python proto_rerank_iso.py <entry-id>   -> rr_iso/lsh-diag_<id>.json   (rows with point ids)"""
import json, pathlib, sys, time
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "scratch" / "planner" / "fenc_proto5"))
import fenc  # noqa
from fenc.compress import archive as A, rerank
eid = sys.argv[1]
t0 = time.time()
rows = rerank.entry_rows("lsh-diag", eid, jobs=8)
e = json.loads((A.archive_dir("lsh-diag") / "entries" / f"{eid}.json").read_text())
pathlib.Path("rr_iso").mkdir(exist_ok=True)
pathlib.Path(f"rr_iso/lsh-diag_{eid}.json").write_text(json.dumps(dict(task="lsh-diag", entry=eid, key=e["key"], rows=rows, wall_s=round(time.time() - t0, 1)), indent=1))
print("lsh-diag", eid, len(rows), "rows", round(time.time() - t0, 1), "s")
