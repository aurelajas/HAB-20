import subprocess, re, sys, os, json, collections
U="/mnt/user-data/uploads/HAB20"
out={}
pages={1:109,2:24,3:33,4:28,5:28,6:22,7:20,8:24}
for b in range(1,9):
    f=f"{U}/HAB 20 - OBJEKTI {b}.pdf"
    d=f"/home/claude/work/pg{b}"; os.makedirs(d,exist_ok=True)
    for p in range(1,pages[b]+1):
        t=f"{d}/{p}.txt"
        if not os.path.exists(t):
            subprocess.run(["pdftotext","-f",str(p),"-l",str(p),f,t],stderr=subprocess.DEVNULL)
        s=open(t,encoding="utf-8",errors="replace").read()
        title=re.findall(r"OBJEKTI\s+(\d+)\s*-\s*(KATI\s*-?\d+|P[ËE]RDHES\w*|BODRUM\w*\s*-?\d*)",s,flags=re.I)
        ban=re.findall(r"Banes[eëa]\s+(\d)\s*[Dd]homesh\w*",s)
        gars=len(re.findall(r"Garsonier",s,flags=re.I))
        lok=re.findall(r"Lokali\s+(\d+)",s)
        depo=len(re.findall(r"^Depo\b",s,flags=re.M))
        park=len(re.findall(r"^P\s?-?\s?\d{1,3}$",s,flags=re.M))
        out[(b,p)]=dict(title=title,ban=ban,gars=gars,lok=lok,depo=depo,n=len(s))
for (b,p),v in out.items():
    if v["title"] or v["ban"] or v["lok"] or v["gars"]:
        tt=";".join(sorted(set(f"{a}-{c}" for a,c in v["title"])))[:60]
        print(f"O{b} p{p:3d} title[{tt}] banese={len(v['ban'])} {dict(collections.Counter(v['ban']))} gars={v['gars']} lokale={len(v['lok'])} depo={v['depo']}")
