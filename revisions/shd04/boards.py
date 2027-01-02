"""Private review sheets. All variants use the same crop, scale and matte per row."""
from functools import lru_cache
from PIL import Image,ImageDraw
from diagnose import read,inputs,Path,sys
from review import text, LIGHT, MINT, SUB, GOLD, BG, COLS

FILES=['01-Front.png','02-Diagonal.png','03-Eyes.png','04-Hair.png','05-Light.png']
LABELS=['Referensi owner','A   /   SHD-02 C','B   /   Premium Anime','C   /   Hybrid Cinematic']


def review(root,src,out):
    out.mkdir(parents=True,exist_ok=True)
    cfg=read(root/'head.json')
    q=read(root/'measurements.json')

    @lru_cache(None)
    def frame(name,k):
        if not k:
            return Image.fromarray(inputs(src,cfg['shots'][name]['camera'])[1].copy())
        with Image.open(root/'ABC'[k-1]/(name+'.png')) as im:
            tile=Image.new('RGB',im.size,'#1E1D1D')
            tile.paste(im,(0,0),im.getchannel('A'))
        return tile

    def sheet(number,title,subtitle,rows,footer,width=640,stress=False):
        start=int(stress)
        step=width+18
        total=step*(4-start)+80
        height=240+sum(h+85 for _,_,_,h in rows)+70
        canvas=Image.new('RGB',(total,height),BG)
        draw=ImageDraw.Draw(canvas)
        text(canvas,48,45,'RIFFAT     /     GRATIA      +      SHD  03–04',23,MINT,True)
        text(canvas,total-354,45,'REVIEW PRIVAT      /      0'+str(number),22,SUB,True)
        text(canvas,45,105,title,49,LIGHT,True)
        text(canvas,48,162,subtitle,26,SUB)
        def column(k):
            return 48+(k-start)*step
        for j in range(start,4):
            x=column(j)
            text(canvas,x,224,LABELS[j],29,COLS[j],True)
            draw.rectangle((x,251,x+width-1,254),fill=COLS[j])
        y=267
        for name,caption,box,h in rows:
            text(canvas,48,y+31,caption,25,LIGHT,True)
            for j in range(start,4):
                im=frame(name,j)
                if box:
                    im=im.crop(box)
                assert abs(im.width/im.height-width/h)<.015,(name,im.size,width,h)
                canvas.paste(im.resize((width,h),Image.Resampling.LANCZOS),(column(j),y+62))
            y+=h+85
        text(canvas,48,height-36,footer,22,SUB)
        canvas.save(out/FILES[number-1])
        canvas.thumbnail((1080,1100))
        canvas.save(root/('check'+str(number)+'.png'))

    sheet(1,'Wajah depan','Perhatikan batas bayangan hidung ke pipi, kontur bibir dan warna kulit.',[
        ('face','01    Potret  ·  kamera terkalibrasi',None,600),
        ('face','02    Detail  ·  pipi, hidung dan bibir',(228,422,648,653),396)],
        'Cycles CPU    /    16 sampel    /    Standard sRGB    /    Cahaya dan transformasi referensi tidak diketahui.',720)
    sheet(2,'Dua sudut diagonal','Bidang pandang mengikuti landmark wajah pada masing-masing screenshot.',[
        ('left','01    Diagonal kiri',None,552),('right','02    Diagonal kanan',None,552)],
        'Periksa sisi jauh wajah, batas kelopak, bentuk bayangan dan respons poni. Perbedaan perspektif masih mungkin terjadi.',600)
    sheet(3,'Iris dan pantulan kornea','Bandingkan arah tatapan, pantulan sumber cahaya, batas iris dan kedalaman pupil.',[
        ('eyes','01    Kedua mata  ·  16 sampel',None,234),
        ('eyes','02    Mata kiri gambar  ·  di balik poni',(68,12,356,228),540),
        ('eyes','03    Mata kanan gambar  ·  sisi teduh',(364,12,652,228),540)],
        'Baris detail memperbesar crop yang sama. Resolusi sumber referensi lebih rendah. Posisi mata dan rig dipertahankan.',720)
    sheet(4,'Kilau rambut dan transparansi selektif','Periksa batas alis, serat di sisi kepala dan pemisahan lapisan rambut panjang.',[
        ('face','01    Poni dan alis',(125,218,725,498),252),
        ('right','02    Arah pantulan di pelipis',(68,60,428,320),390),
        ('length','03    Lapisan belakang dan kuncir',None,626)],
        'HAIR-05 B dan HAIR-06 C    /    Geometri dan arah serat dipertahankan. Tidak ada simulasi.',540)
    sheet(5,'Uji arah cahaya','Hanya arah matahari dan atribut arah shader yang berubah. Kamera, daya sumber serta exposure tetap.',[
        ('front','01    Depan',None,495),('side','02    Samping kanan gambar',None,495),
        ('rear','03    Belakang',None,495)],
        'Uji respons statis    /    8 sampel per gambar. Pantulan kecil dapat terpengaruh denoising.',540,True)


if __name__=='__main__':
    review(*map(Path,sys.argv[1:]))
