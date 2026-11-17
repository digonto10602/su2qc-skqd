import sys, json, copy, pathlib, importlib.util, tempfile, shutil
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path.insert(0, str(STUDY/"src")); import fenc
TMP = STUDY/"scratch/tester"
orig = json.load(open(STUDY.parent/"data/references.json"))
keys = [k for k in orig["references"]]
print("stored keys", keys[:12])
def run(name, mut, git_break=False):
    d = copy.deepcopy(orig); mut(d)
    dd = TMP/f"e2e_{name}"; dd.mkdir(exist_ok=True); json.dump(d, open(dd/"references.json","w"))
    spec = importlib.util.spec_from_file_location("m1r_"+name, STUDY/"scripts/m1_references.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.DATA = dd; m.OUT = dd/"out.json"
    if git_break:
        import fenc.provenance as pv
        # make git fail by pointing REPO to a non-repo dir
        pv.paths.REPO = pathlib.Path("/tmp")
    # provenance() reads paths.DATA/references.json for sha: keep that real
    try:
        rc = m.main()
    except Exception as e:
        print(name, "RAISED", type(e).__name__, e); return
    o = json.load(open(m.OUT)); print(name, "rc", rc, o["summary"]["status"], o["summary"]["checks"], o["summary"]["provenance_errors"][:1])
# find a stored cell with dim 38 (2x2)
def kk(d): return [k for k in d["references"] if k.startswith("2x2")][0]
def pW(d): d["references"][kk(d)]["W"] += 2e-6
def pdim(d): d["references"][kk(d)]["dim"] += 1
def pdt(d): d["references"][kk(d)]["dt"] += 2e-8
def short(d): d["references"][kk(d)]["energies"] = d["references"][kk(d)]["energies"][:5]
run("baseline", lambda d: None)
run("W", pW); run("dim", pdim); run("dt", pdt); run("short", short)
run("gitbreak", lambda d: None, git_break=True)
