"""Independent clean clips, labelled comparisons, optional separate landmark overlays."""
from pathlib import Path
import numpy as np,cv2 as cv,sys,json
from films import Film,title,stack
cv.setNumThreads(1)
def read(path):
    return cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
def save(path,pic):
    assert cv.imwrite(str(path),pic,[cv.IMWRITE_JPEG_QUALITY,97])
def crop(pic,center,w=234):
    x,y=center*pic.shape[1::-1]
    return cv.resize(cv.getRectSubPix(pic,(w,w),(float(x),float(y))),(414,414),interpolation=cv.INTER_CUBIC)
def compare(w,original):
    d=w/'review';old=read(original)
    shots=np.load(w/'D.npz')['shot']
    source=np.load(w/'eval-old.npz');new=np.load(w/'native.npz')
    players=[read(d/'CU-D.mp4'),read(d/'NC-D.mp4')]
    gaze=Film(d/'Eyes.mp4',414,892)
    face=Film(d/'Occlusion.mp4',360,784)
    diag=Film(d/'QC.mp4',360,672)
    scale=Film(d/'Scale.mp4',576,544)
    regular=[[],[]]
    for i,k in enumerate(shots):
        first=old.read()[1];correct=players[k%2].read()[1]
        before=cv.resize(first,(360,640),interpolation=cv.INTER_AREA)
        def centre(m):
            return m['marks'][i,:2,:2].mean(0)
        if k%2==0 and (3<=i<65 or 205<=i<269 or 474<=i<535):
            x=crop(before,centre(source),174);y=crop(correct,centre(new),174)
            gaze.put(np.vstack([title(x,'R5.4C   /   D'),title(y,'CU-D    /    C.1')]))
            face.put(np.vstack([title(before[:360],'Sebelum'),title(correct[:360],'CU-D')]))
        if k%2 and (78<=i<144 or 342<=i<400):
            scale.put(np.hstack([title(cv.resize(x,(288,512)),nm)for x,nm in [(before,'R5.4C'),(correct,'NC-D')]]))
        if i+1 in [15,50,95,117,225,349,490,535]:
            regular[k%2].append(title(correct,f'F{i+1:03}'))
        x=correct.copy()
        for pt,occ in zip(new['marks'][i],new['occlusion'][i]):
            col=(73,218,165) if not np.any(occ) else ((62,74,255)if np.isin(occ,[2,3,4]).any()else(50,180,255))
            cv.circle(x,tuple(np.rint(pt[:2]*[360,640]).astype(int)),6,col,1,cv.LINE_AA)
        cv.rectangle(x,(6,7),(353,633),(221,170,122),1)
        diag.put(title(x,f'F{i+1:03}   /   CU-D' if k%2==0 else f'F{i+1:03}   /   NC-D'))
    for v in [gaze,face,diag,scale]:v.end()
    for j,name in enumerate(['CU','NC']):
        save(d/(name+'-D.jpg'),np.hstack(regular[j]))
def sheet(w,name):
    d=w/'review'
    players=[read(d/f'{name}-{tag}.mp4') for tag in 'ABCD']
    count=336 if name=='CU' else 239
    movie=Film(d/(name+'-Sync.mp4'),504,960)
    for i in range(count):
        pics=[player.read()[1]for player in players]
        movie.put(stack([title(cv.resize(x,(252,448),interpolation=cv.INTER_AREA),name+'-'+tag)for x,tag in zip(pics,'ABCD')]))
        if i==(97 if name=='CU'else 44):
            save(d/(name+'-Compare.jpg'),stack([title(x,lab)for x,lab in zip(pics,(['A    /    Portrait','B    /    Gesture','C    /    Three-quarter','D    /    Integrated']if name=='CU'else['A    -15 deg    up 5','B    -20 deg    up 7','C    -30 deg    up 10','D    -17.5 deg    up 8']))]))
    movie.end()
def cycles(w):
    d=w/'review';movie=Film(d/'Cycles.mp4',324,608)
    def img(f):
        return cv.imread(str(w/f'soft/cycles/{f:04d}.png'))
    for start in (15,117,225,350):
        for n in [1,2]:
            for f in range(start,start+9):
                for _ in range(n):movie.put(title(img(f),f'Cycles   /   F{f:03}     {1/n:g}x'))
    movie.end()
    save(d/'Cycles.jpg',np.vstack([np.hstack([title(img(f),f'Cycles   /   F{f:03}')for f in row]) for row in [(15,50,117),(225,350,490)]]))
if __name__=='__main__':
    w=Path(sys.argv[1])
    if 'before' in sys.argv:compare(w,sys.argv[-1])
    if 'grid' in sys.argv:
        for key in ['NC','CU']:sheet(w,key)
    if 'cycles' in sys.argv:cycles(w)
