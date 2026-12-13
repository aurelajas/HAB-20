import pickle, numpy as np, trimesh, collections
W_="/home/claude/work"
files=[f"floor{n}" for n in range(2,14)]+["mall_f1","mall_g","mall_b1"]
hits=np.load(W_+"/shell_hits.npy"); pos=0; CAP=200
BX=(35.0,52.0); BY=(52.2,65.5); BZ=(9.6,13.3)
op=[[],[],[],0]; gl=[[],[],0]; skipped=0
for fn in files:
    g=pickle.load(open(f"{W_}/{fn}_geom.pkl","rb"))
    for e in g["elems"]:
        if e["type"]=="IfcSite" or len(e["f"])>15000 or len(e["f"])==0: continue
        n=len(e["f"]); h=hits[pos:pos+n]>0; pos+=n
        if not h.any(): continue
        v=e["v"]; mn=v.min(0); mx=v.max(0)
        if mn[0]<-5 or mx[0]>155 or mn[1]<-5 or mx[1]>95 or mx[2]>66: continue
        inter=mx[0]>=BX[0] and mn[0]<=BX[1] and mx[1]>=BY[0] and mn[1]<=BY[1] and mx[2]>=BZ[0] and mn[2]<=BZ[1]
        if inter and (mx[0]-mn[0])<45 and (mx[1]-mn[1])<45: skipped+=1; continue
        keep=np.ones(n,bool) if n<=CAP else h
        for mi in np.unique(e["mid"][keep]):
            mt=e["mats"][mi] if 0<=mi<len(e["mats"]) else ("none",(0.8,0.8,0.8),0.0)
            f=e["f"][keep&(e["mid"]==mi)]
            used=np.unique(f); remap=np.full(len(v),-1); remap[used]=np.arange(len(used)); vv=v[used]; ff=remap[f]
            if (mt[2] or 0)>0.05:
                gl[0].append(vv); gl[1].append(ff+gl[2]); gl[2]+=len(vv)
            else:
                c3=tuple(round(float(x),2) for x in mt[1][:3])
                c3={(0.41,0.41,0.41):(0.8,0.8,0.78),(0.39,0.39,0.42):(0.05,0.05,0.055),(0.33,0.33,0.33):(0.2,0.2,0.2),(0.7,0.7,0.7):(0.74,0.74,0.73)}.get(c3,c3)
                col=np.clip(np.array(c3)*255,0,255).astype(np.uint8)
                op[0].append(vv); op[1].append(ff+op[3]); op[2].append(np.tile(col,(len(vv),1))); op[3]+=len(vv)
print("skipped near apartment",skipped)
m=trimesh.Trimesh(np.vstack(op[0]),np.vstack(op[1]),vertex_colors=np.hstack([np.vstack(op[2]),np.full((op[3],1),255,np.uint8)]),process=False)
m.export(W_+"/bl/context_opaque.ply"); print("opaque",len(m.vertices),len(m.faces))
m2=trimesh.Trimesh(np.vstack(gl[0]),np.vstack(gl[1]),process=False); m2.export(W_+"/bl/context_glass.ply"); print("glass",len(m2.vertices),len(m2.faces))
# colour histogram
import collections
c=collections.Counter(map(tuple,np.vstack(op[2])[::50])); print(c.most_common(12))
print(m.bounds)
