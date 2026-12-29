"""Rasterize native evaluated Blender surfaces, lossless RGBA, Mesa CPU. Call with work, source, plates."""
from render import *
folder=w/'clean';folder.mkdir(exist_ok=True)
X=np.load(w/'after.npy','r');c=np.load(w/'after-pose.npz')['cams']
for i in range(len(c)):
    filename=folder/f'{i+1:04d}.png'
    if filename.exists():continue
    draw(X[i],i,c[i])
    z=np.frombuffer(fb.read(components=4),np.uint8).reshape(height,width,4)[::-1]
    assert cv2.imwrite(str(filename),z[:,:,[2,1,0,3]],[cv2.IMWRITE_PNG_COMPRESSION,2])
    if i%50==0:print(i,flush=True)
