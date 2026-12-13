# Builds a tileable herringbone parquet texture from the project's oak veneer image.
import cv2, numpy as np, sys
src=cv2.imread(sys.argv[1]).astype(np.float32)/255.0; out=sys.argv[2]
N=6; W=0.09; PER=4*N            # plank 9 x 54 cm; tile = 24 plank widths = 2.16 m
S=2048; px=S/PER
yy,xx=np.mgrid[0:S,0:S].astype(np.float32); u=xx/px; v=yy/px
i=np.floor(u).astype(np.int64); j=np.floor(v).astype(np.int64); fu=u-i; fv=v-j
a=np.mod(i-j,2*N); hor=a<N
along=np.where(hor,a+fu,(a-N)+fv); across=np.where(hor,fv,fu)
id1=np.where(hor,j,i)%PER; id2=np.where(hor,np.mod(i-a,PER),np.mod(j+a-N,PER)); pid=(id1*PER+id2+np.where(hor,0,PER*PER)).astype(np.int64)
rng=np.random.RandomState(7); nid=2*PER*PER
ox=rng.rand(nid)*(src.shape[1]-1); oy=rng.rand(nid)*(src.shape[0]-1); tone=0.93+rng.rand(nid)*0.12; warm=rng.rand(nid)*0.03
k=src.shape[1]/1.6/ (1.0/W)     # source px per plank-width (image spans 1.6 m, grain along x)
sx=(ox[pid]+along*k)%(src.shape[1]-1); sy=(oy[pid]+across*k)%(src.shape[0]-1)
img=cv2.remap(src,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
img*=tone[pid][...,None]; img[...,2]*=1+warm[pid]; 
# joints: darken near plank edges
e=np.minimum(np.minimum(across,1-across),np.minimum(along,N-along))*W*1000   # mm from edge
j_=np.clip(e/0.7,0,1); img*=(0.55+0.45*j_)[...,None]
hsv=cv2.cvtColor(np.clip(img,0,1),cv2.COLOR_BGR2HSV); hsv[...,1]*=0.80; img=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
cv2.imwrite(out,(np.clip(img,0,1)*255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93]); cv2.imwrite(out.replace(".jpg","_preview.jpg"),cv2.resize((np.clip(img,0,1)*255).astype(np.uint8),(700,700),interpolation=cv2.INTER_AREA))
