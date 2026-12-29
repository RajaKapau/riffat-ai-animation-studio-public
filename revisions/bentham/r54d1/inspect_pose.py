import numpy as np,sys
p=np.load(sys.argv[1]+'/source.npz');m=p['world'];x=m[:,:,:3,3]
for f in (16,110,240,385,500):
 i=f-1;print(f,np.round(x[i,[1,2,3,4,5,6,7,8,9,10]],3))
 print('front',np.round(m[i,[0,9,10],:3,:3]@p['rest'][[0,9,10],:3,:3].transpose(0,2,1)@[0,-1,0],2))
