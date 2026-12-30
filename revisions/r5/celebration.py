"""Bake event timing into transforms. No drivers, callbacks or caches."""
from math import sin, cos, pi
import random
import numpy as np

PHASES = [('atmosphere',0,140),('bite',141,156),('hold',157,183),
          ('trail',184,201),('celebration',202,239)]


def project(xyz):
    """R4 PMX space to the orthographic design frame."""
    x,y,z = np.moveaxis(xyz-[-.65,18.3648548437042,-1.551049955221566],-1,0)
    return np.stack([540+x/.01125,960-(y*cos(.06)+z*sin(.06))/.01125,
                     (z*cos(.06)-y*sin(.06))/.01125],-1)


def digit_tracks(points, bone):
    centers = {}
    for i in (1,2,3):
        p = points[:,bone==i]
        if i!=2 and abs((p-p[0])-(p-p[0]).mean(1,keepdims=True)).max()>.0001:
            raise ValueError('Rotating or deforming digits need a different binding')
        centers[i] = project((p.min(1)+p.max(1))*.5)
    return centers


def animate(o, samples, first, last, kind):
    o['event'] = kind
    o['span'] = [first,last]
    for f,xyz,angle,size in samples:
        if not first<=f<=last:
            raise ValueError('Out of cue')
        if xyz is not None:
            o.location = xyz
            o.keyframe_insert(data_path='location',frame=f)
        if angle is not None:
            o.rotation_euler = angle
            o.keyframe_insert(data_path='rotation_euler',frame=f)
        if size is not None:
            o.scale = (size,)*3
            o.keyframe_insert(data_path='scale',frame=f)
    for f,v in [(first-1,True),(first,False),(last,False),(last+1,True)]:
        o.hide_render = o.hide_viewport = v
        for path in ('hide_render','hide_viewport'):
            o.keyframe_insert(data_path=path,frame=f)


def glove_clearance(mesh):
    """Bake a 3.6 mm taper into the terminal only. Preserve the carrier."""
    v = np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    v[:,1] -= 4*np.clip((v[:,1]-30)/30,0,1)
    mesh.vertices.foreach_set('co',v.ravel())
    mesh.update()


def digits(kit,font,tracks):
    from royal import glyph
    for i,text,w in [(1,'202',290),(3,'7',98)]:
        obs = glyph(text,font,kit,tracks[i][0],(w,128),'Cinzel Bold | '+text,True)
        for ob in obs:
            if i==3:
                glove_clearance(ob.data)
            for f,v in enumerate(tracks[i]):
                ob.location = v
                ob.keyframe_insert(data_path='location',frame=f)


def effects(kit,tracks):
    from royal import Model, TAU
    rng = random.Random(2027)
    def twinkle(kind,color,r,start,end,getpos):
        m = Model()
        m.star(0,0,0,r,color,4,slim=.21)
        m.star(0,0,-r*.31,r*.45,'comet',4,offset=pi/4)
        o = m.build(kit,kind+' | stellate')
        animate(o,[(f,getpos(f),(.18,.1,(f-start)*.035),
                    .12+.88*sin(pi*(f-start+.5)/(end-start+1))**2)
                   for f in range(start,end+1)],start,end,kind)
    for i in range(56):
        x = rng.choice((1,-1))*rng.uniform(218,528)+540
        y = rng.uniform(32,1850)
        start = rng.randrange(0,212)
        z = rng.randrange(590,1230)
        twinkle('air',rng.choice(['spark','glint','pale']),rng.uniform(5,13),
                start,start+27,lambda f:(x+6*sin(f*.06),y-1.6*(f-start),z))
    for i in range(4):
        start = 141+i*3
        # Pudding perimeter, with a clear centre for the bite.
        twinkle('bite','spark',15,start,min(start+8,156),
                lambda f:tracks[2][f]+[(-1)**i*(95+2*(f-start)),(i-1.5)*28,-104])
    # Small sections of three tapered spatial curves follow the live centre.
    for j in range(3):
        for k in range(13):
            m = Model()
            m.tube([(-.5,0,0),(.5,0,0)],.5,'comet' if j==0 else 'foil')
            ob = m.build(kit,'trail | filament')
            ob['event'] = 'trail'
            ob['span'] = [184,201]
            def p(f,t):
                u = max(181.,f-t*.63)
                i = int(u)
                v = tracks[3][i]*(1-u+i)+tracks[3][i+1]*(u-i)
                return v+[45+2*t,35*(j-1)+10*sin(.32*t+j),28+j*9]
            for f in range(183,203):
                t = max(0,min(1,(f-183)/4,(202-f)/3))
                a,b = p(f,k),p(f,k+1)
                dx,dy,dz = b-a
                length = np.linalg.norm(b-a)
                ob.location = (a+b)/2
                ob.rotation_euler = (0,-np.arcsin(dz/length),np.arctan2(dy,dx))
                w = (1-k/14)*(4 if j==0 else 2.4)
                ob.scale = (length*1.08,w*t,w*t)
                ob.hide_viewport = ob.hide_render = not t
                for attr in ('scale','location','rotation_euler','hide_render','hide_viewport'):
                    ob.keyframe_insert(data_path=attr,frame=f)
    for i in range(7):
        start = 184+i*2
        twinkle('trail','spark',10,start,min(start+6,201),
                lambda f:tracks[3][start]+[74,(i%3-1)*44+2*(f-start),32])
    for j,(x,y,start,r,tint) in enumerate([(158,267,202,190,'spark'),(921,583,207,166,'rose'),
                                      (203,702,214,139,'glint'),(921,127,218,119,'spark')]):
        for tier in range(2):
            m = Model()
            for i in range(26 if not tier else 17):
                a = TAU*(i+rng.uniform(-.26,.26))/(26 if not tier else 17)
                reach = r*rng.uniform(.74,1.03)*(.64 if tier else 1)
                depth = rng.uniform(-.6,.6)
                def point(t):
                    return (reach*t*cos(a),reach*(t*sin(a)+.19*t*t),depth*t*reach)
                for t in (.23,.41,.59,.75,.89):
                    length = rng.uniform(.06,.15)
                    m.tube([point(t),point(t+length)],rng.uniform(.68,1.65),
                           'pale' if tier else tint,5)
                m.star(*point(1.06),rng.uniform(2,6),'comet' if i%4==0 else tint)
            ob = m.build(kit,'celebration | chrysanthemum')
            samples=[]
            for f in range(start,240):
                t = (f-start)/38
                samples.append((f,(x,y+54*t*t,920+140*tier),(.14*sin(2*t),.16*t,t*.08),
                                .04+.96*(1-(1-t)**(3+tier))))
            animate(ob,samples,start,239,'celebration')
    for j in range(102):
        m = Model()
        w,h = rng.uniform(4,10),rng.uniform(10,24)
        m.face([(-w/2,-h/2,0),(-w/2,0,2),(w/2,0,2),(w/2,-h/2,0)],'foil')
        m.face([(-w/2,0,2),(-w/2,h/2,0),(w/2,h/2,0),(w/2,0,2)],'pale' if j%4 else 'rose')
        o = m.build(kit,'celebration | foil')
        x = rng.uniform(12,1068)
        far = min(x,1080-x)>56
        z = rng.uniform(610,1120) if far else rng.uniform(280,810)
        y = rng.uniform(-320,1490) if min(x,1080-x)<290 else rng.uniform(-330,410)
        start = rng.randint(202,224)
        phase = rng.random()*TAU
        speed = rng.uniform(5,13)
        samples = []
        for f in range(start,240):
            t = f-start
            samples.append((f,(x+59*sin(phase+.08*t),y+speed*t+.081*t*t,z+70*cos(phase+.06*t)),
                           (phase+.13*t, .09*t, .06*t+phase),min(1,(1+t)/6)))
        animate(o,samples,start,239,'celebration')
