import sys, json, random, pathlib; sys.path.insert(0,"src")
import fenc
from fenc import ks, terms, counts
from fenc.terms import term_sequence
D=pathlib.Path("scratch/builder3/m3_counts_out/counts")
rng=random.Random(19)
picks=[("twelve",3),("spinnet",2),("lsh",4)]
# also one at 2x4: (the third pick) -- plus one extra for twelve at 2x4 block hop
picks.append(("twelve",4))
out=[]
for enc,L in picks:
    c=json.load(open(D/f"general_{enc}_2x{L}.json"))
    r=rng.choice(c["terms"])
    th=ks.reference(L,4.0,0)["dt"]
    if enc=="twelve" and r["kind"]=="hop":
        from fenc.terms import twelve
        tc=twelve.build_term(L,"hop",r["index"],th,4.0,None,"general",r["hop_construction"])
    else:
        tc=terms.build_term(enc,L,r["kind"],r["index"],th,4.0)
    lg=counts.logical(tc.circuit); T=counts.t_count(tc.circuit,1e-6)
    cz={s:counts.cz_all_to_all(tc.circuit,s)["cz"] for s in (7,8,9)}
    stored=r["cz_all_to_all"]["per_seed"]
    ok=(lg["cx"]==r["logical"]["cx"] and lg["n_rot"]==r["logical"]["n_rot"] and lg["t_fixed"]==r["logical"]["t_fixed"] and lg["depth"]==r["logical"]["depth"] and T==r["T_1e-6"]
        and all(cz[s]==stored[str(s)]["cz"] for s in cz))
    print(enc,L,r["term"],r["hop_construction"],"cx",lg["cx"],r["logical"]["cx"],"T",T,r["T_1e-6"],"cz",cz,[stored[str(s)]["cz"] for s in (7,8,9)],"OK" if ok else "MISMATCH")
