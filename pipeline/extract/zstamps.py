import subprocess, re, os, html, collections, json, sys
U="/mnt/user-data/uploads/HAB20"; W="/home/claude/work"
num=re.compile(r"^\d{1,3}(,\d{3})*\.\d{2}$")
def words(b,p):
    f=f"{W}/bb_{b}_{p}.html"
    if not os.path.exists(f): subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",f"{U}/HAB 20 - OBJEKTI {b}.pdf",f],stderr=subprocess.DEVNULL)
    return [(float(m[1]),float(m[2]),float(m[3]),float(m[4]),html.unescape(m[5])) for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f,encoding="utf-8",errors="replace").read())]
def zone_stamps(b,p):
    ws=words(b,p); out=[]
    for w in ws:
        if not num.match(w[4]): continue
        h=w[3]-w[1]
        unit=[x for x in ws if x[4] in ("m","m2","m²") and abs(x[1]-w[1])<0.25*h and 0<x[0]-w[2]<1.2*h]
        if not unit: continue
        above=sorted([x for x in ws if 0.6*h<w[1]-x[1]<1.5*h and x[2]>w[0]-4*h and x[0]<w[2]+4*h and abs((x[3]-x[1])-h)<0.2*h and not num.match(x[4])])
        name=" ".join(x[4] for x in above)
        xs=[w[0],unit[0][2]]+[x[0] for x in above]+[x[2] for x in above]
        out.append(dict(name=name,area=float(w[4].replace(",","")),x=(min(xs)+max(xs))/2,y=w[1],h=round(h,1)))
    return out
if __name__=="__main__":
    for p in (3,5,7,13):
        z=zone_stamps(1,p); c=collections.Counter(re.sub(r"\s*\d+$","",s["name"]) for s in z)
        print(p,len(z),c.most_common(14))
        print("   lokale:",sorted([(int(s["name"].split()[-1]),s["area"]) for s in z if s["name"].startswith("Lokali")])[:30])
