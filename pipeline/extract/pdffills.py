import fitz, collections, sys
doc=fitz.open("/mnt/user-data/uploads/HAB20/HAB 20 - OBJEKTI 1.pdf"); pg=doc[int(sys.argv[1])-1]
print("page",pg.rect, "rotation",pg.rotation)
dr=pg.get_drawings(); print("drawings",len(dr))
c=collections.Counter(); big=[]
for d in dr:
    if d.get("fill") is None: continue
    col=tuple(round(x,2) for x in d["fill"]); r=d["rect"]; a=r.width*r.height
    c[col]+=1
    if a>2000: big.append((round(a),col,round(d.get("fill_opacity") or 1,2),len(d["items"]),[round(x) for x in r]))
print(c.most_common(15))
big.sort(reverse=True)
for b in big[:45]: print(b)
