"""Independent 540x960 display-referred graphics pass. Input plates are premultiplied RGBA."""
from pathlib import Path
import os,json
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
os.environ['LP_NUM_THREADS']='1'
from math import sin,cos,pi
import cv2 as cv,numpy as np,moderngl as gl
cv.setNumThreads(1)
here=Path(__file__).resolve().parent

def heart():
    # Closed, inflated heart with a rounded cleft and broad enamel bevel.
    a,b=np.meshgrid(np.linspace(0,2*pi,121),np.linspace(0,pi,49))
    r=np.sin(b)
    x=np.sin(a)*r
    y=-np.cos(a)*r*.80-.50*np.sqrt(abs(x)+.015)+.29
    z=.53*np.cos(b)*(1-.21*np.exp(-22*x*x)*np.clip(-y,0,1))
    p=np.stack([x,y,z],axis=2)
    k=np.arange(p.size//3).reshape(a.shape)
    i,j=k[:-1,:-1].ravel(),k[1:,1:].ravel()
    faces=np.stack([i,i+1,j,i,j,j-1],1).astype('i')
    n=np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0))
    n[[0,-1]]=n[[1,-2]]
    n[:,0]=n[:,-1]=(n[:,0]+n[:,-1])*.5
    n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1.e-8)
    return np.dstack([p,n]).astype('f'),faces

def matrix(a,b,c):
    return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])@np.array(
        [[cos(b),0,sin(b)],[0,1,0],[-sin(b),0,cos(b)]])@np.array(
        [[1,0,0],[0,cos(c),-sin(c)],[0,sin(c),cos(c)]])

def sparkle(img,x,y,r,shade):
    a=np.arange(0,2*pi+.01,pi/24)
    p=np.column_stack([.69*np.cos(a)**3,np.sin(a)**3])*r+[x,y]
    cv.fillPoly(img,[np.rint(p*16).astype('i')],shade,cv.LINE_AA,4)

class Graphics:
    def __init__(self,assets=here):
        self.presets=json.loads((assets/'looks.json').read_text())
        self.ctx=c=gl.create_standalone_context(backend='egl')
        assert 'llvmpipe' in c.info['GL_RENDERER'].lower()
        self.fb=c.simple_framebuffer((540,960),components=4)
        self.bg=c.program(vertex_shader="""#version 330
        void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
          gl_Position=vec4(p,.9,1.);}""",fragment_shader=(assets/'stage.frag').read_text())
        self.full=c.vertex_array(self.bg,[])
        self.jewel=c.program(vertex_shader="""#version 330
        in vec3 pos,nrm;
        uniform mat3 spin; uniform vec3 centre; uniform float radius;
        out vec3 normal,local;
        void main(){
          vec3 v=spin*pos;
          normal=spin*nrm; local=pos;
          vec2 q=centre.xy+radius*v.xy*(1.+.11*v.z);
          gl_Position=vec4(q.x/270.-1.,1.-q.y/480.,centre.z-.17*v.z,1.);
        }""",fragment_shader="""#version 330
        in vec3 normal,local;
        uniform vec3 enamel;
        out vec4 color;
        void main(){
          vec3 n=normalize(normal); if(n.z<0.)n=-n;
          float light=dot(n,normalize(vec3(-.53,-.81,.48)));
          float rim=pow(1.-n.z,2.);
          vec3 c=enamel*(.70+.29*light)+vec3(.12,.082,.20);
          c=mix(c,vec3(1.,.967,.97),.45*smoothstep(.36,1.,light));
          c+=vec3(.18,.09,.084)*smoothstep(.36,.90,n.y);
          float bevel=1.-smoothstep(.018,.044,abs(abs(local.z)-.205));
          c=mix(c,vec3(1.,.856,.65),bevel*.97);
          c+=vec3(.57,.49,.45)*rim;
          float glint=dot(n,normalize(vec3(-.34,-.44,1.)));
          float strip=abs(dot(n,normalize(vec3(.94,.35,.0)))-.65);
          c+=vec3(.9)*pow(max(0.,glint),81.)+vec3(.5,.58,.68)*(1.-smoothstep(.018,.10,strip));
          color=vec4(c,1.);
        }""")
        v,f=heart()
        self.obj=c.vertex_array(self.jewel,[(c.buffer(v),'3f 3f','pos','nrm')],c.buffer(f))

    def render(self,name,cue):
        opt=self.presets[name]
        phase,pulse,turn,wipe,side,shot,motion=cue
        phase*=2*pi
        beat=pulse*opt['pulse'];depth=opt['parallax']
        drift=depth*motion;style=opt['stage']
        self.fb.use();self.fb.clear(depth=1.)
        self.ctx.enable_only(gl.DEPTH_TEST)
        for key,v in dict(style=style,phase=phase,pulse=beat,turn=turn,wipe=wipe,
                          side=side,shot=shot,drift=drift).items():self.bg[key].value=v
        self.full.render(vertices=3)
        sparkles=[]
        for j,(x,y,r,a,k) in enumerate(opt['hearts']):
            t=phase*(2+j%2)+j*1.73
            z=depth*(.6+.4*r/55)
            x+=z*(22*sin(t)+8*motion+13*side*turn)
            y+=z*(36*cos(t)+13*shot+72*turn*(1-2*wipe))
            if j==1 and style:
                y-=(55+style*27)*(1-shot)*max(0.,-sin(phase))
            if j==0:
                y-=turn*96+min(style,1)*31
            scale=r*(1+beat*(.12+.032*style)+.11*z*cos(t)+.20*turn*z)
            angle=a+(.19+.10*style)*sin(t)+turn*side*.52
            spin=matrix(angle,(.35+.24*style)*cos(t)+.22+turn*pi*style*.53,.28*sin(t))
            self.jewel['spin'].write(spin.T.astype('f').tobytes())
            self.jewel['centre'].value=(x,y,.41-.007*r)
            self.jewel['radius'].value=scale
            self.jewel['enamel'].value=[(.99,.50,.71),(.64,.48,.99),(.98,.78,.60)][k]
            self.obj.render()
            sparkles.append((x+.72*r,y-.87*r,5+10*beat))
        img=np.frombuffer(self.fb.read(components=3,alignment=1),'u1').reshape(960,540,3)[::-1,:,::-1].copy()
        for i,(x,y,r) in enumerate([(49,96,15),(478,287,18),(402,786,11),(95,554,14),(231,49,9),(460,896,11)]):
            t=phase*2+i*5
            x+=depth*(25*sin(t)+motion*8)
            y+=depth*31*cos(t)
            rad=r*(.7+.3*sin(t)+beat*.85)
            if style==2:
                sparkle(img,x+3,y+4,rad*1.4,(155,82,92))
                sparkle(img,x,y,rad*1.35,(254,251,255))
                sparkle(img,x,y,rad*.86,(144,215,255))
            else:
                sparkle(img,x,y,rad+2,(193,205,251))
                sparkle(img,x,y,rad,(255,255,255))
            sparkle(img,x+13,y-14,rad*.37,(255,255,255))
        for x,y,r in sparkles:sparkle(img,x,y,r,(255,255,255))
        # Diffuse bright enamel only on the graphics plane.
        light=cv.resize(img,(135,240),interpolation=cv.INTER_AREA)
        light=cv.GaussianBlur(cv.subtract(light,(228,228,228,0)),(11,11),2.8)
        return cv.addWeighted(img,1.,cv.resize(light,(540,960)),.40,0.)

def composite(bg,rgba):
    alpha=rgba[:,:,3]
    assert alpha.max()==255 and alpha.min()==0
    # The complete character is above every graphic layer.
    shadow=cv.resize(alpha,(135,240),interpolation=cv.INTER_AREA)
    shadow=cv.GaussianBlur(shadow,(17,17),3.6)
    sh=cv.warpAffine(shadow,np.float32([[4,0,8],[0,4,14]]),(540,960))
    shaded=cv.subtract(bg,cv.merge([sh//22,sh//10,sh//12]))
    unmasked=cv.cvtColor(255-alpha,cv.COLOR_GRAY2BGR)
    result=cv.add(cv.cvtColor(rgba,cv.COLOR_RGBA2BGR),cv.multiply(shaded,unmasked,scale=1/255))
    return result
