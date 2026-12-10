"""Workstream HC, step HC1: the context `ctx` a program's build(ctx) / rewrite(ir, ctx) receives (plan section 3).

Runs inside the evaluator's build worker (src/hc_evaluate.py) only.  Fields and methods:
  task, encoding, Lx, lattice ('2x3'), case (key), case_index, segment (canonical id), klass ('operator' | 'start'),
  sector (None | 'B0' | 'B1'), signs (tuple), a (start angle or None), angles {label: angle} (tied, plan section 2),
  factors [{'name', 'kind', 'layer', 'theta'}] in order (first acts first), variants, n_wires (= the wire limit of
  plan section 1, the H3 register), n_data;
  term_ir(name, theta)  the H3 term circuit; for an encoding in CONTINUED_ENCODINGS (the spin network) its affine
                        continuation (plan Amendment A1.1): ONE gate list for every angle, the ordinary gate list of
                        the H3 builder with every rotation parameter a_j + b_j theta (law fitted from raw builder
                        outputs at ordinary reference angles and verified at further ones, see fit_law);
                        duplicated flux returns the raw builder output bit for bit;
  term_ir_raw(name, theta)  the raw builder output (diagnostics; a program built on it is rejected, `skeleton`);
  affine_continuation(fn)   the same construction for a program's own synthesis: fn(angles {label: angle}) -> IR,
                        fitted at reference points, verified at further points, returned at this case's angles;
  start_ir()            the H3 start circuit of this case (start-exact cases);
  baseline_ir()         start (if any) + the H3 term circuits of the segment, unfinished;
  parent_ir()           the parent circuit of this case at this angle set: the evaluator's chain of archived programs
                        (segment program, then passes) folded in order, or baseline_ir() when the chain is empty;
  codes                 codeword integer of every basis state (qubit k = bit k);
  valid_codes(twoB)     codewords of the sector (ancillas 0);
  term_matrix(name, twoB)  sector block of the term generator H_gamma (scipy csr; the target of a factor is
                           exp(-i theta H_gamma) on it);
  reachable()           start cases: codewords that can carry amplitude before each factor (manual section 3i);
  c2x4                  read-only handles: proposals, hopframe, linsynth, sparsemux, reach, plaqfactor, peephole
                        (and P, the c2x4 Problem, for dupflux);
  fenc_terms            five_encodings_skqd_v1 fenc.terms (read only).
Not offered (plan section 3): exact amplitudes, energies, the H2 angles.
"""
from __future__ import annotations

import hashlib
import os
import sys
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import hc_units as U                                              # noqa: E402

_TERM_CACHE = {}
_MODS = {}
_C2X4_NS = {}


def builder(enc, Lx):
    import h_circuits as HC
    return HC.get_builder(enc, Lx)


def warm_up(task, lattices):
    """Everything heavy, before the worker's audit guard: builders, both sectors, one build of every term (fills the
    read-only caches of c2x4 / fenc), the c2x4 module handles."""
    enc, _ = U.TASKS[task]
    for Lx in lattices:
        b = builder(enc, Lx)
        U.sector(Lx, 0)
        U.sector(Lx, 2)
        if continued(enc):
            ensure_laws(enc, Lx)                                 # (re)fits and stores laws if needed: before the guard
        else:
            for nm in U.term_names(Lx):
                b.term_ir(nm, 0.123)
        if enc == "dupflux":
            _c2x4_ns(enc, Lx)
    _c2x4_ns(enc, None)
    _fenc_terms()
    import h_noiseless  # noqa: F401  (start constructors)


def _c2x4_ns(enc, Lx):
    key = (enc, Lx)
    if key not in _C2X4_NS:
        import h_circuits as HC
        HC._c2x4()
        from c2x4 import hopframe, linsynth, peephole, plaqfactor, proposals, reach, sparsemux
        ns = types.SimpleNamespace(proposals=proposals, hopframe=hopframe, linsynth=linsynth, sparsemux=sparsemux,
                                   reach=reach, plaqfactor=plaqfactor, peephole=peephole, P=None)
        if enc == "dupflux" and Lx is not None:
            ns.P = builder(enc, Lx).P
        _C2X4_NS[key] = ns
    return _C2X4_NS[key]


def _fenc_terms():
    if "fenc_terms" not in _MODS:
        import p0_common as P0
        P0.add_paths()
        from fenc import terms
        _MODS["fenc_terms"] = terms
    return _MODS["fenc_terms"]


# ================================================================================================ affine continuation
# Plan Amendment A1.1 (owner decision HC-D10 = A).  Method parameters, written once here (not expected values):
CONTINUED_ENCODINGS = ("spinnet",)  # encodings whose raw builder output changes its gate list in the zero scan
                                    # (results/hc/selftest/zero_scan.json; checked by the self-test, done-check (i-b))
CONT_REF = 0.37                     # reference angle of the law (ordinary: far from 0 and from multiples of pi)
CONT_CLOSE = 0.38                   # close partner: the slope modulo nothing (fixes the multiple of the period)
CONT_FAR = 1.37                     # partner one radian away: refines the slope
CONT_VERIFY = (0.91, -2.3, 1.7, 3.0, -0.05)   # further ordinary angles at which the law is verified
CONT_TOL = 1e-12                    # parameters equal modulo the period (A1.1 item 2)
PERIODS = {"p": 2 * np.pi, "rz": 4 * np.pi, "ry": 4 * np.pi, "rx": 4 * np.pi, "cp": 2 * np.pi, "rzz": 4 * np.pi,
           "gphase": 2 * np.pi}     # = hc_evaluate.PARAM_GATES (checked equal by tests_hc)
LAW_DIR = os.path.join(os.path.dirname(HERE), "results", "hc", "cache", "laws")
_LAWS = {}


class ContinuationError(RuntimeError):
    """A continuation law that fails its verification: an evaluator error (BLOCKED.json), never a candidate verdict
    when it concerns ctx.term_ir; a program error (build_error) when it concerns the program's own fn."""


def _wrap(r, per):
    return (r + per / 2) % per - per / 2


def _skel(ir):
    return [(str(g[0]), tuple(int(q) for q in g[1])) for g in ir]


def _ir_sha(ir) -> str:
    import json
    out = []
    for nm, qs, p in ir:
        if p is None:
            pj = None
        elif np.ndim(p) == 0:
            pj = repr(float(np.real(p)))
        else:
            a = np.asarray(p, complex)
            pj = [repr(float(x)) for x in np.concatenate([a.real.ravel(), a.imag.ravel()])]
        out.append([str(nm), [int(q) for q in qs], pj])
    return hashlib.sha256(json.dumps(out, separators=(",", ":")).encode()).hexdigest()


def fit_law(f, ref, close, far, verify):
    """Affine law of a gate-list valued function of ONE angle: f(theta) -> IR.  Returns (law, record).
    law = [(name, qubits, kind, a, b)] with kind 'affine' (parameter a + b theta), 'const' (parameter None) or
    'matrix' (a = the constant 2x2 matrix).  Raises ContinuationError when the gate lists at the reference and
    verification angles differ, a parameter misses the law by more than CONT_TOL modulo its period, or a constant
    gate / matrix changes."""
    A, B, Cf = f(ref), f(close), f(far)
    if not (_skel(A) == _skel(B) == _skel(Cf)):
        raise ContinuationError("gate list differs between the reference angles")
    law = []
    for (nm, qs, pa), (_, _, pb), (_, _, pc) in zip(A, B, Cf):
        if nm in PERIODS:
            per = PERIODS[nm]
            b0 = _wrap(float(pb) - float(pa), per) / (close - ref)
            d = float(pc) - float(pa)
            span = far - ref
            b = (d + per * round((b0 * span - d) / per)) / span
            law.append((nm, tuple(int(q) for q in qs), "affine", float(pa) - b * ref, b))
        elif p_is_none(pa):
            if not (p_is_none(pb) and p_is_none(pc)):
                raise ContinuationError(f"{nm} on {list(qs)}: parameter appears at another angle")
            law.append((nm, tuple(int(q) for q in qs), "const", None, None))
        else:
            ma = np.asarray(pa, complex)
            if not (np.array_equal(ma, np.asarray(pb, complex)) and np.array_equal(ma, np.asarray(pc, complex))):
                raise ContinuationError(f"{nm} on {list(qs)}: constant matrix changes with the angle")
            law.append((nm, tuple(int(q) for q in qs), "matrix", ma, None))
    worst, rows = 0.0, []
    for th in verify:
        R = f(th)
        if _skel(R) != _skel(A):
            raise ContinuationError(f"gate list at the verification angle {th} differs from the reference one")
        w = 0.0
        for (nm, qs, p), (_, _, kind, a, b) in zip(R, law):
            if kind == "affine":
                w = max(w, abs(_wrap(float(p) - (a + b * th), PERIODS[nm])))
            elif kind == "const":
                if not p_is_none(p):
                    raise ContinuationError(f"{nm} on {list(qs)} at {th}: constant gate got a parameter")
            elif not np.array_equal(np.asarray(p, complex), a):
                raise ContinuationError(f"{nm} on {list(qs)} at {th}: constant matrix differs")
        rows.append({"theta": float(th), "max_param_mismatch_mod_period": w})
        worst = max(worst, w)
    if not worst <= CONT_TOL:
        raise ContinuationError(f"law misses the builder by {worst:.3e} > {CONT_TOL:g} modulo the period")
    rec = {"reference_angles": [ref, close, far], "verify": rows, "max_param_mismatch_mod_period": worst,
           "n_gates": len(law), "n_affine": sum(1 for l in law if l[2] == "affine"),
           "n_const": sum(1 for l in law if l[2] == "const"), "n_matrix": sum(1 for l in law if l[2] == "matrix"),
           "slopes": sorted({float(l[4]) for l in law if l[2] == "affine"}), "ref_ir_sha256": _ir_sha(A)}
    return law, rec


def p_is_none(p):
    return p is None


def eval_law(law, theta):
    out = []
    for nm, qs, kind, a, b in law:
        if kind == "affine":
            out.append((nm, list(qs), float(a + b * theta)))
        elif kind == "const":
            out.append((nm, list(qs), None))
        else:
            out.append((nm, list(qs), a.copy()))
    return out


def _law_to_json(law):
    return [[nm, list(qs), kind, (None if a is None else ({"re": a.real.tolist(), "im": a.imag.tolist()}
                                                          if kind == "matrix" else a)), b]
            for nm, qs, kind, a, b in law]


def _law_from_json(js):
    out = []
    for nm, qs, kind, a, b in js:
        if kind == "matrix":
            a = np.asarray(a["re"], float) + 1j * np.asarray(a["im"], float)
        out.append((nm, tuple(qs), kind, a, b))
    return out


def term_law(enc, Lx, name):
    """(law, record) of one term, fitted from the raw builder output (no cache)."""
    b = builder(enc, Lx)
    return fit_law(lambda th: b.term_ir(str(name), float(th)), CONT_REF, CONT_CLOSE, CONT_FAR, CONT_VERIFY)


def ensure_laws(enc, Lx, write=True) -> dict:
    """{term: law} of a continued encoding on one lattice.  The laws are stored in LAW_DIR/<enc>_2x<Lx>.json; a stored
    law is used only if the raw builder output at CONT_REF still has the stored ir sha256 (one build per term), else it
    is refitted and verified again.  Called by trusted code only (the build worker calls it before its guard)."""
    key = (enc, int(Lx))
    if key in _LAWS:
        return _LAWS[key]
    import hc_common as C
    path = os.path.join(LAW_DIR, f"{enc}_2x{Lx}.json")
    stored = C.load(path) if os.path.exists(path) else {"terms": {}}
    b = builder(enc, Lx)
    import hc_units as UU
    laws, changed = {}, False
    for nm in UU.term_names(Lx):
        rec = stored["terms"].get(nm)
        ok = rec is not None and rec.get("method") == law_method() and \
            _ir_sha(b.term_ir(nm, CONT_REF)) == rec["record"]["ref_ir_sha256"]
        if ok:
            laws[nm] = _law_from_json(rec["law"])
        else:
            law, r = term_law(enc, Lx, nm)
            laws[nm] = law
            stored["terms"][nm] = {"law": _law_to_json(law), "record": r, "method": law_method()}
            changed = True
    if changed and write:
        stored["encoding"], stored["lattice"] = enc, f"2x{Lx}"
        stored["provenance"] = C.provenance(what="affine continuation laws (plan Amendment A1.1)")
        C.dump(stored, path)
    _LAWS[key] = laws
    return laws


def law_method() -> dict:
    return {"ref": CONT_REF, "close": CONT_CLOSE, "far": CONT_FAR, "verify": list(CONT_VERIFY), "tol": CONT_TOL}


def continued(enc) -> bool:
    return enc in CONTINUED_ENCODINGS


# reference points of Ctx.affine_continuation (method parameters): label k of the case
AFF_REF = lambda k: 0.37 + 0.11 * k                                        # noqa: E731
AFF_CLOSE_STEP = 0.01
AFF_FAR_STEP = 1.0
AFF_VERIFY = ((0.91, 0.07), (-2.3, -0.13), (1.7, 0.29))                    # point m: base + slope * k


class Ctx:
    def __init__(self, task, job, cache, loader, chain=None):
        self._job, self._cache, self._loader = job, cache, loader
        self._chain = list(job["chain"] if chain is None else chain)
        c = U.get_case(task, job["case"])
        self._case_obj = c
        self.task, self.encoding, self.Lx, self.lattice = task, c.encoding, c.Lx, f"2x{c.Lx}"
        self.case, self.case_index, self.segment, self.klass = c.key, c.index, c.seg, c.klass
        self.sector, self.signs = c.start, tuple(job.get("signs") or ())
        ang = job["angles"]
        self.angles = {k: float(ang[k]) for k in c.labels}
        self.a = float(ang["a"]) if c.has_a() else None
        self.factors = [{"name": nm, "kind": U.kind_of(nm), "layer": off, "theta": float(ang[U.factor_label(off, nm)])}
                        for off, nm in c.factors]
        self.variants = list(c.variants)
        b = builder(c.encoding, c.Lx)
        self.n_wires, self.n_data = c.wire_limit, int(b.n_data)
        self.codes = np.asarray(b.codes, np.int64).copy()
        self.c2x4 = _c2x4_ns(c.encoding, c.Lx if c.encoding == "dupflux" else None)
        self.fenc_terms = _fenc_terms()

    # ---------------------------------------------------------------- circuits
    def term_ir(self, name, theta):
        """The term circuit under test: the affine continuation for a continued encoding, else the raw output."""
        if continued(self.encoding):
            return eval_law(ensure_laws(self.encoding, self.Lx)[str(name)], float(theta))
        return self.term_ir_raw(name, theta)

    def term_ir_raw(self, name, theta):
        """The raw H3 builder output (it switches gate lists near 0 and multiples of pi for the spin network)."""
        key = (self.encoding, self.Lx, str(name), float(theta))
        if key not in _TERM_CACHE:
            _TERM_CACHE[key] = [tuple(g) for g in builder(self.encoding, self.Lx).term_ir(str(name), float(theta))]
        # matrix parameters are copied: a program that edits a returned matrix in place cannot change the cached term
        # circuit seen by later jobs of the same build worker
        return [(nm, list(qs), p.copy() if isinstance(p, np.ndarray) else p) for nm, qs, p in _TERM_CACHE[key]]

    def affine_continuation(self, fn):
        """fn(angles {label: angle}) -> IR, continued to this case's angles: fn is evaluated at a reference point, at
        a close and a far partner along every label, and at three further points; the parameters must be affine there
        (CONT_TOL modulo the period, same gate list, constant gates and matrices identical), else ContinuationError
        (a build_error of the program).  The start angle a is not varied (fn may read ctx.a)."""
        labs = list(self.angles)
        r0 = {k: AFF_REF(i) for i, k in enumerate(labs)}
        base = fn(dict(r0))
        law_parts = []
        slopes = {}
        for i, k in enumerate(labs):
            def f1(t, k=k):
                v = dict(r0)
                v[k] = t
                return fn(v)
            law, _ = fit_law(f1, r0[k], r0[k] + AFF_CLOSE_STEP, r0[k] + AFF_FAR_STEP, ())
            law_parts.append(law)
            slopes[k] = [l[4] for l in law]
        if not labs:
            return [(nm, list(qs), p) for nm, qs, p in base]
        ref_law = law_parts[0]
        if any(_skel([(l[0], l[1], None) for l in lw]) != _skel(base) for lw in law_parts):
            raise ContinuationError("gate list changes along a label")

        def at(v):
            out = []
            for j, (nm, qs, kind, a, _) in enumerate(ref_law):
                if kind == "affine":
                    p0 = float(base[j][2])
                    out.append((nm, list(qs), p0 + sum(slopes[k][j] * (v[k] - r0[k]) for k in labs)))
                elif kind == "const":
                    out.append((nm, list(qs), None))
                else:
                    out.append((nm, list(qs), a.copy()))
            return out

        for b_, s_ in AFF_VERIFY:
            v = {k: b_ + s_ * i for i, k in enumerate(labs)}
            R, P = fn(dict(v)), at(v)
            if _skel(R) != _skel(P):
                raise ContinuationError(f"gate list at the verification point {v} differs")
            for (nm, qs, p), (_, _, q) in zip(R, P):
                if nm in PERIODS:
                    if abs(_wrap(float(p) - float(q), PERIODS[nm])) > CONT_TOL:
                        raise ContinuationError(f"{nm} on {list(qs)} is not affine in the angles (point {v})")
                elif (p is None) != (q is None) or (p is not None and not np.array_equal(np.asarray(p, complex),
                                                                                        np.asarray(q, complex))):
                    raise ContinuationError(f"{nm} on {list(qs)}: constant gate differs at {v}")
        return at(self.angles)

    def start_ir(self):
        if self.klass != "start":
            raise ValueError("start_ir: not a start-exact case")
        import h_circuits as HC
        sec = U.sector(self.Lx, U.TWOB[self.sector])
        st = U.start_object(self.Lx, self.sector, self.signs)
        ir, _ = HC.start_ir(builder(self.encoding, self.Lx), sec, st, [self.a] if self.sector == "B1" else [])
        return [(nm, list(qs), p) for nm, qs, p in ir]

    def baseline_ir(self):
        ir = self.start_ir() if self.klass == "start" else []
        for f in self.factors:
            ir += self.term_ir(f["name"], f["theta"])
        return ir

    def parent_ir(self):
        if not self._chain:
            return self.baseline_ir()
        el = self._chain[-1]
        mod = self._module(el)
        sub = Ctx(self.task, self._job, self._cache, self._loader, chain=self._chain[:-1])
        if el["kind"] == "segment":
            out = mod.build(sub)
        else:
            out = mod.rewrite(sub.parent_ir(), sub)
        return [(nm, list(qs), p) for nm, qs, p in out]

    def _module(self, el):
        path = el["path"]
        if path not in self._cache:
            with open(path, "rb") as fh:
                data = fh.read()
            if hashlib.sha256(data).hexdigest() != el["sha256"]:
                raise RuntimeError(f"parent program {path} changed after archiving (sha256)")
            self._cache[path] = self._loader(path, "hc_parent_" + el["sha256"][:16])
        return self._cache[path]

    # ---------------------------------------------------------------- data
    def valid_codes(self, twoB):
        sec = U.sector(self.Lx, int(twoB))
        return self.codes[sec.idx].copy()

    def term_matrix(self, name, twoB):
        sec = U.sector(self.Lx, int(twoB))
        return sec.full_groups[str(name)][sec.idx][:, sec.idx].tocsr()

    def reachable(self):
        if self.klass != "start":
            raise ValueError("reachable: start-exact cases only")
        sec = U.sector(self.Lx, U.TWOB[self.sector])
        sets = U.reachable_sets(self.Lx, self.sector, self.signs, self._case_obj.factors)
        return [self.codes[sec.idx[s]].copy() for s in sets]
