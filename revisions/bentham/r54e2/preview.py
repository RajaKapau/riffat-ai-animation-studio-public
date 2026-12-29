"""Lightweight Mesa approximation of the selected profile. Cycles stills are authoritative."""
from pathlib import Path
import sys,json
import cv2 as cv,numpy as np
from PIL import Image
d,y=map(Path,sys.argv[1:3]);tag=sys.argv[3]
here=Path(__file__).resolve().parent
w=y.parent/'R5.4E.1'
p=json.loads((here/'profiles.json').read_text())[tag]
sys.argv=['render',str(d.parent/'c1'),str(d.parent/'c'),'library']
import render as r
r.width,r.height=720,1280
r.fb=r.ctx.simple_framebuffer((720,1280),components=4)
r.pr=r.ctx.program(vertex_shader="""#version 330
in vec3 pos,norm,atlas; out vec3 normal,uv; uniform mat3 cam; uniform mat4 mvp;
void main(){gl_Position=mvp*vec4(pos,1.); normal=cam*norm;uv=atlas;}""",
 fragment_shader=(here/'preview.frag').read_text())
r.vao=r.ctx.vertex_array(r.pr,[(r.vb,'3f 3f','pos','norm'),(r.ctx.buffer(r.tex),'3f','atlas')],index_buffer=r.ctx.buffer(r.ind.astype('u4')))
mask=r.ctx.texture_array((1024,1024,5),4)
for i,suffix in enumerate(['Hair01_A_AnisoMaskPS','Body01_A_AnisoMaskSP','Body01_A_MRA','Body01_B_MRA','Hat01_A_MRA']):
    im=Image.open(d/'tex'/('T_BenthamDefault_'+suffix+'.png')).convert('RGBA').resize((1024,1024))
    mask.write(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(),viewport=(0,0,i,1024,1024,1))
mask.build_mipmaps()
r.maps.use(0);mask.use(1)
r.pr['masks'].value=1
r.pr['maps'].value=0
for name,k,channels in [('hair','hair',['root','spec','ribbon','edge']),('eye','eye',['chroma','dome','rim','caustic']),('cloth','costume',['glaze','metal','edge','cloth_depth']),('skin','skin',['warmth','gloss'])]:
    r.pr[name].value=tuple(p[k][c] for c in channels)
r.pr['edge'].value=p['lighting']['Edge']
cam=np.load(d/'Release-native.npz')['cams']
mesh=np.load(w/'G30.npy','r')
ref=np.load(w/'G30-plates.npy','r')
sky=np.loadtxt(y/'reflection.csv',delimiter=',')
out=np.lib.format.open_memmap(y/(tag+'-plates.npy'),'w+',dtype='u1',shape=ref.shape)
for i,c in enumerate(cam):
    r.pr['sky'].value=tuple(sky[i,3:])
    r.draw(mesh[i],i,c)
    a=np.frombuffer(r.fb.read(components=4),np.uint8).reshape(r.height,r.width,4)[::-1]
    out[i]=cv.resize(a,(540,960),interpolation=cv.INTER_AREA)
    assert np.array_equal(out[i,:,:,3],ref[i,:,:,3])
    if i%100==0:print(i,flush=True)
out.flush()
