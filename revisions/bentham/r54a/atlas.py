"""Build the private portrait study pages from decoded MP4 frames and Blender test renders."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from concepts import themes,plate
from relative import tip
ink='#17162A';paper='#FCF9F4';grey='#CBC8DE';aqua='#90E3D7';rose='#FFAAAB';gold='#FFDA93'
root=Path(__file__).resolve().parent
X=np.load('x.npy','r')
out=Path('Review')
out.mkdir(exist_ok=True)
framesdir=Path(sys.argv[1])
def put(x,y,s,size=29,c=paper,b=False,maxw=None):
    width=maxw or 1042-x
    while True:
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',size)
        if dr.textlength(s,font=font)<=width:break
        size-=1
    assert size>=19,(s,size)
    dr.text((x,y),s,fill=c,font=font)
def page(no,tag,title,note):
    global im,dr
    im=Image.new('RGB',(1080,1720),ink)
    dr=ImageDraw.Draw(im)
    put(40,31,'RIFFAT    /    BENTHAM      +      5.4A',24,aqua,True)
    put(759,31,tag,23,grey,True)
    put(38,81,title,60,paper,True)
    put(40,169,note,29,grey)
    dr.line((40,1630,1040,1630),fill='#565272',width=2)
    put(40,1654,'STUDI PRIVAT     /     BARS',23,grey,True)
    put(927,1654,f'{no:02}    /    12',23,aqua,True)
def save(n):im.save(out/f'{n:02}.jpg',quality=94,subsampling=0)
def raw(f):return Image.fromarray(X[f-1,:,:,::-1])
def paste(img,x,y,w,h):im.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
def note(y,t,s,c=aqua):
    put(40,y,t,33,c,True);put(41,y+48,s,29,grey)
def mark(x,y,r=25,c=rose):
    for col,w in [(ink,8),(c,5)]:dr.ellipse((x-r,y-r,x+r,y+r),outline=col,width=w)
def info(x,y,f,sz=23,cap=300):
    put(x,y,f'F{f:03}    {(f-1)/30:05.2f} dtk',sz,grey,True,cap)
def compare():
    page(1,'DIAGNOSIS','Apa yang membuatnya hidup?','Rambut meneruskan gerak saat wajah kembali ke posisi awal.')
    for i,f in enumerate((95,127)):
        x=40+510*i
        paste(raw(f).crop((142,63,518,439)),x,242,490,490)
        a,b=tip[f];mark(x+round((a-142)*490/376),242+round((b-63)*490/376),30,aqua)
        info(x,745,f,27)
    note(811,'+68 px ke kanan   /   +16 px ke bawah','Ujung depan relatif ke wajah pada video 720 × 720. Lihat lingkaran.')
    for i,f in enumerate([63,71,79]):
        x=40+i*340
        paste(Image.open(framesdir/f'{f:04}.png').crop((0,0,360,450)),x,960,320,400)
        put(x,1376,['F063   Keluar','F071   Sembunyikan','F079   Masuk'][i],25,rose if i==1 else aqua,True)
    note(1460,'Bentham   /   kamera A eksperimental','Ganti bagian putaran dengan dua pose bergerak dan satu sapuan.',rose)
    save(1)
def timeline():
    page(2,'REFERENSI','Satu gerak, dua skala','MP4 asli   /   573 frame   /   30 fps   /   19,10 detik gambar')
    for i,fs in enumerate([[1,29,68],[88,107,127],[210,261,320],[346,372,438],[460,522,573]]):
        y=227+273*i
        for j,f in enumerate(fs):
            x=40+249*j
            paste(raw(f),x,y,232,232)
            info(x,y+233,f,20)
        for j,s in enumerate([['Potret','Miring, kedip,','tangan tetap.'],['Medium','Jaket melebar,','rambut menyusul.'],['Potret','Diagonal berbalik.','Isyarat dekat pipi.'],['Medium','Telapak kembali','ke pelipis.'],['Potret','Ritme mereda.','Akhir tetap hidup.']][i]):
            put(801,y+41+j*43,s,28,aqua if not j else grey,j==0)
    save(2)
def wipe(n,f):
    page(n,f'TRANSISI   0{1 if n==3 else 3}','Pose baru naik dari bawah','Sembilan frame berurutan. Penanda merah muda mengikuti batas.')
    for j in range(9):
        x=40+338*(j%3);y=234+371*(j//3)
        paste(raw(f+j),x,y,322,322)
        info(x,y+325,f+j,24)
        if j==1:mark(x+64,y+310,18,aqua)
        if 2<=j<=7:
            v=y+int([712,680,622,530,391,215][j-2]*322/720)
            dr.line((x,v,x+34,v),rose,7);dr.line((x+288,v,x+322,v),rose,7)
    note(1360,'01   /   Telapak mendahului garis','Sarung tangan muncul ketika potret lama masih mendominasi.')
    note(1491,'02   /   Bidang mempercepat','Garis bergerak dari 99% ke 30% tinggi layar dalam lima sela frame.',rose)
    save(n)
def slide(n,f):
    page(n,f'TRANSISI   0{2 if n==4 else 4}','Potong, lalu geser ke kanan','Lihat pergantian pose pada dua frame pertama di baris atas.')
    for j in range(15):
        x=52+328*(j%3);y=227+266*(j//3)
        paste(raw(f+j),x,y,233,233)
        info(x,y+234,f+j,20)
        if 1<=j<=12:
            edge=[306,310,330,362,404,450,504,560,606,616,624,632][j-1]
            if n==6:edge=[304,310,328,362,402,450,504,562,606,616,624,632][j-1]
            u=x+round(edge*233/720)
            dr.polygon([(u-9,y+14),(u+9,y+14),(u,y+29)],'#C94068')
    put(50,1576,'Segitiga menandai batas kanan piksel gelap di pita kepala.',28,aqua,True)
    save(n)
def motion():
    page(7,'GERAK LOKAL','Helai depan melewati kerah','Titik merah muda menandai ujung. Perhatikan acuan merah di leher.')
    fs=[95,107,113,119,127,137,143,152,161]
    for i,f in enumerate(fs):
        x=40+338*(i%3);y=230+322*(i//3)
        paste(raw(f).crop((204,142,476,380)),x,y,320,280)
        a,b=tip[f];mark(x+round((a-204)*320/272),y+round((b-142)*280/238),17)
        info(x,y+281,f)
    put(40,1210,'Perpindahan horizontal relatif terhadap wajah',32,aqua,True)
    rows=json.loads((root/'evidence/relative.json').read_text())['observations']['face']
    points=[(65+(f-95)*14,1460-dx*1.72) for f,_,_,_,_,dx,dy in rows]
    dr.line((64,1460,1004,1460),'#736B89',3)
    dr.line(points,fill=rose,width=6)
    for i in (0,11,15,-1):
        x,y=points[i]
        dr.ellipse((x-8,y-8,x+8,y+8),fill=gold)
        put(min(935,int(x)-18),int(y)-45,str(round(rows[i][5]))+' px',23,paper,True)
        put(min(947,int(x)-24),1478,'F%03d'%rows[i][0],22,grey)
    put(40,1550,'Sampel 2D. Puncak F137 masih bergeser setelah tangan berganti arah.',27,grey)
    save(7)
def detail():
    page(8,'GERAK LOKAL','Cari acuan yang dekat','Pisahkan gerak kepala, panggul dan ornamen sebelum membandingkan.')
    for i,(a,b,box,title,desc,pts) in enumerate([
       (10,20,(303,145,619,342),'Poni dan tatapan','Tepi poni bergeser dekat mata. Kepala juga berubah sudut.',None),
       (95,110,(190,356,490,543),'Cincin tali dan sabuk','Relatif ke sabuk, ujung cincin bergeser sekitar 22 px ke kanan.',[(291,510),(298,493)]),
       (95,107,(233,222,450,357),'Liontin dan kerah','Sisa perpindahan sekitar 6 px ke kanan. Ketelitian lebih rendah.',[(336,336),(337,330)])]):
        y=230+457*i
        for j,f in enumerate((a,b)):
            x=40+510*j
            paste(raw(f).crop(box),x,y,490,305)
            if pts:
                xx,yy=pts[j]
                mark(x+int((xx-box[0])*490/(box[2]-box[0])),y+int((yy-box[1])*305/(box[3]-box[1])),26)
            put(x,y+315,f'F{f:03}',23,gold,True)
        put(40,y+352,title,31,aqua,True);put(40,y+397,desc,28,grey)
    save(8)
def design(k):
    name,style,pal=themes[k]
    page(9+k,'KONSEP   0'+str(k+1),name+'   /   '+style,'Studi Bentham di Cycles   •   dua pose tetap   •   belum disetujui')
    for i in range(2):
        x=40+510*i
        paste(Image.open(f'soft/tests/{k}-{i}.png'),x,230,486,864)
        put(x,1106,['F037    Potret','F100    Gestur'][i],25,grey,True)
    for j,c in enumerate(pal):
        x=40+251*j
        dr.rounded_rectangle((x,1171,x+234,1232),radius=10,fill=c)
        put(x,1244,c,24,grey,True)
    t,u,v,w=[
    ('Kandidat utama','Biarkan putih hangat memisahkan poni dari latar lavender.','Saat berganti pose','Balik diagonal pada pergantian skala. Jaga wajah tetap bersih.'),
    ('Aksen ritmis','Busur dan bintang menggemakan gerak telapak serta pita.','Risiko','Jauhkan bintang dari jari. Batasi pola titik pada satu sudut.'),
    ('Siluet panggung','Lengkung emas membingkai rambut terang dan detail perak.','Risiko','Sarung gelap menyatu dengan ungu. Uji bidang lebih terang.')][k]
    note(1315,t,u);note(1460,v,w,rose)
    save(9+k)
def final():
    page(12,'KEPUTUSAN','Urutan pengujian','Ambil keputusan visual di ukuran ponsel dan kecepatan asli.')
    for i,(l,t,s) in enumerate([
        ('B','Rambut dan pakaian','Saat kepala berhenti, ujung mengikuti tanpa menutupi mata.'),
        ('C','Sambungan antarpose','Dua pose bergerak. Tidak ada putaran penuh atau frame beku.'),
        ('D','Bahasa grafis','Tonjolkan wajah dan tangan. Uji satu aksen setiap frasa.'),
        ('E','Detail dan integrasi','Nilai kilau, tekstur dan ritme bersama di bawah lampu L02.')]):
        y=245+i*189
        dr.rounded_rectangle((40,y,133,y+93),radius=18,fill=aqua if i%2==0 else rose)
        put(64,y+10,l,56,ink,True);put(164,y+6,t,38,paper,True)
        put(164,y+67,s,28,grey)
    for i,k in enumerate(range(3)):paste(Image.open(f'soft/tests/{k}-0.png'),40+338*i,984,316,562)
    put(40,1567,'R5.4 E tetap eksperimen. R5.3 D tetap acuan fisika.',30,aqua,True)
    save(12)
compare();timeline();wipe(3,73);slide(4,196);wipe(5,326);slide(6,449)
motion();detail()
for k in range(3):design(k)
final()
# Keep printed page numbers sequential in the downloadable PDF.
pages=[Image.open(out/f'{i:02}.jpg').convert('RGB') for i in range(1,13)]
pages[0].save(out/'R54A-Visual.pdf',save_all=True,append_images=pages[1:],resolution=144,quality=92,title='Bentham • R5.4A')
