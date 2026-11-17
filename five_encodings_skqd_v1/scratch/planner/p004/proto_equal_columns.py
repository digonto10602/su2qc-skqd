"""Planner prototype (plan 004): the claim behind the pattern-complete cover, measured.
For a WRONG circuit (so that the column distances are not all ~0) and ONE global phase fitted on all basis states of the
sectors 2B = 0, 2, every basis state has the same column distance as the others of its group, where the group is
  unit codecs: the bit pattern on tc.qubits;   twelve (hop): (local labels of the end vertices, occupations n_z between).
Wrong circuits: (a) the production hop at angle 1.3 theta, (b) the production hop preceded by a sign flip of one data pattern
that the label cover misses.  Also: the weights of the mode patterns of a between site in the twelve encoding by n_z.
  python proto_equal_columns.py out.json
"""
import json, sys, pathlib, types
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np
import scipy.sparse.linalg as spl
import fenc  # noqa
from fenc import ks, terms, verify, sim
from fenc.codecs import get_codec
import conftest as C

rows = []
for name, Lx, index in (("spinnet", 3, 2), ("lsh", 3, 3), ("twelve", 3, 5), ("twelve", 2, 2), ("lsh", 2, 0)):
    codec = get_codec(name, Lx); M = ks.model(Lx)
    g2, m = 4.0, 0.75
    theta = ks.reference(Lx, g2, 0)["dt"]
    tc = terms.build_term(name, Lx, "hop", index, theta, g2)
    everything = sorted(C.sector_indices(Lx))
    label = C.local_cover(Lx, "hop", index)
    cover = C.pattern_cover(codec, tc.qubits, Lx, "hop", index)
    missed = sorted(C.data_patterns(codec, tc.qubits, cover) - C.data_patterns(codec, tc.qubits, label))
    wrong = {"angle_1.3": terms.build_term(name, Lx, "hop", index, 1.3 * theta, g2), "sign_flip": C.corrupt_on_pattern(tc, missed[len(missed) // 2])}
    H = ks.groups(Lx, g2, m)[ks.group_names(Lx).index(f"hop{index}")].tocsc()
    E = np.zeros((M.basis.dim, len(everything)), dtype=complex); E[everything, np.arange(len(everything))] = 1.0
    V = spl.expm_multiply(-1j * theta * H, E); V[np.abs(V) < 1e-15] = 0
    ref = verify.encode_superpositions(codec, V)
    k0, c0, a0 = verify.encode_columns(codec, everything)
    if codec.unit:
        pat = C._restrict(np.array([int(codec.encode(k)[0][0]) for k in everything]), tc.qubits)
        group = {k: int(p) for k, p in zip(everything, pat)}
    else:
        group = {k: C.between_occupation_key(Lx, index, k) for k in everything}
    for wname, w in wrong.items():
        k1, c1, a1, sl = sim.apply(w, k0, c0, a0, len(everything))
        d, phi = verify.column_distances((k1, c1, a1), ref, len(everything), sl)
        by = {}
        for k, dist in zip(everything, d):
            by.setdefault(group[k], []).append(float(dist))
        spread = max(max(v) - min(v) for v in by.values())
        incover = {group[k] for k in cover}
        rows.append(dict(enc=name, Lx=Lx, term=f"hop{index}", wrong=wname, n_states=len(everything), n_groups=len(by), groups_in_cover=len(incover),
                         all_groups_in_cover=set(by) == incover, max_spread_within_group=spread, max_distance=float(d.max()),
                         max_distance_on_label_cover=float(max(d[everything.index(k)] for k in label)),
                         max_distance_on_pattern_cover=float(max(d[everything.index(k)] for k in cover)), phi=phi))
        print(rows[-1], flush=True)
# weights of the mode patterns of a site by its occupation (twelve): from the vertex vectors of the codec
w = {}
for Lx in (2, 3, 4):
    codec = get_codec("twelve", Lx); M = ks.model(Lx)
    for s in range(codec.n_sites):
        modes = [codec.mode0 + 2 * s, codec.mode0 + 2 * s + 1]
        locs = {codec._builder.local_label(M.basis.labels[int(k)], s) for t in (0, 2) for k in M.basis.sector(t)}
        for loc in locs:
            keys, amps = codec._vertex_vector(s, loc)
            p = C._restrict(keys, modes)
            wt = {int(q): float(np.sum(np.abs(amps[p == q]) ** 2)) for q in np.unique(p)}
            n = loc[1]
            for q, x in wt.items():
                a = w.setdefault((n, q), [x, x]); a[0] = min(a[0], x); a[1] = max(a[1], x)
weights = {f"n={n} modes(bit0=colour0,bit1=colour1)={q:02b}": v for (n, q), v in sorted(w.items())}
print(weights)
json.dump(dict(rows=rows, mode_pattern_weights_min_max=weights), open(sys.argv[1], "w"), indent=1)
