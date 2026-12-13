import fitz, numpy as np, pickle, sys, cv2, json, re, collections
from scipy import ndimage
sys.path.insert(0,"/home/claude/scripts")
from zstamps import zone_stamps
W_="/home/claude/work"; S=200*0.0254/72; CX,CY=73.5,40.0
LO=np.array([-6.0,-6.0]); HI=np.array([150.0,86.0]); R=0.05
LV={"b2":(7,-8.4,3.4),"b3":(9,-11.4,3.0),"b4":(11,-14.4,3.0)}
doc=fitz.open("/mnt/user-data/uploads/HAB20/HAB 20 - OBJEKTI 1.pdf")
def contour(mask):
    cs,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); ap=cv2.approxPolyDP(max(cs,key=cv2.contourArea),1.2,True)[:,0,:]
    return [[round(float(LO[0]+q[0]*R-CX),2),round(float(HI[1]-q[1]*R-CY),2)] for q in ap]
allu=[]; summary={}; slist=[]; plist=[]
for key,(page,Z0,Hh) in LV.items():
    walls=cv2.imread(f"{W_}/mall_{key}_walls.png",0)
    img=(cv2.morphologyEx((walls>0).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0)
    lab,k=ndimage.label(~img); sizes=ndimage.sum(~img,lab,range(1,k+1))*R*R
    border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
    comps={i+1:s for i,s in enumerate(sizes) if (i+1) not in border and 1.2<=s<600}
    st=[s for s in zone_stamps(1,page) if "Depo" in s["name"]]
    P=np.array([[s["x"],s["y"]] for s in st]); A=np.array([s["area"] for s in st])
    def score(dx,dy):   # dx,dy in metres
        xm=P[:,0]*S+dx; ym=-P[:,1]*S+dy
        cx=np.round((xm-LO[0])/R).astype(int); cy=np.round((HI[1]-ym)/R).astype(int)
        ok=(cx>=0)&(cx<lab.shape[1])&(cy>=0)&(cy<lab.shape[0]); L=np.zeros(len(P),int); L[ok]=lab[cy[ok],cx[ok]]
        ar=np.array([comps.get(l,0) for l in L]); good=(ar>=0.70*A)&(ar<=1.08*A)
        return int(good.sum()),L,good
    # previous levels: model x = LO0 + px*S + 18*0.1 ; y = HI1 - py*S + 62*0.1
    bx,by=LO[0]+1.8,HI[1]+6.2; best=(-1,0,0)
    for ddx in np.arange(-0.6,0.61,0.05):
        for ddy in np.arange(-0.6,0.61,0.05):
            n,_,_=score(bx+ddx,by+ddy)
            if n>best[0]: best=(n,ddx,ddy)
    n,ddx,ddy=best
    # centre of the plateau of equally good shifts
    pl=[(a,b) for a in np.arange(-0.6,0.61,0.05) for b in np.arange(-0.6,0.61,0.05) if score(bx+a,by+b)[0]>=n-1]
    ddx,ddy=np.mean([a for a,_ in pl]),np.mean([b for _,b in pl]); n,L,good=score(bx+ddx,by+ddy)
    print(f"{key}: depo stamps {len(st)} matched {n} shift tweak ({ddx:.2f},{ddy:.2f}) plateau {len(pl)}")
    used=collections.Counter(L[good]); dup=[l for l,c in used.items() if c>1]
    bad=[(st[i]["area"],round(comps.get(L[i],0),1)) for i in range(len(st)) if not good[i]]; print("   unmatched (stamp area, region area):",bad[:20],"| regions hit twice:",len(dup))
    rng=np.random.default_rng(100+page); seen=set(); order=sorted(range(len(st)),key=lambda i:(round(st[i]["y"]/40),st[i]["x"])); items=[]
    for j,i in enumerate(order,1):
        s_=st[i]; code=f"{key.upper()}-D{j:03d}"; ok3d=bool(good[i] and L[i] not in seen); u=float(rng.random())
        slist.append(dict(code=code,lv=key,elev=Z0,area=s_["area"],in3d=ok3d))
        if not ok3d: continue
        seen.add(L[i]); items.append(code)
        allu.append(dict(code=code,name="Storage unit",kind="storage",lv=key,elev=Z0,h=2.2,area=s_["area"],status="available" if u<0.6 else ("reserved" if u<0.75 else "sold"),poly=contour(lab==L[i])))
    # parking stalls
    pg=doc[page-1]; stalls=[]
    for d in pg.get_drawings():
        f=d.get("fill")
        if f is None or d.get("fill_opacity") is None or not (0.28<d["fill_opacity"]<0.31) or abs(f[0]-0.91)>0.02 or abs(f[1]-0.91)>0.02: continue
        r=d["rect"]; a=r.width*r.height*S*S
        if 8<a<22: stalls.append(r)
    stalls.sort(key=lambda r:(round(r.y0/30),r.x0)); ar=[]
    for j,r in enumerate(stalls,1):
        x0,x1=r.x0*S+bx+ddx-CX,r.x1*S+bx+ddx-CX; y0,y1=-r.y1*S+by+ddy-CY,-r.y0*S+by+ddy-CY; u=float(rng.random()); a=round((x1-x0)*(y1-y0),1); ar.append(a)
        plist.append(dict(code=f"{key.upper()}-P{j:03d}",lv=key,elev=Z0,area=a))
        allu.append(dict(code=f"{key.upper()}-P{j:03d}",name="Parking space",kind="parking",lv=key,elev=Z0,h=1.4,area=a,status="available" if u<0.6 else ("reserved" if u<0.75 else "sold"),
            poly=[[round(x0,2),round(y0,2)],[round(x1,2),round(y0,2)],[round(x1,2),round(y1,2)],[round(x0,2),round(y1,2)]]))
    print(f"   parking stalls {len(stalls)} | sizes m2:",collections.Counter(ar).most_common(5))
    summary[key]=dict(storage=len(items),storage_stamps=len(st),parking=len(stalls))
json.dump(allu,open(W_+"/storage_parking.json","w")); json.dump(dict(storage=slist,parking=plist),open(W_+"/sp_lists.json","w")); json.dump(summary,open(W_+"/sp_summary.json","w")); print(summary)
