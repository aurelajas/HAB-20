import re,html,sys
W="/home/claude/work"
for b,p in [(2,13),(7,12),(6,15),(1,21),(2,14),(3,13),(4,10)]:
    ws=[]
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',open(f"{W}/bb_{b}_{p}.html",encoding="utf-8",errors="replace").read()):
        ws.append((float(m[1]),float(m[2]),float(m[3]),float(m[4]),html.unescape(m[5])))
    big=[w for w in ws if 15<(w[3]-w[1])<20]
    big.sort(key=lambda w:(round(w[1]/6),w[0]))
    print(f"== O{b} p{p}:"," | ".join(f"{w[4]}@{int(w[0])},{int(w[1])}" for w in big))
