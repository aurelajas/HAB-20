import pickle, numpy as np, cv2, csv, json, collections, re, html, itertools, trimesh
from scipy import ndimage
from scipy.optimize import linear_sum_assignment
W_="/home/claude/work"
d=pickle.load(open(W_+"/floor2_geom.pkl","rb")); elems=[e for e in d["elems"] if e["type"]!="IfcSite"]
lab=np.load(W_+"/lab.npy"); m=pickle.load(open(W_+"/plan_meta.pkl","rb")); lo,hi,R=m["lo"],m["hi"],m["R"]; comps=dict(m["comps"])
st=pickle.load(open(W_+"/units_stage.pkl","rb")); apt_of,cw,top,bot=st["apt_of"],st["cw"],st["top"],st["bot"]
blocks={1:top[0],2:top[1],3:top[2],4:top[3],8:bot[0],7:bot[1],6:bot[2],5:bot[3]}
pages={1:(15,2),2:(6,2),3:(11,3),4:(10,3),5:(11,3),6:(11,3),7:(10,2),8:(10,2)}
num=re.compile(r"^\d{1,3}\.\d{2}$")
def stamps(b,p):
    ws=[(float(x[1]),float(x[2]),float(x[3]),float(x[4]),html.unescape(x[5])) for x in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f"{W_}/bb_{b}_{p}.html",encoding="utf-8",errors="replace").read())]
    out=[]
    for w in ws:
        h=w[3]-w[1]
        if w[4] in ("Banese","Duplex") and 12<h<25:
            c=[x for x in ws if num.match(x[4]) and 0.4*h<x[1]-w[1]<1.5*h and w[0]-15<x[0]<w[2]+140 and abs((x[3]-x[1])-h)<2.5]
            if not c: continue
            c.sort(key=lambda x:abs(x[1]-w[1]-0.92*h)); out.append((w[0],w[1],float(c[0][4]),w[4]))
    return out
rows=list(csv.DictReader(open(W_+"/apartments.csv")))
cx,cy=(lo+hi)/2; Z0=10.0
units=[]; rng=np.random.default_rng(20)
def norm(P):
    P=np.array(P,float); mn=P.min(0); sp=np.maximum(P.max(0)-mn,1e-6); return (P-mn)/sp
for b,corr in blocks.items():
    p,k=pages[b]; S=stamps(b,p); A=sorted(apt_of[corr]); assert len(S)==len(A),(b,len(S),len(A))
    net=np.array([comps[a] for a in A]); gross=np.array([s[2] for s in S]); kf=net.sum()/gross.sum()
    Pm=norm([cw[a] for a in A]); Ps0=norm([(s[0],-s[1]) for s in S])
    best=None
    for fx,fy in ((1,1),(-1,-1),(-1,1),(1,-1)):
        Ps=norm(Ps0*np.array([fx,fy]))
        C=np.linalg.norm(Pm[:,None,:]-Ps[None,:,:],axis=2)+3*np.abs(net[:,None]/kf-gross[None,:])/gross[None,:]
        r,c=linear_sum_assignment(C); tot=C[r,c].sum()
        if best is None or tot<best[0]: best=(tot,r,c,(fx,fy))
    tot,r,c,ori=best
    print(f"block {b}: n={len(A)} ratio net/gross={kf:.3f} orient={ori} cost={tot:.2f} ::",", ".join(f"{net[i]:.1f}->{gross[j]:.2f}({net[i]/gross[j]:.2f})" for i,j in zip(r,c)))
    for i,j in zip(r,c):
        s=S[j]
        if s[3]=="Duplex": row=[x for x in rows if int(x["Block"])==b and int(x["Floor"])==k and x["Type"]=="Duplex"]
        else: row=[x for x in rows if int(x["Block"])==b and int(x["Floor"])==k and x["Type"]=="Apartment" and abs(float(x["Area m2"])-s[2])<0.005]
        row=[x for x in row if x["Code (provisional)"] not in {u["code"] for u in units}][0]
        msk=(lab==A[i]).astype(np.uint8)
        cs,_=cv2.findContours(msk,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); cnt=max(cs,key=cv2.contourArea)
        ap=cv2.approxPolyDP(cnt,1.6,True)[:,0,:]
        poly=[[round(float(lo[0]+q[0]*R-cx),2),round(float(hi[1]-q[1]*R-cy),2)] for q in ap]
        u=float(rng.random()); status="available" if u<0.6 else ("reserved" if u<0.75 else "sold")
        units.append(dict(code=row["Code (provisional)"],block=b,floor=k,type=row["Type"],rooms=row["Rooms"],area=float(row["Area m2"]),net=round(float(net[i]),1),status=status,poly=poly))
common=[]
for b,corr in blocks.items():
    cs,_=cv2.findContours((lab==corr).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); ap=cv2.approxPolyDP(max(cs,key=cv2.contourArea),1.6,True)[:,0,:]
    common.append(dict(block=b,poly=[[round(float(lo[0]+q[0]*R-cx),2),round(float(hi[1]-q[1]*R-cy),2)] for q in ap]))
with open(W_+"/site/units.json","w") as f:
    f.write("[\n"+",\n".join(json.dumps(u,separators=(",",":")) for u in units)+"\n]\n")
json.dump(common,open(W_+"/site/common.json","w"),separators=(",",":"))
print("units",len(units),collections.Counter(u["status"] for u in units))
# ---- GLB
zs=collections.defaultdict(list)
groups=collections.defaultdict(lambda:[[],[],0]); kept=0; dropped=collections.Counter()
for e in elems:
    v,f=e["v"],e["f"]; zmin,zmax=v[:,2].min(),v[:,2].max()
    if zmin>Z0+2.3 or zmax<Z0-0.6 or zmax>Z0+3.5: dropped[e["type"]]+=1; continue      # ceiling slabs, beams above, things below
    kept+=1
    P=np.empty_like(v); P[:,0]=v[:,0]-cx; P[:,1]=v[:,2]-Z0; P[:,2]=-(v[:,1]-cy)
    for mi in np.unique(e["mid"]):
        mt=e["mats"][mi] if mi>=0 and mi<len(e["mats"]) else ("none",(0.8,0.8,0.8),0.0)
        col=tuple(round(float(x),2) for x in mt[1][:3]); tr=round(float(mt[2] or 0),1)
        key=(col,tr) if e["type"]!="IfcWindow" or tr>0 else (col,tr)
        g=groups[key]; ff=f[e["mid"]==mi]
        g[0].append(P); g[1].append(ff+g[2]); g[2]+=len(P)
print("kept",kept,"dropped",dict(dropped),"material groups",len(groups))
import base64
recs=[]; tris=0
for i,((col,tr),g) in enumerate(groups.items()):
    V=np.vstack(g[0]).astype(np.float32); F=np.vstack(g[1])
    me=trimesh.Trimesh(V,F,process=False); me.merge_vertices(digits_vertex=3); tris+=len(me.faces)
    recs.append(json.dumps(dict(color=[col[0],col[1],col[2]],opacity=round(1.0-tr,2),pos=base64.b64encode(np.asarray(me.vertices,dtype="<f4").tobytes()).decode(),idx=base64.b64encode(np.asarray(me.faces,dtype="<u4").tobytes()).decode()),separators=(",",":")))
open(W_+"/site/model.json","w").write("[\n"+",\n".join(recs)+"\n]\n"); print("model.json bytes",sum(len(r) for r in recs),"tris",tris)
print("extent", (hi-lo))
