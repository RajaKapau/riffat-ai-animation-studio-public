"""Benchmark elapsed Cycles log samples. Guard against mistaking short exposure changes for flicker."""
from pathlib import Path
import re,json,sys
import numpy as np
import cv2 as cv
from films import Film,title
def analyse(w):
    log=(w/'final.log').read_text()
    samples={int(i):float(t) for i,t in re.findall(r'^SECONDS (\d+) ([.0-9]+)',log,re.M)}
    assert len(samples)==15
    avg=float(np.mean(list(samples.values())))
    memory=max(map(float,re.findall(r'Peak ([0-9.]+)M',log)))
    seq=[cv.imread(str(w/f'soft/final/{f:04d}.png'))for f in range(225,231)]
    assert all(x.shape==(960,540,3)for x in seq)
    jump=[float(cv.absdiff(x,y).mean())for x,y in zip(seq,seq[1:])]
    lum=[float(cv.cvtColor(x,cv.COLOR_BGR2GRAY).mean())for x in seq]
    stats=dict(seconds=samples,mean=avg,median=float(np.median(list(samples.values()))),peak_blender_MiB=memory,
               linear_full_128_seconds_per_frame=avg*4*12.8,linear_full_hours=575*avg*4*12.8/3600,
               luminance_225_230=lum,delta_225_230=jump)
    print(stats,flush=True)
    (w/'qc/benchmark.json').write_text(json.dumps(stats,indent=1))
    # Six consecutive native samples. Review reel cycles through speeds, with no motion interpolation.
    movie=Film(w/'review/Temporal.mp4',540,992)
    for rate,repeat in [(1,1),(.5,2),(.2,5)]:
        for j in range(2):
            for i,x in enumerate(seq):
                pic=title(x,'Cycles   /   F%d    %gx'%(225+i,rate))
                for _ in range(repeat):movie.put(pic)
    movie.end()
    panel=np.vstack([np.hstack([cv.resize(title(cv.imread(str(w/f'soft/final/{f:04d}.png')),f'Cycles   /   F{f:03}'),(324,595),interpolation=cv.INTER_AREA) for f in row])for row in [(15,117,208),(225,349,460)]])
    cv.imwrite(str(w/'review/Cycles.jpg'),panel,[cv.IMWRITE_JPEG_QUALITY,95])
if __name__=='__main__':analyse(Path(sys.argv[1]))
