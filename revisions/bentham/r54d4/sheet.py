import cv2 as cv,numpy as np,sys
from pathlib import Path
w=Path(sys.argv[1])
rows=[]
for i in [158,503]:
    tiles=[]
    for tag in 'FGHI':
        pic=cv.imread(str(w/'cycles'/f'{tag}-{i}.png'))
        assert pic is not None
        h,l=pic.shape[:2]
        header=np.full((48,l,3),(41,30,32),np.uint8)
        cv.putText(header,f'{tag}    /    F{i}    CU2    Cycles',(14,32),cv.FONT_HERSHEY_SIMPLEX,.67,(231,228,235),1,cv.LINE_AA)
        tiles.append(np.vstack([header,pic[90:806]]))
    rows.append(np.hstack(tiles))
a=np.vstack(rows)
cv.imwrite(str(w/'review/Cycles-FGHI.png'),a)
cv.imwrite(str(w/'sheet.jpg'),cv.resize(a,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA))
