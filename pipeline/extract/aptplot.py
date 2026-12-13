import pickle, numpy as np, json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
d=pickle.load(open("bl/apt_obj.pkl","rb")); V=d["V"]
u=[x for x in json.load(open("site2/units.json")) if x["code"]=="O1-K02-A05"][0]
P=np.array(u["poly"])+[73.5,40.0]
mats=sorted({g["mtl"] for g in d["groups"] if g["faces"]})
cm=plt.get_cmap("tab20")
fig,axs=plt.subplots(1,2,figsize=(26,12))
for ax,(zlo,zhi,title) in zip(axs,[(10.0,12.9,"walls/doors/windows cut 10-12.9"),(9.0,14,"all")]):
    for mi,m in enumerate(mats):
        polys=[]
        for g in d["groups"]:
            if g["mtl"]!=m: continue
            for f in g["faces"]:
                pts=V[[t[0]-1 for t in f]]
                if pts[:,2].min()>=zlo-0.01 and pts[:,2].max()<=zhi+0.01: polys.append(pts[:,:2])
        if polys: ax.add_collection(PolyCollection(polys,facecolor=cm(mi%20),edgecolor=cm(mi%20),alpha=0.35,linewidth=0.4,label=m))
    ax.plot(*np.r_[P,P[:1]].T,"k-",lw=2); ax.set_aspect("equal"); ax.set_xlim(34,53); ax.set_ylim(51,67); ax.set_title(title); ax.legend(fontsize=7,loc="upper left"); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig("bl/apt_plan.png",dpi=70)
# z stats per type
import collections
for g in d["groups"]:
    if g["name"].split(" ")[0] in ("CEIL","OBJ","COLU") and g["faces"]:
        idx=np.array(sorted({t[0] for f in g["faces"] for t in f}))-1
        print(g["name"][:60], V[idx].min(0).round(2), V[idx].max(0).round(2))
