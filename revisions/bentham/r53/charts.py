"""Draw private QC evidence from actual evaluated edge lengths and BVH pair records."""
import sys,csv
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from movies import out,primary,ink,fg,line,light,colors,font
here=Path(__file__).resolve().parent
evidence=Path(sys.argv[1]) if len(sys.argv)>1 else here/'evidence'
rows=list(csv.DictReader((evidence/'frame_qc.csv').open()))
data={key:[r for r in rows if r['version']==key] for key in 'AD'}
def values(tag,name):
    return np.array([float(row[name]) for row in data[tag]])
def bar(img,x,y,w,h,col):
    ImageDraw.Draw(img).rounded_rectangle((x,y,x+w,y+h),radius=min(8,h/2),fill=col)
def tone(tag):return '#b5a1fe' if tag=='A' else primary
def plot(img,tag,trace,y,h,maximum):
    draw=ImageDraw.Draw(img)
    pts=[(80+i*750/(len(trace)-1),y+h-h*v/maximum) for i,v in enumerate(trace)]
    draw.line(pts,fill=tone(tag),width=2)
def sheet():
    img=Image.new('RGB',(900,1520),ink)
    line(img,37,49,'BENTHAM    /    R5.3      +      ANALISIS BVH',21,primary)
    line(img,37,109,'Di mana permukaan bertemu?',40)
    line(img,37,167,'Jumlah pasangan segitiga yang berpotongan tiap frame',24,light)
    for k,(name,title) in enumerate([('panel_skin','Panel dan kulit'),('panel_arm','Panel dan lengan'),('skirt_leg','Rok dan kaki'),('bodice_trim','Panel atas dan tepi'),('hair_face','Rambut dan wajah'),('ribbon_upper','Pita dan tubuh atas')]):
        y=213+192*k
        bar(img,25,y,850,175,'#201f33')
        line(img,49,y+32,title,26)
        scale=max(values(j,name).max() for j in 'AD') or 1
        line(img,834,y+32,'Skala  0–%d'%scale,17,light,'rm')
        for idx,j in enumerate('AD'):
            pos=y+66+idx*54
            line(img,52,pos+10,j,22,tone(j))
            trace=values(j,name);line(img,830,pos-7,'Total   %s'%f'{int(sum(trace)):,}'.replace(',','.'),16,tone(j),'rm')
            ImageDraw.Draw(img).line((80,pos+29,831,pos+29),fill='#4a4568')
            plot(img,j,trace,pos,28,scale)
    for i in [1,94,210,321,453,575]:
        line(img,80+(i-1)*750/574,1388,'F%03d'%i,17,light,'mm')
    line(img,37,1441,'Kontak di jahitan dan akar rambut bisa menetap.',23)
    line(img,37,1481,'Grafik ini tidak mengukur kedalaman penetrasi.',21,light)
    img.save(out/'Contacts.png')
def strain():
    d=np.load('raw/data.npz')
    t=d['tri'];m=d['slots'];v=d['base'];e=np.load('fit-edges.npy')
    show=np.isin(e[:,0],np.unique(t[m==7]))
    pos=v[e]
    show&=(np.abs(pos[:,:,0])<.121).all(1)&(pos[:,:,2]>1.216).all(1)&(pos[:,:,2]<1.45).all(1)
    points=np.stack([(-pos[:,:,0]+.125)*1560+15,(1.457-pos[:,:,2])*1560+248],axis=2).astype(int)
    img=Image.new('RGB',(900,1260),ink)
    line(img,38,44,'BENTHAM    /    R5.3      +      F094',22,primary)
    line(img,38,101,'Perubahan panjang tepi',40)
    line(img,38,156,'Ukuran 7 terhadap 5 pada pose yang sama',25,light)
    palette=['#3a4267','#637bc6','#60dec9','#ffb575','#ff6887']
    for j,key in enumerate('AD'):
        ratio=np.abs(np.load(key+'/strain.npy',mmap_mode='r')[93])
        line(img,35+438*j,215,key+'    '+('R5.2 asli' if j==0 else 'Adaptif'),25,tone(key))
        anchor=points[np.flatnonzero((e==[18007,18008]).all(1))[0]].mean(0)
        painter=ImageDraw.Draw(img)
        for i in ratio.argsort():
            if not show[i]:continue
            x1,y1,x2,y2=points[i].ravel()
            color=palette[int(np.searchsorted([.05,.10,.20,.30],ratio[i]))]
            painter.line((x1+438*j,y1,x2+438*j,y2),fill=color,width=2)
        x,y=anchor;x+=438*j
        painter.ellipse((x-16,y-16,x+16,y+16),outline='white',width=3)
        line(img,38+438*j,659,'Tepi 18007–18008',20,light)
        line(img,38+438*j,709,('%.2f%%'%(values(key,'critical')[93]*100)).replace('.',','),40,tone(key))
    for j,label in enumerate(['< 5%','5–10%','10–20%','20–30%','≥ 30%']):
        bar(img,38+j*170,786,23,23,palette[j])
        line(img,70+j*170,798,label,19)
    line(img,38,873,'Puncak 12.168 tepi sepanjang tarian',28)
    for val in (0,20,40):
        y=1120-val*4.6
        ImageDraw.Draw(img).line((80,y,830,y),fill='#494964')
        line(img,75,y,str(val)+'%',16,light,'rm')
    for key in 'AD':plot(img,key,100*values(key,'abs_strain'),936,184,40)
    for i in [1,94,210,321,453,575]:
        line(img,80+(i-1)*750/574,1149,'F%03d'%i,16,light,'mm')
    line(img,38,1200,'Peta memakai koordinat panel saat diam.',20,light)
    line(img,38,1232,'Nilai absolut mencakup pemanjangan dan pemendekan.',20,light)
    img.save(out/'Strain.png')
if __name__=='__main__':sheet();strain()

def still():
    c=Image.new('RGB',(1554,1508),ink)
    for j,tag in enumerate('AD'):
        x=14+j*770
        c.paste(Image.open('soft/detail/'+tag+'/F094.png').convert('RGB'),(x,80))
        line(c,x+18,43,tag+'  /  '+('R5.2 asli' if j==0 else 'R5.3 adaptif'),33,tone(tag))
        line(c,x+18,1467,'F094    •    Tepi 18007–18008    %.2f%%'%(values(tag,'critical')[93]*100),27,tone(tag))
    c.save(out/'F094.jpg',quality=97,subsampling=0)
if __name__=='__main__':still()
