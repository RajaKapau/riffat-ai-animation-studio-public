"""Identical compositing. All images remain private."""
from pathlib import Path
import sys
import subprocess
import json
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from review04 import text,panel,crop,BG,INK,GOLD,CYAN,MUTED


NAMES=['A    HAIR-03 B','B    Silver Palace adaptasi','C    Hibrida']
CREDIT='Gratia  /  Silver Palace     •     MMD SheepyLord'
LABELS=dict(front='Depan',left='Diagonal 01',right='Diagonal 02',profileR='Profil',back='Belakang',
            fringe='Poni',brows='Alis dan mata',Temple='Pelipis',Plait='Kepangan',Sweep='Kuncir')


def sheet(w,h,n,title,note):
    im=Image.new('RGB',(w,h),BG)
    text(im,36,37,'RIFFAT    /    HAIR 06     +     GRATIA                              '+n+'    /    03',18,GOLD,True)
    text(im,36,89,title,38,INK,True)
    text(im,36,138,note,20,MUTED)
    text(im,36,h-35,CREDIT,18,GOLD)
    text(im,w-365,h-35,'SIKLUS REVIEW PRIVAT    /    CPU',17,MUTED)
    return im


def comparison(root,plan,refs):
    if refs:
        rows=plan['ref']
        names=['Referensi owner']+NAMES
        info=('01','Warna dan respons cahaya',
              'Kamera A–C dikunci per baris. Cahaya dan transformasi warna screenshot tidak diketahui.')
    else:
        rows=plan['macro']+[[n,None,None,w,h] for n,_,_,_,_,w,h,_ in plan['detail']]
        names=NAMES
        info=('02','Detail permukaan',
              'Baca pada ukuran asli. Periksa batas alis, tekstur sepanjang helai, serta pemisahan lapisan.')
    W=max(r[-2] for r in rows)
    im=sheet(60+(W+12)*len(names),290+sum(r[-1]+56 for r in rows),*info)
    for j,label in enumerate(names):
        text(im,36+j*(W+12),196,label,22,CYAN,True)
    y=215
    for name,i,rect,w,h in rows:
        text(im,36,y+25,LABELS[name],18,GOLD,True)
        y+=47
        panels=[panel(root/key/(name+'.png')) for key in 'ABC']
        if refs:
            panels.insert(0,crop(Image.open(root/f'ref{i}.png').convert('RGB'),rect,w,h))
        for j,tile in enumerate(panels):
            assert tile.size==(w,h)
            im.paste(tile,(36+j*(W+12)+(W-w)//2,y))
        y+=h+9
    im.save(root/('01-Reference.png' if refs else '02-Macro.png'))


def features(root):
    rows=[('01    Koreksi warna','A','color','Material A dengan koreksi warna'),
          ('02    Respons cahaya','color','B','B dengan dua pantulan dan fill berwarna'),
          ('03    Alis di balik poni','window','layer','Pigmen terproyeksi'),
          ('04    Detail serat','B','fiber','B dengan detail serat'),
          ('05    Gabungan','B','C','C dengan kedua teknik alis dan serat')]
    im=sheet(1216,306+len(rows)*241,'03','Kontribusi tiap fitur',
             'Crop yang sama pada 8 sampel. Pada baris 03 kedua teknik diuji terpisah di atas B.')
    for j,label in enumerate(['Pengujian','Kontrol','Perubahan']):
        text(im,36+390*j,201,label,21,CYAN,True)
    for i,(label,a,b,note) in enumerate(rows):
        y=244+i*241
        text(im,36,y+70,label,21,GOLD,True)
        text(im,36,y+111,['Warna awal vs regional','Dye sama, BSDF berbeda',
                         'Transparansi vs pigmen','Tanpa efek alis','B vs C'][i],18,MUTED)
        for j,key in enumerate((a,b)):
            x=426+390*j
            im.paste(panel(root/key/'test.png'),(x,y))
            text(im,x,y+203,note if j else {'window':'Transparansi lokal','color':'A dengan koreksi warna'}.get(a,a),16)
    im.save(root/'03-Features.png')


def movie(root,plan):
    p=plan['sweep']
    w,h=p['w'],p['h']
    W,H=2*w+44,h+110
    dest=root/'04-Light.mp4'
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W}x{H}','-r','8','-i','-','-c:v','libx264','-crf','14','-threads','2',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        n=p['n']
        for i in [*range(n),*range(n-2,0,-1)]:
            im=Image.new('RGB',(W,H),BG)
            text(im,16,24,'HAIR 06     /     CAHAYA DAN KAMERA',15,GOLD,True)
            for j,key in enumerate('AC'):
                x=16+(w+12)*j
                text(im,x,58,NAMES[j*2],18,CYAN,True)
                im.paste(panel(root/key/f'move{i:02}.png'),(x,78))
            text(im,16,H-17,CREDIT,12,MUTED)
            text(im,W-152,H-17,'Cycles CPU    /    %02d'%i,13,MUTED)
            proc.stdin.write(im.tobytes())
    if proc.returncode:
        raise RuntimeError('video encode failed')


if __name__=='__main__':
    root=Path(sys.argv[1])
    plan=json.loads((root/'plan.json').read_text())
    comparison(root,plan,True)
    comparison(root,plan,False)
    features(root)
    movie(root,plan)
