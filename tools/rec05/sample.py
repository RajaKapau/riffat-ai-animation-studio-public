import raster as r
import numpy as np,cv2 as cv,sys
from pathlib import Path
meshes=[np.load(s,'r') for s in sys.argv[4:]]
c=np.r_[0,1.1,3.2, np.eye(3).ravel(),1.38,0,0]
# World Z up, camera on positive Y, facing negative Y
c[3:12]=[-1,0,0,0,0,1,0,1,0];c[1:3]=3.1,1.03
rows=[]
for x in meshes:
 rows.append(np.hstack([cv.resize(r.draw(x[f-1],f-1,c),(135,240)) for f in [45,95,193,345,463,550]]))
cv.imwrite(sys.argv[3],np.vstack(rows))
