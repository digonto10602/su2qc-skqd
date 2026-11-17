import sys, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms"); lshm = C.fenc("terms.lsh")
def ops(qc): return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data]
def eq(a, b): return a.qubits == b.qubits and a.n_anc == b.n_anc and ops(a.circuit) == ops(b.circuit) and a.circuit.global_phase == b.circuit.global_phase
res = []; bad = 0
for enc in ("twelve", "spinnet", "lsh"):
    for Lx in (2, 3, 4):
        M = C.skqd_model(Lx); seq = terms.term_sequence(Lx)
        for th in (0.0123, 0.245, 1.7):
            n_dh = 0
            for kd, ix in seq:
                if kd == "plaq": continue
                g = terms.build_term(enc, Lx, kd, ix, th, 4.0, 0.75, "general"); c = terms.build_term(enc, Lx, kd, ix, th, 4.0, 0.75, "compressed")
                ok = eq(g, c) and g.circuit is not c.circuit and c.meta.get("variant") == "compressed" and g.meta.get("variant") == "general"
                bad += not ok; n_dh += 1
            # step structure
            sg = terms.build_step(enc, Lx, th, 4.0, 0.75, "general"); sc = terms.build_step(enc, Lx, th, 4.0, 0.75, "compressed")
            off = 1 if enc == "lsh" else 0
            same_len = len(sg) == len(sc)
            if enc == "lsh":
                T_ok = eq(sg[0], sc[0]) and eq(sg[-1], sc[-1]) and sc[0].meta["variant"] == "compressed"
                tn = [t.meta.get("kind") for t in sc]
                lay = tn[0], tn[-1]
            else:
                T_ok = True; lay = None
            diffs = [i for i, (a, b) in enumerate(zip(sg, sc)) if not eq(a, b)]
            plaq_idx = [i for i, t in enumerate(sc) if t.meta.get("kind") == "plaq"]
            diff_only_plaq = diffs == plaq_idx
            # compressed step plaquette terms equal build_term compressed plaq (twelve / spinnet) ; lsh: mid circuit = spinnet compressed plaq
            plaq_ok = True
            for i, (kd, ix) in zip(range(off, off + len(seq)), seq):
                t = sc[i]
                if kd == "plaq":
                    ref = terms.build_term("spinnet" if enc == "lsh" else enc, Lx, "plaq", ix, th, 4.0, 0.75, "compressed")
                    plaq_ok &= ops(t.circuit) == ops(ref.circuit) and (enc != "lsh" or (t.meta.get("derived") is True and t.meta.get("archive_id") is None))
                    if enc != "lsh": plaq_ok &= t.meta.get("archive_id") == ref.meta.get("archive_id") and t.meta.get("variant") == "compressed"
            ok = same_len and T_ok and diff_only_plaq and plaq_ok
            bad += not ok
            res.append(dict(enc=enc, Lx=Lx, theta=th, n_diag_hop=n_dh, same_len=same_len, T_Td_equal_general=T_ok, step_differs_only_at_plaq_terms=diff_only_plaq, plaq_terms_compressed=bool(plaq_ok), n_terms=len(sc), layout_first_last=lay))
# m7 still stubs, bad kind still ValueError
import pytest
for enc in ("twelve", "spinnet", "lsh"):
    for kd in ("diag", "hop", "plaq"):
        try: terms.build_term(enc, 2, kd, 0, 0.1, 4.0, variant="m7"); r = "NO RAISE"
        except NotImplementedError: r = "NotImplementedError"
        except Exception as e: r = type(e).__name__
        if r != "NotImplementedError": print("m7", enc, kd, r); bad += 1
    try: terms.build_step(enc, 2, 0.1, 4.0, variant="m7"); print("m7 step no raise", enc); bad += 1
    except NotImplementedError: pass
    try: terms.build_term(enc, 2, "diag", 0, 0.1, 4.0, variant="bogus"); print("bogus no raise", enc); bad += 1
    except NotImplementedError: pass
for r in res: print(json.dumps(r))
print("BAD", bad)
json.dump(res, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026/structure.json", "w"), indent=1)
