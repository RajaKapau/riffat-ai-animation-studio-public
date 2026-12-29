import sys,hashlib
from PIL import Image
for f in sys.argv[1:]:
 im=Image.open(f)
 assert im.size==(360,640) and im.format=='PNG'
 im.verify()
 im=Image.open(f)
 assert im.getextrema()[0][1]>im.getextrema()[0][0]
 print(f,im.size,hashlib.sha256(im.tobytes()).hexdigest())
