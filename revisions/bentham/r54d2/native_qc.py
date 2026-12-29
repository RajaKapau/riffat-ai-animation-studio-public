from audit import *
from h1 import apply_delta
from soft import response
from measure import metrics
def validate(w):
    pred=np.load(w/'D.npy','c')
    apply_delta(pred,w)
    actual=np.load(w/'Release.npy','r')
    err=np.max(np.abs(actual-pred),axis=(1,2))
    refcam=np.load(w/'A-native.npz')['cams']
    rendered=np.load(w/'Release-native.npz')['cams']
    NC=np.load(w/'qc/projections.npz')['kind']=='NC'
    s=np.zeros((121,3));s[:6]=.01
    y=np.abs(response(s,30,5.4,.79)[6:,0])
    info=dict(world_max_mm=float(err.max()*1000),world_peak=int(err.argmax()+1),NC_max=float(abs(refcam[NC]-rendered[NC]).max()),camera_max=float(abs(rendered-np.load(w/'camera.npz')['cam'][2]).max()),recovery_frames_to_one_pct=int(np.where(y>.0001)[0].max()+1))
    print(info,flush=True)
    info['surface']=metrics(actual)
    (w/'qc/native.json').write_text(json.dumps(info,indent=2))
    assert info['world_max_mm']<.01 and info['camera_max']<1e-5
if __name__=='__main__':validate(w)
