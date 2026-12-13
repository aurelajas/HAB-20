import sys, numpy as np, json, collections, pickle
p=sys.argv[1]
V=[];VT=[];groups=[];cur=None
for line in open(p,errors="replace"):
    c=line[:2]
    if c=="v ":
        a=line.split(); V.append((float(a[1]),float(a[2]),float(a[3])))
    elif c=="vt":
        a=line.split(); VT.append((float(a[1]),float(a[2])))
    elif c=="g ":
        cur=dict(name=line[2:].rstrip("\n"),mtl=None,faces=[]); groups.append(cur)
    elif c=="us": cur["mtl"]=line.split(None,1)[1].strip()
    elif c=="f ":
        cur["faces"].append([tuple(int(x) for x in t.split("/")) for t in line.split()[1:]])
V=np.array(V);VT=np.array(VT)
print(len(V),len(VT),len(groups))
out=[]
for g in groups:
    if not g["faces"]: continue
    idx=np.array(sorted({t[0] for f in g["faces"] for t in f}))-1
    bb=np.r_[V[idx].min(0),V[idx].max(0)]
    typ=g["name"].split(" ")[0]
    out.append((typ,g["mtl"],len(g["faces"]),bb.round(2),g["name"]))
c=collections.Counter((o[0],o[1]) for o in out)
for k,v in sorted(c.items()): print(v,k)
pickle.dump(dict(V=V,VT=VT,groups=groups),open("bl/apt_obj.pkl","wb"))
