"""Prototype (research 001 section c): LSH register with staggered quarks on the ladder.
  corner site (2 link ends e1 < e2 + quark)       : 1D LSH matter site |n_l, n_i, n_o>   (RS20 Eqs. 45-48)   3 qubits
  interior site (3 link ends e1 < e2 < e3 + quark): gluonic trivalent site (e1, e2, v) |l12, l2v, lv1>  +
                                                    matter site between v and e3 |n_l, n_i, n_o>            6 qubits
  N_L = n_l + n_o (1 - n_i),  N_R = n_l + n_i (1 - n_o)   (RS20 Eq. 48);  N_1 = lv1 + l12, N_2 = l12 + l2v, N_v = l2v + lv1.
Validity = site rules (flux caps) + Abelian Gauss law on every physical link (two ends) and every virtual link.
Checks: the valid codes are exactly the images of the skqd labels (exhaustive at 2x2 and 2x3; structured count at 2x4);
decoder statistics (random acceptance, single-flip detection)."""
import sys, json, time, itertools
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *

class LSH:
    def __init__(self, M):
        self.M = M; self.lat = M.lat; self.basis = M.basis; self.ends = self.lat.ends()
        self.off = []; o = 0
        for s in range(self.lat.n_sites):
            self.off.append(o); o += 3 if len(self.ends[s]) == 2 else 6
        self.n_qubits = o
    @staticmethod
    def matter(NL, NR, n):
        if n in (0, 2):
            assert NL == NR
            return (NL, n // 2, n // 2)
        if (NL, NR) == (0, 1): return (0, 1, 0)
        if (NL, NR) == (1, 0): return (0, 0, 1)
        if (NL, NR) == (2, 1): return (1, 0, 1)
        raise ValueError((NL, NR, n))
    def encode(self, label):
        j2, n, iota = label; bits = []
        for s in range(self.lat.n_sites):
            f = [j2[l] for l, _ in self.ends[s]]
            if len(f) == 2:
                bits += list(self.matter(f[0], f[1], n[s]))
            else:
                if f[0] != f[1]: Nv = 1
                elif f[0] == 0: Nv = 0
                else:
                    Nv = 2 * iota[s] if (f[2] == 1 and n[s] == 1) else (0 if (f[2] == 0 and n[s] != 1) else None)
                    assert Nv is not None
                l12 = (f[0] + f[1] - Nv) // 2; l2v = (f[1] + Nv - f[0]) // 2; lv1 = (Nv + f[0] - f[1]) // 2
                bits += [l12, l2v, lv1] + list(self.matter(Nv, f[2], n[s]))
        return tuple(bits)
    def decode(self, bits, target_twoB=None):
        seen = {}; n = []; iota = []
        for s in range(self.lat.n_sites):
            o = self.off[s]; e = self.ends[s]
            if len(e) == 2:
                nl, ni, no = bits[o:o + 3]
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                if NL > 1 or NR > 1: return None, "site"
                fl = (NL, NR); io = 0
            else:
                l12, l2v, lv1, nl, ni, no = bits[o:o + 6]
                N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                if N1 > 1 or N2 > 1 or NR > 1: return None, "site"
                if Nv != NL: return None, "agl_virtual"
                fl = (N1, N2, NR); io = 1 if (Nv == 2) else 0
            n.append(ni + no); iota.append(io)
            for (l, _), f in zip(e, fl): seen.setdefault(l, []).append(f)
        for l in range(self.lat.n_links):
            if seen[l][0] != seen[l][1]: return None, "agl_link"
        if target_twoB is not None and sum(n[s] - self.lat.n_vac(s) for s in range(self.lat.n_sites)) != target_twoB:
            return None, "sector"
        lab = (tuple(seen[l][0] for l in range(self.lat.n_links)), tuple(n), tuple(iota))
        k = self.basis.index.get(lab)
        return (k, "ok") if k is not None else (None, "unknown")

res = {}
for Lx in (2, 3, 4):
    M = model(Lx); C = LSH(M); t0 = time.time()
    cws = [C.encode(b) for b in M.basis.labels]
    assert len(set(cws)) == M.basis.dim
    rt = all(C.decode(cw)[0] == k for k, cw in enumerate(cws))
    row = dict(n_qubits=C.n_qubits, dim=M.basis.dim, round_trip=bool(rt))
    if C.n_qubits <= 24:
        # exhaustive: every bit string that decodes (no sector filter) must be a codeword
        n_ok = 0; reasons = {}
        cwset = set(cws)
        for x in range(2 ** C.n_qubits):
            bits = tuple((x >> q) & 1 for q in range(C.n_qubits))
            k, why = C.decode(bits)
            if k is not None:
                n_ok += 1; assert bits in cwset
            else:
                reasons[why] = reasons.get(why, 0) + 1
        row.update(exhaustive_valid=n_ok, reject_reasons=reasons)
        for twoB in (0, 2):
            idx = M.basis.sector(twoB); det = 0; tot = 0; silent = 0; by = {}
            for k in idx:
                c = list(cws[k])
                for q in range(C.n_qubits):
                    c[q] ^= 1; tot += 1
                    kk, why = C.decode(tuple(c), twoB)
                    if kk is None: det += 1; by[why] = by.get(why, 0) + 1
                    elif kk != k: silent += 1
                    c[q] ^= 1
            row[f"B={twoB//2}"] = dict(dim=int(len(idx)), random_acceptance=len(idx) / 2 ** C.n_qubits,
                                       single_flip_detected=det / tot, silent_other=silent, by=by)
    else:
        for twoB in (0, 2):
            idx = M.basis.sector(twoB)
            rng = np.random.default_rng(20261116); det = tot = 0
            for k in rng.choice(idx, 2000, replace=False):
                c = list(cws[k])
                for q in range(C.n_qubits):
                    c[q] ^= 1; tot += 1
                    det += C.decode(tuple(c), twoB)[0] is None
                    c[q] ^= 1
            row[f"B={twoB//2}"] = dict(dim=int(len(idx)), random_acceptance=len(idx) / 2 ** C.n_qubits,
                                       single_flip_detected_sampled=det / tot, sample=2000)
    print(f"2x{Lx}:", row, f"({time.time()-t0:.1f}s)", flush=True)
    res[f"2x{Lx}"] = row
json.dump(res, open(__file__.replace(".py", ".json"), "w"), indent=1)
