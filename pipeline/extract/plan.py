import pickle, numpy as np, cv2, collections
from scipy import ndimage
d=pickle.load(open("/home/claude/work/floor2_geom.pkl","rb")); elems=[e for e in d["elems"] if e["type"]!="IfcSite"]; ops=d["ops"]
walls=[e for e in elems if e["type"]=="IfcWall"]
zmin=np.array([e["v"][:,2].min() for e in walls]); zmax=np.array([e["v"][:,2].max() for e in walls])
print("wall zmin hist",np.round(np.percentile(zmin,[0,5,25,50,75,95,100]),2),"zmax",np.round(np.percentile(zmax,[0,5,50,95,100]),2))
allv=np.vstack([e["v"] for e in walls]); lo=allv.min(0)[:2]-2; hi=allv.max(0)[:2]+2; print("walls bbox",lo,hi)
R=0.05; W=int((hi[0]-lo[0])/R)+1; H=int((hi[1]-lo[1])/R)+1; print("grid",W,H)
img=np.zeros((H,W),np.uint8)
def px(p): 
    q=np.empty((len(p),2),np.int32); q[:,0]=np.round((p[:,0]-lo[0])/R); q[:,1]=np.round((hi[1]-p[:,1])/R); return q
def fill_tris(v,f,val):
    for t in f: cv2.fillConvexPoly(img,px(v[t]),val)
Z0=10.0
for e in walls+[e for e in elems if e["type"]=="IfcColumn"]:
    v,f=e["v"],e["f"]
    if v[:,2].min()>Z0+1.2 or v[:,2].max()<Z0+0.5: continue   # not at this floor's wall zone
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); ln=np.linalg.norm(n,axis=1)+1e-12; nz=n[:,2]/ln
    zc=v[f][:,:,2].mean(1)
    m=(nz<-0.9)&(zc<Z0+0.6)
    fill_tris(v,f[m],255)
bar=0
INT=("D3","D4","D5","D6")
for o in ops:
    fl=o["fill"]
    if fl and fl[0]=="IfcDoor" and fl[1] in INT: fill_tris(o["v"],o["f"],0)
for o in ops:
    fl=o["fill"]
    if fl and fl[0]=="IfcDoor" and fl[1] in INT: continue
    fill_tris(o["v"],o["f"],200); bar+=1
print("barrier openings",bar)
cv2.imwrite("/home/claude/work/plan_walls.png",img)
img=np.where(cv2.morphologyEx((img>0).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0,np.maximum(img,128),0).astype(np.uint8)
cv2.imwrite("/home/claude/work/plan_walls.png",img)
free=(img==0)
lab,n=ndimage.label(free)
sizes=ndimage.sum(free,lab,range(1,n+1))*R*R
border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
comps=[(i+1,s) for i,s in enumerate(sizes) if (i+1) not in border and s>=3]
print("components >=3m2:",len(comps)); print(sorted([round(s,1) for _,s in comps],reverse=True)[:80])
np.save("/home/claude/work/lab.npy",lab); pickle.dump(dict(lo=lo,hi=hi,R=R,comps=comps),open("/home/claude/work/plan_meta.pkl","wb"))
# preview
rng=np.random.default_rng(1); col=np.zeros((H,W,3),np.uint8)+255
for i,s in comps:
    col[lab==i]=rng.integers(80,230,3) if s>=30 else (200,200,200)
col[img>0]=(0,0,0)
cv2.imwrite("/home/claude/work/plan_prev.jpg",cv2.resize(col,(W//2,H//2),interpolation=cv2.INTER_AREA)[:, :W//4+60])
print(W//3,H//3)
