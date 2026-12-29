from solve import *
from observe import Visibility,separation
from stage import cards,windows
w=Path(sys.argv[1])
q=np.load(w/'fit.npz');cam=q['cam'];good=q['good'];cfg=config()
vis=Visibility(w,dict(np.load(w/'geometry.npz')),cfg)
src=np.load(w/'source.npz');points=np.array(json.loads(Path(__file__).with_name('match.json').read_text())['anchors'])
report={}
for tag in ['H1','H2']:
 import time
 while not (w/(tag+'-native.npz')).is_file():time.sleep(4)
 data=np.load(w/(tag+'-native.npz'));M=data['pose'];x=np.load(w/(tag+'.npy'),'r')
 v=[];bounds=[];marks=[]
 for i in good:
    z,b,m=vis.read(x[i],cam[i]);v.append(z);bounds.append(b);marks.append(m)
 v=np.asarray(v);bounds=np.asarray(bounds);marks=np.array(marks)
 p=M[:,:,:3,3];look=M[:,1:3,:3,:3]@src['rest'][1:3,:3,:3].transpose(0,2,1)@[0,-1,0]
 err=separation(look,cam[:,None,:3]-p[:,1:3])
 assert max(data['errors'][good])<1e-5
 assert np.max(abs(p[:,9:]-src['world'][:,9:,:3,3]))<1e-5
 scored=[];pred=[]
 for f,ex,ey,hx,hy in points:
    i=f-1;k=np.where(good==i)[0][0]
    eye=marks[k,:2,:2].mean(0)*[180,320];waist=px((p[i,10]*.72+p[i,9]*.28)[None],cam[i])[0]
    scored.append([int(f),np.linalg.norm(eye-[ex,ey])/320,np.linalg.norm(waist-[hx,hy])/320])
    pred.append([int(f),*eye,*waist])
 d=dict(camera_max_visible=max(data['errors'][good]),unorthogonal_hidden_target_max=max(data['errors']),scored=scored,projections=pred)
 for group,mask in [('NC',((good>=78)&(good<190))|((good>=335)&(good<445))),('CU',(good<63)|((good>=203)&(good<323))|(good>=457))]:
    d[group]=dict(frames=int(mask.sum()),any_head_edge_out=int((bounds[mask,0].min(1)<0).sum()),any_hand_edge_out=int((bounds[mask,2].min(1)<0).sum()),gaze_deg=np.percentile(err[good[mask]],[50,95,100]).tolist(),arm_on_face_samples=(good[mask][np.isin(v[mask],[2,3,4]).any((1,2))]+1).tolist())
 d['mean_eye_waist']=np.mean(np.array(scored)[:,1:],0).tolist()
 report[tag]=d
 np.savez_compressed(w/'qc'/(tag+'-visibility.npz'),marks=marks,bounds=bounds,hits=v,good=good)
 (w/'qc/metrics.json').write_text(json.dumps(report,indent=1))
 print(tag,d['mean_eye_waist'],d['NC'],d['CU'],flush=True)
