from recipe import *
from lib0 import _clebsch
import json, pickle

def end_info(d):
    n,L,vx,vy,xo,yo,btw=roles(d)
    h=np.asarray(d['h']); states=[int(s) for s in d['states']]
    ends={}
    for E,o,v in (('x',xo,vx),('y',yo,vy)):
        e=dict(o=o,v=v,ang=None)
        if len(o)==2:
            ang=_clebsch(states,h,L,v,o)
            e['ang']=ang if ang is not None and abs(ang)>1e-12 else None
        ends[E]=e
    return ends

def mode_options(d, pe):
    n,L,vx,vy,xo,yo,btw=roles(d)
    ends=end_info(d)
    used=set([L,vx,vy]+xo+yo)
    pure=[w for w in btw if w not in used]
    per={}
    for E in ('x','y'):
        e=ends[E]
        if len(e['o'])<2: per[E]=['-']; continue
        if e['ang'] is not None: per[E]=['anc']; continue
        m=['anc']+['xor:%d'%w for w in pure]
        oth='y' if E=='x' else 'x'
        if len(ends[oth]['o'])==2: m.append('xor:flag'+oth)
        if E==pe: m.append('pp')
        per[E]=m
    out=[]
    for mx in per['x']:
        for my in per['y']:
            fm={'x':mx,'y':my}
            if mx.startswith('xor:flag') and my!='anc': continue
            if my.startswith('xor:flag') and mx!='anc': continue
            out.append(fm)
    return out

def prefix3(d, pe, fm):
    n,L,vx,vy,xo,yo,btw=roles(d)
    ends=end_info(d)
    ops=[]; nq=n; flags={}
    for E in ('x','y'):
        if fm[E]=='anc':
            flags[E]=nq; nq+=1
            ops.append(('rccx',ends[E]['o'][0],ends[E]['o'][1],flags[E]))
    for E in ('x','y'):
        if ends[E]['ang'] is not None:
            ops+=clebsch_ops(L,flags[E],ends[E]['v'],ends[E]['ang'],'full')
    for E in ('x','y'):
        m=fm[E]
        if m.startswith('xor:'):
            t=m[4:]
            w=flags[t[-1]] if t.startswith('flag') else int(t)
            ops.append(('rccx',ends[E]['o'][0],ends[E]['o'][1],w))
    q={}
    for E in ('x','y'):
        o=ends[E]['o']
        if len(o)==2:
            ops.append(('cx',o[0],o[1])); q[E]=o[1]
        else: q[E]=o[0]
    oth='y' if pe=='x' else 'x'
    if fm[pe]=='pp':
        o1,o2=ends[pe]['o']
        ops+=[('t',L),('cx',o1,L),('tdg',L),('cx',o2,L),('tdg',L),('cx',o1,L),('t',L)]
    else:
        ops.append(('cx',q[pe],L))
    ops.append(('cx',q[pe],q[oth]))
    return ops,nq,dict(L=L,M=q[oth],vx=vx,vy=vy,flags=flags,btw=btw,q=q,xo=xo,yo=yo)

def search3(key, maxk=2, verbose=True, pes=('x','y')):
    d=D[key]
    res=[]; t0=time.time(); ne=0
    for pe in pes:
        for fm in mode_options(d,pe):
            pre,nq,info=prefix3(d,pe,fm)
            cand=sorted(set(info['btw']+list(info['flags'].values())+info['xo']+info['yo']))
            seen=set()
            for desc,seq in blocks(info):
                if len(desc[6])>maxk: continue
                k=tuple(seq)
                if k in seen: continue
                seen.add(k); ne+=1
                e=evaluate(d,pre,nq,info,seq,cand)
                if e: res.append((e,pe,json.dumps(fm),desc))
            if verbose: print(' ',key,pe,fm,'best so far',min(res)[0] if res else None,round(time.time()-t0,1),flush=True)
    res.sort(key=lambda x:x[0])
    if verbose: print(key,'n_eval',ne,'found',len(res),'time',round(time.time()-t0,1), res[0] if res else None, flush=True)
    return res
if __name__=='__main__':
    out={}
    tag=sys.argv[1]
    for key in sys.argv[2:]:
        out[key]=search3(key)[:30]
        pickle.dump(out,open('r3_'+tag+'.pkl','wb'))
