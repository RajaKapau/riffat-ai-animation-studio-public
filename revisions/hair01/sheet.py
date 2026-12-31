"""Lay out the twelve unaltered RGBA Cycles frames at their native resolution."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont


def compose(folder, output):
    bg, ink, sub, accent = '#101c29','#edf3f7','#aac0d1','#83e2d4'
    image = Image.new('RGB',(1990,1540),bg)
    draw = ImageDraw.Draw(image)
    def label(x,y,s,size,color=ink,bold=False,anchor='lm'):
        f = ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf', size)
        draw.text((x,y),s,fill=color,font=f,anchor=anchor)
    label(52,54,'HAIR–01     /     STUDI GEOMETRI',22,accent,True)
    label(50,112,'Rambut berlapis',48,ink,True)
    label(1932,105,'Medium    /    Cycles CPU    /    24 sampel',24,sub,False,'rm')
    for i,title in enumerate(('Depan','Diagonal 45°','Samping','Belakang')):
        label(495+414*i,188,title,23,ink,True,'mm')
    for j,(name,title,note,counts) in enumerate([
        ('basic','Poligon','Satu lapisan','26 lock'),
        ('layered','Prosedural','Tiga lapisan','66 lock'),
        ('hybrid','Hybrid','Mesh dan kurva','66 lock\n384 serat')]):
        y = 221+415*j
        draw.line((52,y+41,238,y+41),fill='#406073',width=2)
        label(50,y+102,chr(65+j),58,accent,True)
        label(50,y+172,title,30,ink,True)
        label(50,y+216,note,21,sub)
        label(50,y+287,counts,22,ink)
        for i,degree in enumerate((0,45,90,180)):
            x = 295+i*414
            frame = Image.open(folder/f'{name}-{degree}.png').convert('RGBA')
            if frame.size!=(400,400):
                raise ValueError('unexpected frame size')
            draw.rounded_rectangle((x,y,x+399,y+399),radius=15,fill='#c9d6dd')
            image.paste(frame,(x,y),frame)
    label(50,1493,'Fixture sintetis     /     Geometri kepala, kamera, cahaya dan material identik',21,sub)
    label(1930,1493,'RIFFAT    •    01',20,accent,True,'rm')
    image.save(output)


if __name__=='__main__':
    compose(Path(sys.argv[1]),Path(sys.argv[2]))
