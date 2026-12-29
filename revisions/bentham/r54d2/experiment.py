from audit import *
from soft import *
from scipy.spatial import cKDTree
profile=json.loads(Path(__file__).with_name('soft_profile.json').read_text())
validate(profile['soft_tissue'])
x=local(M,X[:,ids]);p=x.mean(0)
skin=np.isin(ids,np.unique(T[slots==profile['surfaces'][0]]))
other=np.setdiff1d(np.unique(T[np.any(ch[T]>0,axis=1)]),ids)
boundary=smooth(cKDTree(local(M,X[:,other]).mean(0)).query(p)[0]/.030)
basis,outer=modes(p,skin,profile,boundary)
signal=x[:,outer].mean(1)-p[outer].mean(0)
# Nearest arm surface in evaluated world, using baseline triangle vertices.
armids=np.where(weight([162,163,164,165,166,225,226,227,228,229])>.6)[0]
dist=np.array([cKDTree(row[armids]).query(row[ids[outer]],distance_upper_bound=.03)[0].min() for row in X])
proximity=smooth((.019-dist)/.016)
data=dict(ids=ids,basis=basis*.04,p=p,outer=outer,skin=skin,signal=signal,proximity=proximity)
for tag in sys.argv[2:] or 'BCD':
    co=drive(signal,profile,tag,proximity)
    assert np.array_equal(co,drive(signal,profile,tag,proximity))
    data[tag]=co/.04
    if len(sys.argv)>2:
        for alt in set('BCD')-set(sys.argv[2:]):data[alt]=np.load(w/'surface.npz')[alt]
    delta=(co@basis.reshape(len(basis),-1)).reshape(x.shape)
    print(tag,'peak',abs(co).max(),np.linalg.norm(delta,axis=2).max(),proximity.max(),flush=True)
    Y=np.lib.format.open_memmap(w/(tag+'.npy'),mode='w+',dtype='f',shape=X.shape)
    Y[:]=X
    Y[:,ids]+=skin_delta(delta,ids,g['weights'],M,g['rest'])
    Y.flush()
np.savez(w/'surface.npz',**data)
