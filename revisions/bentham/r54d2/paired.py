from films import title
import cv2 as cv,sys,numpy as np
from pathlib import Path
w=Path(sys.argv[1])
rows=[]
for f in (197,240,350):
    row=[]
    for k,folder in [('A','compareA'),('D','cycles')]:
        x=cv.imread(str(w/'soft'/folder/f'{f:04}.png'))
        row.append(title(x[200:782],f'F{f}    {k}   /   Cycles    CU2   H1 clearance'))
    rows.append(np.hstack(row))
cv.imwrite(str(w/'review'/'Cycles-AD.png'),np.vstack(rows))
