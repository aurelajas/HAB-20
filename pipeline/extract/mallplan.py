import pickle, numpy as np, cv2, sys
from scipy import ndimage
W_="/home/claude/work"; key=sys.argv[1]; Z0=float(sys.argv[2])
LO=np.array([-6.0,-6.0]); HI=np.array([150.0,86.0]); R=0.05
Wd=int((HI[0]-LO[0])/R)+1; H=int((HI[1]-LO[1])/R)+1
def px(p):
    q=np.empty((len(p),2),np.int32); q[:,0]=np.round((p[:,0]-LO[0])/R); q[:,1]=np.round((HI[1]-p[:,1])/R); return q
def fill(img,v,f,val):
    for t in f: cv2.fillConvexPoly(img,px(v[t]),val)
g=pickle.load(open(f"{W_}/mall_{key}_geom.pkl","rb")); img=np.zeros((H,Wd),np.uint8)
for e in g["elems"]:
    v,f=e["v"],e["f"]; zmin,zmax=v[:,2].min(),v[:,2].max(); t=e["type"]
    if zmin>Z0+1.2 or zmax<Z0+0.5: continue
    if t in ("IfcWall","IfcColumn"):
        nr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); nz=nr[:,2]/(np.linalg.norm(nr,axis=1)+1e-12); zc=v[f][:,:,2].mean(1)
        fill(img,v,f[(nz<-0.9)&(zc<Z0+0.6)],255)
    elif t in ("IfcPlate","IfcMember","IfcCurtainWall"):
        ext=v.max(0)-v.min(0)
        if zmax-zmin>1.5 and min(ext[0],ext[1])<0.6: fill(img,v,f,180)   # upright glazing panels and mullions
for o in g["ops"]: fill(img,o["v"],o["f"],200)
img2=(cv2.morphologyEx((img>0).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0)
lab,k=ndimage.label(~img2); sizes=ndimage.sum(~img2,lab,range(1,k+1))*R*R
border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
comps={i+1:s for i,s in enumerate(sizes) if (i+1) not in border and s>=8}
print(key,"regions>=8m2:",len(comps),sorted([round(s,1) for s in comps.values()],reverse=True)[:60])
np.save(f"{W_}/mall_{key}_lab.npy",lab.astype(np.int32)); pickle.dump(dict(comps=comps,LO=LO,HI=HI,R=R),open(f"{W_}/mall_{key}_meta.pkl","wb")); cv2.imwrite(f"{W_}/mall_{key}_walls.png",img)
rng=np.random.default_rng(5); col=np.zeros((H,Wd,3),np.uint8)+255
for i in comps: col[lab==i]=rng.integers(110,235,3)
col[img==255]=(0,0,0); col[img==180]=(200,120,0); col[img==200]=(0,0,255)
cv2.imwrite(f"{W_}/mall_{key}_prev.jpg",cv2.resize(col,(Wd//3,H//3),interpolation=cv2.INTER_AREA))
