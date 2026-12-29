"""Pose driven collision shapes on the lowered, non-gesturing cuff/arm surface only.
All camera keys, gesture keys, bones and motion Actions are preserved.
"""
from fit import *
from direction import turn,groups,config
def solve(w,limit):
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'));p['mats']=p['pose']
    W=p['root'][:,None]@p['pose'];X=np.load(w/'before.npy','r')
    Y=np.load(w/'trial.npy','r+');q=np.load(w/'qc/pairs-before.npz')['data']
    shots=np.array(json.loads((w/'timeline.json').read_text())['shot'])
    arm=groups(g,config());out={};report=[]
    for j,other,which,panel in [(225,162,[2,4],11),(162,225,[0],13)]:
        ids,r=arm[j];take=(r[:,0]>.015)&(g['base'][ids,2]<1.52)
        ids=ids[take];r=r[take]
        fs=np.concatenate([np.where(shots==k)[0]for k in which])
        shoulder=W[fs,j,:3,3]
        wrist=W[fs,j+4,:3,3]
        side=unit(shoulder-W[fs,other,:3,3]);side[:,2]=0;side=unit(side)
        down=unit(wrist-shoulder)
        axis=unit(np.cross(down,side))
        count=q[fs,panel:panel+2,15:17,0].sum((1,2))+q[fs,4,15,0]
        weight=np.zeros(len(fs))
        for k in which:
            f=shots[fs]==k
            v=np.clip((1.23-wrist[f,2])/.16,0,1)*np.clip((count[f]/90)**.42,0,1)
            weight[f]=gaussian_filter1d(maximum_filter1d(v,5),2.1)
        extra=0.
        if (w/'qc/iteration1.npz').exists():
            remaining=np.load(w/'qc/iteration1.npz')['data'][fs,panel:panel+2,15:17,0].sum((1,2))
            extra=gaussian_filter1d(maximum_filter1d(np.minimum(1.,remaining/15),7),2)*4.0
        rad=np.radians(limit*weight+extra)
        x=X[fs[:,None],ids]
        taper=np.clip((np.linalg.norm(x-shoulder[:,None],axis=2)-.04)/.15,0,1)
        taper=taper*taper*(3-2*taper)
        delta=((x-shoulder[:,None])@(turn(axis*rad[:,None])-np.eye(3)).transpose(0,2,1))*r*taper[:,:,None]
        # The non-gesture arm has the original basis on these frames.
        sub={'mats':p['pose'][fs],'root':p['root'][fs]}
        M=skin_matrix(g,sub,np.tile(np.eye(4),(len(fs),1,1)),ids)
        raw=(invert(M)@delta[...,None])[...,0].astype('f')
        mat=raw.reshape(len(fs),-1)
        d,u=np.linalg.eigh(mat@mat.T)
        u=u[:,::-1][:,:16]
        coeff=np.zeros((575,len(u.T)),'f')
        sc=np.max(abs(u),axis=0);coeff[fs]=u/sc
        basis=((sc[:,None]*u.T)@mat).reshape(len(sc),len(ids),3)
        pred=(coeff[fs]@basis.reshape(len(sc),-1)).reshape(raw.shape)
        move=(M@pred[...,None])[...,0]
        Y[fs[:,None],ids]=x+move
        report.append(dict(joint=j,vertices=len(ids),peak_mm=round(float(np.max(np.linalg.norm(move,axis=2))*1000),3),p95_residual_mm=float(np.percentile(np.linalg.norm(delta-move,axis=2),95)*1000),peak_deg=float(np.degrees(rad.max()))))
        out[str(j)+'ids']=ids;out[str(j)+'basis']=basis;out[str(j)+'weights']=coeff
    Y.flush();np.savez(w/'clearance.npz',**out)
    print(report);(w/'qc/clearance.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':solve(Path(sys.argv[1]),float(sys.argv[2]))
