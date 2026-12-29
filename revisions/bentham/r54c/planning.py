"""Retime source monotonically around four safe pose cuts. Frame numbers are one based."""
import numpy as np,sys,hashlib,json
from pathlib import Path
from scipy.ndimage import gaussian_filter1d as smooth
d=Path(__file__).resolve().parent
for folder in [d/'legacy',d.parent/'r54',d.parent/'r54a']:sys.path.append(str(folder))
from cues import audio
from turns import inspect
def plan(w,s,ref):
    c=json.loads((d/'profiles/edit.json').read_text())
    g=dict(np.load(w/'geometry.npz'));p=np.load(w/'mat.npz')
    music=audio(s/'waw 2.wav',30,575)
    idx=list(g['names']);nodes=[];roles=[]
    for key,suffix in zip(['eye','shoulder','hip','ankle'],c['rig']):
        for sign,name in zip('LR','左右'):
            roles.append(key+sign);nodes.append(idx.index(name+suffix))
    mats=p['root'][:,None]@p['mats'][:,nodes]
    turns=inspect(dict(names=roles,world=mats,fps=30))
    print(music['bpm'],[(e['exclude'],e['peaks']['shoulder'])for e in turns['windows']],turns['max_retained_shoulder_deg_per_frame'])
    source=np.arange(1,576,dtype=float);shot=np.zeros(575,int)
    for k,(e,window) in enumerate(zip(turns['windows'],c['events'],strict=True)):
        a,b=e['exclude'];start,cut,end=window['handles']
        assert start<a<cut<b<end and window['beat'] in music['beats']
        source[start-1:cut-1]=np.linspace(start,a-1,cut-start)
        source[cut-1:end]=np.linspace(b+1,end,end-cut+1)
        shot[cut-1:]=k+1
        assert not ((source>=a)&(source<=b)).any()
    assert np.all(np.diff(source)>0)
    X=np.load(w/'A/mesh.npy','r')
    head=np.unique(g['tri'][np.isin(g['slots'],[0,10,11,12])])
    pos=X[:,head];screen=2.6*(pos[:,:,[0,2]]-[.11,1.24])/(2.78-pos[:,:,1:2])
    top=screen[:,:,1].max(1)
    cx=(screen[:,:,0].min(1)+screen[:,:,0].max(1))*.5
    tracks={}
    for tag,version in c['edits'].items():
        rows=[]
        for j,span in enumerate(version['spans']):
            mask=shot==j;F=source[mask];n=len(F)
            size=np.linspace(span[0],span[1],n)
            x=smooth(np.interp(F,np.arange(1,576),cx),6)*(.58 if j%2==0 else .36)
            h=np.interp(F,np.arange(1,576),top)
            y=smooth(h,7)-size*(.395 if j%2==0 else .386)
            y=np.maximum(y,h-size*.46)
            if j in (2,4) and tag in 'AD':
                x-=.052*np.maximum(0,1-np.arange(n)/11)**2
            rows.extend(np.c_[x,y,size].round(6).tolist())
        tracks[tag]=rows
    record=dict(mapping=source.round(7).tolist(),shot=shot.tolist(),camera=tracks,turns=turns,music=music,
                reference=hashlib.sha256(ref.read_bytes()).hexdigest())
    (w/'timeline.json').write_text(json.dumps(record,ensure_ascii=False))
if __name__=='__main__':plan(*map(Path,sys.argv[1:]))
