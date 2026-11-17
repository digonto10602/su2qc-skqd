"""Planner prototype (plan 004): data-pattern coverage of the label cover, pattern-complete covers, errors and cost.
Production code is imported read-only (src/fenc); nothing here is production code.
  python proto_patterns.py <out.json> [Lx ...]
"""
import json, sys, time, pathlib
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "src"))
import numpy as np
import fenc  # noqa
from fenc import ks, terms, verify
from fenc.codecs import get_codec
from fenc.params import POINTS

out_path = sys.argv[1]
LXS = [int(a) for a in sys.argv[2:]] or [2, 3, 4]


def restrict(keys, qubits):
    keys = np.asarray(keys, dtype=np.int64)
    p = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(qubits):
        p |= ((keys >> q) & 1) << i
    return p


def pattern_cover_unit(codec, qubits, Lx, kind, index, twoBs=(0, 2)):
    M = ks.model(Lx)
    base = verify.local_cover(Lx, kind, index, twoBs)
    idx = np.array([int(k) for t in twoBs for k in M.basis.sector(t)], dtype=np.int64)
    keys = np.array([int(codec.encode(int(k))[0][0]) for k in idx], dtype=np.int64)
    pat = restrict(keys, qubits)
    pos = {int(k): i for i, k in enumerate(idx)}
    seen = {int(pat[pos[k]]) for k in base}
    extra = []
    order = np.argsort(idx, kind="stable")
    for i in order:
        p = int(pat[i])
        if p not in seen:
            seen.add(p); extra.append(int(idx[i]))
    return sorted(set(base) | set(extra)), len(base), len(set(pat.tolist())), len({int(pat[pos[k]]) for k in base})


def nres_cover(Lx, kind, index, twoBs=(0, 2)):
    """label key with the occupations n_z of the between sites instead of their parity"""
    M = ks.model(Lx); lat = M.lat; ends = lat.ends()
    x, y, _ = lat.links[index]
    sites, between = [x, y], list(range(x + 1, y))
    seen = {}
    for t in twoBs:
        for k in M.basis.sector(t):
            j2, n, io = M.basis.labels[int(k)]
            key = tuple((tuple(j2[l] for l, _ in ends[s]), n[s], io[s]) for s in sites) + tuple(n[z] for z in between)
            seen.setdefault((t,) + key, int(k))
    return sorted(seen.values())


rows = []
for Lx in LXS:
    M = ks.model(Lx)
    for enc in ("spinnet", "lsh", "twelve"):
        codec = get_codec(enc, Lx)
        allidx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
        tw_pat = None
        for kind, index in terms.term_sequence(Lx):
            if kind == "diag":
                continue
            th = ks.reference(Lx, 4.0, 0)["dt"]
            tc = terms.build_term(enc, Lx, kind, index, th, 4.0)
            qs = [int(q) for q in tc.qubits]
            row = dict(enc=enc, Lx=Lx, term=f"{kind}{index}", n_data=len(qs), wires=tc.circuit.num_qubits)
            if kind == "hop":
                x, y, _ = M.lat.links[index]
                row["between"] = list(range(x + 1, y))
            t0 = time.time()
            if codec.unit:
                cov, nb, ntot, nreach = pattern_cover_unit(codec, qs, Lx, kind, index)
                row.update(label_cover=nb, patterns_total=ntot, patterns_label_cover=nreach, pattern_cover=len(cov))
            else:
                base = verify.local_cover(Lx, kind, index, (0, 2))
                cov = nres_cover(Lx, kind, index) if kind == "hop" else base
                assert set(base) <= set(cov)
                row.update(label_cover=len(base), pattern_cover=len(cov))
                touching = [s_ for s_ in range(codec.n_sites) if True]
                def vpat(s_, loc):
                    return tuple(sorted(set(restrict(codec._vertex_vector(s_, loc)[0], qs).tolist())))
                cache = {}
                def pats_fact(labels):
                    out = set()
                    for k in labels:
                        label = codec.basis.labels[int(k)]
                        base_bits = 0
                        for l in range(codec.n_links):
                            if label[0][l]:
                                base_bits |= 1 << (3 * l + 2)
                        b0 = int(restrict(np.array([base_bits]), qs)[0])
                        parts = tuple(vpat(s_, codec._builder.local_label(label, s_)) for s_ in touching)
                        ck = (b0, parts)
                        if ck not in cache:
                            cur = {b0}
                            for ps in parts:
                                if ps == (0,):
                                    continue
                                cur = {a | b for a in cur for b in ps}
                            cache[ck] = cur
                        out |= cache[ck]
                    return out
                tot = pats_fact(allidx)
                row.update(patterns_total=len(tot), patterns_label_cover=len(pats_fact(base)), patterns_pattern_cover=len(pats_fact(cov)))
                if Lx <= 3:
                    def pats(labels):
                        s = set()
                        for k in labels:
                            s.update(restrict(codec.encode(int(k))[0], qs).tolist())
                        return s
                    assert pats(allidx) == tot and pats(cov) == pats_fact(cov) and pats(base) == pats_fact(base)
                    row["factorised_equals_bruteforce"] = True
            row["cover_s"] = round(time.time() - t0, 2)
            errs = {}
            for g2, m in POINTS.items():
                th = ks.reference(Lx, g2, 0)["dt"]
                tc = terms.build_term(enc, Lx, kind, index, th, g2)
                t1 = time.time()
                e = verify.term_error(codec, tc, Lx, kind, index, th, g2, m, cov)
                errs[str(g2)] = dict(error=e, wall_s=round(time.time() - t1, 2))
            row["errors"] = errs
            rows.append(row)
            print(json.dumps(row), flush=True)
            json.dump(rows, open(out_path, "w"), indent=1)
