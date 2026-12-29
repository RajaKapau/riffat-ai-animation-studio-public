"""Choose linear inputs by measuring a Blender colour-managed PNG swatch."""
import numpy as np,json,sys
from PIL import Image
from motif import PALETTE
def calibrate(path):
    x=np.linspace(0,1,64)**3*6
    a=np.stack(np.meshgrid(x,x,x),-1).reshape(-1,3)
    display=np.array(Image.open(path).convert('RGB'))[::-1].reshape(-1,3).astype(float)
    result=[]
    for c in PALETTE:
        y=np.array(list(bytes.fromhex(c)))
        k=np.argmin(((display-y)**2).sum(1)+np.maximum(a.max(1)-2.7,0)**2*32)
        z=a[k]
        result.append(((z+.14*z.max())/1.14).round(5).tolist())
    return result
if __name__=='__main__':print(json.dumps(calibrate(sys.argv[1]),indent=2))
