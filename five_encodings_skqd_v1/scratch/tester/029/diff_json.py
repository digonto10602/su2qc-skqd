import json, sys, re
IGN = re.compile(r'(wall|time|elapsed|_s$|^s$|seconds|timestamp)', re.I)
def walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k == 'provenance' and path == '': continue
            if k not in a or k not in b:
                out.append((path + '/' + k, 'missing', k in a, k in b)); continue
            if IGN.search(k): continue
            walk(a[k], b[k], path + '/' + k, out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append((path, 'len', len(a), len(b))); return
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, f'{path}[{i}]', out)
    else:
        if isinstance(a, float) or isinstance(b, float):
            try:
                if a == b: return
                out.append((path, 'val', a, b, abs(a - b)))
            except TypeError: out.append((path, 'type', a, b))
        elif a != b: out.append((path, 'val', a, b))
if __name__ == '__main__':
    a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2])); out = []
    walk(a, b, '', out)
    print(sys.argv[2].split('/')[-1], 'ndiff=', len(out))
    for o in out[:int(sys.argv[3]) if len(sys.argv) > 3 else 15]: print('  ', o)
