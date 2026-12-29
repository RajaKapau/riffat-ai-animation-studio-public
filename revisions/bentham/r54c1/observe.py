"""Depth-aware face audit, with separate self, fabric, arm and hair channels."""
import numpy as np,ctypes as ct
from pathlib import Path
def ptr(x):return ct.c_void_p(x.ctypes.data)
def regions(g,c):
    v,b,a=g['weights'].T
    def part(j):
        take=np.zeros(len(g['parent']),bool);take[j]=True
        for _ in range(32):take|=take[g['parent']]&(g['parent']>=0)
        return np.bincount(v.astype(int),weights=a*take[b.astype(int)],minlength=len(g['base']))>.48
    arms=part(c['shoulders']);hands=part(c['wrists']);fore=part(c['elbows'])
    t=g['tri'];s=g['slots']
    classes=np.select([np.isin(s,[11,12]),hands[t].sum(1)>1,fore[t].sum(1)>1,arms[t].sum(1)>1,s==10,s>=6],[1,2,3,4,5,6],0)
    face=np.unique(t[s==0]);iris=np.unique(t[s==1]);base=g['base']
    def nearest(ids,xyz,n):
        return ids[np.argsort(np.linalg.norm(base[ids]-xyz,axis=1))[:n]]
    target=np.array([nearest(iris,[x,-.062,1.599],10) for x in [.035,-.035]]+[nearest(face,[0,-.102,1.577],10),nearest(face,[0,-.084,1.55],10)])
    ids=[np.unique(t[np.isin(s,slots)])for slots in [[0,10,11,12],c['upper_slots']]]
    return classes.astype('i'),target.astype('i'),[*ids,np.where(hands)[0],np.where(arms)[0]]
class Visibility:
    def __init__(self,w,g,c):
        self.c=c;self.labels,self.target,self.ids=regions(g,c)
        self.tri=np.ascontiguousarray(g['tri'],'i')
        self.run=ct.CDLL(str(Path(w).resolve()/'sight.so')).sight
        self.run.restype=None
    def read(self,x,a):
        B=a[3:12].reshape(3,3);u=(x-a[:3])@B.T
        u[:,2]*=-1;u[:,:2]*=a[12]/u[:,2:];u[:,:2]-=a[13:]
        u[:,0]=.5+u[:,0]/self.c['frame_aspect'];u[:,1]=.5-u[:,1]
        u=np.ascontiguousarray(u,'f')
        out=np.zeros_like(self.target)
        self.run(ptr(u),ptr(self.tri),ptr(self.labels),len(self.tri),ptr(self.target),out.size,ptr(out))
        side=[]
        for ids in self.ids:
            v=u[ids,:2];lo=v.min(0);hi=1-v.max(0)
            side.append([lo[0],hi[0],lo[1],hi[1]])
        return out,side,u[self.target].mean(1)
def separation(x,y):
    v=x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))
    u=y/np.maximum(1.e-10,np.linalg.norm(y,axis=-1,keepdims=True))
    return np.degrees(np.arccos(np.clip((v*u).sum(-1),-1,1)))
