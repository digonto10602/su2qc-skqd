"""Workstream H: import the Perlmutter noisy-VQE chunks of the 2x4 duplicated-flux cells (jobs 62826485, 62826486) and
complete the cells with the existing desktop merge code (scripts/h_queue.merge_cell, imported UNCHANGED).

The exported tarballs came from the git branch origin/perlmutter-results (untrusted data).  They are unpacked by hand
into results/h/perlmutter/import/<request>/extract/ (own empty directory); this script only READS them (run it with
`python -I`), never executes anything from them.

  python -I scripts/h_import_perlmutter.py verify              read-only checks -> results/h/perlmutter/import/verify.json
  python -I scripts/h_import_perlmutter.py bitcheck DIR [...]  arrays of chunks recomputed on the desktop (DIR = out root of
                                                               h_chunk.run_chunk) vs the imported ones, array by array
  python -I scripts/h_import_perlmutter.py merge --date D      copy the verified chunks into results/h/noisy/chunks (never
                                                               overwrites), back up the 4 partial cells as
                                                               <cell>.json.partial-D, merge the 12 cells, rewrite
                                                               results/h/noisy/h5_summary.json (old one saved as
                                                               h5_summary.prev-D.json)
N4 doubling request (job of h_vqe_dupflux_2x4_n4, scripts/h_n4_package.py):
  python -I scripts/h_import_perlmutter.py unpack [--ref origin/perlmutter-results]   git cat-file + sha256 + safe unpack
  python -I scripts/h_import_perlmutter.py n4-verify | n4-bitcheck DIR | n4-merge --date D
  (n4-merge: verify, copy the p03 chunks into results/h/noisy/chunks, back up each cell as <cell>.json.pre-n4-D,
  merge into the same cells with N_f 800, N4 rule of the plan: PASS if se(E_PS) <= 0.2, else FLAGGED; h5_summary.json
  rewritten, old one saved as h5_summary.prev-n4-D.json)
Checks of `verify` (any failure -> exit 1, nothing is merged): sha256 of the tarballs vs manifest.json; the chunk set
equals the set of chunks of the part files p01/p02 (no gap, no duplicate, no extra); per chunk: identity, start and
trajectory count of the part, seed = crc32 rule, noise-spec sha256, code sha256 and export-file sha256 of
results/h/export/h_vqe_dupflux_2x4/manifest.json, array shapes, finite, nf >= 1; clean state and P0 identical within a
cell and (HD L3) identical to the desktop chunks of the same cell; no overlap with the desktop chunks; desktop + Perlmutter
chunks tile [0, N_f) (or [0, 2 N_f) when the cell's N4 doubling was granted) without gap or overlap.
"""
from __future__ import annotations

import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import argparse  # noqa: E402
import glob  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import zlib  # noqa: E402

import numpy as np  # noqa: E402

IMPORT = os.path.join(STUDY, "results", "h", "perlmutter", "import")
CELL = "h_vqe_dupflux_2x4"
REQUESTS = {"h_vqe_dupflux_2x4": "62826485", "h_vqe_dupflux_2x4_hd_l3": "62826486"}
TAGS = ("p01", "p02")                       # part files of the first two requests
N4MODE = False                              # True for the N4 doubling request (set_mode)
N4_REQUEST = "h_vqe_dupflux_2x4_n4"
VERIFY_OUT = "verify.json"
GIT_BRANCH = "origin/perlmutter-results"
EXPORT_MANIFEST = os.path.join(STUDY, "results", "h", "export", CELL, "manifest.json")
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
PERL_GROUPS = [("HPD", 2), ("HPD", 3)]
DESK_CHUNKS = os.path.join(STUDY, "results", "h", "noisy", "chunks")


def load(p):
    with open(p) as fh:
        return json.load(fh)


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def seed_of(dev, cid, k):
    return zlib.crc32(f"H|{CELL}|{dev}|{cid}|{''}|{k}".encode()) % 2 ** 31


def planned():
    """{(device, cid, chunk): (start, n, part file)} of the four part files."""
    plan = {}
    files = sorted(f for t in TAGS for f in glob.glob(os.path.join(STUDY, "perlmutter", "parts", f"{CELL}__*__{t}.json")))
    for f in files:
        d = load(f)
        for cid, k, st, n, _ in d["chunks"]:
            key = (d["device"], cid, int(k))
            if key in plan:
                raise AssertionError(f"chunk planned twice: {key}")
            plan[key] = (int(st), int(n), os.path.basename(f))
    return plan


def imported():
    got = {}
    for r in REQUESTS:
        for j in glob.glob(os.path.join(IMPORT, r, "extract", CELL, "*", "*", "c*.json")):
            p = j.split("/")
            key = (p[-3], p[-2], int(p[-1][1:4]))
            if key in got:
                raise AssertionError(f"chunk imported twice: {key}")
            got[key] = (r, j)
    return got


def desktop():
    out = {}
    for j in glob.glob(os.path.join(DESK_CHUNKS, CELL, "*", "*", "c*.json")):
        p = j.split("/")
        out[(p[-3], p[-2], int(p[-1][1:4]))] = j
    return out


# ------------------------------------------------------------------------------------------------ verify
def cmd_verify():
    import h_noisy as HN
    EXP = load(EXPORT_MANIFEST)
    problems = []
    res = {"what": "read-only verification of the imported Perlmutter H chunks", "requests": {}}
    for r, job in REQUESTS.items():
        man = load(os.path.join(IMPORT, r, "raw", "manifest.json"))
        (ent,) = man["files"]
        ok = sha(os.path.join(IMPORT, r, "raw", ent["name"])) == ent["sha256"]
        size_ok = os.path.getsize(os.path.join(IMPORT, r, "raw", ent["name"])) == ent["bytes"]
        res["requests"][r] = {"job": job, "tar": ent["name"], "sha256": ent["sha256"], "sha256_ok": ok,
                              "bytes_ok": size_ok, "manifest_chunks": ent["chunks"], "manifest_commit": man["commit"],
                              "manifest_utc": man["utc"], "node_hours": man["jobs"][0]["node_hours"],
                              "slurm_state": man["jobs"][0]["slurm_state"], "exit_code": man["jobs"][0]["exit_code"]}
        if not (ok and size_ok):
            problems.append(f"{r}: tarball sha256 / size differs from manifest.json")
    plan, got, desk = planned(), imported(), desktop()
    res["chunks_planned"] = len(plan)
    res["chunks_imported"] = len(got)
    res["chunks_per_request"] = {r: sum(1 for v in got.values() if v[0] == r) for r in REQUESTS}
    if set(plan) != set(got):
        problems.append(f"chunk set != parts: missing {sorted(set(plan) - set(got))[:3]} extra {sorted(set(got) - set(plan))[:3]}")
    res["overlap_with_desktop_chunks"] = len(set(desk) & set(got))
    if set(desk) & set(got):
        problems.append("imported chunks overlap desktop chunks")
    per_cell = {}
    for (dev, cid, k), (r, j) in sorted(got.items()):
        if (dev, cid, k) not in plan:
            continue
        m, z = load(j), np.load(j[:-5] + ".npz")
        st, n, _ = plan[(dev, cid, k)]
        tag = f"{dev} {cid} c{k:03d}"

        def chk(c, msg):
            if not c:
                problems.append(f"{tag}: {msg}")
        chk((m["cell"], m["device"], m["cid"], m["chunk"], m["tag"]) == (CELL, dev, cid, k, ""), "identity")
        chk((m["start"], m["shots_requested"], m["shots"]) == (st, n, n), "start / trajectories differ from the part")
        chk(m["seed_simulator"] == seed_of(dev, cid, k), "seed")
        chk(m["noise_spec_sha256"] == EXP["noise"][dev]["spec_sha256"], "noise spec sha256")
        chk(m["code_sha256"] == EXP["code_sha256"], "code sha256")
        chk(m["export_files_sha256"] == {a: b for a, b in EXP["cids"][cid]["files"].items() if a != "export.json"},
            "export file sha256")
        chk(m["engine"] == "fast" and m["label"].startswith("OPTIMISTIC FOR VQE"), "engine / label")
        S = len(m["sets"])
        for key, shp in (("w", (n,)), ("e", (n,)), ("a", (n, S)), ("b", (n, S)), ("nf", (n,)), ("support", (n,)),
                         ("bound", (n,))):
            chk(z[key].shape == shp, f"shape of {key}")
            chk(bool(np.all(np.isfinite(z[key]))), f"non-finite {key}")
        chk(bool(np.all(z["nf"] >= 1)), "nf >= 1")
        per_cell.setdefault((dev, cid), []).append((k, st, n, m["P0"], json.dumps(m["clean"])))
    for (dev, cid), rows in sorted(per_cell.items()):
        if len({(r[3], r[4]) for r in rows}) != 1:
            problems.append(f"{dev} {cid}: P0 / clean state differ between the imported chunks")
    # agreement with the desktop chunks of the same cell, and tiling
    agree, tile = {}, {}
    state = load(os.path.join(STUDY, "results", "h", "noisy", "queue", "state.json"))
    for (dev, cid), rows in sorted(per_cell.items()):
        twoB, var, L = (2 * int(cid[1]), cid.split("_")[1], int(cid.split("_L")[1]))
        N_f = HN.N_F[("dupflux", 4)][L]
        path = f"results/h/noisy/cells/dupflux/2x4/{dev}/{cid}.json"
        total = (2 if (N4MODE or state["cells"].get(path, {}).get("extended")) else 1) * N_f
        dk = [(k, load(j)) for (d_, c_, k), j in desk.items() if (d_, c_) == (dev, cid)]
        if dk:
            dP = {m["P0"] for _, m in dk}
            dC = {json.dumps(m["clean"]) for _, m in dk}
            agree[f"{dev}/{cid}"] = {"desktop_chunks": len(dk), "P0_identical": dP == {rows[0][3]},
                                     "clean_identical": dC == {rows[0][4]}}
            if not (dP == {rows[0][3]} and dC == {rows[0][4]}):
                problems.append(f"{dev} {cid}: P0 / clean state differ from the desktop chunks")
        spans = sorted([(m["start"], m["start"] + m["shots"], "desktop", k) for k, m in dk]
                       + [(r[1], r[1] + r[2], "perlmutter", r[0]) for r in rows])
        pos, gaps, overlaps = 0, 0, 0
        for a, b, _, _ in spans:
            gaps += a > pos
            overlaps += a < pos
            pos = max(pos, b)
        tile[f"{dev}/{cid}"] = {"N_f_target": total, "covered_to": pos, "desktop_chunks": len(dk),
                                "perlmutter_chunks": len(rows), "gaps": gaps, "overlaps": overlaps,
                                "tiles": pos == total and gaps == 0 and overlaps == 0}
        if not tile[f"{dev}/{cid}"]["tiles"]:
            problems.append(f"{dev} {cid}: chunks do not tile [0, {total}): {tile[f'{dev}/{cid}']}")
    res["agreement_with_desktop_chunks"] = agree
    res["tiling"] = tile
    res["chunks_checked"] = sum(len(v) for v in per_cell.values())
    res["problems"] = problems
    res["status"] = "PASS" if not problems else "FAIL"
    with open(os.path.join(IMPORT, VERIFY_OUT), "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("agreement_with_desktop_chunks", "tiling")}, indent=1)[:3000])
    print("tiling ok:", all(t["tiles"] for t in tile.values()), "cells", len(tile), "| agreement rows", len(agree))
    return 0 if not problems else 1


def cmd_bitcheck(dirs):
    got = imported()
    rows = []
    for d in dirs:
        for j in sorted(glob.glob(os.path.join(d, CELL, "*", "*", "c*.npz"))):
            p = j.split("/")
            key = (p[-3], p[-2], int(p[-1][1:4]))
            if key not in got:
                rows.append({"chunk": list(key), "error": "not imported"})
                continue
            a, b = np.load(j), np.load(got[key][1][:-5] + ".npz")
            same = {k: bool(a[k].shape == b[k].shape and a[k].tobytes() == b[k].tobytes()) for k in b.files}
            rows.append({"chunk": list(key), "arrays_identical": same, "all_identical": all(same.values()),
                         "recompute_wall_s": load(j[:-4] + ".json")["timing_s"]["total"]})
    print(json.dumps(rows, indent=1))
    with open(os.path.join(IMPORT, "bitcheck.json"), "w") as fh:
        json.dump({"what": "chunks recomputed on the desktop (src/h_chunk.run_chunk, same seed rule) vs the imported "
                           "Perlmutter chunks, array by array (tobytes)", "rows": rows}, fh, indent=1)
    return 0 if rows and all(r.get("all_identical") for r in rows) else 1


# ------------------------------------------------------------------------------------------------ merge
def cmd_merge(date):
    import h_ansatz as HA
    import h_noisy as HN
    import h_queue as HQ
    import h_chunk as HK
    if cmd_verify() != 0:
        print("verify failed: nothing merged")
        return 1
    plan = HQ.load(HQ.PLAN)
    state = HQ.load(HQ.STATE)
    got, plan_chunks = imported(), planned()
    tel = {r: load(os.path.join(IMPORT, r, "raw", "telemetry", f"{j}.json")) for r, j in REQUESTS.items()}
    man = {r: load(os.path.join(IMPORT, r, "raw", "manifest.json")) for r in REQUESTS}
    # 1. copy chunks (never overwrite)
    copied = []
    for (dev, cid, k), (r, j) in sorted(got.items()):
        for ext in (".json", ".npz"):
            src = j[:-5] + ext
            dst = HK.chunk_file(HQ.CHUNKS, CELL, dev, cid, k)[:-4] + ext
            if os.path.exists(dst):
                raise AssertionError(f"refusing to overwrite {dst}")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            if sha(src) != sha(dst):
                raise AssertionError(f"copy differs: {dst}")
            copied.append({"file": os.path.relpath(dst, STUDY), "sha256": sha(dst), "request": r})
    with open(os.path.join(IMPORT, "copied_chunks.json"), "w") as fh:
        json.dump({"what": "chunk files copied from results/h/perlmutter/import/*/extract into results/h/noisy/chunks "
                           "(byte-identical, sha256 checked after copy)", "files": copied}, fh, indent=1)
    # 2. cell descriptors: the desktop plan's cells (HD L3) + the Perlmutter groups (HPD L2, L3)
    T = HQ.load(HQ.TIMING)
    cells = [c for c in plan["cells"] if c["enc"] == "dupflux" and c["Lx"] == 4 and c["var"] == "HD" and c["L"] == 3]
    new_groups = []
    for tc in T["cells"]:
        if tc["where"] != "perlmutter":
            continue
        var, L = tc["variant"], int(tc["L"])
        part_t = HQ.load(os.path.join(STUDY, tc["part"]))
        for twoB in (0, 2):
            for dev in DEVICES:
                s = next(s for s in part_t["subs"] if s["twoB"] == twoB and s["device"] == dev)
                cid = HK.cid_name(twoB, var, L)
                chs = sorted([k, st, n, 0.0] for (d_, c_, k), (st, n, _) in plan_chunks.items() if (d_, c_) == (dev, cid))
                nf = HN.N_F[("dupflux", 4)][L]
                cells.append({"enc": "dupflux", "Lx": 4, "twoB": twoB, "var": var, "L": L, "device": dev,
                              "cell": CELL, "cid": cid, "group": HQ.gkey(("dupflux", 4, var, L)), "N_f": nf,
                              "chunk_size": chs[0][2], "chunks": chs, "s_per_trajectory_timing": float(s["s_per_trajectory"]),
                              "trajectories_timed": s["trajectories_timed"],
                              "path": HQ.rel(HQ.cell_path("dupflux", 4, dev, twoB, var, L))})
        new_groups.append({"group": ["dupflux", 4, var, L], "key": HQ.gkey(("dupflux", 4, var, L)),
                           "engine": tc["engine_chosen"], "N_f": HN.N_F[("dupflux", 4)][L],
                           "predicted_core_h_timing": tc["predicted_core_h"],
                           "predicted_core_h_se_timing": tc["predicted_core_h_se"], "timing_part": tc["part"],
                           "last": False, "cap_core_h": HQ.CAP_CORE_H})
    # 3. back up the partial cell files (name does not end in .json: h_compare globs cells/**/*.json)
    backups = []
    for c in cells:
        p = os.path.join(STUDY, c["path"])
        if os.path.exists(p):
            b = p + f".partial-{date}"
            if os.path.exists(b):
                raise AssertionError(f"backup exists: {b}")
            shutil.copyfile(p, b)
            backups.append({"cell": c["path"], "backup": os.path.relpath(b, STUDY), "sha256": sha(b)})
    # 4. flags: the 'desktop cap' flags are history now; the N4 doubling flag stays
    for c in cells:
        st = state["cells"].setdefault(c["path"], {})
        st["flags"] = [f for f in st.get("flags", []) if f.startswith("N4")]
    # 5. merge with the desktop code, one cell at a time
    merged = []
    for c in cells:
        n_before = len(HQ.cell_chunks(c, state))
        out = HQ.merge_cell(plan, state, c)
        if out["status"] != "COMPLETE" or out["chunks_done"] != n_before:
            print("INCOMPLETE:", c["path"], out["status"], out["chunks_done"], n_before)
        hosts = {}
        for m in out["chunks"]:
            hosts[m["host"]] = hosts.get(m["host"], 0) + 1
        pchunks = [k for (d_, c_, k) in got if (d_, c_) == (c["device"], c["cid"])]
        # N4 may be above the tolerance: the doubling (once) is not run here, say so
        out["merge_provenance"] = {
            "merged_utc": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
            "merged_by": "scripts/h_import_perlmutter.py merge (h_queue.merge_cell imported unchanged)",
            "date_label": date, "chunks_from_perlmutter": len(pchunks),
            "trajectories_from_perlmutter": sum(m["trajectories"] for m in out["chunks"] if m["host"].startswith("nid")),
            "chunks_from_desktop": out["chunks_done"] - len(pchunks),
            "hosts": hosts,
            "perlmutter_jobs": {r: {"job": j, "node_hours": man[r]["jobs"][0]["node_hours"],
                                    "tar_sha256": man[r]["files"][0]["sha256"], "manifest_commit": man[r]["commit"],
                                    "export_utc": man[r]["utc"]} for r, j in REQUESTS.items()
                                if any(v[0] == r for (d_, c_, _k), v in got.items() if (d_, c_) == (c["device"], c["cid"]))},
            "source_branch": "origin/perlmutter-results",
            "previous_partial_file": next((b["backup"] for b in backups if b["cell"] == c["path"]), None),
            "verify": "results/h/perlmutter/import/" + VERIFY_OUT}
        out["provenance"]["cores_note"] = ("chunks ran in the skqd-h5 desktop scope (taskset 13-17, one thread each) "
                                           "and/or on Perlmutter CPU nodes (one thread per chunk worker); this merge "
                                           "ran on the desktop, see merge_provenance")
        HA.dump(out, os.path.join(STUDY, c["path"]))
        merged.append({"path": c["path"], "status": out["status"], "chunks": out["chunks_done"], "N_f": out["N_f"],
                       "E_PS_minus_E0": out["E_PS_minus_E0"], "se": out["se_E_PS"],
                       "N4": out["checks"]["N4"]["status"], "N5": out["checks"]["N5"]["status"],
                       "N7": out["checks"]["N7"]["status"]})
    # 6. h5_summary with the Perlmutter cells added
    SUM = HQ.SUMMARY
    prev = f"{SUM[:-5]}.prev-{date}.json"
    shutil.copyfile(SUM, prev)
    old = load(prev)
    plan2 = dict(plan)
    plan2["cells"] = plan["cells"] + [c for c in cells if c["group"] != "dupflux__4__HD__3"]
    plan2["groups"] = plan["groups"] + new_groups
    S = HQ.write_summary(plan2, state)
    S = load(SUM)
    # desktop-only numbers stay as they were; Perlmutter thread time is a separate field (never mixed into core_hours_used)
    thread_h = {r: tel[r]["thread_seconds"] / 3600 for r in REQUESTS}
    for gk, g in S["groups"].items():
        if gk in old["groups"]:
            g["used_core_h_incl_perlmutter_chunks"] = g["used_core_h"]
            g["used_core_h"] = old["groups"][gk]["used_core_h"]
        else:
            g["used_core_h_incl_perlmutter_chunks"] = g["used_core_h"]
            g["used_core_h"] = 0.0
    S["core_hours_used"] = old["core_hours_used"]
    S["core_hours_used_note"] = "desktop core-hours only (unchanged by the Perlmutter import)"
    S["perlmutter"] = {"jobs": {r: {"job": REQUESTS[r], "node_hours": man[r]["jobs"][0]["node_hours"],
                                    "wall_s": tel[r]["wall_s"], "thread_hours": thread_h[r],
                                    "trajectories": tel[r]["shots_run_now"]} for r in REQUESTS},
                       "node_hours_total": sum(man[r]["jobs"][0]["node_hours"] for r in REQUESTS),
                       "cells": [m["path"] for m in merged], "merged_date": date,
                       "label": "OPTIMISTIC FOR VQE"}
    S["what"] = ("H5 + H6 summary: desktop noisy VQE cells and the 2x4 duplicated-flux cells completed on Perlmutter "
                 "(PLAN-H-vqe.md section 4)")
    HA.dump(S, SUM)
    with open(os.path.join(IMPORT, "merge_log.json"), "w") as fh:
        json.dump({"date": date, "backups": backups, "merged": merged, "summary_prev": os.path.relpath(prev, STUDY),
                   "summary_status": S["status"], "cells_total": S["cells_total"], "cells_ok": S["cells_ok"]}, fh, indent=1)
    print(json.dumps({"merged": merged, "summary_status": S["status"], "cells_total": S["cells_total"],
                      "cells_ok": S["cells_ok"]}, indent=1))
    return 0


# ------------------------------------------------------------------------------------------------ N4 doubling request
def set_mode_n4():
    """Switch the module to the N4 doubling request: its tarball, its part files (p03), tiling to 2 N_f."""
    global REQUESTS, TAGS, N4MODE, VERIFY_OUT
    mp = os.path.join(IMPORT, N4_REQUEST, "raw", "manifest.json")
    if not os.path.exists(mp):
        raise SystemExit(f"no {mp}: run `unpack` first")
    REQUESTS = {N4_REQUEST: str(load(mp)["jobs"][0]["jobid"])}
    TAGS = ("p03",)
    N4MODE = True
    VERIFY_OUT = "verify_n4.json"


def cmd_unpack(ref):
    """git cat-file the request's files from `ref` into import/<N4_REQUEST>/raw (own directory), check the tarball
    sha256 against manifest.json, unpack into import/<N4_REQUEST>/extract with tarfile filter 'data' (regular files and
    directories only, no links, no absolute or '..' names).  Nothing from the archive is executed."""
    import subprocess
    import tarfile
    base = os.path.join(IMPORT, N4_REQUEST)
    if os.path.exists(base) and os.listdir(base):
        raise SystemExit(f"{base} is not empty: refusing to unpack over it")
    names = subprocess.run(["git", "-C", os.path.dirname(STUDY), "ls-tree", "-r", "--name-only", ref,
                            f"requests/{N4_REQUEST}/"], capture_output=True, text=True, check=True).stdout.split()
    if not names:
        raise SystemExit(f"nothing under requests/{N4_REQUEST}/ in {ref}")
    seqs = sorted({n[len(f"requests/{N4_REQUEST}/"):].split("/")[0] for n in names})
    if len(seqs) != 1:
        raise SystemExit(f"more than one export sequence {seqs} under requests/{N4_REQUEST}/ in {ref}: decide which")
    names = [n for n in names if n.startswith(f"requests/{N4_REQUEST}/{seqs[0]}/")]
    for n in names:
        rp = n[len(f"requests/{N4_REQUEST}/{seqs[0]}/"):]
        if rp.startswith("/") or ".." in rp.split("/"):
            raise SystemExit(f"suspicious path {n}")
        dst = os.path.join(base, "raw", rp)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data = subprocess.run(["git", "-C", os.path.dirname(STUDY), "cat-file", "-p", f"{ref}:{n}"],
                              capture_output=True, check=True).stdout
        with open(dst, "wb") as fh:
            fh.write(data)
    man = load(os.path.join(base, "raw", "manifest.json"))
    os.makedirs(os.path.join(base, "extract"), exist_ok=True)
    for ent in man["files"]:
        tp = os.path.join(base, "raw", ent["name"])
        if sha(tp) != ent["sha256"]:
            raise SystemExit(f"{tp}: sha256 differs from manifest.json")
        with tarfile.open(tp) as t:
            for m in t.getmembers():
                if not (m.isfile() or m.isdir()) or m.name.startswith("/") or ".." in m.name.split("/"):
                    raise SystemExit(f"unsafe member {m.name}")
            t.extractall(os.path.join(base, "extract"), filter="data")
    print(f"unpacked {len(names)} files of {ref} into {base}; request {man['request']}, jobs {man['jobs']}")
    return 0


def cmd_n4_merge(date):
    """Import the p03 chunks and merge them into the 11 doubled cells (N_f 800); the plan's N4 rule is applied by
    h_queue.merge_cell with the cell marked doubled: PASS if se(E_PS) <= 0.2, FLAGGED if still above."""
    import time
    import h_ansatz as HA
    import h_queue as HQ
    import h_chunk as HK
    set_mode_n4()
    if cmd_verify() != 0:
        print("verify failed: nothing merged")
        return 1
    state = HQ.load(HQ.STATE)
    got, plan_chunks = imported(), planned()
    (req, job), = REQUESTS.items()
    tel = load(os.path.join(IMPORT, req, "raw", "telemetry", f"{job}.json"))
    man = load(os.path.join(IMPORT, req, "raw", "manifest.json"))
    todo = sorted({(d, c) for (d, c, _k) in plan_chunks})
    # 1. copy chunks (never overwrite)
    copied = []
    for (dev, cid, k), (r, j) in sorted(got.items()):
        for ext in (".json", ".npz"):
            src = j[:-5] + ext
            dst = HK.chunk_file(HQ.CHUNKS, CELL, dev, cid, k)[:-4] + ext
            if os.path.exists(dst):
                raise AssertionError(f"refusing to overwrite {dst}")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            if sha(src) != sha(dst):
                raise AssertionError(f"copy differs: {dst}")
            copied.append({"file": os.path.relpath(dst, STUDY), "sha256": sha(dst), "request": r})
    with open(os.path.join(IMPORT, "copied_chunks_n4.json"), "w") as fh:
        json.dump({"what": "N4 doubling chunk files copied from import/%s/extract into results/h/noisy/chunks "
                           "(byte-identical, sha256 checked after copy)" % req, "files": copied}, fh, indent=1)
    # 2. cell descriptors from the current cell records (their chunk lists are the first N_f trajectories)
    cells, backups = [], []
    for dev, cid in todo:
        twoB, var, L = HK.parse_cid(cid)
        path = HQ.rel(HQ.cell_path("dupflux", 4, dev, twoB, var, L))
        cur = load(os.path.join(STUDY, path))
        if cur["checks"]["N4"]["status"] != "FAIL_PENDING_DOUBLING" or cur["N_f"] != 400:
            raise AssertionError(f"{path}: not a cell awaiting the N4 doubling")
        base = sorted((m["chunk"], m["start"], m["trajectories"]) for m in cur["chunks"])
        cells.append({"enc": "dupflux", "Lx": 4, "twoB": twoB, "var": var, "L": L, "device": dev, "cell": CELL,
                      "cid": cid, "group": HQ.gkey(("dupflux", 4, var, L)), "N_f": cur["N_f"],
                      "chunk_size": base[0][2], "chunks": [[k, st, n, 0.0] for k, st, n in base],
                      "s_per_trajectory_timing": cur["s_per_trajectory_timing"], "path": path,
                      "trajectories_timed": None, "_se_before": cur["se_E_PS"], "_prev": cur})
        b = os.path.join(STUDY, path) + f".pre-n4-{date}"
        if os.path.exists(b):
            raise AssertionError(f"backup exists: {b}")
        shutil.copyfile(os.path.join(STUDY, path), b)
        backups.append({"cell": path, "backup": os.path.relpath(b, STUDY), "sha256": sha(b)})
        st = state["cells"].setdefault(path, {})
        st["extended"] = True
        st["flags"] = [f"N4: se(E_PS) {cur['se_E_PS']:.4f} > 0.2 with N_f 400: N_f doubled once on Perlmutter "
                       f"(job {job}, plan section 4, N4)"] + [f for f in st.get("flags", []) if not f.startswith("N4")]
    # 3. merge with the desktop code
    merged = []
    for c in cells:
        out = HQ.merge_cell(None, state, c)
        prev = c["_prev"]
        hosts = {}
        for m in out["chunks"]:
            hosts[m["host"]] = hosts.get(m["host"], 0) + 1
        pp = prev.get("merge_provenance") or {}
        pjobs = dict(pp.get("perlmutter_jobs", {}))
        pjobs[req] = {"job": job, "node_hours": man["jobs"][0]["node_hours"], "tar_sha256": man["files"][0]["sha256"],
                      "manifest_commit": man["commit"], "export_utc": man["utc"]}
        out["merge_provenance"] = {
            "merged_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "merged_by": "scripts/h_import_perlmutter.py n4-merge (h_queue.merge_cell imported unchanged)",
            "date_label": date, "step": "N4 doubling (plan section 4): 400 more trajectories, merged into the cell",
            "chunks_from_perlmutter": sum(v for h, v in hosts.items() if h.startswith("nid")),
            "chunks_from_desktop": sum(v for h, v in hosts.items() if not h.startswith("nid")), "hosts": hosts,
            "perlmutter_jobs": pjobs, "source_branch": "origin/perlmutter-results",
            "previous_cell_file": next(b["backup"] for b in backups if b["cell"] == c["path"]),
            "first_merge": pp, "verify": "results/h/perlmutter/import/" + VERIFY_OUT,
            "se_E_PS_before_doubling": c["_se_before"], "N_f_before_doubling": 400}
        out["provenance"]["cores_note"] = prev["provenance"]["cores_note"]
        HA.dump(out, os.path.join(STUDY, c["path"]))
        merged.append({"path": c["path"], "status": out["status"], "chunks": out["chunks_done"], "N_f": out["N_f"],
                       "E_PS_minus_E0": out["E_PS_minus_E0"], "se": out["se_E_PS"], "N4": out["checks"]["N4"]["status"],
                       "N5": out["checks"]["N5"]["status"], "N7": out["checks"]["N7"]["status"]})
    # 4. h5_summary: all cells of the desktop plan + the Perlmutter groups, as in the first merge
    SUM = HQ.SUMMARY
    prev_sum = f"{SUM[:-5]}.prev-n4-{date}.json"
    shutil.copyfile(SUM, prev_sum)
    old = load(prev_sum)
    plan = HQ.load(HQ.PLAN)
    T = HQ.load(HQ.TIMING)
    extra_cells, new_groups = [], []
    import h_noisy as HN
    for tc in T["cells"]:
        if tc["where"] != "perlmutter":
            continue
        var, L = tc["variant"], int(tc["L"])
        for twoB in (0, 2):
            for dev in DEVICES:
                cid = HK.cid_name(twoB, var, L)
                path = HQ.rel(HQ.cell_path("dupflux", 4, dev, twoB, var, L))
                cur = next((c for c in cells if c["path"] == path), None)
                if cur is None:
                    cur = {"enc": "dupflux", "Lx": 4, "twoB": twoB, "var": var, "L": L, "device": dev, "cell": CELL,
                           "cid": cid, "group": HQ.gkey(("dupflux", 4, var, L)), "N_f": HN.N_F[("dupflux", 4)][L],
                           "chunks": [], "path": path}
                extra_cells.append(cur)
        new_groups.append({"group": ["dupflux", 4, var, L], "key": HQ.gkey(("dupflux", 4, var, L)),
                           "predicted_core_h_timing": tc["predicted_core_h"]})
    plan2 = dict(plan)
    plan2["cells"] = plan["cells"] + extra_cells
    plan2["groups"] = plan["groups"] + new_groups
    for c in plan2["cells"]:                       # HD L3 cells of the desktop plan that were just doubled
        for m in cells:
            if m["path"] == c["path"]:
                c["chunks"] = m["chunks"]
    S = HQ.write_summary(plan2, state)
    S = load(SUM)
    for gk, g in S["groups"].items():
        g["used_core_h_incl_perlmutter_chunks"] = g["used_core_h"]
        g["used_core_h"] = old["groups"].get(gk, {}).get("used_core_h", 0.0)
    S["core_hours_used"] = old["core_hours_used"]
    S["core_hours_used_note"] = "desktop core-hours only (unchanged by the Perlmutter imports)"
    pj = dict(old.get("perlmutter", {}).get("jobs", {}))
    pj[req] = {"job": job, "node_hours": man["jobs"][0]["node_hours"], "wall_s": tel["wall_s"],
               "thread_hours": tel["thread_seconds"] / 3600, "trajectories": tel["shots_run_now"]}
    S["perlmutter"] = {"jobs": pj, "node_hours_total": sum(v["node_hours"] for v in pj.values()),
                       "cells": sorted(set(old.get("perlmutter", {}).get("cells", [])) | {m["path"] for m in merged}),
                       "merged_date": date, "label": "OPTIMISTIC FOR VQE"}
    S["what"] = old["what"]
    HA.dump(S, SUM)
    with open(os.path.join(IMPORT, "merge_log_n4.json"), "w") as fh:
        json.dump({"date": date, "backups": backups, "merged": merged, "summary_prev": os.path.relpath(prev_sum, STUDY),
                   "summary_status": S["status"], "cells_total": S["cells_total"], "cells_ok": S["cells_ok"]}, fh, indent=1)
    print(json.dumps({"merged": merged, "summary_status": S["status"], "cells_total": S["cells_total"],
                      "cells_ok": S["cells_ok"]}, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("verify", "bitcheck", "merge", "unpack", "n4-verify", "n4-bitcheck", "n4-merge"))
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--date")
    ap.add_argument("--ref", default=GIT_BRANCH)
    a = ap.parse_args()
    if a.cmd == "verify":
        return cmd_verify()
    if a.cmd == "bitcheck":
        return cmd_bitcheck(a.dirs)
    if a.cmd == "unpack":
        return cmd_unpack(a.ref)
    if a.cmd == "n4-verify":
        set_mode_n4()
        return cmd_verify()
    if a.cmd == "n4-bitcheck":
        set_mode_n4()
        return cmd_bitcheck(a.dirs)
    if a.cmd == "n4-merge":
        if not a.date:
            ap.error("n4-merge needs --date")
        return cmd_n4_merge(a.date)
    if not a.date:
        ap.error("merge needs --date")
    return cmd_merge(a.date)


if __name__ == "__main__":
    sys.exit(main())
