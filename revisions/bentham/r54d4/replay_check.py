"""Run in Blender from REC-05 with the extracted D4 delta on sys.path."""
from pathlib import Path
import sys
w=Path(sys.argv[-2]);tag=sys.argv[-1]
sys.path.insert(0,str(w/'extracted'))
import activate
from activate import install,mesh_at,np,b
assert Path(activate.__file__).parent==w/'extracted'
assert Path(sys.modules['actor'].__file__).parent==w/'extracted'
install(w/'extracted',tag)
x=np.load(w/(tag+'.npy'),'r')
cams=np.load(Path(b.data.filepath).parent/'Release-native.npz')['cams']
frames=[1,16,61,72,77,87,158,194,200,209,210,240,319,327,334,343,350,365,446,452,457,464,503,575]
errors=[]
for f in frames:
    y,c=mesh_at(f)
    errors.append(max(np.max(abs(y-x[f-1])),np.max(abs(c-cams[f-1]))))
assert max(errors)<1e-5
print('REPLAY',tag,len(frames),max(errors))
