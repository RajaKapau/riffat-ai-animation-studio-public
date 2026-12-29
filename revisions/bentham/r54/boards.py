"""Contact sheets and trajectory diagrams for offline review."""
from movies import *
def panel(size,head,sub):
    im=Image.new('RGB',size,ink)
    d=ImageDraw.Draw(im)
    text(d,(32,23),'RIFFAT     /     BENTHAM      •      CAMERA     05.4',17,tints[4],True)
    text(d,(30,55),head,38,white,True)
    text(d,(32,111),sub,18,dim)
    return im,d

def sheets():
    im,d=panel((1252,1860),'E    /    Director’s Cut','Cycles CPU    •    Pearlescent    /    L02    /    AgX High Contrast    •    288 × 512    /    5 spp    /    OIDN')
    for i,p in enumerate(sorted(Path('soft/still/E').glob('*.png'))):
        x,y=32+i%4*300,160+i//4*560
        im.paste(Image.open(p),(x,y))
        f=int(p.stem[1:])
        j=sum(f>=keys[0][0] for _,_,keys in plan['tracks']['E'])-1
        text(d,(x,y+520),p.stem+'    /    '+plan['tracks']['E'][j][0],17,tints[j],True)
    im.save('Review/R54-Cycles.jpg',quality=96,subsampling=0)
    im,d=panel((1380,1650),'Dari pose ke potret','Cycles CPU    /    F100, F265, F575    •    A–D  252 px, 4 spp    /    E  288 px, 5 spp    •    OIDN')
    for j,k in enumerate(labels):
        x=32+j*264
        text(d,(x,163),k+'   /   '+labels[k],16,tints[j],True)
        for i,f in enumerate([100,265,575]):
            y=202+i*478
            im.paste(Image.open(f'soft/still/{k}/F{f}.png').resize((252,448)),(x,y))
            text(d,(x,y+451),'F'+str(f),15,dim)
    im.save('Review/R54-Lenses.jpg',quality=95,subsampling=0)

def diagram():
    tracks=dict(np.load('tracks.npz'))
    cues=json.loads((root/'evidence/cues.json').read_text())
    im,d=panel((1540,1750),'Lintasan kamera dan urutan shot','Tampak atas    /    skala sama    •    titik besar awal shot    /    garis putus saat cut    •    subjek di tanda +')
    for i,k in enumerate(labels):
        x=28+300*i
        d.rounded_rectangle((x,168,x+284,682),18,'#24233a')
        color=tints[i]
        text(d,(x+15,187),k+'    '+labels[k],17,color,True)
        def xy(a,b):return (x+146-94*a,246+94*b)
        for y in range(4):
            d.line([xy(-1.2,y),xy(1.2,y)],'#444059')
            text(d,(x+6,247+94*y),str(y)+'m',12,dim)
        text(d,(x+128,246),'+',22,white,True)
        for j,segment in enumerate(np.split(tracks[k+'_loc'],tracks[k+'_cuts']-1)):
            pts=[xy(a,b) for a,b,c in segment]
            d.line(pts,color,4)
            a,b=pts[0]
            d.ellipse((a-7,b-7,a+7,b+7),white)
            text(d,(a+7,b-14),str(j+1),14,white,True)
        text(d,(x+16,635),str(len(tracks[k+'_cuts']))+' cut',16,dim)
    text(d,(32,720),'E    /    Kamera dan musik',32,white,True)
    X=lambda f:round(52+(f-1)*1432/574)
    for j,(name,_,keys) in enumerate(plan['tracks']['E']):
        x=X(keys[0][0])
        d.rounded_rectangle((x,794,X(keys[-1][0])-3,866),8,tints[j])
        text(d,(x+10,804),name,19,ink,True)
        text(d,(x+10,832),f'F{keys[0][0]:03}',15,ink)
    for f in cues['music']['beats']:
        d.line([(X(f),882),(X(f),900)],dim,2)
    for f in cues['music']['accents']:
        d.line([(X(f),903),(X(f),931)],tints[3],4)
    text(d,(50,942),'Ketukan perkiraan    /    aksen audio jingga    /    puncak putaran merah muda',17,dim)
    data=np.genfromtxt('qc/E.csv',names=True,delimiter=',')
    for j,(key,caption,bounds) in enumerate([('mm','Lensa   /   mm',(46,72)),('eye_depth','Kedalaman mata   /   meter',(1.2,3.5)),('face_height','Tinggi proyeksi wajah   /   % layar',(5,25))]):
        y=1030+230*j
        text(d,(50,y-38),caption,20,white,True)
        for a in [0,1]:
            d.line([(52,y+a*152),(1484,y+a*152)],'#444059',2)
            text(d,(1491,y+a*152-9),str(bounds[1-a]),15,dim)
        for f in cues['motion']['turn'][1:]:
            d.line([(X(f),y),(X(f),y+152)],tints[0],2)
        vals=data[key]*(100 if j==2 else 1)
        for i,(_,_,keys) in enumerate(plan['tracks']['E']):
            pts=[(X(f),y+152*(bounds[1]-vals[f-1])/(bounds[1]-bounds[0])) for f in range(keys[0][0],keys[-1][0]+int(i==4))]
            d.line(pts,tints[i],4)
    text(d,(50,1690),'F001     /     0 s',16,dim)
    text(d,(1302,1690),'F575     /     19,17 s',16,dim)
    im.save('Review/R54-Trajectory.png')
if __name__=='__main__':
    diagram()
    sheets()
