"""Conservative dye suggestions, kept separate from approved artist settings."""
from pathlib import Path
import json
import numpy as np


def suggest(pairs):
    """Equal view weights, trim deep shadows, shrink lighting-dependent corrections."""
    samples=[]
    for observed,base in pairs:
        if min(observed['n'],base['n'])<300:
            continue
        ref,rgb=np.array([observed['rgb'],base['rgb']],float)
        if np.any(rgb<32) or np.any(ref<32) or max(*ref,*rgb)>248:
            continue
        # sRGB midtones only. No attempt to invert unknown source tone mapping.
        samples.append(2.2*np.log((ref+14)/(rgb+14)))
    if len(samples)<2:
        return dict(views=len(samples),gain=[1.]*3,confidence='insufficient')
    med=np.median(samples,axis=0)
    mad=np.median(abs(samples-med),axis=0)
    gain=np.clip(np.exp(med*.68),.68,1.45)
    return dict(views=len(samples),gain=gain.tolist(),log_mad=mad.tolist(),
                confidence='low' if mad.max()>.23 else 'review')


def analyze(root):
    from metrics import read,stats,load,view
    pairs={name:[] for name in [*read(root/'profile.json')['regions'],'tips']}
    for row in read(root/'plan.json')['ref']:
        ref,z=view(root,row)
        base=load(root,'A',row[0])
        for i,name in enumerate(pairs,1):
            m=(z==i)&(base[:,:,3]>240)
            if m.sum()>=300:
                pairs[name].append([stats(ref[m]),stats(base[m,:3])])
    results={name:suggest(rows) for name,rows in pairs.items()}
    (root/'calibration.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    import sys
    analyze(Path(sys.argv[1]))
