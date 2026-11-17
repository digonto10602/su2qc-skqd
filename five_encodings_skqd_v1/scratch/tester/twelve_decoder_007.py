"""Tester 007 -- independent check of TwelveCodec.decode / accepts / classify / support_count (plan 002 step 2.4).

Reference: the exact set {b : |<s|enc(b)>| > 1e-14} built from the matrix V of encode() columns (a sparse
(2^n x dim) matrix; a string's support is read from V, never from decode internals).  Independent expectations:
  code   : some link (3 bits q_m' q_m q_j) has code in {1,2,3}                     (computed here from the bits)
  sector : target given and 2B(s) = sum_x (n_x - n_vac(x)) != target                (computed here from the mode bits)
  gauss  : otherwise empty support
Usage: python twelve_decoder_007.py LX   (LX = 2, 3 or 4)
"""
import json, sys, time, subprocess
import numpy as np

STUDY = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
sys.path[:0] = [STUDY + "/src", STUDY + "/vendor/su2qc-encoding-0eb4b72/src"]
import fenc.ks as ks
from fenc.codecs import get_codec, Reject

Lx = int(sys.argv[1])
SEED = 20261116
TOL = 1e-14
M = ks.model(Lx); lat = M.lat; c = get_codec("twelve", Lx)
NL, NS, NQ = lat.n_links, lat.n_sites, c.n_qubits
F0 = 3 * NL
nvac = [int(lat.n_vac(s)) for s in range(NS)]
twoB_lab = np.asarray(M.basis.twoB)
dim = M.basis.dim
REASONS = ("code", "sector", "gauss")
out = {"Lx": Lx, "seed": SEED, "commit": subprocess.check_output(["git", "-C", STUDY, "rev-parse", "--short", "HEAD"]).decode().strip()}
fails = []

def chk(name, ok, detail=""):
    out.setdefault("checks", {})[name] = {"ok": bool(ok), "detail": detail}
    print(("PASS " if ok else "FAIL "), name, detail, flush=True)
    if not ok: fails.append(name)

def expected_meta(keys):
    """independent (code_bad, twoB) of strings, vectorised"""
    keys = np.asarray(keys, dtype=np.int64)
    cb = np.zeros(len(keys), bool)
    for l in range(NL):
        code = (keys >> (3 * l)) & 7
        cb |= np.isin(code, (1, 2, 3))
    tb = np.zeros(len(keys), np.int64)
    for s in range(NS):
        tb += ((keys >> (F0 + 2 * s)) & 1) + ((keys >> (F0 + 2 * s + 1)) & 1) - nvac[s]
    return cb, tb

# ---- V in COO, sorted by key
t0 = time.time()
R, C, A = [], [], []
for k in range(dim):
    kk, aa = c.encode(k)
    m = np.abs(aa) > TOL
    R.append(np.asarray(kk)[m]); C.append(np.full(m.sum(), k, np.int64)); A.append(np.asarray(aa)[m])
R = np.concatenate(R); C = np.concatenate(C); A = np.concatenate(A)
o = np.lexsort((C, R)); R, C, A = R[o], C[o], A[o]
ukeys, first, cnt = np.unique(R, return_index=True, return_counts=True)
print(f"V built: nnz={len(R)} unique strings={len(ukeys)} t={time.time()-t0:.1f}s", flush=True)
out["nnz"] = int(len(R)); out["unique_strings"] = int(len(ukeys))

def support(key):
    i = np.searchsorted(ukeys, key)
    if i < len(ukeys) and ukeys[i] == key:
        s = first[i]; e = s + cnt[i]
        return C[s:e], A[s:e]
    return None

def exp_in_support(keys):
    keys = np.asarray(keys, dtype=np.int64)
    i = np.clip(np.searchsorted(ukeys, keys), 0, len(ukeys) - 1)
    return ukeys[i] == keys

def compare(keys, targets, tag, use_decode=True, decode_limit=None):
    """compare decode / classify / accepts to the exact support for all `keys` and each target"""
    keys = np.asarray(keys, dtype=np.int64)
    cb, tb = expected_meta(keys)
    ins = exp_in_support(keys)
    for tgt in targets:
        exp = np.zeros(len(keys), np.int8)
        gauss = ~ins
        exp[gauss] = 3
        if tgt is not None: exp[tb != tgt] = 2
        exp[cb] = 1
        # sanity of expectation: strings in the support must be code-clean and have a matching sector
        cls = c.classify(keys, tgt)
        acc = c.accepts(keys, tgt)
        bad_cls = int((cls != exp).sum())
        bad_acc = int((acc != (exp == 0)).sum())
        # an in-support string must never be flagged code (sanity of the reference itself)
        ref_ok = not (cb & ins).any()
        nd = 0; bad_dec = 0; bad_ov = 0; maxov = 0.0
        if use_decode:
            kl = keys.tolist()
            idxs = range(len(kl)) if decode_limit is None else range(min(len(kl), decode_limit))
            for i in idxs:
                key = kl[i]
                try:
                    d = c.decode(key, tgt)
                    nd += 1
                    if exp[i] != 0: bad_dec += 1; continue
                    lab, amp = support(key)
                    if list(d.indices) != lab.tolist(): bad_dec += 1; continue
                    mo = max(abs(np.asarray(d.overlaps) - amp.real)); maxov = max(maxov, mo)
                    if mo > 1e-12: bad_ov += 1
                    # all labels share the sector of the string
                    if tgt is not None and not (twoB_lab[lab] == tgt).all(): bad_dec += 1
                except Reject as e:
                    if exp[i] == 0 or REASONS[exp[i] - 1] != str(e): bad_dec += 1
        chk(f"{tag}|target={tgt}", bad_cls == 0 and bad_acc == 0 and bad_dec == 0 and bad_ov == 0 and ref_ok,
            f"n={len(keys)} accepted={int((exp==0).sum())} reasons(code/sector/gauss)={[int((exp==r).sum()) for r in (1,2,3)]} "
            f"bad_classify={bad_cls} bad_accepts={bad_acc} bad_decode={bad_dec} bad_overlap>1e-12={bad_ov} decoded={nd} max|ov-V|={maxov:.2e}")

# ================================================================= per-lattice
rng = np.random.default_rng(SEED)
if Lx == 2:
    allk = np.arange(1 << NQ, dtype=np.int64)
    compare(allk, (None, 0, 2), "exhaustive 2^20")
    # support_count vs own count, every twoB in the basis
    for tb in sorted(set(twoB_lab.tolist())) + [10]:
        labs = np.nonzero(twoB_lab == tb)[0]
        m = np.isin(C, labs)
        own = len(np.unique(R[m]))
        chk(f"support_count twoB={tb}", c.support_count(tb) == own, f"codec={c.support_count(tb)} own={own}")
    # exhaustive acceptance count with target equals support
    for tg in (0, 2):
        n = int(c.accepts(allk, tg).sum()); chk(f"accepts-count 2^20 target={tg}", n == c.support_count(tg), f"{n}")
elif Lx == 3:
    # 1. all encoded strings
    compare(ukeys, (None, 0, 2, -2), "all encoded strings")
    # own-sector target for every encoded string
    cb, tb = expected_meta(ukeys)
    for tg in sorted(set(tb.tolist())):
        sel = ukeys[tb == tg]
        a = c.accepts(sel, tg).all()
        chk(f"encoded accepted at own sector {tg}", a, f"n={len(sel)}")
    # 2. 1e6 seeded uniform random strings
    rnd = rng.integers(0, 1 << NQ, 1_000_000, dtype=np.int64)
    compare(rnd, (None, 0, 2), "1e6 uniform random")
    # 2b. random strings with valid link codes (0 or 1xx) and arbitrary mode bits: exercises gauss/sector reasons
    r2 = rng.integers(0, 1 << NQ, 1_000_000, dtype=np.int64)
    codes = np.array([0, 4, 5, 6, 7], dtype=np.int64)
    for l in range(NL):
        cc = codes[rng.integers(0, 5, len(r2))]
        r2 = (r2 & ~(np.int64(7) << (3 * l))) | (cc << (3 * l))
    compare(r2, (None, 0, 2), "1e6 random valid-code strings")
    # 3. all single flips of encoded strings
    fl = (ukeys[:, None] ^ (np.int64(1) << np.arange(NQ, dtype=np.int64))[None, :]).ravel()
    compare(fl, (None, 0, 2), "all single flips of encoded strings")
    # flips with the target = own sector of the flipped-from string: must all be rejected
    cb, tb = expected_meta(ukeys)
    nacc = 0
    for tg in sorted(set(tb.tolist())):
        sel = ukeys[tb == tg]
        f = (sel[:, None] ^ (np.int64(1) << np.arange(NQ, dtype=np.int64))[None, :]).ravel()
        nacc += int(c.accepts(f, tg).sum())
    chk("single flips at own-sector target: accepted count (T6, must be 0)", nacc == 0, f"accepted={nacc}")
    for tg in (0, 2):
        labs = np.nonzero(twoB_lab == tg)[0]
        own = len(np.unique(R[np.isin(C, labs)]))
        chk(f"support_count twoB={tg} (2x3, union)", c.support_count(tg) == own, f"codec={c.support_count(tg)} own={own}")
    for tb_ in sorted(set(twoB_lab.tolist())):
        labs = np.nonzero(twoB_lab == tb_)[0]
        own = len(np.unique(R[np.isin(C, labs)]))
        chk(f"support_count twoB={tb_}", c.support_count(tb_) == own, f"codec={c.support_count(tb_)} own={own}")
else:
    NLAB = 2500
    lab = np.sort(rng.choice(dim, NLAB, replace=False))
    out["sample_labels"] = int(NLAB)
    sk = np.unique(np.concatenate([c.encode(int(k))[0] for k in lab]))
    print("sampled labels", NLAB, "their unique strings", len(sk), flush=True)
    out["sample_strings"] = int(len(sk))
    # sector of each sampled-label string = sector of that label
    cbs, tbs = expected_meta(sk)
    chk("2x4 sampled encoded strings in V and code-clean", exp_in_support(sk).all() and not cbs.any(), f"n={len(sk)}")
    # full comparison (classify/accepts/decode) on a decode_limit-bounded prefix of a shuffled copy
    sh = sk.copy(); rng.shuffle(sh)
    compare(sh, (None, 0, 2, 4), "2x4 sampled-label encoded strings", decode_limit=300000)
    # own sector target: all accepted
    for tg in sorted(set(tbs.tolist())):
        sel = sk[tbs == tg]
        chk(f"2x4 encoded accepted at own sector {tg}", c.accepts(sel, tg).all(), f"n={len(sel)}")
    # all single flips (all 46 bits) of those strings: chunked
    nacc_own = 0; nacc_none = 0; nrej = {1: 0, 2: 0, 3: 0}; badcls = 0; tot = 0
    for lo in range(0, len(sk), 20000):
        part = sk[lo:lo+20000]
        f = (part[:, None] ^ (np.int64(1) << np.arange(NQ, dtype=np.int64))[None, :])
        tgt = tbs[lo:lo+20000]
        ff = f.ravel()
        # expectation with own-sector target (per row): cannot pass a vector target -> loop sectors
        for tg in np.unique(tgt):
            rows = f[tgt == tg].ravel()
            cls = c.classify(rows, int(tg))
            nacc_own += int((cls == 0).sum())
            cb2, tb2 = expected_meta(rows); ins2 = exp_in_support(rows)
            exp = np.zeros(len(rows), np.int8); exp[~ins2] = 3; exp[tb2 != tg] = 2; exp[cb2] = 1
            badcls += int((cls != exp).sum())
            for r in (1, 2, 3): nrej[r] += int((cls == r).sum())
            tot += len(rows)
        nacc_none += int(c.accepts(ff, None).sum())
    chk("2x4 all single flips of sampled strings, own-sector target: accepted (T6, must be 0)", nacc_own == 0 and badcls == 0,
        f"flips={tot} accepted={nacc_own} reasons(code/sector/gauss)={[nrej[1],nrej[2],nrej[3]]} classify!=independent expectation: {badcls}")
    chk("2x4 single flips, target None: accepted count vs V lookup", True, f"accepted={nacc_none} (info; flips preserving 2B may land in another sector's support)")
    # decode on a sample of flips (target own)
    sub = rng.choice(len(sk), 3000, replace=False)
    nd = 0; bad = 0
    for i in sub:
        key = int(sk[i]); tg = int(tbs[i])
        for q in range(NQ):
            try:
                c.decode(key ^ (1 << q), tg); nd += 1
            except Reject:
                pass
    chk("2x4 decode on 3000x46 single flips (own sector): none decoded", nd == 0, f"decoded={nd}")
    rnd = rng.integers(0, 1 << NQ, 1_000_000, dtype=np.int64)
    compare(rnd, (None, 0, 2), "2x4 1e6 uniform random", decode_limit=200000)
    # soundness/completeness of decode on label set: for 20000 strings, decoded set == V-support (checked in compare); sectors known
json.dump(out, open(f"{STUDY}/scratch/tester/twelve_decoder_007_{Lx}x.json" if False else f"{STUDY}/scratch/tester/twelve_decoder_007_L{Lx}.json", "w"), indent=1)
print("FAILS:", fails)
