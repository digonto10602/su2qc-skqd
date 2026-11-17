"""Prototype of plan 003 step 5.1: decoder statistics without sector knowledge.  NOT production code."""


def install():
    from fenc import decoder_stats as ds

    if getattr(ds, "_proto_m5", False):
        return
    ds._proto_m5 = True
    orig, orig_codes = ds.single_flip, ds._reason_codes

    def single_flip(name, Lx, twoB, sample=None, seed=ds.SEED, sector_known=True):
        if sector_known:
            out = orig(name, Lx, twoB, sample, seed)
            out["sector_known"] = True
            return out
        ds._reason_codes = lambda c, flips, tb: orig_codes(c, flips, None)
        try:
            out = orig(name, Lx, twoB, sample, seed)
        finally:
            ds._reason_codes = orig_codes
        c = ds.get_codec(name, Lx)
        import numpy as np
        twoBs = sorted(set(int(t) for t in c.basis.twoB))
        n_all = sum(int(c.support_count(t)) for t in twoBs)
        out["sector_known"] = False
        out["random_acceptance"] = n_all / 2 ** c.n_qubits
        return out

    ds.single_flip = single_flip
