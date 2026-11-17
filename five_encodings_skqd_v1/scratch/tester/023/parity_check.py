"""Tester 023, check 3a: Gauss-law parity of the rewired qubits on EVERY valid encoded state, both sectors, all plaquettes of 2x2,2x3,2x4.
Expected (archive side, vendored spec/program): t0 = q13^q15 = j_b ^ j_l (corner 0: frame(1,10,..) uses legs b.q_m, l.q_m),
t2 = q21^q23 = j_r ^ j_t (corner 2: frame(3,6,..) legs r.q_m', t.q_m').  j taken from the BASIS LABEL (not from codec bits).
Got: XOR of the codec qubits that gauss_rewiring maps to wires (13,15) / (21,23), read from every key of encode(c)."""
import sys, json, subprocess
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms.twelve"); codecs = C.fenc("codecs")
rows = []
for Lx in (2, 3, 4):
    M = C.skqd_model(Lx); codec = codecs.get_codec("twelve", Lx); lat = M.lat
    states = [(t, int(c)) for t in (0, 2) for c in M.basis.sector(t)]
    for P in range(Lx - 1):
        pl = lat.plaquettes[P]
        # independent corner check: c00 touches links b,l ; c11 touches r,t (from the lattice link ends)
        ends = lat.ends()
        c00l = {l for l, _ in ends[pl["c00"]]}; c11l = {l for l, _ in ends[pl["c11"]]}
        assert {pl["b"], pl["l"]} <= c00l and {pl["r"], pl["t"]} <= c11l, (Lx, P, "corner/link mismatch")
        extra, wmap = terms.gauss_rewiring(codec, P)
        bad = 0; nkeys = 0; ntr = 0; n3 = {}
        for t, c in states:
            label = M.basis.labels[c]; j2 = label[0]
            e0 = (j2[pl["b"]] ^ j2[pl["l"]]) & 1 if False else ((j2[pl["b"]] & 1) ^ (j2[pl["l"]] & 1))
            e2 = (j2[pl["r"]] & 1) ^ (j2[pl["t"]] & 1)
            keys, amps = codec.encode(c)
            for k in keys:
                nkeys += 1
                par = lambda ws: sum((int(k) >> q) & 1 for w in ws for q in wmap[w]) & 1
                if par((13, 15)) != e0 or par((21, 23)) != e2:
                    bad += 1
            ntr += 1
        rows.append(dict(Lx=Lx, plaq=P, n_states=ntr, n_keys=nkeys, n_violations=bad, wire_map={str(k): v for k, v in wmap.items()}, extra=extra))
        print(rows[-1], flush=True)
json.dump(dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(), tree="uncommitted step 4.2",
               seed="none (exhaustive)", rows=rows), open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/023/parity_check.json", "w"), indent=1)
