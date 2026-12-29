"""Porcelain / twin orbits. Shared scene-space motion and colour keys, in units of frame height."""
import math,json
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi,exp
ASPECT=9/16
def polar(r,a):return r*cos(a),r*sin(a)
PALETTE=['9ea5d7','6b6cb4','453d84','fcf6f1','fffefd','dfd7ef','d697bc','ffc7bc','d2e4fb','8984bd','ab74aa','fff1ca','f1d9e1','c6bfe9','908ac9','737eb9','f9dfca','ba718f']
@lru_cache(None)
def beats():
    return json.loads((Path(__file__).parent/'profiles/beats.json').read_text())
def envelope(f,centers,sigma):
    return exp(-.5*(min(abs(f-t) for t in centers)/sigma)**2)
def loop(f):return (f-1)/575*2*pi
def layout(f,mode='B'):
    """Depth positive behind the camera plane along the optical axis. Model is between the two stacks."""
    beta=mode=='C';profile=beats();u=loop(f)
    beat=envelope(f,profile['beats'],2.45)
    hit=envelope(f,profile['transition_peaks'],2.25)
    shots=sum(f>=j for j in [73,194,332,450]);medium=shots%2
    tilt=[-.274,.335,.246,-.315,-.274][shots]+.043*sin(3*u)
    sign=[1,1,-1,-1,1][shots]
    out=[]
    def put(name,shape,k,z,x,y,r,angle=0,spin=0):
        out.append((name,shape,k,z,x,y,r,angle,spin))
    put('Ground','plane',10 if beta else 0,7,0,0,1)
    if mode=='A':return out
    # Enamelled ground, broad ivory sash, two drifting parallel pinstripes.
    sw=1 if beta else 0
    cy=.091+.025*sin(2*u)
    width=.292+.043*medium+.012*beat+.055*hit
    for i,(c,off) in enumerate([(2,.099),(1,.096),(8,.046),(0,.041),(7,.025),(12 if beta else 3,.020)]):
        put('Silk%02d'%i,'sash',c,6.72-i*.047,0,cy,width+off,tilt)
    put('Bloom','disc',5,6.32,.022*cos(2*u),.165,.270+.021*beat+.018*hit)
    put('Pearl','disc',3,6.29,.022*cos(2*u),.165,.256+.020*beat+.018*hit)
    # Orbit lines frame the hair and gloves. The centre is always behind the dancer.
    for i,(r,c) in enumerate([(.307,9),(.317,6),(.382,11),(.407,8)]):
        put('Orbit%d'%i,'ring',c,6.15-.045*i,.035*cos(2*u),.128+.018*sin(2*u),r+.005*beat+.019*hit)
    for i in range(12):
        a=pi*2*i/12+u*sign+.18
        x,y=polar(.317+.005*beat+.019*hit,a)
        put('Dial%02d'%i,'gem',6 if i%3 else 11,5.79-.004*i,x+.035*cos(2*u),y+.128+.018*sin(2*u),(.006 if i%3 else .012)*(1+.28*beat),a)
    # Three individually turning pendants with a bevel, metal rim, facets and catchlight.
    for i,(xx,yy,r) in enumerate([(-.223,.346,.053),(.227,.072,.039),(-.238,-.263,.073),(.192,-.427,.045)]):
        x=xx+.03*cos(2*u+i*1.4)
        y=yy+.066*sin((i%2+1)*u+i*1.2)
        a=.35*sin(2*u+i)+(-.28 if i%2 else .29)
        put('Pendant%d'%i,'heart',6 if i%2==0 else 1,5.57-i*.155,x,y,r*(0.88+.45*sw+.065*beat+.13*hit),a,.68*sin(3*u+2*i))
    for i in range(19+sw*13):
        f1=(i*.61803399+.07)%1
        x=((-1)**i)*(.103+.181*f1+.023*sin(u*2+i))
        y=.49-.98*((.29+.381966*i)%1)+.051*sin(u*(1+i%3)+i)
        pulse=(.5+.5*sin(8*u+i*47))**3
        r=(.0025+.006*pulse+.003*beat)*(1+.55*sw)*(1.7 if i%5==0 else 1)
        put('Dust%02d'%i,'star' if i%3!=1 else 'disc',[4,11,10,4,14][i%5],4.88-i*.009,x,y,r,.27*sin(2*u+i))
    # The beat opens a pair of diagonal accents only behind the silhouette.
    for i,d in enumerate([1,-1]):
        for j,k in enumerate([6,11]):
            put(f'Wave{i}{j}','sash',k,4.5-.04*(2*i+j),0,cy+d*(.7-.49*hit+.038*j),.0001+hit*(.016+.020*sw if not j else .003),tilt)
    # Foreground micro glints are restricted to corners, without a centre wipe.
    for i,d in enumerate([1,-1]):
        put(f'Glint{i}','star',11,.59-.03*i,d*(.269+.003*cos(4*u)),.483-.003*sin(4*u),.004+.003*beat+.001*hit,.18)
    return out

@lru_cache(None)
def model(shape,c):
    # Return clockwise paths, each a planar face with its own material. Hearts have real local depth.
    def v(x,y,z=0):return (x,y,z)
    def circle(r,n):return [v(*polar(r,i*2*pi/n))for i in range(n)]
    if shape in ['plane','sash']:
        a=1 if shape=='plane' else 5
        return [(c,[v(-a,-1),v(a,-1),v(a,1),v(-a,1)])]
    if shape=='disc':return [(c,circle(1,96))]
    if shape=='ring':
        a=circle(1,144);b=circle(.995,144)
        return [(c,[a[i-1],a[i],b[i],b[i-1]]) for i in range(len(a))]
    if shape in ['gem','star']:
        points=[]
        for i in range(8):
            x,y=polar(.22 if i%2 else 1,i*pi/4)
            points.append(v(x*.71,y))
        return [(c,points if shape=='star' else points[::2])]
    def heart(t,r,z):
        return v(r*sin(t)**3,r*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t)+2)/16,z)
    n=40
    back,edge,rim,inner=[[heart(i*pi*2/n,r,z)for i in range(n)]for r,z in [(1,-.2),(1,0),(.92,.075),(.78,.16)]]
    faces=[]
    for i in range(n):
        for p,q,k in [(back,edge,2),(edge,rim,11 if i<23 else 16),(rim,inner,17 if c==6 else 2)]:
            faces.append((k,[p[i-1],p[i],q[i],q[i-1]]))
        col=([6,17,6,12,7] if c==6 else [1,2,1,9,13])[i//8]
        faces.append((col,[inner[i-1],inner[i],v(0,-.06,.32)]))
    faces.append((4,[v(-.57,.65,.28),v(-.48,.51,.3),v(-.3,.46,.32),v(-.47,.41,.3),v(-.55,.25,.32),v(-.6,.42,.28),v(-.72,.48,.26),v(-.6,.52,.28)]))
    return faces
