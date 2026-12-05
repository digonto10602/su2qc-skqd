"""Round-0 seed (plan section 3, "Round 0"): the H3 circuits re-emitted through the program contract.

SUMMARY: every operator-exact segment is built as the H3 term circuits (src/h_circuits.py builders) concatenated in factor order, with no finishing pass.
WHY: each H3 term circuit equals exp(-i theta H_gamma) on every valid state of both sectors and keeps them valid (H3 check T, results/h/circuits/verify.json), so their product in factor order equals the segment's unitary on the valid states.
"""
FAMILY = "seed"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = []


def build(ctx):
    ir = []
    for f in ctx.factors:
        ir += ctx.term_ir(f["name"], f["theta"])
    return ir
