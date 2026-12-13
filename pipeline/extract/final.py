import subprocess, re, os, csv, html, collections, json
U="/mnt/user-data/uploads/HAB20"; W="/home/claude/work"
pages={1:109,2:24,3:33,4:28,5:28,6:22,7:20,8:24}
num=re.compile(r"^\d{1,3}(,\d{3})*\.\d{2}$")
def words(b,p):
    f=f"{W}/bb_{b}_{p}.html"
    if not os.path.exists(f):
        subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",f"{U}/HAB 20 - OBJEKTI {b}.pdf",f],stderr=subprocess.DEVNULL)
    return [(float(m[1]),float(m[2]),float(m[3]),float(m[4]),html.unescape(m[5])) for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f,encoding="utf-8",errors="replace").read())]
def area_below(ws,w,xr,h):
    c=[x for x in ws if num.match(x[4]) and 0.4*h<x[1]-w[1]<1.5*h and w[0]-15<x[0]<xr+5 and abs((x[3]-x[1])-h)<2.5]
    c.sort(key=lambda x:abs(x[1]-w[1]-0.92*h))
    return float(c[0][4].replace(",","")) if c else None
rows=[]; floors=json.load(open(W+"/floors.json")); skipped=[]
for fl in floors:
    b,p,blk,kat=fl["block"],fl["page"],fl["block"],fl["floor"]
    ws=words(b,p)
    for w in ws:
        h=w[3]-w[1]
        if w[4]=="Banese":
            line=sorted(x for x in ws if abs(x[1]-w[1])<2 and w[2]-1<x[0]<w[2]+130)
            typ=line[0][4] if line and re.match(r"^\d(\.\d)?$",line[0][4]) else "?"
            xr=max([x[2] for x in line]+[w[2]])
            a=area_below(ws,w,xr,h)
            if a is None: skipped.append((blk,kat,p,typ)); continue
            rows.append(dict(block=blk,floor=kat,page=p,kind="Apartment",rooms=typ,area=a,x=(w[0]+xr)/2,y=w[1]))
        elif w[4]=="Duplex" and 12<h<25:
            a=area_below(ws,w,w[2]+25,h)
            if a is None: skipped.append((blk,kat,p,"Duplex")); continue
            rows.append(dict(block=blk,floor=kat,page=p,kind="Duplex",rooms="",area=a,x=(w[0]+w[2])/2,y=w[1]))
# pair duplex levels: same block, consecutive floors, nearest x
dups=[r for r in rows if r["kind"]=="Duplex"]; used=set(); merged=[]
for r in sorted(dups,key=lambda r:(r["block"],r["floor"])):
    if id(r) in used: continue
    cand=[q for q in dups if id(q) not in used and q["block"]==r["block"] and q["floor"]==r["floor"]+1]
    if cand:
        q=min(cand,key=lambda q:abs(q["x"]-r["x"])+abs(q["y"]-r["y"])); used|={id(r),id(q)}
        merged.append(dict(block=r["block"],floor=r["floor"],floor2=q["floor"],page=r["page"],kind="Duplex",rooms="",area=round(r["area"]+q["area"],2),parts=f'{r["area"]} + {q["area"]}',x=r["x"],y=r["y"]))
    else: used.add(id(r)); merged.append(dict(r,floor2=None,parts=str(r["area"])))
units=[dict(r,floor2=None,parts="") for r in rows if r["kind"]=="Apartment"]+merged
by=collections.defaultdict(list)
for r in units: by[(r["block"],r["floor"])].append(r)
out=[]
for (b,k),rs in sorted(by.items()):
    ys=sorted(r["y"] for r in rs); mid=(ys[0]+ys[-1])/2
    rs.sort(key=lambda r:(r["y"]>mid,r["x"]))
    for i,r in enumerate(rs,1):
        r["code"]=f"O{b}-K{k:02d}-A{i:02d}"; out.append(r)
with open(f"{W}/apartments.csv","w",newline="") as f:
    wr=csv.writer(f); wr.writerow(["Code (provisional)","Block","Floor","Type","Rooms","Area m2","Note","PDF page"])
    for r in out:
        note=f"Duplex on floors {r['floor']}-{r['floor2']} ({r['parts']} m2); pairing to confirm" if r["kind"]=="Duplex" else ""
        wr.writerow([r["code"],r["block"],r["floor"],r["kind"],r["rooms"],r["area"],note,r["page"]])
print("units",len(out),collections.Counter(r["kind"] for r in out)); print("skipped",skipped)
print("by block",sorted(collections.Counter(r["block"] for r in out).items()))
print("rooms",collections.Counter(r["rooms"] for r in out))
print("total area %.2f"%sum(r["area"] for r in out), "min",min(r["area"] for r in out),"max",max(r["area"] for r in out))
print([ (r["code"],r["area"],r["parts"]) for r in out if r["kind"]=="Duplex"])
# shops from OBJEKTI 1 mall pages
lv={3:"Ground floor (±0.00)",5:"Level -1 (-5.00)",7:"Level -2 (-8.40)",13:"Floor 1 (+5.00)"}
shops=[]
for p,name in lv.items():
    ws=words(1,p); seen={}
    for w in ws:
        if w[4]!="Lokali": continue
        h=w[3]-w[1]
        nx=sorted(x for x in ws if abs(x[1]-w[1])<2 and w[2]-1<x[0]<w[2]+40)
        if not nx or not re.match(r"^\d+$",nx[0][4]): continue
        n=int(nx[0][4]); a=area_below(ws,w,nx[0][2]+30,h)
        seen.setdefault(n,[]).append(a)
    for n in sorted(seen): shops.append((name,n,seen[n]))
    print(name,"shops",len(seen),"dups",{n:a for n,a in seen.items() if len(a)>1},"noarea",[n for n,a in seen.items() if a[0] is None])
with open(f"{W}/shops.csv","w",newline="") as f:
    wr=csv.writer(f); wr.writerow(["Level","Shop no.","Area m2"])
    for name,n,a in shops: wr.writerow([name,n,a[0]])
print("shops total",len(shops),"area %.2f"%sum(a[0] or 0 for _,_,a in shops))
