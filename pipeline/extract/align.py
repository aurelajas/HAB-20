import fitz, numpy as np, pickle, sys, collections
key,page,Z0=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); S=0.2*25.4/72/1000*1000/1000*1000   # placeholder
S=200*0.0254/72   # metres per point at 1:200
doc=fitz.open("/mnt/user-data/uploads/HAB20/HAB 20 - OBJEKTI 1.pdf"); pg=doc[page-1]
pc=[]
for d in pg.get_drawings():
    f=d.get("fill")
    if f is None or max(f)>0.35: continue
    r=d["rect"]; w,h=r.width*S,r.height*S
    if 0.25<w<1.6 and 0.25<h<1.6: pc.append(((r.x0+r.x1)/2*S, -(r.y0+r.y1)/2*S))
pc=np.array(pc); print("pdf dark small fills",len(pc))
g=pickle.load(open(f"/home/claude/work/mall_{key}_geom.pkl","rb"))
mc=[]
for e in g["elems"]:
    if e["type"]!="IfcColumn": continue
    v=e["v"]
    if v[:,2].min()>Z0+1.2 or v[:,2].max()<Z0+0.5: continue
    mc.append(((v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2))
mc=np.array(mc); print("model columns",len(mc))
d=(mc[:,None,:]-pc[None,:,:]).reshape(-1,2)
b=np.round(d/0.1).astype(int); cnt=collections.Counter(map(tuple,b)); top=cnt.most_common(5); print(top)
t0=np.array(top[0][0])*0.1
sel=d[np.linalg.norm(d-t0,axis=1)<0.3]; t=sel.mean(0); print("translation",t,"support",len(sel),"spread",sel.std(0))
pickle.dump(dict(S=S,t=t),open(f"/home/claude/work/mall_{key}_align.pkl","wb"))
