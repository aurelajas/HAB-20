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
    c=[x for x in ws if num.match(x[4]) and 8<x[1]-w[1]<24 and w[0]-15<x[0]<xr+5 and abs((x[3]-x[1])-h)<2.5]
    c.sort(key=lambda x:abs(x[1]-w[1]-16))
    return float(c[0][4].replace(",","")) if c else None
rows=[]; floors=[]; skipped=[]
for b in range(1,9):
    for p in range(1,pages[b]+1):
        s=open(f"{W}/pg{b}/{p}.txt",encoding="utf-8",errors="replace").read()
        m=re.search(r"OBJEKTI\s+(\d+)\s*-\s*KATI\s*(-?\d+)",s)
        if not m: continue
        ws=words(b,p); blk,kat=int(m[1]),int(m[2])
        tit=[w for w in ws if w[4]=="KATI" and (w[3]-w[1])>20]
        gross=None
        if tit:
            t=tit[0]
            c=[w for w in ws if num.match(w[4]) and 15<w[1]-t[1]<40 and abs(w[0]-t[0])<200 and (w[3]-w[1])>20]
            if c: gross=float(c[0][4].replace(",",""))
        floors.append(dict(block=blk,floor=kat,page=p,gross=gross))
        for w in ws:
            h=w[3]-w[1]
            if w[4]=="Banese":
                line=sorted(x for x in ws if abs(x[1]-w[1])<2 and w[2]-1<x[0]<w[2]+130)
                typ=line[0][4] if line and re.match(r"^\d(\.\d)?$",line[0][4]) else "?"
                xr=max([x[2] for x in line]+[w[2]])
                a=area_below(ws,w,xr,h)
                if a is None: skipped.append((blk,kat,p,typ,round(w[0]))); continue
                rows.append(dict(block=blk,floor=kat,page=p,kind="Apartment",rooms=typ,area=a,x=(w[0]+xr)/2,y=w[1]))
            elif w[4]=="Duplex" and 15<h<20:
                a=area_below(ws,w,w[2]+20,h)
                if a is None: skipped.append((blk,kat,p,"Duplex",round(w[0]))); continue
                rows.append(dict(block=blk,floor=kat,page=p,kind="Duplex level",rooms="",area=a,x=(w[0]+w[2])/2,y=w[1]))
# provisional codes: order per floor by reading order (top row then bottom row, left to right)
by=collections.defaultdict(list)
for r in rows: by[(r["block"],r["floor"])].append(r)
out=[]
for (b,k),rs in sorted(by.items()):
    ys=sorted(r["y"] for r in rs); mid=(ys[0]+ys[-1])/2
    rs.sort(key=lambda r:(r["y"]>mid,r["x"]))
    for i,r in enumerate(rs,1):
        r["code"]=f"O{b}-K{k:02d}-A{i:02d}"; out.append(r)
with open(f"{W}/apartments.csv","w",newline="") as f:
    wr=csv.writer(f); wr.writerow(["code","block","floor","kind","rooms","area_m2","pdf_page"])
    for r in out: wr.writerow([r["code"],r["block"],r["floor"],r["kind"],r["rooms"],r["area"],r["page"]])
json.dump(floors,open(f"{W}/floors.json","w"))
print("rows",len(out),"apartments",sum(r["kind"]=="Apartment" for r in out),"duplex levels",sum(r["kind"]!="Apartment" for r in out))
print("skipped (no area):",skipped)
print("by block:",dict(collections.Counter(r["block"] for r in out if r["kind"]=="Apartment")))
print("by rooms:",dict(collections.Counter(r["rooms"] for r in out if r["kind"]=="Apartment")))
print("duplex:",[(r["code"],r["area"]) for r in out if r["kind"]!="Apartment"])
print("area total apartments: %.2f"%sum(r["area"] for r in out if r["kind"]=="Apartment"))
# floor check
for fl in floors:
    rs=by.get((fl["block"],fl["floor"]),[]); s=sum(r["area"] for r in rs)
    if fl["gross"] and (fl["gross"]-s>110 or fl["gross"]-s<40): print(f"  check O{fl['block']} K{fl['floor']}: gross {fl['gross']} units {len(rs)} sum {s:.2f} diff {fl['gross']-s:.1f}")
