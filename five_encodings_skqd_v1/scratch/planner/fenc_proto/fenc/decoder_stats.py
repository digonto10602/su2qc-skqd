import itertools
import numpy as np
from .codecs import get_codec, Reject

def _strings(c, twoB):
    if c.unit:
        return [int(c.encode(int(k))[0][0]) for k in c.basis.sector(twoB)]
    return sorted(set(np.concatenate([c.encode(int(k))[0] for k in c.basis.sector(twoB)]).tolist()))

def single_flip(name, Lx, twoB, sample=None, seed=20261116):
    c = get_codec(name, Lx)
    n_strings = c.support_count(twoB)
    if sample is None:
        strings = _strings(c, twoB); assert len(strings) == n_strings
    else:
        rng = np.random.default_rng(seed)
        ks = rng.choice(c.basis.sector(twoB), sample, replace=True)
        strings = []
        for k in ks:
            keys, amps = c.encode(int(k))
            strings.append(int(rng.choice(keys, p=np.abs(amps) ** 2 / np.sum(np.abs(amps) ** 2))))
    det = 0; by = {r: 0 for r in c.reasons}
    for key in strings:
        for q in range(c.n_qubits):
            try:
                c.decode(key ^ (1 << q), twoB)
            except Reject as r:
                det += 1; by[str(r)] += 1
    flips = len(strings) * c.n_qubits
    return dict(n_qubits=c.n_qubits, dim=int(len(c.basis.sector(twoB))), n_strings=int(n_strings), flips=flips, detected=det,
                detected_by=by, detected_fraction=det / flips, random_acceptance=n_strings / 2 ** c.n_qubits, sample=sample, seed=seed)
