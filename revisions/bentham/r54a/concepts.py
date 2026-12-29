"""Analytical 9:16 swatches, generated from geometric primitives. No production scene changes."""
from PIL import Image,ImageDraw
from pathlib import Path
import math
themes=[
 ("Porcelain","Minimal",["#FAF8F4","#CBCBE9","#7775AA","#42395F"]),
 ("Tempo","Anime pop",["#FFF2E0","#FFB3AC","#B64068","#593359"]),
 ("Nocturne","Premium",["#211C38","#524875","#BAA4D2","#FFD693"])]
def plate(k,reverse=False):
    bg,base,deep,ink=themes[k][2]
    im=Image.new('RGB',(1080,1920),bg)
    d=ImageDraw.Draw(im)
    def glint(x,y,s,col):
        pts=[]
        for i in range(8):
            a=i*math.pi/4
            r=s if not i%2 else s*.25
            pts.append((x+r*math.cos(a)*.78,y+r*math.sin(a)*1.3))
        d.polygon(pts,col)
    if k==0:
        # One broad tilted opening, with thin registration lines outside the performance area.
        d.polygon([(0,0),(1080,0),(1080,342),(0,88)],base)
        d.polygon([(0,1500),(1080,1754),(1080,1920),(0,1920)],base)
        for a in (52,1560):d.line([(0,a),(1080,a+254)],deep,4)
        for a in (0,1,2):d.ellipse((887+40*a,94,904+40*a,111),ink if a==0 else deep)
        glint(100,1740,29,ink)
    if k==1:
        d.ellipse((-1420,-450,615,2350),base)
        d.ellipse((136,1180,1806,2730),deep)
        for a in (0,18,36):
            d.arc((56-a,1110-a,1836+a,2700+a),179,350,ink,4)
        for x in range(10,290,27):
            for y in range(10,550,27):
                if x+y<360:d.ellipse((x,y,x+7,y+7),deep)
        glint(900,164,72,deep)
        glint(991,248,24,ink)
        glint(90,1458,40,bg)
    if k==2:
        d.rounded_rectangle((85,134,995,2240),455,base)
        for off in [14,41]:
            d.rounded_rectangle((85-off,134-off,995+off,2240),455+off,outline=ink,width=3)
        d.arc((-440,1120,1700,2890),185,358,deep,6)
        d.arc((-413,1150,1673,2860),185,358,deep,2)
        for x,y,s in [(893,262,42),(938,196,12),(174,326,21),(540,104,23)]:glint(x,y,s,ink)
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if reverse else im
if __name__=='__main__':
    Path('plates').mkdir(exist_ok=True)
    for k in range(3):
        for n in range(2):plate(k,bool(n)).save(f'plates/{k}-{n}.png')
