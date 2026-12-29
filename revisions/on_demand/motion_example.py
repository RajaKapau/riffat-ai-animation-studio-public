"""Make two private engineering inputs from the verified CMU channel export. No approvals."""
import hashlib
import json
import math
from pathlib import Path
import sys

source, dest=map(Path,sys.argv[1:])
data=source.read_bytes()
if hashlib.sha256(data).hexdigest()!='6c85d6a8af375bd835276ba1be6ed2d5621054430bd429d2aeaf7569b9dbe1bb':
    raise ValueError('expected the corrected 131-channel export')
dest.mkdir(mode=0o700)
prefix='pose.bones["J_Bip_L_LowerArm"].rotation_quaternion:'
for name,degrees in [('plus',6),('minus',-6)]:
    rows=json.loads(data)
    tracks=[rows[prefix+str(j)] for j in range(4)]
    for i,(w,x,y,z) in enumerate(zip(*tracks,strict=True)):
        if 19<i<99:
            half=math.radians(degrees)*.5*math.sin(math.pi*(i-19)/80)**2
            c,s=math.cos(half),math.sin(half)
            v=(w*c-z*s,x*c+y*s,y*c-x*s,z*c+w*s)
            length=math.hypot(*v)
            for track,value in zip(tracks,v,strict=True):
                track[i]=value/length
    raw=json.dumps(rows,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
    (dest/(name+'.json')).write_bytes(raw)
    print(name,len(raw),hashlib.sha256(raw).hexdigest())
