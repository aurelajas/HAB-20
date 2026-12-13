import sys, re, mmap, time, numpy as np
src, outpat, names = sys.argv[1], sys.argv[2], sys.argv[3].split('|')
skip_types = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else set()
t0 = time.time()
N = 21_000_000
off = np.zeros(N, dtype=np.uint64); styled = np.zeros(N, dtype=np.uint32)
rels = {b'IFCRELCONTAINEDINSPATIALSTRUCTURE': [], b'IFCRELAGGREGATES': [], b'IFCRELVOIDSELEMENT': [], b'IFCRELFILLSELEMENT': []}
spatial = {}; header = []; pos = 0; storeys = []
with open(src, 'rb') as f:
    indata = False
    for line in f:
        L = len(line)
        if line[:1] == b'#':
            e = line.find(b'=')
            i = int(line[1:e])
            if i >= N: raise SystemExit('id too large %d' % i)
            off[i] = pos
            p = line.find(b'(', e)
            t = line[e+1:p].strip()
            if t == b'IFCSTYLEDITEM':
                c = line.find(b',', p)
                a = line[p+1:c]
                if a[:1] == b'#': styled[int(a[1:])] = i
            elif t in rels: rels[t].append(line)
            elif t in (b'IFCPROJECT', b'IFCSITE', b'IFCBUILDING', b'IFCBUILDINGSTOREY'):
                spatial[i] = (t, line)
                if t == b'IFCBUILDINGSTOREY': storeys.append(i)
        elif not indata:
            header.append(line)
            if line.startswith(b'DATA;'): indata = True
        pos += L
print('pass1 %.0fs' % (time.time()-t0), flush=True)
f = open(src, 'rb'); mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
for storey_name in names:
    out = outpat % storey_name.split('.')[0]
    ref = re.compile(rb'#(\d+)')
    target = [i for i,(t,l) in spatial.items() if t == b'IFCBUILDINGSTOREY' and ("'%s'" % storey_name).encode() in l]
    assert len(target) == 1, target
    target = target[0]
    def args_refs(line): return [int(x) for x in ref.findall(line[line.find(b'=')+1:])]
    def getline(i):
        o = int(off[i]); e = mm.find(b'\n', o); return mm[o:e+1]
    seeds = []; keeprel = []
    for l in rels[b'IFCRELCONTAINEDINSPATIALSTRUCTURE']:
        r = args_refs(l)
        if r[-1] == target:
            seeds = r[1:-1]; contained_line = l
    def etype(i):
        l = getline(i); e = l.find(b'='); return l[e+1:l.find(b'(', e)].strip().decode()
    if skip_types:
        kept = [i for i in seeds if etype(i) not in skip_types and b",'FU" not in getline(i)[:140]]
        print('seeds', len(seeds), 'kept', len(kept), flush=True); seeds = kept
    elems = set(seeds)
    changed = True
    while changed:
        changed = False
        for l in rels[b'IFCRELAGGREGATES']:
            r = args_refs(l)  # owner, relating, related...
            if r[1] in elems:
                for x in r[2:]:
                    if x not in elems: elems.add(x); changed = True
        for l in rels[b'IFCRELVOIDSELEMENT']:
            r = args_refs(l)
            if r[1] in elems and r[2] not in elems: elems.add(r[2]); changed = True
        for l in rels[b'IFCRELFILLSELEMENT']:
            r = args_refs(l)
            if r[1] in elems and r[2] not in elems: elems.add(r[2]); changed = True
    print('elements', len(elems), flush=True)
    seen = np.zeros(N, dtype=np.bool_)
    stack = list(elems) + list(spatial.keys())
    for i in stack: seen[i] = True
    count = 0
    with open(out, 'wb') as o:
        o.writelines(header)
        while stack:
            i = stack.pop()
            l = getline(i); o.write(l); count += 1
            e = l.find(b'=')
            for x in ref.findall(l[e+1:]):
                x = int(x)
                if not seen[x] and off[x]:
                    seen[x] = True; stack.append(x)
            s = int(styled[i])
            if s and not seen[s]: seen[s] = True; stack.append(s)
        # relationships
        def keep(l):
            r = args_refs(l)
            return all(seen[x] for x in r)
        o.write(b'#%d=IFCRELCONTAINEDINSPATIALSTRUCTURE(\'3Subset00000000000000\',#2,$,$,(%s),#%d);\n' % (20_500_000, b','.join(b'#%d' % x for x in seeds), target))
        n = 0
        for t in (b'IFCRELAGGREGATES', b'IFCRELVOIDSELEMENT', b'IFCRELFILLSELEMENT'):
            for l in rels[t]:
                if keep(l): o.write(l); n += 1
        o.write(b'ENDSEC;\nEND-ISO-10303-21;\n')
    print('entities', count, 'rels', n, 'done %.0fs' % (time.time()-t0), flush=True)
