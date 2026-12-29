import numpy as np,sys,json
from pathlib import Path
w=Path(sys.argv[1]);good=np.load(w/'fit.npz')['good']
report={}
for tag in ['control','H1','H2']:
 d=np.load(w/'qc'/('pairs-'+tag+'.npz'));g=list(d['groups']);r=d['data'][good]
 report[tag]={}
 for a,b in [('inner0','outer0'),('inner1','outer1'),('cloth','hands'),('ruffle','hands'),('legs','hands'),('outer0','hands'),('face','hair'),('hair','hands'),('jacket','hair'),('ribbon','upperarms'),('forearms','trim'),('face','hands'),('hair','upperarms')]:
    i,j=sorted([g.index(a),g.index(b)]);v=r[:,i,j];k=int(v[:,1].argmax())
    report[tag][a+'-'+b]=[int(sum(v[:,0]>0)),int(v[:,0].sum()),round(float(v[k,1]),3),int(good[k]+1) if v[k,1] else None]
 print(tag,report[tag])
(w/'qc/visible_windows.json').write_text(json.dumps(report,indent=1))
