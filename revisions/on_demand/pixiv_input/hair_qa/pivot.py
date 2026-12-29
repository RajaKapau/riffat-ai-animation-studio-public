import bpy as b,numpy as np,json
s=b.context.scene
body=s.objects['Body']
p=s.objects['Riffat.Pixiv'].pose.bones['J_Bip_R_Foot']
d=json.load(open('../base-data.json'))
v0=None
for f in (91,92,93):
    s.frame_set(f)
    o=body.evaluated_get(b.context.evaluated_depsgraph_get())
    v=np.array([o.matrix_world@x.co for x in o.data.vertices])*1000
    q=p.matrix.to_quaternion()
    print(f,'toe heel mm',*[v[i,2].min() for i in d['patch']['R'].values()])
    if v0 is not None:
        idx=d['feet']['R']
        mask=(v0[idx,2]<5)&(v[idx,2]<5)
        print('rotation degrees',np.degrees(2*np.arccos(min(1,abs(q.dot(q0))))),'shared',mask.sum(),'step mm',np.median(np.linalg.norm((v-v0)[idx,:2][mask],axis=1)))
    q0=q
    v0=v
