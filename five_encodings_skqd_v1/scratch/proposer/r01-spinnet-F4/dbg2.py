import importlib.util, itertools
spec=importlib.util.spec_from_file_location('m','cand.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
A=[[0],[0,3],[0,1,3],[0,1,3,4],[0,1,3,5],[0,1,3,4,5],[0,4],[0,3,5],[0,3,4,5]]
B=[[0],[0,3],[0,1],[0,1,4],[0,1,5],[0,1,4,5],[0,4],[0,5],[0,4,5]]
for T in (A,B):
    T=[frozenset(t) for t in T]
    print(m._gray_cost(T)[0])
    # exact TSP by DP
    n=len(T); INF=99
    import functools
    @functools.lru_cache(None)
    def f(mask,last):
        if mask==(1<<n)-1: return len(T[last])
        return min(len(T[last]^T[j])+f(mask|1<<j,j) for j in range(n) if not mask>>j&1)
    print(' exact',min(len(T[j])+f(1<<j,j) for j in range(n)))
