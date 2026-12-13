import pickle, numpy as np, json, cv2, trimesh
from scipy import ndimage as ndi
d=pickle.load(open("bl/apt_obj.pkl","rb")); V=d["V"]
tri=[]
for g in d["groups"]:
    t=g["name"].split(" ")[0]
    if t not in ("WALL","COLU") or g["mtl"]=="Air": continue
    for f in g["faces"]:
        ix=[x[0]-1 for x in f]
        for k in range(1,len(ix)-1): tri.append((ix[0],ix[k],ix[k+1]))
m=trimesh.Trimesh(V,np.array(tri),process=False)
X0,Y0,S=33.0,52.0,0.02; W,H=int(20/S),int(16/S)
def ras(z):
    img=np.zeros((H,W),np.uint8)
    lines=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
    for a,b in lines:
        p=((np.array([a[:2],b[:2]])-[X0,Y0])/S).astype(int)
        cv2.line(img,tuple(p[0]),tuple(p[1]),255,1)
    return img
img=ras(12.55)
# fill closed loops: walls are closed outlines; flood-fill free space instead
closed=cv2.morphologyEx(img,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
lab,n=ndi.label(closed==0)
u=[x for x in json.load(open("site2/units.json")) if x["code"]=="O1-K02-A05"][0]
P=np.array(u["poly"])+[73.5,40.0]
mask=np.zeros((H,W),np.uint8); cv2.fillPoly(mask,[((P-[X0,Y0])/S).astype(np.int32)],1)
rooms=[]
vis=cv2.cvtColor(255-closed,cv2.COLOR_GRAY2BGR)
for i in range(1,n+1):
    r=lab==i; a=r.sum()*S*S
    if a<0.8 or a>80: continue
    inside=(r&(mask>0)).sum()/r.sum()
    if inside<0.6: continue
    cs,_=cv2.findContours(r.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    c=max(cs,key=cv2.contourArea); c=cv2.approxPolyDP(c,2.0,True)[:,0,:]
    poly=(c*S+[X0,Y0]).round(3)
    cen=poly.mean(0)
    rooms.append(dict(area=round(float(a),2),poly=poly.tolist(),cen=cen.round(2).tolist()))
    col=tuple(int(x) for x in np.random.RandomState(i).randint(60,230,3))
    cv2.fillPoly(vis,[c.astype(np.int32)],col)
    cv2.putText(vis,f"{len(rooms)-1}:{a:.1f}",tuple(((cen-[X0,Y0])/S).astype(int)-[30,0]),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,0),2)
vis=cv2.flip(vis,0)
# redo text unflipped
vis=cv2.flip(vis,0); vis=vis[::-1].copy()
for k,r in enumerate(rooms):
    p=((np.array(r["cen"])-[X0,Y0])/S).astype(int); cv2.putText(vis,f"R{k} {r['area']}",(int(p[0])-40,H-int(p[1])+30),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,255),2)
cv2.imwrite("bl/rooms.png",vis[100:650,150:900])
json.dump(rooms,open("bl/rooms.json","w"))
for k,r in enumerate(rooms): print(k,r["area"],r["cen"],len(r["poly"]))
print("sum",sum(r["area"] for r in rooms))
# doors and windows
for g in d["groups"]:
    t=g["name"].split(" ")[0]
    if t in("DOOR","WIND") and g["faces"]:
        idx=np.array(sorted({x[0] for f in g["faces"] for x in f}))-1
        print(t,g["mtl"],len(g["faces"]),V[idx].min(0).round(2),V[idx].max(0).round(2))
