import ast, sys, collections
memo = collections.OrderedDict()
for line in open('memo_entries.txt'):
    sig, entry, cost = line.rstrip('\n').split('\t')
    sig = ast.literal_eval(sig); entry = ast.literal_eval(entry); cost = ast.literal_eval(cost)
    memo.setdefault(sig, [])
    if entry not in [e for c, e in memo[sig]]:
        memo[sig].append((cost, entry))
lines = ['', '', '# signature -> verified hints (lm, orient, pol, tgt, variant, sign multiplier m, Walsh support labels) found',
         '# offline by the same frame_eval; coefficients, phases, tour and end are recomputed from ctx and every entry',
         '# is checked exactly at emission time; a miss falls back to _search.',
         'USE_MEMO = True', 'MEMO = {']
for sig, lst in memo.items():
    lst.sort(key=lambda t: t[0])
    lines.append('    %r: [' % sig)
    for c, e in lst[:2]:
        lines.append('        %r,' % (e,))
    lines.append('    ],')
lines.append('}')
open('memo_part.py', 'w').write('\n'.join(lines) + '\n')
doc = open('docstring.txt').read()
body = open('base_part.py').read()
prog = doc + body + open('new_part.py').read() + open('frame_part.py').read() + open('memo_part.py').read() + open('plan_part.py').read()
out = sys.argv[1]
open(out, 'w').write(prog)
print('wrote', out, len(prog.split('\n')))
