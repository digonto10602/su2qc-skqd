"""Workstream HC, step HC1: units, segments, tasks, cases, angle sets and exact targets of the VQE compression loop.

Plan in force: notes/PLAN-HC-vqe-compression.md, section 2 (units, segments, tasks, exactness criteria X1-X5, angle
sets) and section 3 (program contract).  Everything here is trusted evaluator-side code; no proposer code runs here.

Ansatz (notes/PLAN-H-vqe.md, src/h_ansatz.py): one layer of variant V is the product of exp(-i theta_gamma H_gamma) over
the factor sequence of V (HPD: hops, plaquettes, diag; HD: hops, diag; first listed acts first).  Angle mode tied: one
angle per (layer, kind), kinds diag / hop / plaq.  Both variants end with `diag`, so the cyclic factor sequence of every
variant wraps (a new layer, new angles) right after `diag`.

Segment (plan section 2): a contiguous run of the cyclic factor sequence of HPD or HD, at most two layers long
(operator-exact), or the start state followed by the first n factors of layer 1 (start-exact).  Canonical id: the factor
names joined by '>' with '|' at the layer wrap, e.g. 'hop2>hop3', 'plaq1>diag|hop0'; start segments 'start' and
'start+hop0>...'.  Accepted aliases (also as SEGMENTS of a program): term:<name>, pair:<a>,<b> (pair:diag,hop0 crosses the
layer boundary), group:hops, group:plaqs, layer:<V>, layer2:<V>, run:<V>:<i>:<n> (n factors from position i of V's
layer, cyclic), start, start+run:<V>:<n>, start+layer:<V>, seq:<canonical id>; wildcards term:* pair:* group:* layer:*
layer2:* start+layer:* start+run:*  (pair:* = every consecutive pair of the cyclic HPD and HD sequences).

Units (plan section 2, assembled in step HC3, listed here): U1 layer (lattice x variant), U2 layer boundary (two layers,
independent angles), U3 start + layer 1 (lattice x sector-start x variant), U4 start + L layers, L = 1, 2, 3.

Tasks: dupflux-bulk, spinnet-bulk (operator-exact segments); dupflux-start, spinnet-start (start-exact segments).
Mode trial = the 2x3 cases, mode full = 2x3 and 2x4.  Sector-starts of the start tasks: B0 (vacuum) and B1 (the
fixed-symmetry start cos(a) u1 + sin(a) u, every sign pattern, free angle a; PLAN-H-vqe section 2).

Case index (for the angle seed of plan section 2): the position of the case in the canonical enumeration of its task and
lattice (every run of the cyclic HPD and HD sequences up to two layers, deduplicated, ordered by length, then variant
HPD before HD, then start position; start tasks: sector B0 before B1, then run length, then variant).  It depends only
on the task and the lattice, never on the program.
Angle seed: numpy.random.default_rng(20261203 + 100000 Lx + 1000 case_index + set_index) (plan section 2); one value
uniform in [-pi, pi] per angle label (labels in canonical order), then, for B1 start cases, one more for the start angle
a.  Sets 0, 1, 2 are the random X1 sets (trial: set 0 only), sets 3..9 are added by the coverage check X4 when needed.
X2 / X3 builds (Amendment A1.1, zero policy "continued"): x = set 0, y = set 1, z = set 2, 0, x+y, x+y-z, and the
small sets s_k (k = 2, 4, ..., 12) and s_k+x-z (start angle a held at its set-0 value); X1 in full mode also at s_10.
States of X1 at 2x4 (plan section 2): 500 valid states per sector, numpy.random.default_rng(SEED_STATES + 100000 Lx +
10000 twoB) without replacement; 2 random superpositions of all valid states per sector, complex Gaussian, normalised,
default_rng(SEED_SUPER + 100000 Lx + 10000 twoB + j).
"""
from __future__ import annotations

import functools
import itertools
import os
import sys

import math

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
for _p in (HERE, os.path.join(STUDY, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import h_ansatz as HA                                            # noqa: E402

ENCODINGS = ("dupflux", "spinnet")
LATTICES = (3, 4)
VARIANTS = ("HPD", "HD")
SECTOR_STARTS = ("B0", "B1")
TWOB = {"B0": 0, "B1": 2}
TASKS = {"dupflux-bulk": ("dupflux", "operator"), "spinnet-bulk": ("spinnet", "operator"),
         "dupflux-start": ("dupflux", "start"), "spinnet-start": ("spinnet", "start")}
MODES = ("trial", "full")
MODE_LATTICES = {"trial": (3,), "full": (3, 4)}
KINDS = ("diag", "hop", "plaq")                                  # canonical label order (h_ansatz.KIND_CODE)
ANGLE_SEED_BASE = 20261203                                       # plan section 2
SEED_STATES = ANGLE_SEED_BASE + 5_000_000                        # + 100000 Lx + 10000 twoB (2x4 valid-state choice)
SEED_SUPER = ANGLE_SEED_BASE + 6_000_000                         # + 100000 Lx + 10000 twoB + j (superpositions)
N_STATES_2X4 = 500                                               # plan section 2, X1
N_SUPER_2X4 = 2                                                  # plan section 2, X1
N_RANDOM_SETS = {"trial": 1, "full": 3}                          # plan section 2: 3 seeded sets (trial: 1) + X3 sets
MAX_SETS = 10                                                    # plan X4: angle sets added up to 10
WIRE_LIMIT = {("dupflux", 3): 20, ("dupflux", 4): 28, ("spinnet", 3): 20, ("spinnet", 4): 25}   # plan section 1


def kind_of(name: str) -> str:
    return "diag" if name == "diag" else ("hop" if name.startswith("hop") else "plaq")


# ------------------------------------------------------------------------------------------------ sectors and layers
@functools.lru_cache(maxsize=None)
def sector(Lx: int, twoB: int):
    return HA.Sector(int(Lx), int(twoB), eig=False)


@functools.lru_cache(maxsize=None)
def layer_seq(Lx: int, variant: str) -> tuple:
    return tuple(sector(Lx, 0).layer(variant))


def term_names(Lx: int) -> list:
    return list(sector(Lx, 0).names)


def check_wire_limits():
    """The plan's wire limits (section 1) are the H3 register sizes: checked against the builders, never assumed."""
    import h_circuits as HC
    out = {}
    for (enc, Lx), lim in WIRE_LIMIT.items():
        nw = int(HC.get_builder(enc, Lx).n_wires)
        out[f"{enc} 2x{Lx}"] = {"plan_limit": lim, "h3_n_wires": nw, "equal": nw == lim}
    return out


# ------------------------------------------------------------------------------------------------ segments
def canon(factors) -> str:
    """Canonical id of a run [(layer offset, name)]: names joined by '>' and '|' at each layer step."""
    out = ""
    for k, (off, nm) in enumerate(factors):
        if k:
            out += "|" if off != factors[k - 1][0] else ">"
        out += nm
    return out


def parse_canon(s: str):
    fac = []
    for off, part in enumerate(s.split("|")):
        for nm in part.split(">"):
            if not nm:
                raise ValueError(f"empty factor name in {s!r}")
            fac.append((off, nm))
    return fac


def run_of(Lx: int, variant: str, i: int, n: int):
    seq = layer_seq(Lx, variant)
    m = len(seq)
    if not (0 <= i < m) or not (1 <= n <= 2 * m):
        raise ValueError(f"run {variant}:{i}:{n} outside 0 <= i < {m}, 1 <= n <= {2 * m}")
    fac, off = [], 0
    for k in range(n):
        j = (i + k) % m
        if k and j == 0:
            off += 1
        fac.append((off, seq[j]))
    return fac


def runs(Lx: int, variant: str):
    """Every run of the cyclic sequence of `variant`, as (i, n, factors)."""
    m = len(layer_seq(Lx, variant))
    for n in range(1, 2 * m + 1):
        for i in range(m):
            yield i, n, run_of(Lx, variant, i, n)


def segment_variants(Lx: int, factors) -> list:
    """Variants in which the factor list is a run of the cyclic sequence (the wrap must follow 'diag')."""
    out = []
    for V in VARIANTS:
        if len(factors) > 2 * len(layer_seq(Lx, V)):
            continue
        for i, n, fac in runs(Lx, V):
            if n == len(factors) and fac == list(factors):
                out.append(V)
                break
    return out


def prefix_variants(Lx: int, factors) -> list:
    """Variants whose layer 1 starts with the factor list (start segments, at most one layer)."""
    return [V for V in VARIANTS if len(factors) <= len(layer_seq(Lx, V)) and
            all(off == 0 for off, _ in factors) and list(layer_seq(Lx, V)[:len(factors)]) == [nm for _, nm in factors]]


def expand_alias(alias: str, Lx: int, klass: str) -> list:
    """Canonical segment ids of one SEGMENTS entry (wildcards expand to several).  ValueError if not a segment of the
    class ('operator' or 'start') on this lattice."""
    a = alias.strip()
    if klass == "operator":
        if a.startswith("start"):
            raise ValueError(f"{alias!r} is a start segment, not an operator-exact one")
        if a == "term:*":
            return [canon([(0, nm)]) for nm in term_names(Lx)]
        if a == "pair:*":
            out = []
            for V in VARIANTS:
                seq = layer_seq(Lx, V)
                for i in range(len(seq)):
                    s = canon(run_of(Lx, V, i, 2))
                    if s not in out:
                        out.append(s)
            return out
        if a == "group:*":
            return [expand_alias("group:hops", Lx, klass)[0], expand_alias("group:plaqs", Lx, klass)[0]]
        if a == "layer:*":
            return [canon(run_of(Lx, V, 0, len(layer_seq(Lx, V)))) for V in VARIANTS]
        if a == "layer2:*":
            return [canon(run_of(Lx, V, 0, 2 * len(layer_seq(Lx, V)))) for V in VARIANTS]
        if a.startswith("term:"):
            fac = [(0, a[5:])]
        elif a.startswith("pair:"):
            x, y = a[5:].split(",")
            fac = [(0, x), (1 if x == "diag" else 0, y)]
        elif a == "group:hops":
            fac = [(0, nm) for nm in layer_seq(Lx, "HPD") if kind_of(nm) == "hop"]
        elif a == "group:plaqs":
            fac = [(0, nm) for nm in layer_seq(Lx, "HPD") if kind_of(nm) == "plaq"]
        elif a.startswith("layer:"):
            V = a[6:]
            fac = run_of(Lx, V, 0, len(layer_seq(Lx, V)))
        elif a.startswith("layer2:"):
            V = a[7:]
            fac = run_of(Lx, V, 0, 2 * len(layer_seq(Lx, V)))
        elif a.startswith("run:"):
            V, i, n = a[4:].split(":")
            fac = run_of(Lx, V, int(i), int(n))
        elif a.startswith("seq:"):
            fac = parse_canon(a[4:])
        else:
            raise ValueError(f"unknown segment alias {alias!r}")
        if any(nm not in term_names(Lx) for _, nm in fac):
            raise ValueError(f"{alias!r}: unknown term name at 2x{Lx}")
        if not segment_variants(Lx, fac):
            raise ValueError(f"{alias!r} is not a run of the HPD or HD cyclic sequence at 2x{Lx}")
        return [canon(fac)]
    if klass != "start":
        raise ValueError(klass)
    if not a.startswith("start"):
        raise ValueError(f"{alias!r} is not a start segment")
    if a == "start":
        return ["start"]
    if a == "start+layer:*":
        return [f"start+{canon(run_of(Lx, V, 0, len(layer_seq(Lx, V))))}" for V in VARIANTS]
    if a == "start+run:*":
        out = []
        for V in VARIANTS:
            for n in range(1, len(layer_seq(Lx, V)) + 1):
                s = f"start+{canon(run_of(Lx, V, 0, n))}"
                if s not in out:
                    out.append(s)
        return out
    if a.startswith("start+layer:"):
        V = a[len("start+layer:"):]
        fac = run_of(Lx, V, 0, len(layer_seq(Lx, V)))
    elif a.startswith("start+run:"):
        V, n = a[len("start+run:"):].split(":")
        if not 1 <= int(n) <= len(layer_seq(Lx, V)):
            raise ValueError(f"{alias!r}: n outside 1..{len(layer_seq(Lx, V))}")
        fac = run_of(Lx, V, 0, int(n))
    elif a.startswith("start+seq:") or a.startswith("start+"):
        fac = parse_canon(a.split("+", 1)[1].replace("seq:", "", 1))
    else:
        raise ValueError(f"unknown start segment alias {alias!r}")
    if not prefix_variants(Lx, fac):
        raise ValueError(f"{alias!r} is not the start of layer 1 of HPD or HD at 2x{Lx}")
    return [f"start+{canon(fac)}"]


def segment_factors(seg: str):
    """[(layer offset, name)] of a canonical id ('start' -> [])."""
    if seg == "start":
        return []
    if seg.startswith("start+"):
        return parse_canon(seg[len("start+"):])
    return parse_canon(seg)


def angle_labels(factors) -> list:
    labs = sorted({(off, kind_of(nm)) for off, nm in factors}, key=lambda t: (t[0], KINDS.index(t[1])))
    return [f"L{off + 1}:{k}" for off, k in labs]


def factor_label(off: int, name: str) -> str:
    return f"L{off + 1}:{kind_of(name)}"


# ------------------------------------------------------------------------------------------------ cases
class Case:
    """One circuit a program must build: (task, lattice, segment[, sector-start]).  Angles and sign patterns vary."""

    def __init__(self, task, Lx, seg, start, index):
        self.task, self.Lx, self.seg, self.start, self.index = task, int(Lx), seg, start, int(index)
        self.encoding, self.klass = TASKS[task]
        self.factors = segment_factors(seg)
        self.labels = angle_labels(self.factors)
        self.key = f"2x{self.Lx}:{seg}" if start is None else f"2x{self.Lx}:{start}:{seg}"
        self.wire_limit = WIRE_LIMIT[(self.encoding, self.Lx)]
        if self.klass == "operator":
            self.variants = segment_variants(self.Lx, self.factors)
        else:
            self.variants = prefix_variants(self.Lx, self.factors) if self.factors else list(VARIANTS)

    @property
    def twoB(self):
        return None if self.start is None else TWOB[self.start]

    def sign_patterns(self) -> list:
        if self.start != "B1":
            return [()]
        n_pairs = sum(1 for o in sector(self.Lx, 2).b1_pairs() if len(o) == 2)
        return [tuple(p) for p in itertools.product((1, -1), repeat=n_pairs)]

    def has_a(self) -> bool:
        return self.start == "B1"

    def describe(self) -> dict:
        return {"key": self.key, "task": self.task, "lattice": f"2x{self.Lx}", "segment": self.seg,
                "sector_start": self.start, "case_index": self.index, "factors": [list(f) for f in self.factors],
                "angle_labels": self.labels, "variants": self.variants, "wire_limit": self.wire_limit,
                "sign_patterns": [list(s) for s in self.sign_patterns()]}


@functools.lru_cache(maxsize=None)
def task_cases(task: str, Lx: int) -> tuple:
    """Canonical enumeration of every case of a task on one lattice (fixes the case index)."""
    enc, klass = TASKS[task]
    segs = []
    if klass == "operator":
        rows = []
        for vi, V in enumerate(VARIANTS):
            for i, n, fac in runs(Lx, V):
                rows.append((n, vi, i, canon(fac)))
        for n, vi, i, s in sorted(rows):
            if s not in segs:
                segs.append(s)
        return tuple(Case(task, Lx, s, None, k) for k, s in enumerate(segs))
    out = []
    for st in SECTOR_STARTS:
        rows = [(0, 0, "start")]
        for vi, V in enumerate(VARIANTS):
            for n in range(1, len(layer_seq(Lx, V)) + 1):
                rows.append((n, vi, f"start+{canon(run_of(Lx, V, 0, n))}"))
        seen = []
        for n, vi, s in sorted(rows):
            if s not in seen:
                seen.append(s)
        for s in seen:
            out.append((st, s))
    return tuple(Case(task, Lx, s, st, k) for k, (st, s) in enumerate(out))


UNIT_L = (1, 2, 3)                                                 # plan section 2: U4 = start + L layers


@functools.lru_cache(maxsize=None)
def unit_extra_cases(task: str, Lx: int) -> tuple:
    """Start-exact unit cases that are not cases of a program (plan section 2: "U4 is never proposed directly"): the
    start followed by L = 2, 3 whole layers, for both sector starts and both variants.  Their case index continues the
    task's enumeration (so their seeded angle sets are distinct from every program case).  Empty for bulk tasks."""
    if TASKS[task][1] != "start":
        return ()
    base = len(task_cases(task, Lx))
    out = []
    for st in SECTOR_STARTS:
        for V in VARIANTS:
            m = len(layer_seq(Lx, V))
            for L in UNIT_L[1:]:
                out.append(Case(task, Lx, "start+" + canon(run_of(Lx, V, 0, L * m) if L * m <= 2 * m else
                                                           _layers(Lx, V, L)), st, base + len(out)))
    return tuple(out)


def _layers(Lx: int, variant: str, L: int) -> list:
    seq = layer_seq(Lx, variant)
    return [(off, nm) for off in range(L) for nm in seq]


def get_case(task: str, key: str) -> Case:
    Lx = int(key.split(":", 1)[0][2:])
    for c in task_cases(task, Lx) + unit_extra_cases(task, Lx):
        if c.key == key:
            return c
    raise KeyError(f"{key!r} is not a case of {task}")


def cases_for(task: str, mode: str, segments) -> list:
    """Cases of a program: every lattice of the mode x every segment of its SEGMENTS (aliases expanded) x (start
    tasks) both sector-starts.  ValueError for a segment that is not one of the task."""
    if task not in TASKS:
        raise ValueError(f"unknown task {task!r}; tasks = {sorted(TASKS)}")
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    klass = TASKS[task][1]
    out = []
    for Lx in MODE_LATTICES[mode]:
        segs = []
        for a in segments:
            for s in expand_alias(a, Lx, klass):
                if s not in segs:
                    segs.append(s)
        by_key = {c.key: c for c in task_cases(task, Lx)}
        for s in segs:
            starts = [None] if klass == "operator" else list(SECTOR_STARTS)
            for st in starts:
                key = f"2x{Lx}:{s}" if st is None else f"2x{Lx}:{st}:{s}"
                out.append(by_key[key])
    return out


# ------------------------------------------------------------------------------------------------ angle sets
def angle_set(case: Case, set_index: int) -> dict:
    """{label: angle} (+ 'a' for B1 start cases) of one seeded set (plan section 2)."""
    seed = ANGLE_SEED_BASE + 100000 * case.Lx + 1000 * case.index + int(set_index)
    rng = np.random.default_rng(seed)
    v = rng.uniform(-np.pi, np.pi, len(case.labels) + (1 if case.has_a() else 0))
    d = {lab: float(x) for lab, x in zip(case.labels, v)}
    if case.has_a():
        d["a"] = float(v[-1])
    d["_seed"] = seed
    return d


def x3_sets(case: Case) -> dict:
    """The X3 sets: x = set 0, y = set 1, zero, x + y over the angle labels; the start angle a is held at set 0's."""
    x, y = angle_set(case, 0), angle_set(case, 1)
    out = {"x": {k: x[k] for k in case.labels}, "y": {k: y[k] for k in case.labels},
           "zero": {k: 0.0 for k in case.labels}, "x+y": {k: x[k] + y[k] for k in case.labels}}
    if case.has_a():
        for v in out.values():
            v["a"] = x["a"]
    return out


SMALL_SCALES = (2, 4, 6, 8)        # zero policy "small_sets" (the executor's proposal, NOT signed: Amendment A1.1)
CONT_SCALES = (2, 4, 6, 8, 10, 12)  # zero policy "continued" (Amendment A1.1 item 3, in force): small sets s_k
X1_SMALL_SCALE = 10                # Amendment A1.1 item 3: X1 in full mode also at s_10 (inside the raw windows)


def small_set(case: Case, k: int) -> dict:
    """s_k: every layer angle of magnitude in [10^-k, 2 10^-k]; sign and position in the range from set 0 (x)."""
    x = angle_set(case, 0)
    return {lab: math.copysign(10.0 ** (-k) * (1.0 + abs(x[lab]) / math.pi), x[lab]) for lab in case.labels}


def x1_small_set(case: Case) -> dict:
    """The extra X1 set of full mode (s_10), with the start angle a of set 0 for B1 starts."""
    d = small_set(case, X1_SMALL_SCALE)
    if case.has_a():
        d["a"] = angle_set(case, 0)["a"]
    d["_seed"] = None
    d["_name"] = f"s{X1_SMALL_SCALE}"
    return d


def x3_quads(case: Case, policy: str = "continued") -> tuple:
    """(sets, quads) of X2 / X3.  sets {name: angles}; quads [(p1, p2, m1, m2)] with p(p1) + p(p2) - p(m1) - p(m2) = 0
    for an affine parameter.
    policy "continued" (in force, Amendment A1.1 item 3): sets x = set 0, y = set 1, z = set 2, zero, x+y, x+y-z, and
    for k in CONT_SCALES s_k (small_set) and s_k+x-z: 18 builds; quads (x+y, zero, x, y), (x, y, z, x+y-z) and
    (s_k, x, z, s_k+x-z) for the six k.  Every set counts for X2 (the zero set included).
    policy "plan": the plan's sets 0 / x / y / x+y (quad (x+y, zero, x, y)).
    policy "small_sets": the executor's unsigned proposal (k in SMALL_SCALES, zero set diagnostic only).
    The start angle a is held at set 0's value."""
    x, y = angle_set(case, 0), angle_set(case, 1)
    L = case.labels
    if policy == "plan":
        sets = {"x": {k: x[k] for k in L}, "y": {k: y[k] for k in L}, "zero": {k: 0.0 for k in L},
                "x+y": {k: x[k] + y[k] for k in L}}
        quads = [("x+y", "zero", "x", "y")]
    elif policy in ("small_sets", "continued"):
        z = angle_set(case, 2)
        sets = {"x": {k: x[k] for k in L}, "y": {k: y[k] for k in L}, "z": {k: z[k] for k in L},
                "x+y-z": {k: x[k] + y[k] - z[k] for k in L}, "zero": {k: 0.0 for k in L}}
        quads = [("x", "y", "z", "x+y-z")]
        if policy == "continued":
            sets["x+y"] = {k: x[k] + y[k] for k in L}
            quads.insert(0, ("x+y", "zero", "x", "y"))
        for e in (CONT_SCALES if policy == "continued" else SMALL_SCALES):
            s = f"s{e}"
            sk = small_set(case, e)
            sets[s] = sk
            sets[f"{s}+x-z"] = {k: sk[k] + x[k] - z[k] for k in L}
            quads.append((s, "x", "z", f"{s}+x-z"))
    else:
        raise ValueError(f"unknown zero policy {policy!r}")
    if case.has_a():
        for v in sets.values():
            v["a"] = x["a"]
    return sets, quads


def a_affinity_sets(case: Case) -> dict:
    """Diagnostic only (not a criterion): start angle a at 0, a_x, a_y, a_x + a_y with the layer angles of set 0."""
    x, y = angle_set(case, 0), angle_set(case, 1)
    base = {k: x[k] for k in case.labels}
    return {"x": {**base, "a": x["a"]}, "y": {**base, "a": y["a"]}, "zero": {**base, "a": 0.0},
            "x+y": {**base, "a": x["a"] + y["a"]}}


def factor_thetas(case: Case, angles: dict) -> list:
    return [(nm, float(angles[factor_label(off, nm)])) for off, nm in case.factors]


# ------------------------------------------------------------------------------------------------ targets
def checked_states(Lx: int, twoB: int):
    """(positions of the checked valid states in the sector, superposition coefficient vectors, seeds)."""
    sec = sector(Lx, twoB)
    if Lx == 3:
        return np.arange(sec.dim), [], {"states": "all valid states", "superpositions": 0}
    seed = SEED_STATES + 100000 * Lx + 10000 * twoB
    pos = np.sort(np.random.default_rng(seed).choice(sec.dim, N_STATES_2X4, replace=False))
    sups, sseeds = [], []
    for j in range(N_SUPER_2X4):
        s = SEED_SUPER + 100000 * Lx + 10000 * twoB + j
        r = np.random.default_rng(s)
        c = r.normal(size=sec.dim) + 1j * r.normal(size=sec.dim)
        sups.append(c / np.linalg.norm(c))
        sseeds.append(s)
    return pos, sups, {"states_seed": seed, "n_states": int(len(pos)), "superposition_seeds": sseeds}


def apply_factors(Lx: int, twoB: int, thetas, M):
    """prod exp(-i theta H_gamma) (first factor first) on the sector vectors / columns M (h_ansatz projector form)."""
    sec = sector(Lx, twoB)
    for nm, th in thetas:
        M = sec.gates[nm].apply(th, M)
    return M


def start_object(Lx: int, start: str, signs=()):
    import h_noiseless as HN                                       # the H2 driver's own start constructor (read only)
    sec = sector(Lx, TWOB[start])
    if start == "B0":
        return HN.start_of(sec, ["vac"])
    return HN.start_of(sec, ["sym", list(signs)])


def start_vector(Lx: int, start: str, signs, a):
    sec = sector(Lx, TWOB[start])
    st = start_object(Lx, start, signs)
    v, _ = st.vec(np.array([a] if start == "B1" else [], float), sec.dim)
    return v


def reachable_sets(Lx: int, start: str, signs, factors) -> list:
    """Reachable sets (manual section 3i): sector positions that can carry amplitude before factor k, k = 0..n
    (the last one = after the run): S_0 = support of the start vector, S_{k+1} = union of the connected components of
    term k's graph that meet S_k (diag: S_{k+1} = S_k).  Independent of every angle and amplitude."""
    from scipy.sparse.csgraph import connected_components
    import scipy.sparse as sp
    sec = sector(Lx, TWOB[start])
    st = start_object(Lx, start, signs)
    if isinstance(st, HA.StartSym):
        s0 = np.flatnonzero(np.abs(st.u1) + np.abs(st.u2))
    else:
        s0 = np.array([st.p])
    out = [np.sort(s0)]
    comp = {}
    for _, nm in factors:
        cur = out[-1]
        if nm == "diag":
            out.append(cur)
            continue
        if nm not in comp:
            g = sec.full_groups[nm][sec.idx][:, sec.idx].tocsr()
            pat = sp.csr_matrix((np.ones(g.nnz), g.indices, g.indptr), shape=g.shape)
            comp[nm] = connected_components(pat, directed=False)[1]
        lab = comp[nm]
        out.append(np.flatnonzero(np.isin(lab, np.unique(lab[cur]))))
    return out
