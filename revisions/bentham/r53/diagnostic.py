"""Fixed orthographic review of actual Blender-evaluated surface samples on Mesa CPU."""
import numpy as np, os, json, sys, time
from pathlib import Path
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
os.environ['LP_NUM_THREADS']='1'
import moderngl as gl
import cv2
from PIL import Image
cv2.setNumThreads(1)
home=Path(__file__).parent
folder,source,views,*rest=sys.argv[1:]
path=Path(folder)
config=json.loads((Path(rest[1]) if len(rest)>1 else home/'profiles/bentham.json').read_text())
X=np.load(path/'mesh.npy',mmap_mode='r')
compare=np.load(Path(rest[2])/'mesh.npy',mmap_mode='r') if len(rest)>2 else None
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
width,height=504,556
w,h=756,834
fb=ctx.simple_framebuffer((w,h),components=4)
fb.use()
ctx.enable(gl.DEPTH_TEST)
pr=ctx.program(vertex_shader="""#version 330
in vec3 pos,norm,atlas;
in float shift;
out float dist;
out vec3 normal,uv;
uniform mat3 cam;
uniform vec2 scale;
uniform vec3 center;
void main(){
 vec3 p=cam*(pos-center);
 gl_Position=vec4(p.xy*scale,-p.z*.6,1);
 dist=shift; normal=cam*norm; uv=atlas;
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
 if(thermal==1){
    vec3 t=mix(vec3(.23,.23,.38),vec3(.25,.85,.85),smoothstep(.12,1.,dist));
    t=mix(t,vec3(1.,.76,.25),smoothstep(1.,4.,dist));
    t=mix(t,vec3(1.,.25,.42),smoothstep(4.,10.,dist));
    c=t*(.67+.33*a);
 }
 color=vec4(c,1.);
}""")
maps=ctx.texture_array((768,768,len(g['maps'])),4)
for i,rel in enumerate(g['maps']):
 rel=config['preview_maps'].get(str(i),rel[2:])
 im=Image.open(Path(source)/rel).convert('RGBA').resize((768,768),Image.Resampling.LANCZOS) if rel else Image.new('RGBA',(768,768),'#eeeaff')
 maps.write(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(),viewport=(0,0,i,768,768,1))
maps.build_mipmaps()
maps.use()
vb=ctx.buffer(reserve=len(vert)*28,dynamic=True)
vao=ctx.vertex_array(pr,[(vb,'3f 3f 1f','pos','norm','shift'),(ctx.buffer(tex),'3f','atlas')],index_buffer=ctx.buffer(ind.astype('u4')))
zoom=config['height']/1.8
pr['center'].value=(.085*zoom,.16*zoom,1.26*zoom)
pr['scale'].value=(h/w*1.74/zoom,1.74/zoom)
camera={'front':0,'side':90,'quarter':45,'rear':180}
pr['thermal'].value=int(compare is not None)
out=path/('deviation' if compare is not None else 'diagnostic')
out.mkdir(exist_ok=True)
angles=views.split(',')
for name in angles:(out/name).mkdir(exist_ok=True)
start=time.time()
back=np.zeros((h,w,3),np.uint8)
back[:]=np.linspace([24,21,42],[68,69,97],h)[:,None,:]
frames=range(len(X)) if not rest or rest[0]=='all' else [int(x)-1 for x in rest[0].split(',')]
for i in frames:
 if all((out/name/f'{i+1:04d}.png').exists() for name in angles):continue
 p=X[i]
 n=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
 N=np.array([sum(np.bincount(col,weights=c,minlength=len(p)) for col in tri.T) for c in n.T],dtype='f').T
 N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1.e-9)
 shift=np.linalg.norm(p-compare[i],axis=1)*1000 if compare is not None else np.zeros(len(p))
 vb.write(np.c_[p[vert],N[vert],shift[vert]].astype('f'))
 for name in angles:
  dst=out/name/f'{i+1:04d}.png'
  if dst.exists():continue
  a=np.deg2rad(camera[name]);c=np.cos(a);s=np.sin(a)
  pr['cam'].write(np.array([[-c,s,0],[0,0,1],[s,c,0]],dtype='f').T.copy())
  fb.clear(0,0,0,0)
  vao.render()
  pix=np.frombuffer(fb.read(components=4),np.uint8).reshape(h,w,4)[::-1]
  rgb=np.where(pix[:,:,3:]>0,pix[:,:,:3],back)
  result=cv2.resize(rgb,(width,height),interpolation=cv2.INTER_AREA)
  assert cv2.imwrite(str(dst),result[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
 if i%50==0:print(folder,i+1,round(time.time()-start,1),flush=True)
