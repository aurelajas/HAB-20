import pickle, numpy as np, json, trimesh
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union, polygonize
d=pickle.load(open("bl/apt_obj.pkl","rb")); V=d["V"]
tri=[]
for g in d["groups"]:
    t=g["name"].split(" ")[0]
    if t not in ("WALL","COLU") or g["mtl"]=="Air": continue
    for f in g["faces"]:
        ix=[x[0]-1 for x in f]
        for k in range(1,len(ix)-1): tri.append((ix[0],ix[k],ix[k+1]))
m=trimesh.Trimesh(V,np.array(tri),process=False)
lines=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,12.55])
segs=[]
for a,b in lines:
    a=np.round(a[:2],3); b=np.round(b[:2],3)
    if 33<a[0]<52 and 52<a[1]<66 and np.abs(a-b).max()>0: segs.append(LineString([a,b]))
print(len(segs))
u=unary_union(segs); faces=list(polygonize(u)); print("faces",len(faces))
seeds={"bed1":(39.0,57.0),"bed2":(42.0,57.0),"living":(46.0,60.5),"bath1":(40.16,61.86),"bath2":(42.02,61.86),"wc":(43.53,61.86)}
out={}
for k,s in seeds.items():
    # union of faces not wall: pick face containing seed
    f=[p for p in faces if p.contains(Point(s))]
    p=max(f,key=lambda q:q.area) if len(f)>1 else f[0]
    p=p.simplify(0.002)
    c=np.array(p.exterior.coords)[:-1]
    if Polygon(c).exterior.is_ccw is False: c=c[::-1]
    out[k]=dict(area=round(p.area,2),poly=c.round(3).tolist(),holes=len(p.interiors))
    print(k,round(p.area,2),len(c),"holes",len(p.interiors)); print("  ",c.round(3).tolist())
json.dump(out,open("bl/rooms_exact.json","w"))
