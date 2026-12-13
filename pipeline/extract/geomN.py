import ifcopenshell, ifcopenshell.geom, numpy as np, pickle, time, multiprocessing, collections
import sys
N=sys.argv[1]
f=ifcopenshell.open(f"/mnt/user-data/uploads/HAB20/web-test/floor-{N}.ifc")
s=ifcopenshell.geom.settings(); s.set("use-world-coords",True)
def run(include=None, exclude=None):
    kw={}
    if include is not None: kw["include"]=include
    if exclude is not None: kw["exclude"]=exclude
    it=ifcopenshell.geom.iterator(s,f,multiprocessing.cpu_count(),**kw)
    out=[]; fails=0
    if it.initialize():
        while True:
            sh=it.get(); g=sh.geometry
            v=np.array(g.verts,dtype=np.float64).reshape(-1,3); fa=np.array(g.faces,dtype=np.int32).reshape(-1,3)
            mats=[(m.name, tuple(m.diffuse.components) if hasattr(m.diffuse,'components') else tuple(m.diffuse), m.transparency if m.transparency==m.transparency else 0.0) for m in g.materials]
            mid=np.array(g.material_ids,dtype=np.int32)
            out.append(dict(id=sh.id,guid=sh.guid,type=sh.type,name=sh.name,v=v,f=fa,mats=mats,mid=mid))
            if not it.next(): break
    return out
t=time.time()
elems=run(exclude=("IfcOpeningElement",))
print("elements",len(elems),"%.0fs"%(time.time()-t), "tris",sum(len(e["f"]) for e in elems))
ops=run(include=f.by_type("IfcOpeningElement"))
print("openings",len(ops))
# which opening is filled by which element
fill={}
for r in f.by_type("IfcRelFillsElement"): fill[r.RelatingOpeningElement.id()]=(r.RelatedBuildingElement.is_a(), r.RelatedBuildingElement.Name)
for o in ops: o["fill"]=fill.get(o["id"])
pickle.dump(dict(elems=elems,ops=ops),open(f"/home/claude/work/floor{N}_geom.pkl","wb"))
allv=np.vstack([e["v"] for e in elems]); print("bbox",allv.min(0),allv.max(0))
print(collections.Counter(e["type"] for e in elems))
print(collections.Counter(o["fill"] for o in ops).most_common(30))
