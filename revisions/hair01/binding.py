"""Select binding triangles by hairline angle. Use the same head for collision."""
from pathlib import Path
import sys
import numpy as np
from fixtures import blueprint, head


def export(folder, bp, v, tri):
    points = v[tri].mean(1)
    angle = np.arctan2(points[:,0],-points[:,1])
    polar = np.arctan2(np.linalg.norm(points[:,:2],axis=1),points[:,2])
    selected = polar <= np.interp(angle,*np.array(bp['scalp']['hairline']).T)
    scale = bp['head']['unit_m']
    with open(folder/'head.obj','w') as f:
        np.savetxt(f,v*scale,fmt='v %.9f %.9f %.9f')
        np.savetxt(f,tri+1,fmt='f %d %d %d')
    ids,faces = np.unique(tri[selected],return_inverse=True)
    x = v[ids]
    # Stereographic chart over a cap that excludes the south pole.
    uv = x[:,:2]/(np.linalg.norm(x,axis=1)+x[:,2])[:,None]
    uv = .5+.49*uv/np.abs(uv).max()
    with open(folder/'scalp.obj','w') as f:
        np.savetxt(f,x*scale,fmt='v %.9f %.9f %.9f')
        np.savetxt(f,uv,fmt='vt %.9f %.9f')
        np.savetxt(f,np.repeat(faces.reshape(-1,3)+1,2,axis=1),fmt='f %d/%d %d/%d %d/%d')


if __name__=='__main__':
    export(Path(sys.argv[1]),blueprint('medium'),*head())
