import re,html,glob,json
W="/home/claude/work"
fl=json.load(open(W+"/floors.json"))
num=re.compile(r"^\d{1,3}\.\d{2}$")
for f in fl:
    b,p=f["block"],f["page"]
    ws=[(float(m[1]),float(m[2]),float(m[3]),float(m[4]),html.unescape(m[5])) for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f"{W}/bb_{b}_{p}.html",encoding="utf-8",errors="replace").read())]
    for w in ws:
        if w[4].lower().startswith("duple"):
            near=[(x[4],round(x[1]-w[1]),round(x[3]-x[1],1)) for x in ws if num.match(x[4]) and 0<x[1]-w[1]<40 and abs(x[0]-w[0])<80]
            print(f"O{b} K{f['floor']} p{p} Duplex h={w[3]-w[1]:.1f} at {int(w[0])},{int(w[1])} near={near}")
