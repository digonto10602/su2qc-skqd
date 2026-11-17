"""Audit 003 N3: fenc.ks.reference is bit-reproducible across processes (fixed ARPACK start vector above the dense limit)."""
import json
import os
import pathlib
import struct
import subprocess
import sys

import numpy as np

import fenc.ks as ks

_SRC = pathlib.Path(__file__).resolve().parents[2] / "src"
_CODE = (
    "import sys, json, struct; sys.path.insert(0, %r); import fenc; from fenc import ks\n"
    "out = {}\n"
    "for Lx, g2, twoB in ((4, 4.0, 2), (4, 2.0, 2), (3, 4.0, 2)):\n"
    "    r = ks.reference(Lx, g2, twoB)\n"
    "    out['%%d|%%s|%%d' %% (Lx, g2, twoB)] = [struct.pack('>d', r[k]).hex() for k in ('E0', 'emax', 'W', 'dt')]\n"
    "print(json.dumps(out))\n" % str(_SRC)
)


def _run():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("FENC_SRC", None)
    r = subprocess.run([sys.executable, "-c", _CODE], capture_output=True, text=True, env=env, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_two_fresh_processes_give_the_same_bits_and_the_package_value_to_1e14():
    a, b = _run(), _run()
    assert a == b                                              # E0, emax, W, dt: identical bit patterns
    f = lambda h: struct.unpack(">d", bytes.fromhex(h))[0]
    for key, (E0, emax, W, dt) in a.items():
        Lx, g2, twoB = key.split("|")
        pk = ks.model(int(Lx)).reference(float(g2), int(twoB), m=ks.POINTS[float(g2)])
        assert abs(f(dt) - pk.dt) <= 1e-14 * pk.dt, key
        assert abs(f(E0) - pk.E0) <= 1e-14 * abs(pk.E0) and abs(f(emax) - pk.emax) <= 1e-14 * abs(pk.emax), key
        assert abs(f(dt) - np.pi / f(W)) <= 1e-14 * pk.dt


def test_route_and_dense_cells_are_the_package_values():
    assert ks.reference_route(2, 0) == ks.reference_route(3, 0) == ks.reference_route(3, 2) == "dense"
    assert ks.reference_route(4, 0) == ks.reference_route(4, 2) == "arpack-seeded"
    for Lx, g2, twoB in ((2, 4.0, 0), (3, 2.0, 2)):
        pk = ks.model(Lx).reference(g2, twoB, m=ks.POINTS[g2])
        r = ks.reference(Lx, g2, twoB)
        assert r["dt"] == pk.dt and r["emax"] == pk.emax and r["energies"] == [float(e) for e in pk.energies]
