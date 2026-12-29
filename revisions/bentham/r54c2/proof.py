"""Run with paths to work and previous R54C stage, then 'proof'. Uses the R54C1 Mesa renderer."""
from render import *
from direction import camera_basis
from PIL import ImageDraw, ImageFont
from films import stack
images=w/'review'
take=np.load(w/'after-pose.npz')['cams']
X=np.load(w/'before.npy','r');Y=np.load(w/'after.npy','r')
rec=json.loads((w/'orbit.json').read_text())[0]
def label(x,msg):
    return title(x,msg)
i=116
before=np.load(w/'src/C.npz')
pic=draw(get(before,i,cache[i]),i,before['camera'][i])
new=draw(Y[i],i,take[i])
c=take[i].copy();center=np.array(rec['center']);B=camera_basis(rec['front_world'],10)
c[:3]=center+B[2]*np.linalg.norm(c[:3]-center);c[3:12]=B.ravel()
u=(Y[i]-c[:3])@B.T
v=u[:,:2]*(-c[12]/u[:,2,None]);c[13]=.5*(v[:,0].min()+v[:,0].max());c[14]=v[:,1].max()-.43
frontal=draw(Y[i],i,c)
a=Image.new('RGB',(1080,1040),'#171728');d=ImageDraw.Draw(a)
def text(x,y,t,k,col='#fbf6f4'):
    d.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',k),fill=col)
for j,(heading,pic) in enumerate([('01     C.1   /   NC-C',pic),('02     Frontal   /   0°',frontal),('03     C.2   /   −30°',new)]):
    text(20+360*j,17,heading,24)
    a.paste(Image.fromarray(pic[:,:,::-1]),(j*360,65))
text(28,727,'F117   /   Tampak atas',23)
text(28,778,'Sumbu lokal karakter',21,'#babbcf')
text(28,816,'Jarak  %.3f m'%np.linalg.norm(c[:3]-center),20)
text(28,848,'Elevasi  +10°',20)
o=np.array([671.,991.])
for name,r,col in [('01',np.array(rec['before']),'#fc9b91'),('02',c[:3],'#fffdf8'),('03',np.array(rec['after']),'#78e7d3')]:
    diff=r-center;p=o+np.array([-diff@rec['side'],-diff@rec['forward']])*96
    d.line([tuple(o),tuple(p)],width=4,fill=col)
    d.ellipse([*(p-8),*(p+8)],fill=col);text(p[0]-14,p[1]-41,name,23,col)
d.line([(420,991),(923,991)],width=2,fill='#c8c1f9')
text(394,960,'+X',18);text(915,960,'−X',18);text(682,880,'Depan',18)
d.ellipse((660,980,682,1002),fill='#fffefa')
a.save(images/'Camera.jpg',quality=96)
movie=Film(images/'Collision.mp4',720,672)
for yaw,frames in [(-105,range(8,42)),(119,range(194,226)),(119,range(450,482)),(154,range(337,357))]:
    B=camera_basis(yaw,0);center=np.array([.114,.108,1.055])
    c=np.r_[center+B[2]*2.7,B.ravel(),2.7/.83,0,0]
    for f in frames:
        row=np.hstack([label(draw(mesh[f-1],f-1,c),f'{name}   /   F{f:03}')for mesh,name in [(X,'Collision D'),(Y,'C.2')]])
        if f in [15,208,349,460]:cv2.imwrite(str(images/f'Probe-{f}.jpg'),row)
        movie.put(row);movie.put(row)
movie.end()
