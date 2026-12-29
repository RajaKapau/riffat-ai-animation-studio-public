"""Adjacent face dihedral change, viewport-independent geometric curvature proxy."""
from measure import *
from collections import defaultdict
adj=defaultdict(list)
for j,t in enumerate(tri):
    for i in range(3):adj[tuple(sorted((t[i],t[i-1])))].append(j)
left,right=np.array([r for r in adj.values() if len(r)==2]).T
def dihedral(Y):
    n=normal(Y[:,roi].astype(float))
    a,b=n[:,left],n[:,right]
    return np.degrees(np.arctan2(norm(np.cross(a,b)),(a*b).sum(-1)))
ref=dihedral(X)
change=abs(dihedral(np.load(w/'Release.npy','r'))-ref)
result=dict(adjacent=len(left),baseline_deg=stats(ref),difference_deg=stats(change))
print(result)
(w/'qc/dihedral.json').write_text(json.dumps(result,indent=2))
