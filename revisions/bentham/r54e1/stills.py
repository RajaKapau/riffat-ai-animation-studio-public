from graphics import Graphics,composite,cv,np,Path
import sys
w=Path(sys.argv[1])
tag=sys.argv[2]
g=Graphics()
q=np.loadtxt(w/'score.csv',delimiter=',')
rows=[]
for f in [16,110,334,503]:
    im=cv.imread(str(w/f'{tag}-{f}.png'),-1)
    rgba=cv.cvtColor(im,cv.COLOR_BGRA2RGBA)
    assert rgba[:,:,3].min()==0
    rgba[:,:,:3]=np.rint(rgba[:,:,:3]*(rgba[:,:,3:]/255.))
    row=[]
    for k in 'ABC':
        img=composite(g.render(k,q[f-1]),rgba)
        h=np.full((44,540,3),(65,41,42),'u1')
        cv.putText(h,k+'  /  '+g.presets[k]['title'],(17,29),cv.FONT_HERSHEY_SIMPLEX,.59,(250,241,247),1,cv.LINE_AA)
        cv.putText(h,'F%03d'%f,(462,29),cv.FONT_HERSHEY_SIMPLEX,.55,(222,203,255),1,cv.LINE_AA)
        row.append(np.vstack([h,img]))
    rows.append(np.hstack(row))
sheet=np.vstack(rows)
cv.imwrite(str(w/'review/Cycles-MG.png'),sheet)
cv.imwrite(str(w/'sheet.jpg'),cv.resize(sheet,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA))
