import fitz, numpy as np, pickle, sys, cv2, json, re, collections
from scipy import signal
sys.path.insert(0,"/home/claude/scripts")
from zstamps import zone_stamps
W_="/home/claude/work"; S=200*0.0254/72; CX,CY=73.5,40.0
LO=np.array([-6.0,-6.0]); HI=np.array([150.0,86.0]); R=0.05
def polys_from_page(page):
    pg=fitz.open("/mnt/user-data/uploads/HAB20/HAB 20 - OBJEKTI 1.pdf")[page-1]; out=[]
    for d in pg.get_drawings():
        f=d.get("fill")
        if f is None or d.get("fill_opacity") is None or d["fill_opacity"]>0.5: continue
        col=tuple(round(x,2) for x in f); pts=[]
        for it in d["items"]:
            if it[0]=="l":
                if not pts: pts.append((it[1].x,it[1].y))
                pts.append((it[2].x,it[2].y))
            elif it[0]=="re": r=it[1]; pts+=[(r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1)]
            elif it[0]=="qu": q=it[1]; pts+=[(q.ul.x,q.ul.y),(q.ur.x,q.ur.y),(q.lr.x,q.lr.y),(q.ll.x,q.ll.y)]
            elif it[0]=="c": pts+=[(it[1].x,it[1].y),(it[4].x,it[4].y)]
        if len(pts)<3: continue
        P=np.array(pts); a=0.5*abs(np.dot(P[:,0],np.roll(P[:,1],1))-np.dot(P[:,1],np.roll(P[:,0],1)))*S*S
        if a>=5: out.append(dict(col=col,op=d["fill_opacity"],pts=P,area=a))
    return out,pg.rect
def run(key,page,Z0,prefix,want_prev=False):
    polys,rect=polys_from_page(page)
    stamps=[s for s in zone_stamps(1,page) if s["name"].startswith("Lokali")]
    # shop polygons = those containing a Lokali stamp
    shops=[]
    for s in stamps:
        best=None
        for p in polys:
            if cv2.pointPolygonTest(p["pts"].astype(np.float32),(float(s["x"]),float(s["y"])),False)>=0:
                if best is None or abs(p["area"]-s["area"])<abs(best["area"]-s["area"]): best=p
        shops.append((s,best))
    global S
    k=float(np.median([np.sqrt(s["area"]/p["area"]) for s,p in shops if p is not None]))
    if abs(k-1)>0.01:
        S=S*k
        for p in polys: p["area"]*=k*k
        print("  page scale differs: factor %.4f -> 1:%.0f"%(k,200*k))
    ok=[(s,p) for s,p in shops if p is not None and abs(p["area"]-s["area"])/s["area"]<0.05]
    print(key,"stamps",len(stamps),"with polygon",sum(p is not None for _,p in shops),"area within 5%",len(ok),"| off:",[(s["name"],s["area"],round(p["area"],1) if p else None) for s,p in shops if (s,p) not in ok])
    # alignment by correlating zone outlines with model walls
    R2=0.1; Wp=int(rect.width*S/R2)+2; Hp=int(rect.height*S/R2)+2
    A=np.zeros((Hp,Wp),np.uint8)
    for s,p in ok: cv2.polylines(A,[np.round(p["pts"]*S/R2).astype(np.int32)],True,255,1)
    walls=cv2.imread(f"{W_}/mall_{key}_walls.png",0); B=cv2.resize(((walls==255)*255).astype(np.uint8),(walls.shape[1]//2,walls.shape[0]//2),interpolation=cv2.INTER_AREA)
    B=cv2.dilate((B>40).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32); A=(A>0).astype(np.float32)
    c=signal.correlate(B,A,mode="full",method="fft"); iy,ix=np.unravel_index(np.argmax(c),c.shape)
    dy,dx=iy-(A.shape[0]-1),ix-(A.shape[1]-1)     # B[y+dy,x+dx] ~ A[y,x]
    srt=np.sort(c.ravel()); print("  corr peak",round(float(c.max())),"second-ish",round(float(srt[-200])),"shift px",dx,dy,"hit ratio %.2f"%(c.max()/A.sum()))
    # pdf metres -> model: xm = LO0 + (xp/R2+dx)*R2 ; ym = HI1 - (yp/R2+dy)*R2  with xp=px*S, yp=py*S
    def to_model(P): return np.stack([LO[0]+P[:,0]*S+dx*R2, HI[1]-P[:,1]*S-dy*R2],1)
    out=[]; rng=np.random.default_rng(7+page)
    for s,p in ok:
        M=to_model(p["pts"]); n=int(s["name"].split()[-1]); u=float(rng.random())
        poly=[[round(float(x-CX),2),round(float(y-CY),2)] for x,y in M]
        out.append(dict(code=f"{prefix}-L{n:02d}",name=f"Lokali {n}",kind="shop",lv=key,elev=Z0,area=s["area"],status="available" if u<0.6 else ("reserved" if u<0.75 else "sold"),poly=poly))
    if want_prev:
        im=cv2.cvtColor(((walls>0)*120).astype(np.uint8),cv2.COLOR_GRAY2BGR)
        for o in out:
            P=np.array(o["poly"])+[CX,CY]; q=np.stack([(P[:,0]-LO[0])/R,(HI[1]-P[:,1])/R],1).astype(np.int32); cv2.polylines(im,[q],True,(0,255,0),6)
        cv2.imwrite(f"{W_}/mall_{key}_overlay.jpg",cv2.resize(im,(im.shape[1]//3,im.shape[0]//3),interpolation=cv2.INTER_AREA))
    return out
if __name__=="__main__":
    key,page,Z0,prefix=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
    out=run(key,page,Z0,prefix,True); json.dump(out,open(f"{W_}/mall_{key}_units.json","w")); print("  shops",len(out))
