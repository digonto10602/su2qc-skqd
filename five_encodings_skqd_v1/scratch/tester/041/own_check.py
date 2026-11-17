"""Tester 041: independent pattern-completeness check of fenc.verify.pattern_cover (not using it to compute the expectation).
Own label key, own pattern scan, own occupation key; compares with the production cover.  Then negative controls with an own sign-flip circuit."""
import json, sys, time, types
import numpy as np
from qiskit import QuantumCircuit
from fenc import ks, terms, verify
from fenc.codecs import get_codec

G2, MASS, THETA = 4.0, 0.75, 0.3
TWOBS = (0, 2)
out = {"rows": [], "neg": [], "inclusion": []}


def strings_of(codec, k):
    return [int(v) for v in np.asarray(codec.encode(int(k))[0], dtype=np.int64)]


def pat(s, qubits):
    return sum(((s >> int(q)) & 1) << i for i, q in enumerate(qubits))


def pats_of_state(codec, k, qubits):
    return {pat(s, qubits) for s in strings_of(codec, k)}


def sector_states(M, twoBs):
    return [int(k) for t in twoBs for k in sorted(int(b) for b in M.basis.sector(t))]


def lab_key(M, ends, sites, between, k, t):
    j2, n, io = M.basis.labels[int(k)]
    return (t,) + tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in sites) + (sum(n[z] for z in between) % 2,)


def own_label_cover(M, kind, index, twoBs):
    lat = M.lat; ends = lat.ends()
    if kind == "hop":
        x, y, _ = lat.links[index]; sites, between = [x, y], list(range(x + 1, y))
    else:
        pl = lat.plaquettes[index]; sites, between = [pl["c00"], pl["c10"], pl["c11"], pl["c01"]], []
    seen = {}
    for t in twoBs:
        for k in sorted(int(b) for b in M.basis.sector(t)):
            seen.setdefault(lab_key(M, ends, sites, between, k, t), k)
    return sorted(seen.values())


def own_occ_cover(M, index, twoBs):
    lat = M.lat; ends = lat.ends()
    x, y, _ = lat.links[index]
    first = {}
    for t in twoBs:
        for k in sorted(int(b) for b in M.basis.sector(t)):
            j2, n, io = M.basis.labels[k]
            key = (t,) + tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in (x, y)) + tuple(n[z] for z in range(x + 1, y))
            first.setdefault(key, k)
    return sorted(first.values()), len(first)


def own_unit_cover(codec, M, tc, kind, index, twoBs):
    base = own_label_cover(M, kind, index, twoBs)
    q = list(tc.qubits)
    seen = set()
    for k in base:
        seen |= pats_of_state(codec, k, q)
    extra = []
    for k in sector_states(M, twoBs):
        p = pats_of_state(codec, k, q)
        assert len(p) == 1
        p = next(iter(p))
        if p not in seen:
            seen.add(p); extra.append(k)
    return sorted(set(base) | set(extra)), len(base), len(extra)


def flip_circuit(tc, pattern):
    k, n0 = len(tc.qubits), tc.circuit.num_qubits
    qc = QuantumCircuit(n0 + k - 2)
    anc = list(range(n0, n0 + k - 2))
    zeros = [i for i in range(k) if not (pattern >> i) & 1]
    lad = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros: qc.x(i)
    for a, b, t in lad: qc.ccx(a, b, t)
    qc.cz(anc[k - 3], k - 1)
    for a, b, t in reversed(lad): qc.ccx(a, b, t)
    for i in zeros: qc.x(i)
    qc.compose(tc.circuit, qubits=list(range(n0)), inplace=True)
    return types.SimpleNamespace(circuit=qc, qubits=list(tc.qubits), n_anc=(n0 - k) + (k - 2), meta={})


def check_term(enc, Lx, kind, index, twoBs=TWOBS, neg=False):
    M = ks.model(Lx); codec = get_codec(enc, Lx)
    tc = terms.build_term(enc, Lx, kind, index, THETA, G2)
    q = list(tc.qubits)
    prod = verify.pattern_cover(codec, tc, Lx, kind, index, twoBs)
    allst = sector_states(M, twoBs)
    all_pats = set()
    for k in allst:
        all_pats |= pats_of_state(codec, k, q)
    prod_pats = set()
    for k in prod:
        prod_pats |= pats_of_state(codec, k, q)
    row = dict(enc=enc, Lx=Lx, kind=kind, index=index, n_data=len(q), n_patterns_sector=len(all_pats),
               n_patterns_cover=len(prod_pats), size=len(prod), complete=(prod_pats == all_pats),
               ascending=(prod == sorted(set(prod))), in_sector=set(prod) <= set(allst))
    lab = own_label_cover(M, kind, index, twoBs)
    row["label_size_own"] = len(lab)
    row["label_subset"] = set(lab) <= set(prod)
    if codec.unit:
        exp, nb, ne = own_unit_cover(codec, M, tc, kind, index, twoBs)
        row["expected_size"] = len(exp); row["missed_patterns"] = ne
        row["equal_to_own"] = (exp == prod)
        row["size_rule_ok"] = (len(prod) == nb + ne)
    elif kind == "hop":
        exp, nkeys = own_occ_cover(M, index, twoBs)
        row["expected_size"] = nkeys; row["equal_to_own"] = (exp == prod); row["size_rule_ok"] = (len(prod) == nkeys)
    else:
        row["expected_size"] = len(lab); row["equal_to_own"] = (lab == prod); row["size_rule_ok"] = (len(prod) == len(lab))
    return row, tc, codec, M, prod, lab, all_pats


def negative(enc, Lx, kind, index):
    row, tc, codec, M, prod, lab, all_pats = check_term(enc, Lx, kind, index)
    q = list(tc.qubits)
    lab_pats = set()
    for k in lab: lab_pats |= pats_of_state(codec, k, q)
    missed = sorted(all_pats - lab_pats)
    res = dict(enc=enc, Lx=Lx, kind=kind, index=index, n_missed=len(missed), label_size=len(lab), cover_size=len(prod))
    if not missed:
        res["note"] = "no missed pattern"; return res
    t0 = time.time()
    ok_err_prod = verify.term_error(codec, tc, Lx, kind, index, THETA, G2, MASS, prod)
    ok_err_lab = verify.term_error(codec, tc, Lx, kind, index, THETA, G2, MASS, lab)
    res["correct_circuit_err_on_pattern_cover"] = ok_err_prod
    res["correct_circuit_err_on_label_cover"] = ok_err_lab
    # a few missed patterns: first, middle, last
    pick = sorted({missed[0], missed[len(missed) // 2], missed[-1]})
    res["flips"] = []
    for p in pick:
        bad = flip_circuit(tc, p)
        e_prod = verify.term_error(codec, bad, Lx, kind, index, THETA, G2, MASS, prod)
        e_lab = verify.term_error(codec, bad, Lx, kind, index, THETA, G2, MASS, lab)
        res["flips"].append(dict(pattern=p, err_pattern_cover=e_prod, err_label_cover=e_lab))
    # control: a pattern shown by the label cover must be caught by both
    p0 = sorted(lab_pats)[len(lab_pats) // 2]
    bad = flip_circuit(tc, p0)
    res["shown_pattern_control"] = dict(pattern=p0, err_pattern_cover=verify.term_error(codec, bad, Lx, kind, index, THETA, G2, MASS, prod),
                                       err_label_cover=verify.term_error(codec, bad, Lx, kind, index, THETA, G2, MASS, lab))
    res["wall_s"] = time.time() - t0
    return res


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "enum":
        for Lx in (2, 3):
            n_hop = len(ks.model(Lx).lat.links)
            n_pl = len(ks.model(Lx).lat.plaquettes)
            for enc in ("twelve", "spinnet", "lsh"):
                items = [("hop", i) for i in range(n_hop)] + [("plaq", i) for i in range(n_pl)]
                if Lx == 3: items += []
                for kind, i in items:
                    t0 = time.time()
                    row = check_term(enc, Lx, kind, i)[0]
                    row["wall_s"] = time.time() - t0
                    out["rows"].append(row)
                    print({k: row[k] for k in ("enc", "Lx", "kind", "index", "n_data", "n_patterns_sector", "size", "expected_size", "complete", "equal_to_own", "size_rule_ok", "label_size_own", "label_subset")}, flush=True)
        # twoBs variants
        for enc, Lx, i in (("spinnet", 3, 2), ("lsh", 2, 0), ("twelve", 3, 5)):
            for tb in ((0,), (2,), (2, 0)):
                row = check_term(enc, Lx, "hop", i, twoBs=tb)[0]
                row["twoBs"] = list(tb)
                out["rows"].append(row)
                print("twoBs", tb, {k: row[k] for k in ("enc", "Lx", "index", "size", "expected_size", "complete", "equal_to_own", "label_subset")}, flush=True)
        json.dump(out, open("enum.json", "w"), indent=1, default=str)
    elif which == "neg":
        for enc, Lx, i in (("spinnet", 3, 2), ("lsh", 2, 0), ("twelve", 3, 5), ("lsh", 3, 2), ("spinnet", 3, 4), ("twelve", 3, 4)):
            r = negative(enc, Lx, "hop", i)
            out["neg"].append(r)
            print(json.dumps(r, default=str), flush=True)
        json.dump(out, open("neg.json", "w"), indent=1, default=str)
    elif which == "incl":
        for Lx in (2, 3, 4):
            M = ks.model(Lx)
            tot_l = tot_p = 0
            for i in range(len(M.lat.links)):
                codec = get_codec("twelve", Lx)
                for tb in ((0, 2), (2, 0), (0,), (2,)):
                    lab = verify.local_cover(Lx, "hop", i, tb)
                    pc = verify.pattern_cover(codec, None, Lx, "hop", i, tb)
                    own_lab = own_label_cover(M, "hop", i, tb)
                    ownp, nk = own_occ_cover(M, i, tb)
                    r = dict(Lx=Lx, index=i, twoBs=list(tb), label=len(lab), pattern=len(pc), label_subset=set(lab) <= set(pc), own_label_eq=(own_lab == lab),
                             own_pattern_eq=(ownp == pc), nkeys=nk)
                    out["inclusion"].append(r)
                    if tb == (0, 2):
                        tot_l += len(lab); tot_p += len(pc)
                    if not (r["label_subset"] and r["own_pattern_eq"] and r["own_label_eq"]):
                        print("PROBLEM", r, flush=True)
            print("twelve Lx", Lx, "sum label", tot_l, "sum pattern", tot_p, flush=True)
            out["inclusion"].append(dict(Lx=Lx, sum_label=tot_l, sum_pattern=tot_p))
        json.dump(out, open("incl.json", "w"), indent=1, default=str)
