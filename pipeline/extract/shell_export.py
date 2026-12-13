import pickle, numpy as np, trimesh, json, base64, collections, sys
W_="/home/claude/work"; OUT=W_+"/site2"; CX,CY=73.5,40.0; CAP=int(sys.argv[1]); dry=len(sys.argv)>2
files=[f"floor{n}" for n in range(2,14)]+["mall_f1","mall_g","mall_b1"]
hits=np.load(W_+"/shell_hits.npy"); pos=0; groups=collections.defaultdict(lambda:[[],[],0]); tris=0; nel=0
for fn in files:
    g=pickle.load(open(f"{W_}/{fn}_geom.pkl","rb"))
    for e in g["elems"]:
        if e["type"]=="IfcSite" or len(e["f"])>15000 or len(e["f"])==0: continue
        n=len(e["f"]); h=hits[pos:pos+n]>0; pos+=n
        if not h.any(): continue
        keep=np.ones(n,bool) if n<=CAP else h
        nel+=1; tris+=int(keep.sum())
        if dry: continue
        v=e["v"]; P=np.empty_like(v); P[:,0]=v[:,0]-CX; P[:,1]=v[:,2]-10.0; P[:,2]=-(v[:,1]-CY)
        for mi in np.unique(e["mid"][keep]):
            mt=e["mats"][mi] if 0<=mi<len(e["mats"]) else ("none",(0.8,0.8,0.8),0.0)
            key=(tuple(round(float(x),2) for x in mt[1][:3]),round(float(mt[2] or 0),1)); gg=groups[key]
            gg[0].append(P); gg[1].append(e["f"][keep&(e["mid"]==mi)]+gg[2]); gg[2]+=len(P)
print("cap",CAP,"elements",nel,"tris",tris)
if not dry:
    recs=[]
    for (col,tr),gg in groups.items():
        me=trimesh.Trimesh(np.vstack(gg[0]),np.vstack(gg[1]),process=False); me.merge_vertices(digits_vertex=2); me.remove_unreferenced_vertices(); V=np.asarray(me.vertices)
        mn=V.min(0); sc=np.maximum(V.max(0)-mn,1e-6)/65535.0
        op=1.0 if tr<0.05 else max(0.55,round(1.0-tr,2))
        recs.append(json.dumps(dict(color=list(col),opacity=op,min=[round(float(x),3) for x in mn],scale=[float(x) for x in sc],
            pos=base64.b64encode(np.round((V-mn)/sc).astype("<u2").tobytes()).decode(),idx=base64.b64encode(np.asarray(me.faces,dtype="<u4").tobytes()).decode()),separators=(",",":")))
    open(OUT+"/shell.json","w").write("[\n"+",\n".join(recs)+"\n]\n"); print("shell.json MB %.1f"%(sum(len(r) for r in recs)/1e6),"groups",len(recs))
