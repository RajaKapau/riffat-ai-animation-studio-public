"""Perspective pacing review of actual Blender-evaluated surface samples on Mesa CPU."""
import numpy as np, os, json, sys, time
from pathlib import Path
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
os.environ['LP_NUM_THREADS']='1'
import moderngl as gl
import cv2
from PIL import Image
cv2.setNumThreads(1)
home=Path(__file__).parent
folder,source,views,out,*rest=sys.argv[1:]
path=Path(folder)
config=json.loads(Path(rest[0]).read_text())
X=np.load(path/'mesh.npy',mmap_mode='r')
g=np.load(path/'geometry.npz')
tri=g['tri']
uv=g['uv']
mat=g['slots']
v=np.stack([tri.ravel(),mat.repeat(3),*uv.view('i').T],axis=1)
_,ids,ind=np.unique(v,axis=0,return_index=True,return_inverse=True)
vert=tri.ravel()[ids]
tex=np.c_[uv[ids],mat.repeat(3)[ids]].astype('f')
ctx=gl.create_standalone_context(backend='egl')
print(ctx.info['GL_RENDERER'],flush=True)
assert 'llvmpipe' in ctx.info['GL_RENDERER'].lower()
width,height=360,640
w,h=540,960
fb=ctx.simple_framebuffer((w,h),components=4)
fb.use()
ctx.enable(gl.DEPTH_TEST)
pr=ctx.program(vertex_shader="""#version 330
in vec3 pos,norm,atlas;

out float dist;
out vec3 normal,uv;
uniform mat3 cam;
uniform mat4 mvp;
uniform vec3 center;
void main(){

 gl_Position=mvp*vec4(pos,1);
  normal=cam*norm; uv=atlas;
}""",fragment_shader="""#version 330
in vec3 normal,uv;
in float dist;
uniform int thermal;
out vec4 color;
uniform sampler2DArray maps;
void main(){
 int id=int(uv.z+.5);
 vec4 al=texture(maps,uv);
 if(((id>=2 && id<=5)||id==9||id==12) && al.a<.38)discard;
 vec3 n=normalize(normal);
 if(n.z<0)n=-n;
 float d=dot(n,normalize(vec3(.62,.8,.68)));
 float a=smoothstep(-.48,.92,d);
 vec3 c=al.rgb;
 if(id==7||id==8)c*=.87;
 if(id==9)c*=vec3(.77,.74,.75);
 if(id==7)c=1.2*c-.2*vec3(dot(c,vec3(.25,.5,.25)));
 float body=id<=6?.24:.64;
 vec3 shadow=vec3(.54,.57,.72);
 c*=mix(shadow,vec3(1.13,1.08,1.045),a)*body+vec3(1.-body);
 float rim=pow(1.-abs(n.z),3.);
 float spec=pow(max(0.,dot(n,normalize(vec3(.38,.45,1.)))),18.);
 c+=vec3(.12,.17,.22)*rim+vec3(.095,.08,.08)*spec;
 if(id==0||id==6)c*=vec3(1.055,1.02,1.03);
 if(id==7||id==8)c+=vec3(.07,.045,.14)*pow(1.-abs(n.z),1.5);
 color=vec4(c,1.);
}""")
maps=ctx.texture_array((1024,1024,len(g['maps'])),4)
for i,rel in enumerate(g['maps']):
 rel=config['preview_maps'].get(str(i),rel[2:])
 im=Image.open(Path(source)/rel).convert('RGBA').resize((1024,1024),Image.Resampling.LANCZOS) if rel else Image.new('RGBA',(1024,1024),'#eeeaff')
 maps.write(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(),viewport=(0,0,i,1024,1024,1))
maps.build_mipmaps()
maps.use()
vb=ctx.buffer(reserve=len(vert)*24,dynamic=True)
vao=ctx.vertex_array(pr,[(vb,'3f 3f','pos','norm'),(ctx.buffer(tex),'3f','atlas')],index_buffer=ctx.buffer(ind.astype('u4')))
stage=dict(np.load('stage.npz'))
tracks=dict(np.load('tracks.npz'))
sp=ctx.program(vertex_shader="""#version 330
in vec3 pos,tint;
out vec3 col;
uniform mat4 clip;
void main(){gl_Position=clip*vec4(pos,1);col=tint;}
""",fragment_shader="""#version 330
in vec3 col;
out vec4 color;
void main(){color=vec4(col,1);}
""")
t=stage['tri'].ravel()
colors=np.array([[126,64,194],[235,128,158],[255,249,230]],'f')[np.minimum(2,stage['idx']//2)].repeat(3,0)/255
sb=ctx.buffer(reserve=len(t)*24,dynamic=True)
bg=ctx.vertex_array(sp,[(sb,'3f 3f','pos','tint')])
def clip(name):
 return tracks[name+'_P'][i].T.astype('f').copy()
out=Path(out)
for name in views:(out/name).mkdir(parents=True,exist_ok=True)
frames=range(len(X)) if len(rest)==1 else [int(x)-1 for x in rest[1].split(',')]
start=time.time()
for i in frames:
 p=X[i]
 n=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
 N=np.array([sum(np.bincount(col,weights=c,minlength=len(p)) for col in tri.T) for c in n.T],dtype='f').T
 N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1.e-9)
 vb.write(np.c_[p[vert],N[vert]].astype('f'))
 for name in views:
  dst=out/name/f'{i+1:04d}.png'
  M=clip(name)
  fb.clear(.475,.77,.866,1.)
  sp['clip'].write(M)
  bar=stage['x'][i].copy()
  # Last six glints are camera children. Keep the original camera-local transforms.
  stars=np.unique(t[stage['idx'].repeat(3)>=4])
  bar[stars]=(bar[stars]-tracks['A_loc'][i])@tracks['A_rot'][i].T@tracks[name+'_rot'][i]+tracks[name+'_loc'][i]
  sb.write(np.c_[bar[t],colors].astype('f'))
  bg.render()
  pr['cam'].write(tracks[name+'_rot'][i].T.astype('f').copy())
  pr['mvp'].write(M)
  vao.render()
  pix=np.frombuffer(fb.read(components=4),np.uint8).reshape(h,w,4)[::-1]
  result=cv2.resize(pix,(width,height),interpolation=cv2.INTER_AREA)
  assert cv2.imwrite(str(dst),result[:,:,2::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
 if i%50==0:print(folder,i+1,round(time.time()-start,1),flush=True)
