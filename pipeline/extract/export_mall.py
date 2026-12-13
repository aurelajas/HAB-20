import pickle, numpy as np, json, collections, base64, trimesh
W_="/home/claude/work"; OUT=W_+"/site2"; CX,CY=73.5,40.0
LV={"f1":(5.0,5.0),"g":(0.0,5.0),"b1":(-5.0,5.0),"b2":(-8.4,3.4)}
for key,(Z0,Hh) in LV.items():
    g=pickle.load(open(f"{W_}/mall_{key}_geom.pkl","rb")); groups=collections.defaultdict(lambda:[[],[],0]); kept=0
    for e in g["elems"]:
        if e["type"]=="IfcSite" or len(e["f"])>15000: continue
        v,f=e["v"],e["f"]; zmin,zmax=v[:,2].min(),v[:,2].max()
        if zmin>Z0+2.3 or zmax<Z0-0.6 or zmax>Z0+Hh+0.6: continue
        kept+=1
        P=np.empty_like(v); P[:,0]=v[:,0]-CX; P[:,1]=v[:,2]-Z0; P[:,2]=-(v[:,1]-CY)
        for mi in np.unique(e["mid"]):
            mt=e["mats"][mi] if 0<=mi<len(e["mats"]) else ("none",(0.8,0.8,0.8),0.0)
            keyc=(tuple(round(float(x),2) for x in mt[1][:3]),round(float(mt[2] or 0),1)); gg=groups[keyc]
            gg[0].append(P); gg[1].append(f[e["mid"]==mi]+gg[2]); gg[2]+=len(P)
    recs=[]; tris=0
    for (col,tr),gg in groups.items():
        me=trimesh.Trimesh(np.vstack(gg[0]),np.vstack(gg[1]),process=False); me.merge_vertices(digits_vertex=2); V=np.asarray(me.vertices); tris+=len(me.faces)
        mn=V.min(0); sc=np.maximum(V.max(0)-mn,1e-6)/65535.0
        recs.append(json.dumps(dict(color=list(col),opacity=round(1.0-tr,2),min=[round(float(x),3) for x in mn],scale=[float(x) for x in sc],
            pos=base64.b64encode(np.round((V-mn)/sc).astype("<u2").tobytes()).decode(),idx=base64.b64encode(np.asarray(me.faces,dtype="<u4").tobytes()).decode()),separators=(",",":")))
    open(f"{OUT}/model_{key}.json","w").write("[\n"+",\n".join(recs)+"\n]\n"); print(key,"kept",kept,"tris",tris,"MB %.1f"%(sum(len(r) for r in recs)/1e6))
# merge units
homes=json.load(open(OUT+"/units.json")) if not json.load(open(OUT+"/units.json"))[0].get("kind") else [u for u in json.load(open(OUT+"/units.json")) if u["kind"]=="home"]
for u in homes:
    u["kind"]="home"; u["lv"]=str(u.get("level",u.get("lv"))); u["h"]=3.0; u.pop("level",None); u.pop("check",None)
shops=[]
for key,(Z0,Hh) in LV.items():
    for s in json.load(open(f"{W_}/mall_{key}_units.json")): s["h"]=Hh; shops.append(s)
allu=homes+shops
open(OUT+"/units.json","w").write("[\n"+",\n".join(json.dumps(u,separators=(",",":")) for u in allu)+"\n]\n")
print("homes",len(homes),"shops",len(shops),collections.Counter((s["lv"],s["status"]) for s in shops))
