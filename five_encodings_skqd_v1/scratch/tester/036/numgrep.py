import re,json,glob
def toks(txt):
    # numbers with digits: ints >= 2 digits, decimals, sci
    return set(re.findall(r'(?<![\w.])\d+(?:\.\d+)?(?:e-?\d+)?(?![\w])',txt))
plan=open('prompts/003-compressed-skqd-report-hopping-compression-plan.md').read().split('\n')
sec=[]
mode=None
for l in plan:
    if l.startswith('## '): mode = l.startswith('## 2.') or l.startswith('## 11.')
    if mode: sec.append(l)
src=set(toks('\n'.join(sec)))|toks(open('reports/research/002-skqd-protocol-and-hopping-compression.md').read())
rep=open('scratch/tester/036/out/five_encodings_report.md').read()
# strip provenance section (hashes)
rep_main=rep.split('## 5. Provenance')[0]
rt=toks(rep_main)
hits=sorted((rt&src), key=lambda s:(len(s),s))
# JSON universe: all numbers as strings in raw text of results
js=''
for f in glob.glob('results/*/*.json'): js+=open(f).read()
jn=set(re.findall(r'\d+(?:\.\d+)?',js))
# also numbers in CSV tables
tab=''.join(open(f).read() for f in glob.glob('scratch/tester/036/out/tables/*.csv'))
print(len(rt),len(src),len(hits))
nojson=[h for h in hits if h not in jn]
print('hits not found as a JSON token:',nojson)
json.dump({'hits':hits,'not_in_json':nojson},open('scratch/tester/036/numgrep_out.json','w'))
