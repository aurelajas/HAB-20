import pickle, numpy as np, cv2, csv, json, collections, re, html, base64, os, sys, trimesh
from scipy import ndimage
from scipy.optimize import linear_sum_assignment
W_="/home/claude/work"; OUT=W_+"/site2"; os.makedirs(OUT,exist_ok=True)
LEVELS=[int(x) for x in sys.argv[1].split(",")]
LO=np.array([4.0,3.0]); HI=np.array([143.0,77.0]); R=0.05; CX,CY=73.5,40.0
Wd=int((HI[0]-LO[0])/R)+1; H=int((HI[1]-LO[1])/R)+1
def px(p):
    q=np.empty((len(p),2),np.int32); q[:,0]=np.round((p[:,0]-LO[0])/R); q[:,1]=np.round((HI[1]-p[:,1])/R); return q
def fill(img,v,f,val):
    for t in f: cv2.fillConvexPoly(img,px(v[t]),val)
geo={}
for n in range(2,14):
    p=f"{W_}/floor{n}_geom.pkl"
    if os.path.exists(p): geo[n]=pickle.load(open(p,"rb"))
allwalls=[(n,e) for n,g in geo.items() for e in g["elems"] if e["type"] in ("IfcWall","IfcColumn")]
floors=json.load(open(W_+"/floors_elev.json")); first={}
for f in floors: first[f["block"]]=min(first.get(f["block"],99),f["floor"])
page_of={}  # (block, level n) -> (page, kati)
for f in floors: page_of[(f["block"],f["floor"]-first[f["block"]]+2)]=(f["page"],f["floor"])
UPPER={(1,12),(4,4),(4,7),(5,4),(5,7)}   # pages showing only the upper level of a duplex
num=re.compile(r"^\d{1,3}\.\d{2}$")
def stamps(b,p,kati):
    ws=[(float(x[1]),float(x[2]),float(x[3]),float(x[4]),html.unescape(x[5])) for x in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f"{W_}/bb_{b}_{p}.html",encoding="utf-8",errors="replace").read())]
    out=[]
    for w in ws:
        h=w[3]-w[1]
        if w[4] in ("Banese","Duplex") and 12<h<25:
            if w[4]=="Duplex" and (b,kati) in UPPER: continue
            c=[x for x in ws if num.match(x[4]) and 0.4*h<x[1]-w[1]<1.5*h and w[0]-15<x[0]<w[2]+140 and abs((x[3]-x[1])-h)<2.5]
            if not c: continue
            c.sort(key=lambda x:abs(x[1]-w[1]-0.92*h)); out.append((w[0],w[1],float(c[0][4]),w[4]))
    return out
rows=list(csv.DictReader(open(W_+"/apartments.csv"))); used=set()
def block_of(x,y):
    i=0 if x<50 else 1 if x<85 else 2 if x<115 else 3
    return [1,2,3,4][i] if y>40 else [8,7,6,5][i]
def norm(P):
    P=np.array(P,float); mn=P.min(0); sp=np.maximum(P.max(0)-mn,1e-6); return (P-mn)/sp
def contour(mask):
    cs,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); ap=cv2.approxPolyDP(max(cs,key=cv2.contourArea),1.6,True)[:,0,:]
    return [[round(float(LO[0]+q[0]*R-CX),2),round(float(HI[1]-q[1]*R-CY),2)] for q in ap]
units=[]; common={}; report=[]; rng=np.random.default_rng(20)
for n in LEVELS:
    Z0=10.0+3.0*(n-2); g=geo[n]; ops=g["ops"]
    img=np.zeros((H,Wd),np.uint8)
    for m,e in allwalls:
        v,f=e["v"],e["f"]; zmin,zmax=v[:,2].min(),v[:,2].max()
        if zmin>Z0+1.2 or zmax<Z0+0.5: continue
        if m!=n and zmin<Z0-0.5 and zmax>Z0+1.5: fill(img,v,f,255); continue      # element of another storey passing through
        if m!=n: continue
        nr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); nz=nr[:,2]/(np.linalg.norm(nr,axis=1)+1e-12); zc=v[f][:,:,2].mean(1)
        fill(img,v,f[(nz<-0.9)&(zc<Z0+0.6)],255)
    INT=("D3","D4","D5","D6")
    isint=lambda o:(o["fill"] and o["fill"][0]=="IfcDoor" and o["fill"][1] in INT)
    for o in ops:
        if isint(o): fill(img,o["v"],o["f"],0)
    for o in ops:
        if not isint(o): fill(img,o["v"],o["f"],200)
    img=(cv2.morphologyEx((img>0).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0)
    lab,k=ndimage.label(~img); sizes=ndimage.sum(~img,lab,range(1,k+1))*R*R
    border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
    comps={i+1:s for i,s in enumerate(sizes) if (i+1) not in border and s>=3}
    doors=[]
    for o in ops:
        fl=o["fill"]
        if not (fl and fl[0]=="IfcDoor" and fl[1] in ("D1","D2")): continue
        msk=np.zeros((H,Wd),np.uint8); fill(msk,o["v"],o["f"],1); msk=cv2.dilate(msk,np.ones((9,9),np.uint8))
        ls=set(np.unique(lab[msk>0]))&set(comps); c=o["v"].mean(0)
        doors.append((ls,c[0],c[1]))
    cnt=collections.Counter(l for ls,_,_ in doors for l in ls)
    apts={}; corr=set(); lost=0
    for ls,x,y in doors:
        ls=sorted(ls,key=lambda l:(-cnt[l],comps[l]))
        if len(ls)>=2: corr.add(ls[0]); a=ls[1]
        elif len(ls)==1 and cnt[ls[0]]==1 and comps[ls[0]]>=40: a=ls[0]
        else: lost+=1; continue
        apts.setdefault(a,block_of(x,y))
    apts={a:b for a,b in apts.items() if a not in corr}
    common[n]=[contour(lab==c) for c in corr]
    byb=collections.defaultdict(list)
    for a,b in apts.items(): byb[b].append(a)
    cw={a:np.array(ndimage.center_of_mass(lab==a))[::-1] for a in apts}
    for b in range(1,9):
        A=sorted(byb.get(b,[])); pg=page_of.get((b,n)); S=stamps(b,pg[0],pg[1]) if pg else []
        if not A and not S: continue
        info=dict(level=n,block=b,doors_units=len(A),pdf=len(S),matched=0,ratios=[])
        if A and S:
            net=np.array([comps[a] for a in A]); gross=np.array([s[2] for s in S]); kf=0.77
            Pm=norm([(cw[a][0],-cw[a][1]) for a in A]) if len(A)>1 else np.array([[.5,.5]]); Ps=norm([(s[0],-s[1]) for s in S]) if len(S)>1 else np.array([[.5,.5]])
            wpos=1.0 if len(A)==len(S) else 0.3
            C=wpos*np.linalg.norm(Pm[:,None,:]-Ps[None,:,:],axis=2)+3*np.abs(net[:,None]/kf-gross[None,:])/gross[None,:]
            r,c=linear_sum_assignment(C)
            for i,j in zip(r,c):
                s=S[j]; kati=pg[1]
                if s[3]=="Duplex": cand=[x for x in rows if int(x["Block"])==b and x["Type"]=="Duplex" and int(x["Floor"])==kati]
                else: cand=[x for x in rows if int(x["Block"])==b and int(x["Floor"])==kati and x["Type"]=="Apartment" and abs(float(x["Area m2"])-s[2])<0.005]
                cand=[x for x in cand if x["Code (provisional)"] not in used]
                if not cand: continue
                row=cand[0]; used.add(row["Code (provisional)"]); u=float(rng.random())
                ratio=net[i]/s[2]; info["ratios"].append(round(float(ratio),2)); info["matched"]+=1
                units.append(dict(code=row["Code (provisional)"],block=b,floor=kati,level=n,elev=Z0,type=row["Type"],rooms=row["Rooms"],area=float(row["Area m2"]),net=round(float(net[i]),1),
                    status="available" if u<0.6 else ("reserved" if u<0.75 else "sold"),check=bool(ratio<0.66 or ratio>0.88 or len(A)!=len(S)),poly=contour(lab==A[i])))
        report.append(info)
    print(f"level {n} (+{Z0:.0f}): doors {len(doors)} lost {lost} corridors {len(corr)} units {len(apts)} | "+"; ".join(f"O{i['block']}:{i['doors_units']}/{i['pdf']}" for i in report if i['level']==n),flush=True)
    # model
    groups=collections.defaultdict(lambda:[[],[],0]); 
    for e in g["elems"]:
        if e["type"]=="IfcSite" or len(e["f"])>15000: continue
        v,f=e["v"],e["f"]; zmin,zmax=v[:,2].min(),v[:,2].max()
        if zmin>Z0+2.3 or zmax<Z0-0.6 or zmax>Z0+3.5: continue
        P=np.empty_like(v); P[:,0]=v[:,0]-CX; P[:,1]=v[:,2]-Z0; P[:,2]=-(v[:,1]-CY)
        for mi in np.unique(e["mid"]):
            mt=e["mats"][mi] if 0<=mi<len(e["mats"]) else ("none",(0.8,0.8,0.8),0.0)
            key=(tuple(round(float(x),2) for x in mt[1][:3]),round(float(mt[2] or 0),1)); gg=groups[key]
            gg[0].append(P); gg[1].append(f[e["mid"]==mi]+gg[2]); gg[2]+=len(P)
    recs=[]; tris=0
    for (col,tr),gg in groups.items():
        me=trimesh.Trimesh(np.vstack(gg[0]),np.vstack(gg[1]),process=False); me.merge_vertices(digits_vertex=2); V=np.asarray(me.vertices); tris+=len(me.faces)
        mn=V.min(0); sc=np.maximum(V.max(0)-mn,1e-6)/65535.0
        recs.append(json.dumps(dict(color=list(col),opacity=round(1.0-tr,2),min=[round(float(x),3) for x in mn],scale=[float(x) for x in sc],
            pos=base64.b64encode(np.round((V-mn)/sc).astype("<u2").tobytes()).decode(),idx=base64.b64encode(np.asarray(me.faces,dtype="<u4").tobytes()).decode()),separators=(",",":")))
    open(f"{OUT}/model_{n}.json","w").write("[\n"+",\n".join(recs)+"\n]\n"); print(f"   model_{n}.json {sum(len(r) for r in recs)/1e6:.1f} MB, {tris} tris",flush=True)
open(OUT+"/units.json","w").write("[\n"+",\n".join(json.dumps(u,separators=(",",":")) for u in units)+"\n]\n")
json.dump(common,open(OUT+"/common.json","w"),separators=(",",":")); json.dump(report,open(W_+"/report.json","w"))
print("units matched",len(units),"of",len(rows),"| to check",sum(u["check"] for u in units))
miss=[r["Code (provisional)"] for r in rows if r["Code (provisional)"] not in used]; print("unmatched rows:",miss)
allr=[x for i in report for x in i["ratios"]]; print("ratio net/stamped: median %.3f min %.2f max %.2f"%(np.median(allr),min(allr),max(allr)))
