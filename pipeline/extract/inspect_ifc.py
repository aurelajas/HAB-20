import ifcopenshell, collections, time, sys
t=time.time()
f=ifcopenshell.open("/mnt/user-data/uploads/HAB20/web-test/floor-2.ifc")
print("loaded %.1fs"%(time.time()-t), f.schema)
c=collections.Counter(p.is_a() for p in f.by_type("IfcProduct")); print(c.most_common(20))
d=collections.Counter(x.Name for x in f.by_type("IfcDoor")); print("doors",d.most_common(12))
st=[s for s in f.by_type("IfcBuildingStorey") if s.Name=="2. Story"][0]; print(st.Name, st.Elevation, [len(r.RelatedElements) for r in st.ContainsElements])
print(collections.Counter(p.Name for p in f.by_type("IfcBuildingElementProxy")).most_common(8))
