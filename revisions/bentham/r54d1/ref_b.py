import sys
from timing import *
cv2.setNumThreads(1)
w=Path(sys.argv[1]);src=w/'B.mp4';a=cv2.VideoCapture(str(src));arr=[];diff=[]
while True:
 ok,im=a.read()
 if not ok:break
 im=cv2.resize(im,(180,320),interpolation=cv2.INTER_AREA)
 diff.append(float(cv2.absdiff(arr[-1],im).mean()) if arr else 0)
 arr.append(im)
print(len(arr),sorted(enumerate(diff,1),key=lambda x:-x[1])[:12])
ids=[1,16,44,62,86,110,140,166,185,215,240,276,308,345,385,425,470,500,541,570]
cv2.imwrite(str(w/'b.jpg'),np.vstack([np.hstack([arr[f-1] for f in ids[i:i+5]]) for i in range(0,20,5)]))
info=probe(src)
save(w/'B-time.json',dict(pts=info,mae=diff,alignment=offsets(audio(src),audio(w/'waw 2.wav'))))
np.save(w/'ref.npy',arr)
