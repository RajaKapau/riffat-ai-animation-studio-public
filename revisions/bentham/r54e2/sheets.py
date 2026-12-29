"""Fixed-position review boards for the same cameras and light treatment in all four columns."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,numpy as np,json,cv2 as cv
y=Path(sys.argv[1]); dest=y/'review'
tags=['Base','V1','V2','V3']
titles=['Pearlescent','Refined Native','Premium Stylized Realism','Cinematic Luxury']
ivory='#FAF7F2';ink='#201C31';muted='#CBC0E8';accent='#F2CCA2'
def font(size,bold=False,serif=False):
    return ImageFont.truetype('DejaVu'+('Serif' if serif else 'Sans')+('-Bold' if bold else '')+'.ttf',size)
def source(k,f):
    return Image.open(y/('high' if f in [16,110,503] else 'low')/f'{k}-{f}-MG.png').convert('RGB')
def board(title,subtitle,rows,width,name):
    pad=28;gap=10;tw=4*width+2*pad+3*gap
    out=Image.new('RGB',(tw,175+sum(66+h for _,_,h,_ in rows)+pad),ink)
    dr=ImageDraw.Draw(out)
    dr.text((pad,18),'BENTHAM    /    BARS      +      R5.4E.2     •     G30    ×    MG-B',fill=accent,font=font(16,True))
    dr.text((pad,47),title,fill=ivory,font=font(40,serif=True))
    dr.text((tw-pad,58),subtitle,fill=muted,font=font(18),anchor='ra')
    for j,(k,t) in enumerate(zip(tags,titles)):
        x=pad+(gap+width)*j
        dr.line((x,110,x+width,110),fill='#554B71',width=2)
        dr.text((x,121),k.upper(),fill=accent,font=font(16,True))
        dr.text((x,145),t,fill=ivory,font=font(20,True))
    top=175
    for f,label,h,box in rows:
        dr.text((pad,top+22),f'F{f:03}     /     '+label,fill=muted,font=font(18,True))
        dr.text((tw-pad,top+22),'702 × 1248    •    24 spp' if f in [16,110,503] else '324 × 576    •    8 spp',fill=muted,font=font(16),anchor='ra')
        for j,k in enumerate(tags):
            im=source(k,f)
            if box:im=im.crop(box)
            out.paste(im.resize((width,h),Image.Resampling.LANCZOS),(pad+(gap+width)*j,top+54))
        top+=66+h
    out.save(dest/(name+'.png'))
    out.thumbnail((960,2600))
    out.save(y/(name+'.jpg'),quality=92)

subjects={16:'Potret pembuka',110:'Medium dan kostum',334:'Putaran dan rambut',351:'Pemulihan gerak',490:'Iris pada sudut miring',503:'Pantulan dan tepi rambut'}
board('Studi material dan cahaya','CYCLES CPU    /    L02    /    AgX High Contrast',
      [(f,t,576,None) for f,t in subjects.items()],324,'Contact')
board('Detail karakter','POTONGAN SAMA    /    OIDN    /    TANPA GENERASI DETAIL',[
    (16,'Wajah',372,(128,126,548,498)),(16,'Iris dan kelopak · 2×',164,(211,312,421,394)),
    (503,'Mata dalam gerakan · 2×',250,(380,346,590,471)),
    (16,'Lapisan rambut',224,(121,92,541,316)),
    (110,'Kain tenun, satin dan aksesori',350,(174,497,594,847)),
    (503,'Bahan jaket dan pinggiran logam',255,(60,432,480,687))],420,'Detail')
for f in [16,110,503]:
    board('Bentham   /   '+subjects[f], 'UKURAN ASLI    /    CYCLES CPU    /    AgX High Contrast',
          [(f,'Porcelain Lavender',1248,None)],702,f'F{f:03}')
# Measured hue changes are sanity checks in fixed windows, not perceptual rankings.
info={}
for k in tags:
    p={mode:json.loads((y/mode/f'{k}.json').read_text()) for mode in ['low','high']}
    for mode in ('low','high'):
        p[mode+'_mean_s']=float(np.mean(list(p[mode].values())))
    im=np.array(source(k,16))
    p['iris_saturation_016']=[float(cv.cvtColor(im[j:j+10,i:i+16],cv.COLOR_RGB2HSV)[:,:,1].mean()/255) for i,j in [(263,360),(370,350)]]
    p['face_rgb_016']=im[375:407,285:314].mean((0,1)).tolist()
    info[k]=p
(y/'benchmark.json').write_text(json.dumps(info,indent=2))
