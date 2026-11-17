import json, os, stat, pathlib, shutil, sys, hashlib
import fenc
from fenc.compress import archive as A, evaluate as E
ROOT = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/arch_root_c")
PROG = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/progs")
T = "twelve-hop"
pd = ROOT / "compress" / "programs" / T
res = []
def put(fam, nnn, slug, src_name, mutate=None):
    d = pd / fam; d.mkdir(parents=True, exist_ok=True)
    txt = (PROG / (src_name + ".py")).read_text()
    if mutate: txt = mutate(txt)
    p = d / f"{nnn}-{slug}.py"; p.write_text(txt); return p
def attempt(label, fn):
    try:
        r = fn(); res.append((label, "OK", r)); print(label, "-> OK", r if isinstance(r, str) else "")
        return r
    except A.ArchiveError as e:
        res.append((label, "ArchiveError", str(e))); print(label, "-> ArchiveError:", str(e)[:160])
    except Exception as e:
        res.append((label, "EXC " + type(e).__name__, str(e))); print(label, "-> EXC", type(e).__name__, str(e)[:160])
import re
fam = lambda txt, f: re.sub(r'FAMILY = ".*"', f'FAMILY = "{f}"', txt)
p1 = put("F1", "001", "pad", "padding_cx", lambda t: fam(t, "F1"))
e1 = attempt("add valid F1/001 (identity padding)", lambda: A.add(T, p1, 1, ROOT)["id"])
print("   mode of program:", oct(p1.stat().st_mode & 0o777), "writable?", os.access(p1, os.W_OK))
ent = json.loads((ROOT/"compress/archive"/T/"entries"/"r01-F1-001.json").read_text())
print("   entry keys: program_sha256", ent["program_sha256"][:12], "build_timeout_s", ent["build_timeout_s"], "n_build_jobs", ent["n_build_jobs"], "valid", ent["valid"], "key", ent["key"], "lattice rows", len(ent["lattice"]), "error_finite", ent["error_finite"], "nonfinite_fields", ent["nonfinite_fields"])
# duplicate sha: same bytes under a new NNN
p2 = put("F1", "002", "same", "padding_cx", lambda t: fam(t, "F1"))
attempt("add same bytes as 002 (duplicate sha)", lambda: A.add(T, p2, 1, ROOT)["id"])
# same file again
attempt("add the same file twice", lambda: A.add(T, p1, 1, ROOT)["id"])
# duplicate id, different bytes
p3 = put("F1", "001", "other", "padding_cx", lambda t: fam(t, "F1") + "\n# different bytes\n")
attempt("add F1/001-other (same id r01-F1-001, other sha)", lambda: A.add(T, p3, 1, ROOT)["id"])
# duplicate id different round -> fine
attempt("add F1/001-other in round 2 (id r02-F1-001)", lambda: A.add(T, p3, 2, ROOT)["id"])
# family mismatch
p4 = put("F2", "001", "mismatch", "padding_cx", lambda t: fam(t, "F1") + "\n# F2 folder\n")
n_before = len(A.entries(T, ROOT))
attempt("add FAMILY=F1 file in folder F2", lambda: A.add(T, p4, 3, ROOT)["id"])
print("   entries before/after", n_before, len(A.entries(T, ROOT)), "| p4 writable after refusal:", os.access(p4, os.W_OK))
# outside the programs dir
out = ROOT / "elsewhere.py"; out.write_text((PROG / "seed.py").read_text())
attempt("add program outside compress/programs", lambda: A.add(T, out, 3, ROOT)["id"])
wrong_task = pd.parent / "spinnet-hop" / "F1"; wrong_task.mkdir(parents=True, exist_ok=True)
pw = wrong_task / "001-x.py"; pw.write_text(fam((PROG/"seed.py").read_text(), "F1"))
attempt("add a spinnet-hop program under task twelve-hop", lambda: A.add(T, pw, 3, ROOT)["id"])
pb = pd / "F1" / "badname.py"; pb.write_text(fam((PROG/"seed.py").read_text(), "F1"))
attempt("add badly named file", lambda: A.add(T, pb, 3, ROOT)["id"])
attempt("unknown task", lambda: A.add("nope", p1, 3, ROOT)["id"])
# invalid program archived too
p5 = put("F3", "000", "wrong", "wrong_angle", lambda t: fam(t, "F3"))
attempt("add invalid program (wrong angle)", lambda: A.add(T, p5, 4, ROOT)["id"])
e5 = json.loads((ROOT/"compress/archive"/T/"entries"/"r04-F3-000.json").read_text())
print("   invalid entry:", e5["valid"], e5["reason"], e5["error"], e5["error_finite"], "cases", len(e5["cases"]), "lattice", len(e5["lattice"]))
# NaN program -> strict JSON
p6 = put("F3", "001", "nan", "nan_global_phase", lambda t: fam(t, "F3"))
attempt("add NaN program", lambda: A.add(T, p6, 4, ROOT)["id"])
txt = (ROOT/"compress/archive"/T/"entries"/"r04-F3-001.json").read_text()
def boom(c): raise ValueError("non-strict literal " + c)
e6 = json.loads(txt, parse_constant=boom)
print("   NaN entry: strict-parse OK; error", e6["error"], "error_finite", e6["error_finite"], "nonfinite_fields", e6["nonfinite_fields"][:4], "| 'NaN' in text:", "NaN" in txt, "'Infinity' in text:", "Infinity" in txt)
# contract failure
p7 = put("F4", "000", "nohdr", "no_header", None)
attempt("add contract-failing program (no header)", lambda: A.add(T, p7, 5, ROOT)["id"])
e7 = json.loads((ROOT/"compress/archive"/T/"entries"/"r05-F4-000.json").read_text()); print("   contract entry: reason", e7["reason"], "family", e7["family"], "build_timeout_s", e7["build_timeout_s"], "n_build_jobs", e7["n_build_jobs"], "key", e7["key"])
# check / best / index
print("check ->", A.check(T, ROOT))
ents = A.entries(T, ROOT); idx = json.loads((ROOT/"compress/archive"/T/"index.json").read_text())
print("entries", [e["id"] for e in ents], "index", [r["id"] for r in idx])
valid = [e for e in ents if e["valid"] and e["key"]]
print("best overall", A.best(T, None, ROOT)["id"], A.best(T, None, ROOT)["key"], "| min over valid:", min(valid, key=lambda e: (e["key"], e["id"]))["id"])
print("best F1", A.best(T, "F1", ROOT)["id"], "best F3", A.best(T, "F3", ROOT))
# tamper
os.chmod(p1, 0o644); p1.write_text(p1.read_text() + "\n# tampered\n"); print("check after editing a program ->", A.check(T, ROOT))
os.chmod(p1, 0o644)
# restore
p1.write_text(p1.read_text().replace("\n# tampered\n", "")); os.chmod(p1, 0o444)
print("check after restoring ->", A.check(T, ROOT))
ip = ROOT/"compress/archive"/T/"index.json"; saved = ip.read_text(); ip.write_text(json.dumps(idx[:-1])); print("check with a row removed from index ->", A.check(T, ROOT)); ip.write_text(saved)
# close
print("close ->", A.close(T, "b", 7, ROOT))
# TOCTOU: file changes between the archive's sha and the evaluation
p8 = put("F5", "000", "toctou", "padding_cx", lambda t: fam(t, "F5"))
def evil(path, task_id, mode):
    path.write_text(path.read_text().replace("range(10)", "range(3)") + "\n# edited during evaluation\n")
    return E.evaluate_program(path, task_id, mode)
os.chmod(p8, 0o644)
e8 = A.add(T, p8, 6, ROOT, evaluate=evil)
print("TOCTOU: archived sha", e8["program_sha256"][:12], "| evaluated sha (res)", hashlib.sha256(p8.read_bytes()).hexdigest()[:12], "| key", e8["key"], "| check ->", A.check(T, ROOT))
json.dump([(a, b, str(c)[:300]) for a, b, c in res], open("arch_test.json", "w"), indent=1)
