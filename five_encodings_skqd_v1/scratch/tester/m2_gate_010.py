"""Tester 010: cross-encoding consistency table for the M2 gate.  Usage: python m2_gate_010.py <STUDY_ROOT> <out.json>
STUDY_ROOT = the (worktree) study folder.  Everything recomputed live from the committed codecs and the package basis;
the stored results/decoder/*.json are read only for the decoder statistics and cross-checked against the live counts."""
import json, sys, pathlib, subprocess
STUDY = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc.codecs import get_codec
from fenc import ks
rows = []; ok = True
com = subprocess.check_output(["git", "-C", str(STUDY), "rev-parse", "--short", "HEAD"]).decode().strip()
for Lx in (2, 3, 4):
    for twoB in (0, 2):
        B = twoB // 2
        dim = ks.reference(Lx, 4.0, twoB)["dim"]
        rec = {"lattice": f"2x{Lx}", "twoB": twoB, "basis_dim": dim}
        for enc in ("twelve", "spinnet", "lsh"):
            c = get_codec(enc, Lx)
            sc = c.support_count(twoB)
            j = json.load(open(STUDY / "results" / "decoder" / f"{enc}_2x{Lx}.json"))["sectors"][f"B={B}"]
            nq = j["n_qubits"]
            rec[enc] = {"n_qubits": nq, "support_count_live": int(sc), "support_json": j.get("n_strings") if enc == "twelve" else j.get("n_strings"),
                        "json_dim": j["dim"], "detected_fraction": j["detected_fraction"], "random_acceptance": j["random_acceptance"],
                        "a_equals_sc_over_2n": j["random_acceptance"] == sc / 2 ** nq, "mode": "exhaustive" if Lx < 4 else "sample2000"}
            if enc in ("spinnet", "lsh"):
                good = (sc == dim == j["dim"])
            else:
                good = (j["dim"] == dim and sc >= dim and j["strings_tested"] == (sc if Lx < 4 else 2000)) 
            good = good and rec[enc]["a_equals_sc_over_2n"]
            rec[enc]["consistent"] = bool(good); ok &= bool(good)
        rows.append(rec)
out = {"commit": com, "study": str(STUDY), "ok": ok, "rows": rows}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"commit {com}  all consistent: {ok}")
print("| lattice | B | basis dim | twelve q | twelve support | twelve det | twelve a | spinnet q | spinnet support | spinnet det | spinnet a | lsh q | lsh support | lsh det | lsh a |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    t, s, l = r["twelve"], r["spinnet"], r["lsh"]
    print(f"| {r['lattice']} | {r['twoB']//2} | {r['basis_dim']} | {t['n_qubits']} | {t['support_count_live']} | {t['detected_fraction']:.6f} | {t['random_acceptance']:.3e} | {s['n_qubits']} | {s['support_count_live']} | {s['detected_fraction']:.6f} | {s['random_acceptance']:.3e} | {l['n_qubits']} | {l['support_count_live']} | {l['detected_fraction']:.6f} | {l['random_acceptance']:.3e} |")
