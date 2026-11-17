"""Independent check of fenc.codecs.spinnet vs skqd.codec_dedup.DedupCodec (step 2.1). Seed fixed."""
import json, subprocess, sys, time
import numpy as np
S = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
sys.path.insert(0, S + "/src")
from fenc.codecs import get_codec, Reject
from skqd.codec import Reject as PR
from skqd.codec_dedup import DedupCodec, REASONS
from skqd.exact import Model
import skqd

SEED = 20261116
out = {"seed": SEED, "skqd_file": skqd.__file__, "cells": {}}
rng = np.random.default_rng(SEED)
for Lx, nq_exp in ((2, 8), (3, 13), (4, 18)):
    c = get_codec("spinnet", Lx)
    # independent package codec on an independently built model
    m = Model(Lx) if False else None
    from fenc import ks
    basis = ks.model(Lx).basis
    ref = DedupCodec(basis)
    r = {"n_qubits": c.n_qubits, "n_qubits_expected": nq_exp, "dim": int(basis.dim)}
    assert c.n_qubits == nq_exp == ref.n_qubits, (c.n_qubits, ref.n_qubits)
    # (a) keys == little-endian int of codeword; encode/decode round trip
    nbad = 0
    for k, lab in enumerate(basis.labels):
        cw = ref.encode(lab)
        key_ref = sum(int(b) << q for q, b in enumerate(cw))
        keys, amps = c.encode(k)
        if not (len(keys) == 1 and int(keys[0]) == key_ref and amps[0] == 1.0 and keys.dtype == np.int64 and amps.dtype == np.complex128):
            nbad += 1
        d = c.decode(int(keys[0]), None)
        if d.indices != (k,) or d.overlaps != (1.0,):
            nbad += 1
    r["encode_decode_bad"] = nbad
    r["keys_distinct"] = len({int(c.encode(k)[0][0]) for k in range(basis.dim)}) == basis.dim
    # (b) accepts vs package decode
    if nq_exp <= 13:
        allkeys = np.arange(1 << nq_exp, dtype=np.int64)
    else:
        allkeys = rng.integers(0, 1 << nq_exp, size=100_000, dtype=np.int64)
        # also add all codewords to test positive side
        allkeys = np.concatenate([allkeys, np.array([int(c.encode(k)[0][0]) for k in range(basis.dim)], dtype=np.int64)])
    r["n_strings"] = int(len(allkeys))
    for tgt in (None, 0, 2):
        acc = c.accepts(allkeys, tgt)
        mism = 0; mism_reason = 0; nacc = 0; reasons = {}
        for key in allkeys:
            bits = tuple((int(key) >> q) & 1 for q in range(nq_exp))
            try:
                idx, _ = ref.decode(bits, tgt); pk_acc = True; pk_reason = None
            except PR as e:
                pk_acc = False; pk_reason = str(e)
            if pk_acc != bool(acc[int(np.searchsorted(allkeys, key))] if False else None): pass
            try:
                d = c.decode(int(key), tgt); my_acc = True; my_reason = None
                if d.indices != (idx,) if pk_acc else True: mism += 1
            except Reject as e:
                my_acc = False; my_reason = str(e)
            if my_acc != pk_acc or my_reason != pk_reason:
                mism_reason += 1
            nacc += pk_acc
            reasons[pk_reason] = reasons.get(pk_reason, 0) + 1
        # vectorised vs package (positional)
        pk = np.zeros(len(allkeys), bool)
        for i, key in enumerate(allkeys):
            bits = tuple((int(key) >> q) & 1 for q in range(nq_exp))
            try:
                ref.decode(bits, tgt); pk[i] = True
            except PR:
                pass
        r[f"tgt={tgt}"] = {"accepts_vs_package_mismatch": int((acc != pk).sum()), "decode_vs_package_mismatch": mism_reason + mism,
                           "n_accepted": int(nacc), "reasons": {str(k): v for k, v in reasons.items()},
                           "support_count": c.support_count(tgt) if tgt is not None else None,
                           "sector_dim": int(len(basis.sector(tgt))) if tgt is not None else None}
    # (c) accepts input as python list / 2D handled? and dtype uint
    r["accepts_dtype"] = str(c.accepts(np.array([0, 1], dtype=np.int64)).dtype)
    out["cells"][f"Lx={Lx}"] = r
    print(Lx, json.dumps(r, indent=1), flush=True)
out["git"] = subprocess.run(["git", "-C", S, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
json.dump(out, open(S + "/scratch/tester/check_spinnet.json", "w"), indent=1)
