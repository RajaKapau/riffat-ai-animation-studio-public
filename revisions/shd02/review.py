"""Assemble private review boards from the original crops and common Cycles plates."""
from pathlib import Path
import sys
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
import numpy as np
from quality import inputs
from recover import read

BG='#10151E'
LIGHT='#F7F3E9'
SUB='#B0BCCA'
MINT='#78E2CC'
GOLD='#F1C784'
COLS=[GOLD,SUB,'#91BEFF',MINT]
LABELS=['Owner   /   Referensi','A   /   Baseline','B   /   Koreksi linear','C   /   Warna regional']
PALETTE=['#F9BBC0','#CEF359','#D68567','#F2AE39','#CC9CF6','#73BDEC','#6782DF','#B2DAD6','#9A7355','#FCDA8C']
NAMES=['Wajah','Mata','Kulit tubuh','Rumbai','Sutra','Logam','Aksesori','Mahkota','Rambut panjang','Poni']
FILES=['01-Full.png','02-Face.png','03-Materials.png','04-Color.png']


def text(im,x,y,caption,size=26,col=LIGHT,bold=False):
    weight='Bold' if bold else 'Regular'
    font=ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+weight+'.ttf',size)
    ImageDraw.Draw(im).text((x,y),caption,font=font,fill=col,anchor='lm')


def board(n,title,h,note,w=2656):
    im=Image.new('RGB',(w,h),BG)
    text(im,48,43,'RIFFAT    /    GRATIA      •      SHD  01–02',23,MINT,True)
    text(im,w-336,43,f'REVIEW PRIVAT     /     0{n}',22,SUB,True)
    text(im,46,107,title,49,LIGHT,True)
    text(im,48,h-44,note,24,SUB)
    if n!=4:
        for j,name in enumerate(LABELS):
            x=48+644*j
            text(im,x,193,name,30,COLS[j],True)
            ImageDraw.Draw(im).rectangle((x,223,x+627,226),fill=COLS[j])
    return im


def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    shots=read(root/'shots.json')
    REGIONS=read(root/'profile.json')['regions']
    q=read(root/'measurements.json')
    @lru_cache(maxsize=28)
    def picture(name,k):
        if k=='R':
            return Image.fromarray(inputs(root,shots[name])[1])
        with Image.open(root/k/(name+'.png')) as f:
            src=f.convert('RGBA')
        return Image.alpha_composite(Image.new('RGBA',src.size,'#202124'),src).convert('RGB')

    def row(im,name,y,h,rect=None):
        for j,k in enumerate('RABC'):
            img=picture(name,k)
            if rect:
                img=img.crop(rect)
            im.paste(ImageOps.fit(img,(628,h),Image.Resampling.LANCZOS),(48+644*j,y))

    def save(im,j):
        im.save(out/FILES[j])
        im.thumbnail((1180,890))
        im.save(root/f'check{j}.png')

    im=board(1,'Siluet dan warna karakter',2680,
        'Referensi hanya mencakup tubuh atas. Bagian bawah dinilai antarkandidat.     /     Gratia · Silver Palace     /     MMD · SheepyLord')
    for j,k in enumerate('ABC',1):
        im.paste(picture('full',k).resize((628,1020),Image.Resampling.LANCZOS),(48+644*j,246))
    for y,i,x0,width,txt in [(246,13,445,1030,'Depan'),(764,5,380,1160,'Belakang')]:
        src=Image.open(root/f'ref{i}.png').convert('RGB').crop((x0,0,x0+width,972))
        cell=Image.new('RGB',(628,502),'#191F28')
        tile=ImageOps.contain(src,cell.size,Image.Resampling.LANCZOS)
        cell.paste(tile,((628-tile.width)//2,0))
        im.paste(cell,(48,y))
        text(im,61,y+474,txt,19,GOLD,True)
    text(im,48,1321,'Bidang pandang yang sama    /    Kamera depan',27,LIGHT,True)
    row(im,'front',1360,550)
    text(im,48,1958,'Tampak belakang    /    Kuncir dan lapisan bahu',27,LIGHT,True)
    row(im,'back',1994,571)
    save(im,0)

    im=board(2,'Wajah, mata dan transparansi poni',2070,
        'Baris atas memakai kamera depan. Dua sudut berikutnya memeriksa warna, keterbacaan mata dan respons bayangan.')
    row(im,'face',246,523)
    row(im,'face',785,194,(143,356,721,535))
    row(im,'left',995,484,(144,103,496,374))
    row(im,'right',1495,484,(144,103,496,374))
    save(im,1)

    im=board(3,'Kulit, kain, logam dan aksesori',2140,
        'Baris terakhir memakai sumber putih lebih lebar dan fill abu-abu pada A/B/C. Referensi owner tetap memakai pencahayaan aslinya.')
    for y,title,rect in [(269,'01    Bahu, lengan dan rumbai',(68,470,395,707)),
                          (795,'02    Sutra, bordir dan ornamen',(277,571,684,839)),
                          (1270,'03    Mahkota dan pantulan logam',(264,68,696,316))]:
        text(im,48,y,title,25,SUB,True)
        row(im,'front',y+32,round(628*(rect[3]-rect[1])/(rect[2]-rect[0])),rect)
    text(im,48,1710,'04    Uji cahaya netral pada A/B/C',25,SUB,True)
    row(im,'neutral',1744,302,(22,296,938,736))
    save(im,2)

    im=board(4,'Peta material dan selisih warna',1650,
        'ΔE76 dari median Lab per wilayah. Nilai lebih rendah berarti lebih dekat pada sampel ini. Pencahayaan referensi tidak diketahui.',2400)
    text(im,48,193,'Proyeksi depan    /    ID permukaan',28,GOLD,True)
    ids,_=inputs(root,shots['front'])
    image=np.array(picture('front','C'))*.35
    for slots,hue in zip(REGIONS.values(),PALETTE):
        mask=np.isin(ids,slots)
        rgb=np.array(list(bytes.fromhex(hue[1:])))
        image[mask]=image[mask]*.52+rgb*.80
    im.paste(Image.fromarray(image.clip(0,255).astype('uint8')),(48,246))
    text(im,48,1122,'Warna gelap menandai bagian di luar sepuluh wilayah ukur.',22,SUB)
    text(im,1070,194,'Median depan',27,LIGHT,True)
    for i,txt in enumerate(['Ref','A','B','C','ΔE  A','ΔE  B','ΔE  C']):
        text(im,1412+i*130,194,txt,25,COLS[i if i<4 else i-3],True)
    for j,(key,m) in enumerate(q['views']['front']['regions'].items()):
        idx=list(REGIONS).index(key)
        y=287+j*84
        ImageDraw.Draw(im).ellipse((1070,y-12,1094,y+12),fill=PALETTE[idx])
        text(im,1114,y,NAMES[idx],24)
        for i,k in enumerate(['Ref','A','B','C']):
            rgb=tuple(round(n) for n in m[k]['rgb'])
            ImageDraw.Draw(im).rounded_rectangle((1412+i*130,y-28,1526+i*130,y+28),6,fill=rgb)
            if i:
                text(im,1412+(i+3)*130,y,f"{m[k]['dE76']:.2f}",26,COLS[i],True)
    text(im,48,1213,'Rerata wilayah per sudut',29,LIGHT,True)
    for j,(key,caption) in enumerate([('front','Depan'),('left','Diagonal kiri'),('right','Diagonal kanan'),('back','Belakang'),('mean','Rerata 4 sudut')]):
        x=48+j*468
        text(im,x,1285,caption,25,SUB,True)
        values=q['mean'] if key=='mean' else q['views'][key]['mean_dE76']
        for i,k in enumerate('ABC',1):
            y=1304+i*62
            text(im,x,y,k,25,COLS[i],True)
            ImageDraw.Draw(im).rectangle((x+48,y-9,x+48+values[k]*21,y+9),fill=COLS[i])
            text(im,x+334,y,f'{values[k]:.2f}',26)
    save(im,3)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
