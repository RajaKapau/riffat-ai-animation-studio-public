"""Normalized screen geometry shared by native Blender and the software preview."""
from pathlib import Path
import json,math
def configuration():
    return json.loads((Path(__file__).parent/'profiles/edit.json').read_text())
def curve(t,style):
    t=max(0.,min(1.,t))
    if style=='linear':return t
    if style=='accelerate':return t**1.65
    if style=='smooth':return .54*t+.46*t*t*(3-2*t)
    raise ValueError(style)
def rect(x,y,u,v):return [(x,y),(u,y),(u,v),(x,v)]
def gem(cx,cy,w,h):return [(cx,cy-h),(cx+w,cy),(cx,cy+h),(cx-w,cy)]
def frame(c,timeline,tag,f):
    shot=timeline['shot'][f-1];v=c['edits'][tag]
    bg=[];fg=[]
    def put(dst,key,color,shape):dst.append((key,color,shape))
    # Soft diagonal ribbon leaves a clean ivory window for the eyes.
    slope=[.115,.153,-.127,.16,-.143][shot]
    off=math.sin((f-6)*math.pi/62)*.017
    put(bg,'paper',0,rect(-.4,-.4,1.4,1.4))
    def band(key,color,a,b):
        return put(bg,key,color,[(-.5,a-slope),(1.5,a+slope),(1.5,b+slope),(-.5,b-slope)])
    y0=[-.07,.096,.026,.084,.013][shot]+off
    y1=[.87,.81,.853,.814,.87][shot]+off
    band('north',1,-.55,y0)
    band('northline',4,y0+.012,y0+.016)
    band('south',1,y1,1.55)
    band('southline',4,y1-.018,y1-.014)
    for k,e in enumerate(c['events']):
        middle=e['handles'][1];half=(v['lengths'][k]-1)//2
        if abs(f-middle)>half:continue
        style=v['styles'][k];sign=e['direction']
        u=(f-middle)/half;dist=curve(abs(u),v['ease'])
        progress=math.copysign(dist,u)
        a=1-dist
        def add(key,color,poly):put(fg,key,color,poly)
        if style=='split':
            h=.515*a;skew=.042*sign
            for i,(pad,col) in enumerate([(.037,2),(.029,5),(0,1)]):
                a1=h+pad-.5*skew;b=h+pad+.5*skew
                add('n'+str(i),col,[(-.03,-.4),(1.03,-.4),(1.03,b),(-.03,a1)])
                add('s'+str(i),col,[(-.03,1-a1),(1.03,1-b),(1.03,1.4),(-.03,1.4)])
        elif style in ('kite','iris'):
            for i,(pad,col) in enumerate([(.071,2),(.048,5),(0,1)]):
                r=(1.08 if style=='iris' else 1.19)*a+pad
                add('facet'+str(i),col,gem(.5,.5,r*1.35,r*.78))
        else:
            vertical=style=='up'
            center=.5+progress*(-1 if vertical else sign)*1.43
            tilt=.217*sign if style=='tilt' else (.05*sign if tag!='A' else 0)
            for i,(r,col) in enumerate([(.69,2),(.677,0),(.653,1)]):
                pts=[(center-r-tilt,-.15),(center+r-tilt,-.15),(center+r+tilt,1.15),(center-r+tilt,1.15)]
                if vertical:pts=[(y,x)for x,y in pts]
                add('swipe'+str(i),col,pts)
        if tag in "ABCD":
            # A small split lozenge echoing the clasp on Bentham's bow.
            r=(.082 if tag=="A" else .135)*max(0,1-abs(u)*1.85)**1.3
            for i,(s,col) in enumerate([(1.02,2),(.94,1),(.73,5),(.29,3)]):
                add('seal'+str(i),col,gem(.5,.5,r*s,r*s*.82))
            for i,dx in enumerate([-1,1]):
                add('pin'+str(i),5,gem(.5+dx*1.58*r,.5,.105*r,.083*r))
        # Keep the transition endpoints clean.
        if abs(u)==1:fg=[]
    return bg,fg
