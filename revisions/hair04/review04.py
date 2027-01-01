"""Identical layout/compositing for every candidate. CPU stills and turntable."""
from PIL import Image, ImageDraw, ImageFont
import colorsys
import cv2
import numpy as np
import subprocess
from analysis04 import load

BG='#10161E'
INK='#F5F2EA'
GOLD='#F3C581'
CYAN='#81E3DA'
MUTED='#AABACD'
NAMES=['A   Baseline','B   Placement','C   Volume','D   Integrated']


def text(im,x,y,s,size,color=INK,bold=False):
    weight='Bold' if bold else 'Regular'
    try:
        font=ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+weight+'.ttf',size)
    except OSError:
        font=ImageFont.load_default(size)
    ImageDraw.Draw(im).text((x,y),s,fill=color,font=font,anchor='lm')


def canvas(w,h,number,title,note):
    im=Image.new('RGB',(w,h),BG)
    text(im,40,36,'RIFFAT    /    HAIR 04      •      '+number+'     /     PRIVATE REVIEW',21,GOLD,True)
    text(im,40,95,title,43,INK,True)
    text(im,40,h-38,note,21,MUTED)
    return im


def panel(path):
    src=Image.open(path).convert('RGBA')
    base=Image.new('RGB',src.size,'#242424')
    base.paste(src,mask=src.getchannel('A'))
    return base


def crop(im,rect,w,h):
    x,y,d=rect
    v=d*h/w
    return im.transform((w,h),Image.Transform.EXTENT,(x-d/2,y-v/2,x+d/2,y+v/2),
                        Image.Resampling.BICUBIC)


def sheet(out,refs,dest,cfg,full):
    rows=[r for r in cfg['views_render'] if (r[0] in ('front','left','right','eyes','detail'))!=full]
    if not rows:
        return
    labels={'front':'Front','detail':'Face-framing tips','eyes':'Bangs & eyes','left':'Left 3/4','right':'Right 3/4',
            'full':'Front','profileL':'Left profile','profileR':'Right profile','back':'Rear','top':'Top'}
    columns=['Owner reference']*(not full)+NAMES
    w=max(row[3] for row in rows)
    W=80+len(columns)*(w+10)
    H=264+sum(60+row[-1] for row in rows)
    im=canvas(W,H,'03' if full else '01','Full hair' if full else 'Front focus',
              'Cycles CPU    /    Same camera, lighting and shader across A–D.    '+cfg.get('credit',''))
    for j,s in enumerate(columns):
        text(im,40+j*(w+10),164,s,24,CYAN,True)
    y=190
    for name,i,rect,width,height in rows:
        text(im,40,y+23,labels.get(name,name),20,GOLD,True)
        y+=46
        for j,col in enumerate(columns):
            if col.startswith('Owner'):
                tile=crop(Image.open(refs/cfg['views'][i]['image']).convert('RGB'),rect,width,height)
            else:
                tile=panel(out/col[0]/(name+'.png'))
            im.paste(tile,(40+j*(w+10)+(w-width)//2,y))
        y+=height+14
    im.save(dest/('Full-Hair.png' if full else 'Front-Focus.png'))


def diagnostic(out,refs,dest,cfg,best):
    bp=load(out/'blueprint.json')
    cams=load(out/'fit.json')
    im=canvas(1800,1510,'02','Geometry diagnostic    /    A  vs  '+best,
              'Visible surfaces only.  Contours use frozen cameras.  Heat shows peak vertex travel per visible triangle.')
    colors=np.uint8([[int(c*255) for c in colorsys.hsv_to_rgb((i*.618+.07)%1,.64,.99)]
                     for i in range(len(bp))])
    def colored(ids):
        pic=np.full((*ids.shape,3),[30,39,51],np.uint8)
        pic[ids==0]=[69,78,92]
        pic[ids>0]=colors[ids[ids>0]-1]
        return Image.fromarray(pic)
    base=np.load(out/'A-0.npz')['ids']
    result=np.load(out/(best+'-0.npz'))
    ids=result['ids']
    peak=max(.01,result['heat'].max())
    palette=np.array([[52,71,93],[58,176,198],[152,231,161],[255,212,109],[252,103,78]])
    heat=np.uint8(np.stack([np.interp(result['heat']/peak,np.linspace(0,1,5),p) for p in palette.T],2))
    heat[ids<=0]=[30,39,51]
    front=cfg.get('id_front',cfg['views_render'][0][2])
    rear=next((v for v in cfg['views_render'] if v[1]==cfg.get('rear_index',5)),None)
    panels=[('Front   /   clump ID',colored(base),front)]
    if rear:
        panels.append(('Rear   /   clump ID',colored(np.load(out/f'A-{rear[1]}.npz')['ids']),cfg.get('id_rear',rear[2])))
    panels.append((f'Travel   /   0 – {peak:.2f} mm',Image.fromarray(heat),front))
    for j,(label,tile,rect) in enumerate(panels):
        x=40+576*j
        text(im,x,160,label,24,CYAN,True)
        im.paste(crop(tile,rect,562,522),(x,192))
    for j,name in enumerate(bp):
        if j>=36:
            break
        x=42+(j%6)*287
        y=754+(j//6)*33
        ImageDraw.Draw(im).rectangle((x,y-10,x+23,y+10),fill=tuple(colors[j]))
        text(im,x+34,y,f'{j+1:02}   '+name[:18],18)
    raw=np.array(Image.open(refs/cfg['views'][0]['image']).convert('RGB'))
    selected=[j for j,g in enumerate(bp.values(),1) if g['selected']]
    for mask,color in [(base,(255,132,86)),(ids,(85,255,232))]:
        edges=cv2.findContours(np.uint8(np.isin(mask,selected)),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
        cv2.drawContours(raw,edges,-1,color,1)
    rect=cfg.get('detail',front)
    im.paste(crop(Image.fromarray(raw),rect,856,418),(40,1005))
    text(im,40,977,'Owner screenshot     /     A  orange     •     '+best+'  cyan',23,GOLD,True)
    text(im,942,977,'Peak travel by section    /    mm',24,CYAN,True)
    text(im,942,1024,'Clump                          Root               Middle                Tip',21,MUTED)
    bands=load(out/(best+'-visibility.json'))['maximum_by_band_mm']
    for j,(name,vals) in enumerate(list(bands.items())[:4]):
        y=1068+40*j
        text(im,942,y,name,22)
        for t,v in enumerate(vals):
            text(im,1210+173*t,y,f'{v:.2f}',22)
    text(im,942,1236,'Camera fit    /    nonhair anchors',24,CYAN,True)
    for j,(name,i,*_) in enumerate([r for r in cfg['views_render'] if r[0]!='detail'][:3]):
        fit=cams[i]
        err=fit['rms_px']
        label=f'{err:.2f} px RMS' if err is not None else 'prior only'
        text(im,942,1284+j*45,f"{name:<12}    {label}     /     uncertainty floor {fit['uncertainty_px']:.2f} px",21)
    im.save(dest/'Diagnostic.png')


def movie(out,dest,cfg,best):
    if best=='A':
        return
    t=cfg['turntable']
    w,h=t['width'],t['height']
    W,H=2*w+36,h+68
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
         '-r','8','-i','-','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264',
         '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'Turntable.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
        for i in range(t['frames']):
            im=Image.new('RGB',(W,H),BG)
            for j,k in enumerate(('A',best)):
                x=12+j*(w+12)
                text(im,x,27,NAMES[ord(k)-65],18,CYAN if j else GOLD,True)
                im.paste(panel(out/k/('turn%03d.png'%i)),(x,56))
            pipe.stdin.write(im.tobytes())
    if pipe.returncode:
        raise RuntimeError('ffmpeg failed')


def layout(out,refs,dest):
    cfg=load(out/'mapping.json')
    best=load(out/'presets.json')['recommendation']
    for full in (False,True):
        sheet(out,refs,dest,cfg,full)
    diagnostic(out,refs,dest,cfg,best)
    movie(out,dest,cfg,best)
