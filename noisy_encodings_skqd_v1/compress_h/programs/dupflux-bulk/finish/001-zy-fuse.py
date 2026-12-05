"""Round-1 finishing pass (family finish): pp2, then fuse every CX(c,t) . R . CX(c,t) into one ZZ-type rotation.

SUMMARY: pp2 peephole, then every pair CX(c,t) ... CX(c,t) whose middle holds only Z-type (rz/p) or only Y-type (ry) rotations on t plus gates that avoid t and are diagonal on c becomes one rzz(c,t) (Y-type: dressed by rx(+-pi/2) on t), repeated with pp2 to a fixed point.
WHY: the middle gates that avoid t and are diagonal on c (or use c as a CX control) commute with CX(c,t) and with Z_c, and the t-rotations live on t alone, so CX R_A(theta) CX = exp(-i theta/2 Z_c A_t) (A = Z: rzz_as_cx_rz_cx, plus a global phase for p; A = Y: exp_conj_cx_yt with the frame rx(-pi/2) Z rx(pi/2) = Y) is the same operator at every angle, with a parameter that is the affine sum of the merged rotation parameters.
DISCOVERY: after pp2 the only CX-rotation-CX runs on one pair left in duplicated flux are the corner `cx p cx` of the diagonal term (4 per diag); the Gray-code multiplexor walks and the Ry-Margolus gates never repeat a CX pair with only a rotation between, and no control-side (X/Y on c) run exists, so rule F1(i) is worth -4 per diag only where pp2 has not already cancelled those CX against the neighbouring plaquette (0 in the 2x3 HPD layer, -2 in the 2x4 HPD layer).
DISCOVERY: fusing before pp2 is worse (2x3 HPD layer 863 vs 859): a CX pair cancelled by pp2 saves 2, a fusion saves 1, so the pass must run after the peephole.
"""
FAMILY = "finish"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["rzz_as_cx_rz_cx", "exp_conj_cx_yt", "cx_conj_yt", "exp_conj_frame", "kron_disjoint_comm",
         "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive", "perm_eq_of_fun_eq"]

import math

DIAG = ("rz", "p", "s", "sdg", "cp", "cz", "rzz", "gphase")
ZROT = ("rz", "p", "s", "sdg")
YROT = ("ry",)
WINDOW = 400


def _axis(nm):
    if nm in ZROT:
        return "Z"
    if nm in YROT:
        return "Y"
    return None


def _middle_ok(g, c, t):
    """A non-rotation middle gate: must avoid t, and on c be diagonal or a CX with control c."""
    nm, qs, _ = g
    if t in qs:
        return False
    if c not in qs:
        return True
    if nm in DIAG:
        return True
    if nm == "cx" and qs[0] == c:
        return True
    return False


def _find(g, i):
    """For the CX at i, return (j, rot indices, axis) of a fusible partner, or None."""
    c, t = g[i][1]
    rots, axis = [], None
    for j in range(i + 1, min(len(g), i + 1 + WINDOW)):
        nm, qs, _ = g[j]
        if nm == "cx" and list(qs) == [c, t]:
            if not rots:
                return None                 # plain CX CX: left to pp2
            return j, rots, axis
        if t in qs:
            if len(qs) != 1:
                return None
            a = _axis(nm)
            if a is None or (axis is not None and a != axis):
                return None
            axis = a
            rots.append(j)
            continue
        if not _middle_ok(g[j], c, t):
            return None
    return None


def _fused(c, t, axis, rot_gates):
    if axis == "Y":
        th = 0.0
        for _, _, p in rot_gates:
            th = th + p
        return [("rx", [t], math.pi / 2), ("rzz", [c, t], th), ("rx", [t], -math.pi / 2)]
    th, ph, has_ph = 0.0, 0.0, False
    for nm, _, p in rot_gates:
        if nm == "rz":
            th = th + p
        elif nm == "p":
            th, ph, has_ph = th + p, ph + p / 2, True
        elif nm == "s":
            th, ph, has_ph = th + math.pi / 2, ph + math.pi / 4, True
        else:                                   # sdg
            th, ph, has_ph = th - math.pi / 2, ph - math.pi / 4, True
    out = [("rzz", [c, t], th)]
    if has_ph:
        out.append(("gphase", [], ph))
    return out


def fuse(gates):
    g = [(nm, list(qs), p) for nm, qs, p in gates]
    n_fused = 0
    i = 0
    while i < len(g):
        if g[i][0] == "cx":
            hit = _find(g, i)
            if hit is not None:
                j, rots, axis = hit
                c, t = g[i][1]
                new = _fused(c, t, axis, [g[k] for k in rots])
                drop = set(rots) | {i, j}
                first = rots[0]
                out = []
                for k, x in enumerate(g):
                    if k == first:
                        out.extend(new)
                    elif k not in drop:
                        out.append(x)
                g = out
                n_fused += 1
                continue                         # re-examine position i in the new list
        i += 1
    return g, n_fused


def rewrite(ir, ctx):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    for _ in range(6):
        g, nf = fuse(g)
        g, nc = pp.optimise(g)
        if nf == 0 and nc == 0:
            break
    return g
