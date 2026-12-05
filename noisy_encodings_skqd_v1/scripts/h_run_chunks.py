"""Workstream H, step H6: perlmutter/run_chunks.py with the H VQE chunk unit (src/h_chunk.py) installed.

  python scripts/h_run_chunks.py PART.json [...] --out OUT [same options as perlmutter/run_chunks.py]
  python scripts/h_run_chunks.py --canary-only PART.json [...] --out OUT     (desktop bit-check of the canaries)

Identical to perlmutter/run_chunks.py (imported and called UNCHANGED: scheduling, start-deadline, hard stop, canary,
telemetry, bundles) except that four attributes of perlmutter/cpu_chunk are replaced IN MEMORY for cells named
h_vqe_* (every other cell goes to the original functions, after perlmutter/e_format's v2 decoder is installed exactly
as perlmutter/e_run_chunks.py does):
    verify(cell, device)      -> code sha256 (h_chunk.CODE_FILES), noise spec sha256 + params of the device, and the
                                 sha256 of every exported file, against results/h/export/<cell>/manifest.json
    engine_of(manifest)       -> the manifest's engine ('fast' = a_engine.FastEngine)
    run_chunk(...)            -> src/h_chunk.run_chunk (seed rule, arrays and output layout there)
    code_hashes(engine=None)  -> the original hashes plus h_chunk's (telemetry)
The patch is made at import time of THIS file, which the spawned worker processes import as their __mp_main__ before
running any chunk (the mechanism of e_run_chunks.py), so every worker uses it too.  Nothing on disk is changed.
A 'shot' in the runner's telemetry is one faulty trajectory here.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))          # noisy_encodings_skqd_v1/scripts
STUDY = os.path.dirname(HERE)
PERL = os.path.join(STUDY, "perlmutter")
for _p in (PERL, os.path.join(STUDY, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cpu_chunk  # noqa: E402
import e_format  # noqa: E402
import h_chunk  # noqa: E402

MANIFEST_FORMAT = "noisy_encodings_skqd_v1 H VQE Perlmutter manifest v1"


def manifest_path(cell):
    return os.path.join(h_chunk.EXPORT_ROOT, cell, "manifest.json")


def install(C):
    """Install the H dispatch into an imported cpu_chunk module (in memory only).  Idempotent."""
    if getattr(C, "_h_installed", False):
        return C
    orig = {k: getattr(C, k) for k in ("verify", "engine_of", "run_chunk", "code_hashes")}
    checked = {}

    def is_h(cell):
        return str(cell).startswith("h_vqe_")

    def verify(cell, device, man=None):
        if not is_h(cell):
            return orig["verify"](cell, device, man)
        key = (cell, device)
        if key in checked:
            return checked[key]
        with open(manifest_path(cell)) as fh:
            man = json.load(fh)
        if man.get("format") != MANIFEST_FORMAT or man.get("cell") != cell:
            raise RuntimeError(f"{manifest_path(cell)}: not the H manifest of {cell}")
        have = h_chunk.code_hashes()
        bad = {k: (man["code_sha256"].get(k), v) for k, v in have.items() if man["code_sha256"].get(k) != v}
        if bad or set(have) != set(man["code_sha256"]):
            raise RuntimeError(f"H chunk code differs from the manifest (re-run scripts/h_perlmutter.py on the "
                               f"desktop): {bad or sorted(set(have) ^ set(man['code_sha256']))}")
        nm, _ = h_chunk._imports()
        dv = man["noise"].get(device)
        if dv is None:
            raise RuntimeError(f"device {device} not in the manifest of {cell}")
        if nm.spec_sha256(device) != dv["spec_sha256"]:
            raise RuntimeError(f"device spec {nm.spec_path(device)} differs from the manifest")
        if json.loads(json.dumps(nm.params(device))) != dv["params"]:
            raise RuntimeError(f"noise_models.params({device}) differs from the manifest")
        for cid, ent in man["cids"].items():
            d = h_chunk.export_dir(cell, cid)
            for f, s in ent["files"].items():
                if h_chunk.sha256_file(os.path.join(d, f)) != s:
                    raise RuntimeError(f"{d}/{f}: sha256 differs from the manifest")
        checked[key] = man
        return man

    def engine_of(man):
        if man.get("format") == MANIFEST_FORMAT:
            return man["engine"]
        return orig["engine_of"](man)

    def run_chunk(cell, device, cid, chunk, start, shots, out_root, tag=""):
        if not is_h(cell):
            return orig["run_chunk"](cell, device, cid, chunk, start, shots, out_root, tag=tag)
        man = verify(cell, device)
        if cid not in man["cids"]:
            raise RuntimeError(f"{cell} {cid} is not in the manifest")
        return h_chunk.run_chunk(cell, device, cid, int(chunk), int(start), int(shots), out_root, tag=tag)

    def code_hashes(engine=None):
        d = dict(orig["code_hashes"](engine))
        if engine is None:
            d.update(h_chunk.code_hashes())
        return d

    C.verify, C.engine_of, C.run_chunk, C.code_hashes = verify, engine_of, run_chunk, code_hashes
    C._h_installed = True
    return C


e_format.install(cpu_chunk)
install(cpu_chunk)
import run_chunks  # noqa: E402


def canary_only(argv):
    """Run only the canaries of the parts, through run_chunks.run_canary (the runner's own code path, spawned pool of
    one worker), and print the comparison with the expected arrays recorded in each part."""
    import argparse
    import concurrent.futures as cf
    import multiprocessing as mp
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = []
    with cf.ProcessPoolExecutor(1, mp_context=mp.get_context("spawn")) as pool:
        for p in run_chunks.load_parts(a.parts):
            if p.get("canary"):
                run_chunks.C.verify(p["cell"], p["device"])
                c = run_chunks.run_canary(p["canary"], a.out, pool)
                c["part"] = p["_path"]
                res.append(c)
    print(json.dumps(res, indent=1, default=str))
    return 0 if res and all(c["all_identical"] for c in res) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--canary-only":
        sys.exit(canary_only(sys.argv[2:]))
    tel = run_chunks.main()
    sys.exit(0 if tel["status_complete"] else (2 if not tel["failures"] else 1))
