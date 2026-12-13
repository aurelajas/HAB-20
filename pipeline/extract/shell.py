import pickle, numpy as np, trimesh, json, base64, collections, time, os
W_="/home/claude/work"; OUT=W_+"/site2"; CX,CY=73.5,40.0
files=[f"floor{n}" for n in range(2,14)]+["mall_f1","mall_g","mall_b1"]
V=[];F=[];owner=[];meta=[];off=0;t=time.time()
for fn in files:
    g=pickle.load(open(f"{W_}/{fn}_geom.pkl","rb"))
    for e in g["elems"]:
        if e["type"]=="IfcSite" or len(e["f"])>15000 or len(e["f"])==0: continue
        V.append(e["v"]); F.append(e["f"]+off); off+=len(e["v"]); owner.append(np.full(len(e["f"]),len(meta),np.int32)); meta.append((fn,e))
V=np.vstack(V); F=np.vstack(F); owner=np.concatenate(owner); print("elements",len(meta),"tris",len(F),"load %.0fs"%(time.time()-t),flush=True)
mesh=trimesh.Trimesh(V,F,process=False)
from trimesh.ray.ray_pyembree import RayMeshIntersector
rm=RayMeshIntersector(mesh); print("embree ready",flush=True)
lo,hi=V.min(0),V.max(0); c=(lo+hi)/2; corners=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
hits=np.zeros(len(F),np.int32); step=0.05
dirs=[]
for az in np.arange(0,360,30):
    for el in (8,30,55):
        a,e=np.radians(az),np.radians(el); dirs.append(-np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]))
dirs.append(np.array([0,0,-1.0]))
for k,d in enumerate(dirs):
    up=np.array([0,0,1.0]) if abs(d[2])<0.99 else np.array([0,1.0,0]); u=np.cross(d,up); u/=np.linalg.norm(u); v=np.cross(u,d)
    pu=(corners-c)@u; pv=(corners-c)@v
    us=np.arange(pu.min(),pu.max(),step); vs=np.arange(pv.min(),pv.max(),step)
    for j0 in range(0,len(vs),600):
        vv=vs[j0:j0+600]; UU,VV=np.meshgrid(us,vv); O=c-d*400+UU.reshape(-1,1)*u+VV.reshape(-1,1)*v
        idx=rm.intersects_first(O,np.broadcast_to(d,O.shape)); idx=idx[idx>=0]
        np.add.at(hits,idx,1)
    print("view",k+1,"/",len(dirs),"faces seen",int((hits>0).sum()),"%.0fs"%(time.time()-t),flush=True)
seen_el=np.bincount(owner,weights=(hits>0),minlength=len(meta))
np.save(W_+"/shell_hits.npy",hits); np.save(W_+"/shell_seen_el.npy",seen_el); pickle.dump(owner,open(W_+"/shell_owner.pkl","wb"))
vis=seen_el>=1; print("visible elements",int(vis.sum()),"of",len(meta),"tris",int(sum(len(meta[i][1]['f']) for i in np.nonzero(vis)[0])))
print(collections.Counter(meta[i][1]["type"] for i in np.nonzero(vis)[0]).most_common(12))
