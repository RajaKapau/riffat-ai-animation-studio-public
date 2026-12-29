"""Lay out two registered frames with the attachment map outside the motion previews."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
def make(w):
    dest=w/'Review'
    canvas=Image.new('RGB',(1360,1740),'#111724')
    pen=ImageDraw.Draw(canvas)
    ink='#F1F4FF';muted='#BECADD';sea='#82E7D0';peach='#FFD19B';blue='#ADCBFF'
    def text(x,y,s,n=24,c=ink,bold=False,anchor='lt'):
        face='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
        pen.text((x,y),s,fill=c,font=ImageFont.truetype(face,n),anchor=anchor)
    text(58,50,'BENTHAM     /     R5.4B.2                                      STUDI GERAK     •     F095',24,sea,True)
    text(55,107,'Apa yang ikut bergerak?',62,ink,True)
    text(58,194,'Pita mengikuti bahu. Lipit mengikuti panggul. Rambut tetap memakai gerak E.',28,muted)
    for x,y,tag,shot in [(58,272,'A','all'),(697,272,'D','rear'),(697,891,'D','hem')]:
        im=Image.open(w/f'images/{tag}/{shot}/0095.jpg')
        if shot=='hem':im=im.crop((0,90,576,418)).resize((600,342))
        canvas.paste(im,(x,y))
    def point(n,x,y,dx,dy,col):
        X=x+dx;Y=y+dy
        pen.line((x,y,X,Y),fill='#111724',width=8)
        pen.line((x,y,X,Y),fill=col,width=4)
        pen.ellipse((x-6,y-6,x+6,y+6),fill=col,outline='#111724',width=2)
        pen.ellipse((X-21,Y-21,X+21,Y+21),fill=col,outline='#111724',width=2)
        text(X,Y,str(n),22,'#111724',True,'mm')
    point(1,956,573,-97,65,sea);point(1,1147,649,92,54,sea)
    point(2,1065,482,92,-108,peach)
    point(3,1019,987,167,-45,peach)
    point(4,798,1190,-62,-77,blue)
    point(5,503,528,87,60,blue)
    point(6,249,956,-99,-46,muted)
    text(58,1257,'A    /    ACUAN E',23,muted,True)
    text(697,1257,'D    /    PITA DAN LIPIT',23,muted,True)
    for i,(name,desc,col) in enumerate([
        ('Pita belakang','Dua jalur lentur, enam ruas per sisi.',sea),
        ('Tali bahu','Dua engsel pendek di setiap lengan.',peach),
        ('Simpul dan lipit','Pengait tetap, lipit bisa berayun.',peach),
        ('Keliman','Respons terbatas dan koreksi lapisan.',blue),
        ('Manset','Empat bagian per siku.',blue),
        ('Bilah kaki','Struktur keras, gerak asli dipertahankan.',muted)]):
        x=58+(i%2)*639;y=1334+(i//2)*124
        text(x,y,'0'+str(i+1)+'    '+name,31,col,True)
        text(x,y+46,desc,25,ink)
    canvas.save(dest/'Peta.png')
if __name__=='__main__':make(Path(sys.argv[1]))
