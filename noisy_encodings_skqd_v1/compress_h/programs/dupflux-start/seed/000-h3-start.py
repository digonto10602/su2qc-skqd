"""Round-0 seed (plan section 3, "Round 0"): the H3 start circuits and first-layer circuits re-emitted through the contract.

SUMMARY: the start state is prepared by the H3 start circuit (X gates for B0, h_circuits.sparse_prep_ir for the B1 fixed-symmetry start) followed by the H3 term circuits of the first n factors, with no finishing pass.
WHY: the H3 start circuit prepares the encoded start vector exactly (H3 check S) and each H3 term circuit equals exp(-i theta H_gamma) on every valid state (H3 check T), so the product prepares the ansatz state after n factors.
"""
FAMILY = "seed"
PARENT = None
KIND = "segment"
SEGMENTS = ["start", "start+layer:*"]
RULES = []


def build(ctx):
    ir = ctx.start_ir()
    for f in ctx.factors:
        ir += ctx.term_ir(f["name"], f["theta"])
    return ir
