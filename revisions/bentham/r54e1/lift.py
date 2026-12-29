"""Sample the retimed native Lift input separately from XY and Elastic F."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'r54d4'))
from activate import *
w=Path(sys.argv[-1])
install(w.parent/'R5.4D.4','F')
fc=rig.animation_data.action.fcurves.find('["R53_Lift"]')
u=np.array([fc.evaluate(i) for i in range(1,576)])
np.save(w/'lift.npy',u)
print('LIFT',u.min(),u.max())
for i in [1,61,71,158,331,457,503]:
    s.frame_set(i)
    print(i,u[i-1],keys.key_blocks['Bodice • Lift'].value)
