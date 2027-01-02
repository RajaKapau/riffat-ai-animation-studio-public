"""One-factor proximal response on the benchmark at 60 Hz. No render."""
from full import setup,evaluate,settings,configure,Path,sys,json,np


def calibrate(root):
    p,g,_,_=setup(root)
    free=[i for i,v in enumerate(g) if v['role'] not in ('scalp','braid')]
    out={}
    for level in range(1,11):
        cfg=configure(p,settings('C1',{'proximal':level}))
        d,t,q=evaluate(root,g,cfg,60)
        a=1000*np.sqrt((d[:,free]**2).sum(-1).mean(0))
        out[level]=dict(near_mm=a[:,1:4].mean(),mid_mm=a[:,6].mean(),tip_mm=a[:,-1].mean(),
                        locked_peak_mm=abs(d[:,:,0]).max()*1000)
    (root/'calibration.json').write_text(json.dumps(out,indent=2))
    print(out[1],out[10])


if __name__=='__main__':
    calibrate(Path(sys.argv[1]))
