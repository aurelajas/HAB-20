import pickle, numpy as np, cv2, csv, json, collections, itertools
from scipy import ndimage
from scipy.optimize import linear_sum_assignment
W_="/home/claude/work"
d=pickle.load(open(W_+"/floor2_geom.pkl","rb")); ops=d["ops"]
lab=np.load(W_+"/lab.npy"); m=pickle.load(open(W_+"/plan_meta.pkl","rb")); lo,hi,R=m["lo"],m["hi"],m["R"]; comps=dict(m["comps"])
H,Wd=lab.shape
def px(p):
    q=np.empty((len(p),2),np.int32); q[:,0]=np.round((p[:,0]-lo[0])/R); q[:,1]=np.round((hi[1]-p[:,1])/R); return q
# entrance door adjacency
adj=collections.defaultdict(set); doors=[]
for o in ops:
    fl=o["fill"]
    if not (fl and fl[0]=="IfcDoor" and fl[1] in ("D1","D2")): continue
    msk=np.zeros((H,Wd),np.uint8)
    for t in o["f"]: cv2.fillConvexPoly(msk,px(o["v"][t]),1)
    msk=cv2.dilate(msk,np.ones((9,9),np.uint8))
    ls=set(np.unique(lab[msk>0]))&set(comps)
    doors.append((o["id"],ls))
cnt=collections.Counter(l for _,ls in doors for l in ls)
corr={l for l,c in cnt.items() if c>=2 and comps[l]<70}
print("entrance doors",len(doors),"corridors",len(corr),[round(comps[c],1) for c in corr])
apt_of=collections.defaultdict(set)
for did,ls in doors:
    c=ls&corr; a=ls-corr
    for cc in c:
        for aa in a: apt_of[cc].add(aa)
bad=[(did,ls) for did,ls in doors if len(ls&corr)!=1 or len(ls-corr)!=1]; print("odd doors",len(bad),[ [round(comps[x],1) for x in ls] for _,ls in bad])
cent={l:np.array(ndimage.center_of_mass(lab==l))[::-1] for l in set(itertools.chain(corr,*apt_of.values()))}
def world(c): return np.array([lo[0]+c[0]*R, hi[1]-c[1]*R])
cw={l:world(c) for l,c in cent.items()}
cl=sorted(corr,key=lambda l:cw[l][0])
ymid=np.mean([cw[l][1] for l in cl])
top=[l for l in cl if cw[l][1]>ymid]; bot=[l for l in cl if cw[l][1]<=ymid]
print("top",[(round(cw[l][0]),round(cw[l][1]),len(apt_of[l])) for l in top]); print("bot",[(round(cw[l][0]),round(cw[l][1]),len(apt_of[l])) for l in bot])
pickle.dump(dict(corr=corr,apt_of=dict(apt_of),cw=cw,top=top,bot=bot),open(W_+"/units_stage.pkl","wb"))
