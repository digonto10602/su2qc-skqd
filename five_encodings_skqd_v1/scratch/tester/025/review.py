import sys, subprocess, types, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms"); lsh_now = C.fenc("terms.lsh")
src = subprocess.check_output(["git", "show", "HEAD:five_encodings_skqd_v1/src/fenc/terms/lsh.py"], cwd="/home/digimonk/Projects/su2qc-skqd").decode()
mod = types.ModuleType("fenc.terms.lsh_head"); mod.__package__ = "fenc.terms"; mod.__file__ = "lsh_head.py"
sys.modules["fenc.terms.lsh_head"] = mod
exec(compile(src, "lsh_head.py", "exec"), mod.__dict__)
def ops(qc):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data]
cases = [(2, "plaq", 0), (3, "plaq", 0), (3, "plaq", 1), (4, "plaq", 0), (4, "plaq", 1), (4, "plaq", 2), (2, "diag", 0), (3, "hop", 2), (4, "hop", 5)]
n_ok = 0
for Lx, kind, idx in cases:
    for g2, m, th in ((4.0, 0.75, 0.245), (2.0, 0.375, 0.1)):
        a = lsh_now.build_term(Lx, kind, idx, th, g2, m, "general"); b = mod.build_term(Lx, kind, idx, th, g2, m, "general")
        # also via the dispatcher
        c = terms.build_term("lsh", Lx, kind, idx, th, g2, m, variant="general")
        ok = ops(a.circuit) == ops(b.circuit) == ops(c.circuit) and a.circuit.global_phase == b.circuit.global_phase and list(a.qubits) == list(b.qubits) and a.n_anc == b.n_anc and a.meta == b.meta and c.meta == b.meta and a.circuit.num_qubits == b.circuit.num_qubits
        n_ok += ok
        print(Lx, kind, idx, g2, "identical to HEAD:", ok, "keys", sorted(a.meta) if not ok else "")
print("identical", n_ok, "of", 2 * len(cases))
# compressed meta
for Lx, P in [(2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (4, 2)]:
    tc = terms.build_term("lsh", Lx, "plaq", P, 0.2, 4.0, 0.75, variant="compressed")
    sp = terms.build_term("spinnet", Lx, "plaq", P, 0.2, 4.0, 0.75, variant="compressed")
    g = terms.build_term("lsh", Lx, "plaq", P, 0.2, 4.0, 0.75, variant="general")
    inn = tc.meta["inner"]
    print(Lx, P, "derived", tc.meta["derived"], "archive_id", tc.meta["archive_id"], "derived_from", tc.meta["derived_from"], "variant", tc.meta["variant"],
          "inner==spinnet meta", inn == sp.meta, "inner archive", inn.get("archive_id"), "inner_span", inn.get("inner_span"), "inner_wires len", len(inn.get("inner_wires", [])),
          "general has derived?", "derived" in g.meta, "general inner variant", g.meta["inner"].get("variant"), "sha", inn.get("program_sha256", "")[:12])
# refusal checks
for kind, idx in (("diag", 0), ("hop", 2)):
    try: terms.build_term("lsh", 2, kind, idx, 0.2, 4.0, 0.75, variant="compressed"); print(kind, "NO ERROR")
    except NotImplementedError as e: print(kind, "NotImplementedError:", str(e)[:70])
try: terms.build_term("lsh", 2, "plaq", 0, 0.2, 4.0, 0.75, variant="m7"); print("m7 NO ERROR")
except NotImplementedError as e: print("m7 NotImplementedError:", str(e)[:90])
