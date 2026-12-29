"""Use D.4 camera raster; cache premultiplied character only, for independent composition."""
from pathlib import Path
import numpy as np, cv2 as cv,sys
from direction import project
from stage import palette
d,w=map(Path,sys.argv[1:3])
tag=sys.argv[3]
sys.argv=['render',str(d.parent/'c1'),str(d.parent/'c'),'library']
import render as r
r.width,r.height=720,1280
r.fb=r.ctx.simple_framebuffer((720,1280),components=4)
r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
cam=np.load(d/'Release-native.npz')['cams']
ids=np.load(d/'surface.npz')['ids']
mesh=np.load(w/(tag+'.npy'),'r')
assert (w/(tag+'-native.json')).exists()
out=np.lib.format.open_memmap(w/(tag+'-plates.npy'),'w+',dtype='u1',shape=(575,960,540,4))
crops=np.lib.format.open_memmap(w/(tag+'-crops.npy'),'w+',dtype='u1',shape=(575,440,540,3))
ref=np.load(w.parent/'R5.4D.4/F.npy','r')
from scipy.ndimage import gaussian_filter1d
centers=np.stack([project(x[ids].mean(0)[None],c)[0,:2] for x,c in zip(ref,cam)])
centers=gaussian_filter1d(centers,1.65,axis=0)*[1280,-1280]+[360,622]
for i,c in enumerate(cam):
    img=r.draw(mesh[i],i,c)
    z=np.frombuffer(r.fb.read(components=4),np.uint8).reshape(1280,720,4)[::-1]
    out[i]=cv.resize(z,(540,960),interpolation=cv.INTER_AREA)
    cx,cy=np.clip(np.rint(centers[i]),[270,220],[450,1060]).astype(int)
    crops[i]=img[cy-220:cy+220,cx-270:cx+270]
    if i%100==0:print(tag,i,flush=True)
out.flush()
crops.flush()
