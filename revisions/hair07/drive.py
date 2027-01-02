"""Carrier tracks in SI. Time zero corresponds to Blender frame 1."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation


def affine(rot,pivot,travel):
    m=np.broadcast_to(np.eye(4),(len(rot),4,4)).copy()
    m[:,:3,:3]=rot
    m[:,:3,3]=travel+pivot-rot@pivot
    return m


def benchmark(hz,pivot):
    # Input keys in 30 fps frames, translation in mm, body yaw and local XYZ in degrees.
    keys=np.array([
        [0,0,0,0,0,0,0],[7,0,0,0,0,0,0],[17,0,0,0,0,0,27],
        [29,0,0,0,0,0,-28],[39,0,0,0,0,12,0],[46,0,0,0,0,-6,0],
        [52,0,55,0,0,0,0],[59,0,-22,0,0,0,0],[65,0,33,0,0,0,0],
        [71,0,0,0,0,0,0],[79,92,0,16,0,0,0],[85,-38,0,-9,0,0,0],
        [86,-38,0,-9,0,0,0],[90,-38,0,-9,0,0,0],
        [97,29,26,9,8,-7,12],[102,0,0,0,0,0,0],[120,0,0,0,0,0,0]])
    t=np.arange(4*hz+1)*30/hz
    track=PchipInterpolator(keys[:,0],keys[:,1:])(t)
    travel=track[:,[0,0,1]]*.001
    travel[:,1]=0
    body=Rotation.from_euler('z',track[:,2:3],degrees=True).as_matrix()
    head=body@Rotation.from_euler('xyz',track[:,3:],degrees=True).as_matrix()
    return affine(head,pivot,travel),affine(body,pivot,travel)


def apply(m,x):
    return x@m[...,:3,:3].swapaxes(-1,-2)+m[...,:3,3][...,None,:]


if __name__=='__main__':
    import json
    import sys
    from pathlib import Path
    root=Path(sys.argv[1])
    h,d=benchmark(30,np.array(json.loads((root/'profile.json').read_text())['pivot']))
    np.savez(root/'drive.npz',H=h,D=d)
