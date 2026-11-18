exec(open('s2.py').read().split('rng = random.Random')[0])
rng = random.Random(0)
kinds, sw = ('rccxc', 'rccx', 'rccxc', 'rccx', 'rccxc'), (0, 1, 0, 0, 1)
ops = P4.P_ops(kinds, sw); ops[11], ops[12] = ops[12], ops[11]
print(ops[11:])
A, rr, names = sysm(ops, hint['sign'])
for force in (((13, 0), 2), ((13, 0), 6)):
    ph = solve_odd_sparse(A, rr, names, rng, force=force)
    print(force, ph)
    if ph is None: continue
    for chc1 in (0, 1):
        fr = drop_tail_diag(frame(ops, ph, None, (0, chc1)))
        print(chc1, [g for g in fr if 0 in wires(g)][-14:])
        print('   ', [g for g in merge_diag(fr) if 0 in wires(g)][-10:])
