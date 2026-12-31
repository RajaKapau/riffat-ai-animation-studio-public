"""Finalize the public report without exporting any motion or geometry."""
from base import Path, sys, json, np, REFERENCE, REGISTRY, p3
from sweep05 import file


def make(root):
    def read(rel):
        return json.loads((root/rel).read_text())
    rows=read('sweep.json')
    tests=[]
    for hz in (60,120):
        with np.load(root/file(hz,REFERENCE)) as src:
            a=src['a']
        for k,metric in zip(('GMI','IMI','IMA'),('effective_GMI','effective_IMI','effective_IMA_mm2')):
            series=[]
            for level in (1,3,5,7,10,15,20):
                profile=dict(REFERENCE,**{k:level})
                r=next(x for x in rows if x['requested']==profile and x['hz']==hz)
                with np.load(root/file(hz,profile)) as buf:
                    error=float(abs(buf['a']-a).max()*1000)
                if k!='GMI' and error!=0:
                    raise ValueError('General drift')
                series.append([level,r[metric],error])
            if np.any(np.diff([x[1] for x in series])<0):
                raise ValueError('nonmonotonic calibration')
            tests.append(dict(control=k,hz=hz,columns=['level',metric,'general_delta_vs_reference_mm'],
                              samples=series))
    return dict(baseline='34f636245b761445df8efe9599a88ded7993c031',
                scope='PHY04 combined impulse only, 400 mL neutral proxy, 6s, front center block 0',
                reference=REGISTRY['preset'],reference_verified='both clocks, G exact and U atol 1e-13 m',
                anchors=read('anchors.json'),independence=tests,sweep=rows,
                blender={k:read(f'final/{k}.json') for k in ('solve','bake','reload')},
                actual_character='PENDING / no eligible prepared rig',
                approval='PHY04 B synthetic reference only')


if __name__=='__main__':
    p3.dump(sys.argv[2],make(Path(sys.argv[1])))
