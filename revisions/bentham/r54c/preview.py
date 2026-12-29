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

folder,source,tag,views,frames=sys.argv[1:]
path=Path(folder)
config=json.loads((home/'profiles/look.json').read_text())
pilot=os.environ.get('PILOT')
X=np.load(path/'A/mesh.npy',mmap_mode='r')
if tag!='A':o=dict(np.load(path/(tag+'.npz')))
g=np.load(path/'geometry.npz')
tri,uv,mat=g['tri'],g['uv'],g['slots']
v=np.stack([tri.ravel(),mat.repeat(3),*uv.view('i').T],axis=1)
_,ids,ind=np.unique(v,axis=0,return_index=True,return_inverse=True)
vert=tri.ravel()[ids]
tex=np.c_[uv[ids],mat.repeat(3)[ids]].astype('f')
ctx=gl.create_standalone_context(backend='egl')
print(ctx.info['GL_RENDERER'],flush=True)
assert 'llvmpipe' in ctx.info['GL_RENDERER'].lower()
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
 if(id==11||id==12){
   float silk=pow(max(0.,dot(n,normalize(vec3(-.15,.58,.8)))),21.);
   c=c*vec3(.99,.985,1.025)+vec3(.1,.078,.065)*silk;
 }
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
# Camera stays fixed in world space through each recording. Positive Y faces Bentham.
setups={
 'gate':(700,1000,0,(.11,.18,1.24),1.84),
 'all':(600,960,145,(.1,.15,.895),2.04),
 'fore':(600,960,0,(.1,.15,.895),2.04),
 'side':(576,576,-91,(.095,.058,1.295),.835),
 'rear':(600,600,180,(.12,.06,1.303),.868),
 'angle':(576,576,137,(.12,.08,1.291),.857),
 'fasten':(576,576,-152,(.13,.1,1.164),.649),
 'hem':(448,448,155,(.114,.108,1.035),.703),
 'sidehip':(448,448,96,(.114,.108,1.035),.68),
 'front':(448,448,0,(.114,.108,1.035),.72),
 'sleeve':(576,576,9,(.132,.19,1.38),.89),
 'phone':(540,960,0,(.1,.18,1.138),1.49),
 'dance':(540,720,139,(.10,.1,1.18),1.155),
}
def camera(name):
    width,height,deg,center,span=setups[name]
    w,h=width,height
    if name=='phone':w,h=width,height
    d=np.radians(deg)
    B=np.array([[-np.cos(d),np.sin(d),0],[0,0,1],[np.sin(d),np.cos(d),0.]])
    p=np.eye(4)
    p[:3,:3]=B
    p[:3,3]=-B@center
    p[2,3]-=2.6
    proj=np.zeros((4,4))
    proj[0,0]=5.2/span*h/w
    proj[1,1]=5.2/span
    proj[2,2]=-1.02
    proj[2,3]=-.202
    proj[3,2]=-1.
    fb=ctx.simple_framebuffer((w,h),components=4)
    y,x=np.mgrid[-1:1:complex(h),-1:1:complex(w)]
    tone=np.exp(-1.34*(x*x+(y+.21)**2))
    bg=(np.array([104,99,99])+tone[...,None]*np.array([64,61,59])).astype('u1')
    return (w,h,fb,(proj@p).T.astype('f').copy(),B.T.astype('f').copy(),bg)
views=views.split(',')
cameras={name:camera(name) for name in views}
out=path/(pilot if pilot else 'images')/tag
for name in views:(out/name).mkdir(exist_ok=True,parents=True)
indices=set()
for seg in frames.split(','):
    bounds=list(map(int,seg.split('-')))
    indices.update(range(bounds[0]-1,bounds[-1]))
start=time.monotonic()
if 'gate' in views:source_index=json.loads((path/'timeline.json').read_text())['mapping']
for i in sorted(indices):
    if views==['phone'] and (out/'phone'/f'{i+1:04d}.jpg').is_file():continue
    p=X[i].copy()
    if tag!='A':p[o['ids']]+=o['delta'][i]
    if 'gate' in views:
        a=source_index[i]-1;j=int(a);k=min(len(X)-1,j+1);u=a-j
        p=(1-u)*X[j]+u*X[k]
        p[o['ids']]+=(1-u)*o['delta'][j]+u*o['delta'][k]
        if u and (path/"handles").is_dir():p=np.load(path/"handles"/f"{i+1}.npy")
    n=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
    N=np.array([sum(np.bincount(col,weights=c,minlength=len(p)) for col in tri.T) for c in n.T],dtype='f').T
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1.e-9)
    vb.write(np.c_[p[vert],N[vert]].astype('f'))
    for name,(w,h,fb,M,B,bg) in cameras.items():
        dest=out/name/f'{i+1:04d}.jpg'
        fb.use()
        fb.clear(.45,.45,.46,0.)
        pr['cam'].write(B)
        pr['mvp'].write(M)
        vao.render()
        pix=np.frombuffer(fb.read(components=4),np.uint8).reshape(h,w,4)[::-1]
        if name=='gate':
            assert cv2.imwrite(str(dest.with_suffix('.webp')),cv2.cvtColor(pix,cv2.COLOR_RGBA2BGRA),[cv2.IMWRITE_WEBP_QUALITY,93])
            continue
        a=pix[:,:,2::-1].copy()
        cv2.copyTo(bg,255-pix[:,:,3],a)
        if os.getenv('SILHOUETTE'):a=np.where(pix[:,:,3:4]>0,[228,243,244],[40,27,19]).astype('u1')
        frame=cv2.resize(a,setups[name][:2],interpolation=cv2.INTER_AREA)
        assert cv2.imwrite(str(dest),frame,[cv2.IMWRITE_JPEG_QUALITY,97])
    if i%100==0:print(tag,i+1,round(time.monotonic()-start,2),flush=True)
print(tag,views,len(indices),round(time.monotonic()-start,2),flush=True)
