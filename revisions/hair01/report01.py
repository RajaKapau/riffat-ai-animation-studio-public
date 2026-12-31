"""Four fixed orthographic silhouettes in a common 512 square pixel grid."""
import json
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
from fixtures import STYLES


def masks(path):
    with np.load(path) as arrays:
        v,t = arrays['vertices'],arrays['triangles']
    result = []
    for degree in (0,45,90,180):
        b = np.radians(degree)
        xy = np.stack([v[:,0]*np.cos(b)+v[:,1]*np.sin(b),-v[:,2]],axis=1)
        points = np.rint(xy*88+[256,146]).astype(np.int32)
        if points.min()<0 or points.max()>511:
            raise ValueError('silhouette cropped')
        mask = np.zeros((512,512),np.uint8)
        for face in points[t]:
            cv.fillConvexPoly(mask,face,1)
        result.append(mask.astype(bool))
    return result


def collect(folder):
    rows = json.loads((folder/'qc.json').read_text())
    audit = json.loads((folder/'inspection.json').read_text())
    if audit['inside_fiber_cvs'] or not audit['head_unchanged'] or audit['fiber_root_max_mm']>.01:
        raise ValueError('invalid head attachment')
    rows['audit'] = audit
    ref = masks(folder/'ref.npz')
    for mode in 'ABC':
        row = rows[mode]
        images = masks(folder/(mode+'.npz'))
        row['iou'] = [np.count_nonzero(x&y)/np.count_nonzero(x|y) for x,y in zip(images,ref)]
        row['mean_iou'] = float(np.mean(row['iou']))
        if (any(row[k] for k in ('cap_gap_rays','scalp_triangle_pairs','winding_errors','invalid_uv',
                                 'degenerate_faces','unexpected_overlap_pairs'))
                or row['max_root_error_mm']>.01 or not rows['reload_equal']):
            raise ValueError((folder,mode,row))
    return rows


if __name__=='__main__':
    root = Path(sys.argv[1])
    data = {name:collect(root/name) for name in STYLES}
    (root/'native.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
