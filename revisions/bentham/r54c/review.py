"""Compare sources in their original time base. Compare edits in their output time base."""
from films import *
def size(p,x):return cv.resize(p,(x,x),interpolation=cv.INTER_AREA)
def save(name,p):assert cv.imwrite(str(out/name),p,[cv.IMWRITE_JPEG_QUALITY,96])
def still(p):
    img=cv.imread(str(p));assert img is not None,p
    return img
def plate(tag,v,f):return still(w/f'final/images/{tag}/{v}/{f:04d}.jpg')
def collision():
    frames=[*range(82,120),*range(340,360)]
    for key,views in [('Skirt',['hem']),('Layers',['front','sidehip']),('Follow',['angle']),('Collision-ABCD',['hem'])]:
        quad=key.endswith('ABCD');n=320 if quad else 448
        video=Film(out/(key+'.mp4'),n*2 if quad else n,(n+32)*2)
        for repeat in (1,2):
            for view in views:
                for f in frames:
                    imgs=[title(size(plate(tag,view,f),n),f'{tag}   /   {view}   /   F{f:03}   /   {1/repeat:g}x')for tag in ('ABCD'if quad else 'AD')]
                    a=stack(imgs)if quad else np.vstack(imgs)
                    for _ in range(repeat):video.put(a)
        video.end()
    for view,frames in [('hem',[92,95,163,348,349,384]),('sidehip',[72,95,199,324,348,452]),('angle',[60,199,240,329,460,501]),('front',[95,200,315,324,447,464])]:
        save(view+'.jpg',np.vstack([np.hstack([title(size(plate(tag,view,f),320),f'{tag}   /   {view}  F{f:03}')for tag in 'AD'])for f in frames]))
    save('Cycles-Skirt.jpg',np.vstack([np.hstack([title(still(w/f'soft/final/cycles/bow-{f}-{tag}.png'),f'Cycles   /   {tag}   /   F{f:03}')for tag in 'AD'])for f in (95,348)]))
    rows=[]
    for tag in 'ABCD':
        z=np.load(w/f'final/qc/{tag}-depth0.npz')['depths']
        img=cv.applyColorMap((np.clip(z.T/5,0,1)*255).astype('uint8'),cv.COLORMAP_INFERNO)
        rows.append(title(cv.resize(img,(1150,220),interpolation=cv.INTER_NEAREST),f'{tag}    /    F001 - F575      /     per segitiga     /     puncak {z.max():.2f} mm'))
    scale=cv.applyColorMap(np.linspace(0,255,1150).astype('uint8')[None].repeat(28,0),cv.COLORMAP_INFERNO)
    save('Depth.png',np.vstack([*rows,title(scale,'0 mm                                           2.5 mm                                            5 mm')]))
def cuts(ref):
    t=json.loads((w/'final/timeline.json').read_text())
    assert hashlib.sha256(ref.read_bytes()).hexdigest()==t['reference']
    a=cv.VideoCapture(str(out/'Edit-D.mp4'));b=cv.VideoCapture(str(ref))
    vids=Film(out/'Reference.mp4',448,1088)
    trans=Film(out/'Cuts.mp4',432,768)
    cc=configuration()
    frames={};images=[]
    for f in range(1,574):
        assert a.grab() and b.grab()
        for k,e in enumerate(cc['events']):
            m=e['handles'][1]
            if abs(f-m)<=16:
                x=a.retrieve()[1];y=b.retrieve()[1]
                pair=np.vstack([title(size(y,448),f'Endfield    /    F{f:03}'),title(cv.copyMakeBorder(cv.resize(x,(324,576)),0,0,62,62,cv.BORDER_CONSTANT),f'Bentham D    /    F{f:03}')])
                for _ in (0,1):vids.put(pair)
                frames[f]=x
    for k,e in enumerate(cc['events']):
        m=e['handles'][1];h=cc['edits']['D']['lengths'][k]//2
        images.append(np.hstack([title(cv.resize(frames[f],(189,336)),f'F{f:03}')for f in [m-h,m-2,m,m+2,m+h]]))
        demo=Film(out/f'T{k+1}.mp4',432,768)
        for repeats in [1,2]:
            for f in range(m-16,m+17):
                for _ in range(repeats):
                    demo.put(frames[f]);trans.put(frames[f])
        demo.end()
    trans.end();vids.end()
    save('Transitions.jpg',np.vstack(images))
def cycles():
    film=Film(out/'Cycles.mp4',270,512)
    for rg in [range(63,86),range(188,202),range(326,339),range(443,458)]:
        for repeat in [1,2]:
            for f in rg:
                x=title(still(w/f'soft/integrated/{f:04d}.png'),f'Cycles    F{f:03}    {1/repeat:g}x')
                for _ in range(repeat):film.put(x)
    film.end()
    save('Cycles-Edit.jpg',np.hstack([title(still(w/f'soft/integrated/{f:04d}.png'),f'Cycles    F{f:03}')for f in [15,95,346,462,569]]))
if __name__=='__main__':
    import hashlib
    w=Path(sys.argv[1]);out=w/'review'
    if 'collision' in sys.argv:collision()
    if 'cycles' in sys.argv:cycles()
    if 'cuts' in sys.argv:cuts(Path(sys.argv[-1]))
