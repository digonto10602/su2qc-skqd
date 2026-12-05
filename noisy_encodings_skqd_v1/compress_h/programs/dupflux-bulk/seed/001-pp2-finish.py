"""Round-0 seed pass: the duplicated-flux family's own finishing pass "pp2" (H3 builder DupfluxBuilder.finish).

SUMMARY: c2x4 peephole pass pp2 (merge equal-axis rotations and cancel CX pairs across commuting gates, then CNOT-run resynthesis, then the peephole again), applied to the parent circuit.
WHY: every cancellation commutes a CX past gates that commute with it (disjoint qubits, diagonal gates off its target, CX pairs without control-target conflict, X-type gates on its target) and removes CX CX = 1, and every resynthesised CNOT run has the same GF(2) permutation as the run it replaces (checked on all labels), so the rewritten circuit is the same operator for every angle.
"""
FAMILY = "seed"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive", "perm_eq_of_fun_eq"]


def rewrite(ir, ctx):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g
