"""Private diagnostic replay of selected reference ranges. No synthesis or production edits."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import subprocess as sp
import numpy as np
x=np.load('x.npy','r')
font=lambda sz:ImageFont.truetype("DejaVuSans-Bold.ttf",sz)
ink='#17162A';white='#faf7fc';blue='#90E3D7';pink='#FFAFB1'
plan=[
 (70,89,5,'Tangan lebih dulu','Lihat sudut kiri bawah.','Garis putih menyusul tangan.'),
 (193,212,5,'Ganti pose, lalu geser','Di F197 pose lama sudah hilang.','Potret bergerak dari kiri ke kanan.'),
 (95,160,3,'Ujung rambut depan','Amati helai di kiri layar.','Ia melintas di depan liontin merah.'),
 (323,342,5,'Sapuan kedua','Arah garis kembali ke atas.','Pose baru menutup pose pertama.'),
 (446,465,5,'Geser kedua','Potret masuk di F450.','Gerak mereda mendekati F460.')]
p=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','540x960','-r','30','-i','-','-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','faststart','Review/R54A-Replay.mp4'],stdin=sp.PIPE)
for i,(a,b,delay,title,t1,t2) in enumerate(plan):
    for f in range(a,b+1):
        im=Image.new('RGB',(540,960),ink)
        d=ImageDraw.Draw(im)
        def txt(x,y,s,size,c):
            ft=font(size)
            assert d.textlength(s,font=ft)<540-x
            d.text((x,y),s,font=ft,fill=c)
        txt(21,23,'RIFFAT   /   REFERENSI     +     R5.4A',19,blue)
        txt(21,68,title,32,white)
        txt(22,128,f'0{i+1}     F{f:03}    {(f-1)/30:.2f} dtk     1/{delay}×',20,pink)
        im.paste(Image.fromarray(x[f-1,:,:,::-1]).resize((540,540)),(0,180))
        d.rectangle((0,721,540*(f-a+1)/(b-a+1),728),blue)
        txt(20,770,t1,23,white);txt(20,810,t2,23,white)
        txt(20,907,'DIAGNOSTIK    /    TANPA AUDIO',17,blue)
        for _ in range(delay):p.stdin.write(im.tobytes())
p.stdin.close()
assert p.wait()==0
