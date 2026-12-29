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
import ctypes as ct
from direction import config as load_config,MeshCache,approximate,groups
from design import frame,configuration
from films import Film,title
w=Path(sys.argv[1]);source=Path(sys.argv[2])
config=json.loads((home/"profiles/look.json").read_text())
g=dict(np.load(w/"geometry.npz"))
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
cfg=load_config();dec=configuration();t=json.loads((w/'timeline.json').read_text())
p=dict(np.load(w/'pose.npz'));M=p['root'][:,None]@p['pose']
regions=groups(g,cfg);cache=MeshCache(source)
def ptr(a):return ct.c_void_p(a.ctypes.data)
tri=np.ascontiguousarray(tri,'i');vert=np.ascontiguousarray(vert,'i')
normals=np.empty_like(g['base'],dtype='f');buf=np.empty((len(vert),6),'f')
surface=ct.CDLL(str(w.resolve()/'mesh.so')).surface
surface.restype=None
width,height=360,640
fb=ctx.simple_framebuffer((width,height),components=4)
colors=[tuple(bytes.fromhex(c[1:])[::-1]) for c in dec['palette']]
def draw(u,i,cam,transition=False):
    x=np.ascontiguousarray(u,'f')
    surface(ptr(x),len(x),ptr(tri),len(tri),ptr(vert),len(vert),ptr(normals),ptr(buf))
    vb.write(buf)
    B=cam[3:12].reshape(3,3)
    P=np.eye(4);P[:3,:3]=B;P[:3,3]=-B@cam[:3]
    f=cam[12];a=width/height;cx,cy=cam[13:]
    K=np.array([[2*f/a,0,2*cx/a,0],[0,2*f,2*cy,0],[0,0,-1.002,-.04],[0,0,-1,0]])
    fb.use();fb.clear(0,0,0,0);pr['cam'].write(B.T.astype('f').tobytes())
    pr['mvp'].write((K@P).T.astype('f').tobytes());vao.render()
    z=np.frombuffer(fb.read(components=4),np.uint8).reshape(height,width,4)[::-1]
    a=np.empty((height,width,3),'u1')
    def paint(shapes):
        for _,j,poly in shapes:
            cv2.fillConvexPoly(a,np.rint(np.array(poly)*[width,height]*16).astype('i'),colors[j],cv2.LINE_AA,4)
    if transition:
        bg,fg=frame(dec,t,'A',i+1);paint(bg)
    else:a[:]=colors[0]
    cv2.copyTo(z[:,:,2::-1],z[:,:,3],a)
    if transition:paint(fg)
    return a
def get(q,i,x,noarm=False):
    changes=dict(zip(q['joints'],q['delta'][i]))
    if noarm:changes.pop(cfg['shoulders'][0])
    return approximate(x,M[i],changes,regions,cfg)
def test():
    versions=[dict(np.load(w/(k+'.npz')))for k in sys.argv[4]]
    for f in map(int,sys.argv[5:]):
        i=f-1;x=cache[i];row=[]
        for q in versions:
            row.append(draw(get(q,i,x),i,q['camera'][i]))
        cv2.imwrite(str(w/f'test{f}.jpg'),np.hstack(row),[cv2.IMWRITE_JPEG_QUALITY,97])
if sys.argv[3]=='test':test()
def film(tag):
    q=dict(np.load(w/(tag+'.npz')))
    out=w/'review'
    players=[Film(out/f'{label}-{tag}.mp4',width,height)for label in ['CU','NC']]
    if tag=='D':
        integrated=Film(out/'Bentham.mp4',width,height,music=w/'waw 2.wav')
        hand=Film(out/'Gesture.mp4',360,704)
    start=time.monotonic()
    for i,k in enumerate(q['shot']):
        x=cache[i];cam=q['camera'][i];u=get(q,i,x)
        pic=draw(u,i,cam)
        players[k%2].put(pic)
        if tag=='D':
            layers=frame(dec,t,'A',i+1)
            z=pic.copy()
            for _,j,poly in layers[0][1:]:
                mask=np.zeros((height,width),np.uint8)
                cv2.fillConvexPoly(mask,np.rint(np.array(poly)*[width,height]*16).astype('i'),255,cv2.LINE_8,4)
                z[(mask>0)&np.all(pic==colors[0],axis=2)]=colors[j]
            for _,j,poly in layers[1]:
                cv2.fillConvexPoly(z,np.rint(np.array(poly)*[width,height]*16).astype('i'),colors[j],cv2.LINE_AA,4)
            integrated.put(z)
            if 3<=i<37 or 207<=i<245 or 486<=i<518:
                raw=draw(get(q,i,x,True),i,cam)
                hand.put(np.vstack([title(z[:320],txt)for z,txt in [(raw,'Pose sumber'),(pic,'Koreksi lokal')]]))
        if i%50==0:print(tag,i,time.monotonic()-start,flush=True)
    for player in players:player.end()
    if tag=='D':integrated.end();hand.end()
if sys.argv[3]=='film':film(sys.argv[4])
