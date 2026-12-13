import subprocess, re, os, csv, html, collections
U="/mnt/user-data/uploads/HAB20"; W="/home/claude/work"
pages={1:109,2:24,3:33,4:28,5:28,6:22,7:20,8:24}
num=re.compile(r"^\d{1,3}(,\d{3})*\.\d{2}$")
def words(b,p):
    f=f"{W}/bb_{b}_{p}.html"
    if not os.path.exists(f):
        subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",f"{U}/HAB 20 - OBJEKTI {b}.pdf",f],stderr=subprocess.DEVNULL)
    out=[]
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f,encoding="utf-8",errors="replace").read()):
        out.append((float(m[1]),float(m[2]),float(m[3]),float(m[4]),html.unescape(m[5])))
    return out
rows=[]; floors=[]; issues=[]
for b in range(1,9):
    for p in range(1,pages[b]+1):
        s=open(f"{W}/pg{b}/{p}.txt",encoding="utf-8",errors="replace").read()
        m=re.search(r"OBJEKTI\s+(\d+)\s*-\s*KATI\s*(-?\d+)",s)
        if not m: continue
        ws=words(b,p)
        blk,kat=int(m[1]),int(m[2])
        # floor gross area: number just below the title word 'KATI' with big font
        tit=[w for w in ws if w[4]=="KATI" and (w[3]-w[1])>20]
        gross=None
        if tit:
            t=tit[0]
            c=[w for w in ws if num.match(w[4]) and 15<w[1]-t[1]<40 and abs(w[0]-t[0])<200 and (w[3]-w[1])>20]
            if c: gross=float(c[0][4].replace(",",""))
        floors.append((blk,kat,p,gross))
        for i,w in enumerate(ws):
            if w[4]!="Banese": continue
            h=w[3]-w[1]
            # type: next word(s) on same line
            line=[x for x in ws if abs(x[1]-w[1])<2 and w[2]-1<x[0]<w[2]+130]
            line.sort()
            typ=line[0][4] if line and re.match(r"^\d(\.\d)?$",line[0][4]) else "?"
            xr=max([x[2] for x in line]+[w[2]])
            c=[x for x in ws if num.match(x[4]) and 8<x[1]-w[1]<24 and w[0]-15<x[0]<xr and abs((x[3]-x[1])-h)<2.5]
            c.sort(key=lambda x:abs(x[1]-w[1]-16))
            area=float(c[0][4].replace(",","")) if c else None
            dup=any(x[4].lower().startswith("duple") and abs(x[1]-w[1])<60 and abs(x[0]-w[0])<200 for x in ws)
            if area is None or typ=="?": issues.append((blk,kat,p,typ,area))
            rows.append(dict(block=blk,floor=kat,page=p,rooms=typ,area=area,x=round((w[0]+xr)/2),y=round(w[1]),duplex=dup))
anyd={ (b,k,p): any(re.search("Duple",open(f"{W}/pg{b}/{p}.txt",errors='replace').read()) for _ in [0]) for b,k,p,g in floors}
with open(f"{W}/apartments_raw.csv","w",newline="") as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
print("apartments:",len(rows),"issues:",issues)
by=collections.defaultdict(list)
for r in rows: by[(r["block"],r["floor"])].append(r)
for b,k,p,g in floors:
    rs=by.get((b,k),[])
    print(f"O{b} K{k:>2} p{p:>2} gross={g} n={len(rs)} sum={sum(r['area'] or 0 for r in rs):.2f} dupPage={anyd[(b,k,p)]} :: "+", ".join(f"{r['rooms']}r {r['area']}{'*' if r['duplex'] else ''}" for r in sorted(rs,key=lambda r:(r['y']>900,r['x']))))
