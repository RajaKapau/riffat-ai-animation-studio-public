from pathlib import Path
import sys
w=Path(sys.argv[1])
sys.path.insert(0,str(w/'extracted'))
import graphics
from graphics import Graphics,composite,np,cv
assert Path(graphics.__file__).parent==w/'extracted'
g=Graphics()
q=np.loadtxt(w/'extracted/score.csv',delimiter=',')
frames=np.array([1,16,61,70,77,110,194,200,209,210,240,319,327,334,343,365,446,452,457,464,503,575])
for f in frames:
    for tag in ['G30','G35','H30','H35']:
        plate=np.load(w/(tag+'-plates.npy'),'r')[f-1]
        mask=plate[:,:,3]==255
        for k in 'ABC':
            img=composite(g.render(k,q[f-1]),plate)
            assert np.array_equal(img[mask],plate[:,:,2::-1][mask])
print('Graphics replay',len(frames)*12)
