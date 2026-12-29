"""Offline choreography-aware FK/IK. World matrices, seconds, and model units. No Blender dependency."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, minimum_filter1d
from scipy.spatial.transform import Rotation

def profile(name):
    path=Path(name)
    if not path.is_file():path=Path(__file__).parent/'profiles'/f'{name}.json'
    return json.loads(path.read_text())

def length(v):
    return np.linalg.norm(v,axis=-1)
def unit(v):
    return v/np.maximum(1e-10,length(v))[...,None]
def dot(a,b):
    return np.sum(a*b,axis=-1)
def turn(r,x):
    return np.einsum('...ij,...j->...i',r,x)
def T(r):
    return r.swapaxes(-2,-1)
def rotation(v):
    return Rotation.from_rotvec(v).as_matrix()
def log(R):
    return Rotation.from_matrix(R).as_rotvec()
def align(u,v):
    # Minimal swing, leaving the source twist intact. Inputs must not be antiparallel.
    u,v=unit(u),unit(v)
    axis=np.cross(u,v)
    return rotation(unit(axis)*np.arctan2(length(axis),dot(u,v))[:,None])
def soften(v,r):
    return gaussian_filter1d(v,r,axis=0,mode='nearest') if r>0 else v
def ramp(a,l,h):
    v=np.clip((a-l)/(h-l),0,1)
    return v*v*(3-2*v)
def clipnorm(x,r):
    return x*np.minimum(1,r/np.maximum(length(x),1e-10))[:,None]
def runs(mask):
    t=np.diff(np.r_[False,mask,False].astype(int))
    return list(zip(np.flatnonzero(t>0),np.flatnonzero(t<0)))
def diff(v):
    return np.gradient(v,axis=0)
def continuous(q):
    out=q.copy()
    out[1:]*=np.cumprod(np.where(dot(q[1:],q[:-1])<0,-1.,1.))[:,None]
    return out

class Take:
    def __init__(self,root,character,clip):
        self.path=Path(root)
        self.cfg=character
        self.clip=clip
        self.rig=dict(np.load(self.path/'rig.npz'))
        self.geo=dict(np.load(self.path/'geometry.npz'))
        self.mesh=np.load(self.path/'mesh.npy',mmap_mode='r')
        self.fps=float(self.rig['fps'])
        self.step=self.fps/30
        self.z0=character['min_height']
        self.scale=character['height']/1.8
        names=self.rig['names']
        self.p={k:v[:,:3,3] for k,v in zip(names,self.rig['world'].transpose(1,0,2,3))}
        self.R={k:v[:,:3,:3] for k,v in zip(names,self.rig['world'].transpose(1,0,2,3))}
        self.Q={k:v for k,v in zip(names,self.rig['local'].transpose(1,0,2))}
        self.rest=dict(zip(names,self.rig['rest']))
        self.n=len(self.mesh)
        self.hip=self.mid('hip')
        self.shoulder=self.mid('arm')
        self.lateral=unit((self.p['hipL']-self.p['hipR'])*[1,1,0])
        self.forward=np.cross(self.lateral,[0,0,1])
        self.com=self.mass()
        opt=clip['analysis']
        angle=np.degrees(length(log(self.R['root'][1:]@T(self.R['root'][:-1]))))*self.fps
        spin=maximum_filter1d(np.r_[0,angle],2*round(2*self.step)+1)
        self.spin=spin
        self.turn_mask=spin>=opt['turn_dps']
        self.steady=minimum_filter1d(1-ramp(spin,opt['turn_dps']*.38,opt['turn_dps']),3)
        self.steady=np.minimum(self.steady,soften(self.steady,self.fps*opt['ramp_seconds']*.55))
        self.foot={s:self.sole(s) for s in 'LR'}
        l,r=[self.foot[s] for s in 'LR']
        axis=(l['point']-r['point'])*[1,1,0]
        frac=np.clip(dot(self.com-r['point'],axis)/np.maximum(dot(axis,axis),1e-8),.05,.95)
        # Quasi-static proxy, not a measurement of ground reaction forces.
        conf=[np.exp(-v['gap']/(.028*self.scale))/(1+(v['speed']/(.35*self.scale))**2) for v in [l,r]]
        self.load=soften(frac*conf[0]/(frac*conf[0]+(1-frac)*conf[1]+1e-9),2*self.step)
        self.cop=self.load[:,None]*l['point']+(1-self.load[:,None])*r['point']

    def mid(self,k):
        return (self.p[k+'L']+self.p[k+'R'])/2
    def mass(self):
        p=self.p
        w=self.cfg['body_weight']
        trunk=.50*self.hip+.50*self.shoulder
        com=w['trunk']*trunk+w['head']*(.3*p['neck']+.7*p['head'])
        for s in 'LR':
            def point(a,b,t):
                return (1-t)*p[a+s]+t*p[b+s]
            com+=w['legs']*(.65*point('hip','knee',.43)+.26*point('knee','ankle',.43)+.09*point('ankle','toe',.5))
            com+=w['arms']*(.55*point('arm','elbow',.45)+.45*point('elbow','wrist',.60))
        assert abs(2*w['legs']+2*w['arms']+w['head']+w['trunk']-1)<1e-6
        return com

    def sole(self,s):
        cfg=self.cfg
        c=self.clip['analysis']
        v=self.geo['base']
        keep=(v[:,2]<cfg['sole_ceiling'])&(v[:,0]*cfg['side_sign']*(1 if s=='L' else -1)>0)
        idx=np.flatnonzero(keep)
        a=self.mesh[:,idx].astype('d')
        gap=a[:,:,2].min(1)-self.z0
        patches=[]
        for sign in (1,-1):
            mask=(v[idx,1]-cfg['forefoot_y'])*sign>0
            bottom=mask&(v[idx,2]<np.min(v[idx[mask],2])+.011*self.scale)
            patches.append(a[:,bottom].mean(1))
        heel,ball=patches
        point=(heel+ball)*.5
        speed=length(diff(point[:,:2]))*self.fps
        rot=self.R['ankle'+s]
        omega=np.r_[0,np.degrees(length(log(rot[1:]@T(rot[:-1]))))*self.fps]
        slow=(speed<c['quiet_velocity']*self.scale)&(omega<c['pivot_dps'])&(self.spin<c['turn_dps'])
        low=(gap<c['plant_height']*self.scale)&slow
        anchor=np.zeros_like(point)
        hold=np.zeros(self.n)
        segments=[]
        for lo,hi in runs(slow):
            j=slice(lo,hi)
            if hi-lo<round(c['hold_seconds']*self.fps) or not low[j].any():continue
            center=np.median(point[j],axis=0)
            err=length((point[j]-center)[:,:2])
            # Keep deliberate translations. A long drift gets only local stabilization.
            ref=soften(point[j],self.fps*.28) if np.percentile(err,90)>.043*self.scale else center
            delta=(ref-point[j])*[1,1,0]
            anchor[j]=clipnorm(delta,.035*self.scale)
            hold[j]=1
            segments.append((int(lo+1),int(hi)))
        hold*=soften(hold,1.7*self.step)
        plant=low&(hold>.55)
        return dict(heel=heel,ball=ball,point=point,gap=gap,speed=speed,omega=omega,plant=plant,hold=hold,anchor=anchor,segments=segments)

def two_link(h,k,a,H,target,forward,blend):
    """Find a reach-limited knee on the sphere intersection, preserving original lengths."""
    u,v=length(k-h),length(a-k)
    axis=unit(target-H)
    d=np.clip(length(target-H),np.abs(u-v)+1.e-6,u+v-1.e-7)
    A=H+d[:,None]*axis
    l=(u*u-v*v+d*d)/(2*d)
    rho=np.sqrt(np.maximum(0,u*u-l*l))
    oldaxis=unit(a-h)
    original=k-h-dot(k-h,oldaxis)[:,None]*oldaxis
    pole=unit(forward-dot(forward,axis)[:,None]*axis)
    projected=original-dot(original,axis)[:,None]*axis
    # Blend vector offsets instead of interpolating an unstable straight-knee pole angle.
    desired=projected+pole*blend[:,None]
    K=H+axis*l[:,None]+unit(desired)*rho[:,None]
    return align(k-h,K-H),align(a-k,A-K),K,A

def solve(t,params,adaptive=True):
    c=t.clip
    assert len(params)==len(c['parameters']) and all(0<=v<=1 for v in params)
    w=dict(zip(c['parameters'],params))
    if not any(params):return {}
    n=t.n
    f=t.step
    s=t.scale
    p=t.p
    ease=t.steady
    if adaptive:
        from scipy.ndimage import distance_transform_edt
        ease=ramp(distance_transform_edt(ease>0),0,t.fps*.29)
        ease*=np.minimum(1,soften(t.steady,1.9*f)*1.15)
    H=t.hip
    L,F=t.lateral,t.forward
    Z=np.tile([0.,0.,1.],(n,1))
    gap=np.array([t.foot[side]['gap'] for side in 'LR']).T
    broad=soften(H,6*f)
    shift=dot(H-broad,L)
    speed=length(diff(soften(H,1.5*f)))*f
    activity=ramp(soften(speed,3*f),.00035*s,.005*s)
    live=ease*(.08+.92*activity)
    # Source trajectory lead and lag. No oscillator, no remapping of time.
    lag=soften(H,1.35*f)-H
    target=soften((t.cop-t.com)*[1,1,0],2.6*f)
    sway=(.84*shift+.68*dot(diff(H)*f,L))
    lateral=w['lateral']*np.clip(sway,-.017*s,.017*s)
    lateral+=w['weight_transfer']*np.clip(.095*dot(target,L),-.017*s,.017*s)
    depth=w['fore_aft']*np.clip(.065*dot(target,F)+.62*dot(H-broad,F),-.011*s,.011*s)
    translate=(L*lateral[:,None]+F*depth[:,None])*live[:,None]
    translate+=lag*[1,1,0]*(ease*w['fluidity'])[:,None]
    translate=clipnorm(soften(translate,1.05*f),.026*s)*ease[:,None]
    R=t.R['pelvis']
    omega=np.vstack([np.zeros(3),log(R[1:]@T(R[:-1]))])*f
    omega=soften(clipnorm(omega,.105),1.2*f)
    axis=unit((p['armL']-p['armR'])*[1,1,0])
    twist=dot(np.cross(L,axis),Z)
    yaw=w['yaw']*np.clip(-.15*twist+.68*dot(omega,Z)+.73*dot(diff(H),L)*f/s,-.068,.068)
    pitch=w['pitch']*np.clip(-.69*dot(omega,L)+.8*dot(H-broad,Z)/s,-.041,.041)
    roll=w['roll']*np.clip(1.04*dot(omega,F)+1.15*(gap[:,1]-gap[:,0])/s,-.059,.059)
    settle=w['settle']
    # A persistent shoe gap during a quiet stance can be a retargeting error.
    # Modest tilt reduces its height while retaining the source hip accent.
    roll+=settle*np.clip(soften(gap[:,1]-gap[:,0],2*f)*1.1/s,-.036,.036)
    vector=(yaw[:,None]*Z+pitch[:,None]*L+roll[:,None]*F)*live[:,None]
    vector=soften(vector,1.2*f)*ease[:,None]
    pelvis=rotation(vector)
    tilt=soften((.85*vector-.62*omega*live[:,None]),1.7*f)*ease[:,None]
    spine=rotation(tilt*w['torso_follow'])
    thorax=rotation((-vector*.34-.28*tilt)*w['torso_follow'])
    chest=rotation((-vector*.22-.08*tilt)*w['torso_follow'])
    # The head orientation is recovered exactly by the neck.
    I=np.tile(np.eye(3),(n,1,1))
    delta={'pelvis':pelvis,'spine':spine,'thorax':thorax,'chest':chest,'neck':I}
    parent={'pelvis':I,'spine':I,'thorax':spine,'chest':thorax,'neck':chest}
    required=[]
    legs={}
    # Absorb vertical impact on weight change. Stance velocity gates floor corrections.
    for side in 'LR':
        foot=t.foot[side]
        h,k,a=[p[x+side] for x in ['hip','knee','ankle']]
        H1=H+translate+turn(pelvis,h-H)
        contact=foot['hold']*ease
        anchor=soften(foot['anchor']*contact[:,None],1.0*f)*w['foot_lock']
        ankle=a+anchor*ease[:,None]
        compression=w['compression']
        floor=np.clip(foot['gap'],0,.065*s)
        ankle[:,2]-=floor*contact*(.54*compression+.35*w['foot_lock'])
        # Reach budget for the original shin and thigh, expressed as available hip height.
        cap=length(h-k)+length(a-k)
        room=np.sqrt(np.maximum(0,cap**2-length((ankle-H1)[:,:2])**2))
        required.append(H1[:,2]-ankle[:,2]-room)
        legs[side]=(h,k,a,H1,ankle)
    if adaptive:
        # Filter a bend distance, not the near-singular IK angle. A virtual pole from
        # ankle heading and pelvis yaw remains defined even for a fully extended limb.
        window=ease
        flexion={}
        limits=[]
        for j,side in enumerate('LR'):
            h,k,a,H1,ankle=legs[side]
            delta_xy=(ankle-a)*[1,1,0]
            delta_xy=soften(delta_xy,1.25*f)*window[:,None]
            # One constant offset per extended, almost stationary, wide stance.
            # No pinning or stance narrowing in the fast pivot interval.
            narrow=np.zeros_like(a)
            for b,e in t.foot[side]['segments']:
                jseg=slice(b-1,e)
                offset_xy=np.median(h[jseg]-a[jseg],axis=0)*[1,1,0]
                certainty=ramp(np.median(gap[jseg,j])/s,.012,.035)
                width=ramp(length(offset_xy)/s,.235,.35)
                narrow[jseg]=unit(offset_xy)*certainty*width*.025*s
            target=a+delta_xy+soften(narrow,2.7*f)*window[:,None]*settle
            u,v=length(k-h),length(a-k)
            axis=unit(a-h)
            offset=k-h-dot(k-h,axis)[:,None]*axis
            toe=unit((p['toe'+side]-a)*[1,1,0])
            direction=unit(soften(.68*toe+.32*F,1.65*f))
            rate=soften(np.abs(diff(t.load))*f,1.65*f)
            load=t.load if side=='L' else 1-t.load
            impact=ramp(rate,.012,.115)
            # Preserve accents. Shorten the loaded leg to let the free foot approach the floor.
            depth=(.019+.043*activity+.015*impact+.029*load+.012*ramp(gap[:,1-j]/s,.005,.04))
            depth*=s*w['compression']
            pressure=ramp(gap[:,j]/s,.005,.043)
            depth*=1-.62*pressure
            blend=window*soften(depth,2.4*f)
            # Solve the linkage in pole-offset space; the limiting foot defines ground height.
            radial=offset+blend[:,None]*direction
            rho=length(radial)
            total=np.sqrt(u*u-rho*rho)+np.sqrt(v*v-rho*rho)
            horizontal=length((target-H1)[:,:2])
            vertical=np.sqrt(np.maximum(0,total**2-horizontal**2))
            allowed=H1[:,2]-target[:,2]-vertical+gap[:,j]
            limits.append(allowed)
            flexion[side]=(target,direction,blend,vertical)
        # Smooth the surplus ground clearance over time. Reallocate part of it
        # to the loaded leg, up to a soft ~24 degree bend; keep the residual visible.
        if settle:
            for j,side in enumerate('LR'):
                h,k,a,H1,_=legs[side]
                target,direction,blend,vertical=flexion[side]
                u,v=length(k-h),length(a-k)
                axis=unit(a-h)
                offset=k-h-dot(k-h,axis)[:,None]*axis
                surplus=soften(np.maximum(0,limits[1-j]-limits[j]),2.15*f)
                rate=ramp(surplus/s,.001,.021)
                room=np.sqrt(np.maximum(0,blend**2+.38*s*surplus))
                boost=soften((np.minimum(.1*s,room)-blend)*rate,1.7*f)
                blend=blend+settle*window**2*boost
                rho=length(offset+blend[:,None]*direction)
                total=np.sqrt(u*u-rho*rho)+np.sqrt(v*v-rho*rho)
                vertical=np.sqrt(total**2-length((target-H1)[:,:2])**2)
                flexion[side]=(target,direction,blend,vertical)
            limits=[legs[q][3][:,2]-flexion[q][0][:,2]-flexion[q][3]+gap[:,j] for j,q in enumerate('LR')]
        drop=np.minimum.reduce(limits)
        # Only lift the whole figure as much as necessary to keep the lowest sole grounded.
        # Smooth the supported height through a foot switch without pushing through the plane.
        soft=soften(H[:,2]-drop,.9*f)
        lift=np.clip(soft-(H[:,2]-drop),0,.002*s)*window*w['fluidity']
        translate[:,2]=-drop+lift
    else:
        need=np.maximum.reduce(required)
        vertical=w['compression']*s*(.006+.010*activity+.005*ramp(abs(diff(t.load))*f,0,.11))
        drop=vertical*ease+np.minimum(np.maximum(need,0),.023*s)
        drop=soften(drop,1.45*f)*ease
        drop=np.maximum(drop,np.minimum(need+.003*s*w['compression'],.020*s)*ease)
        translate[:,2]=-np.minimum(.037*s,drop)
    if adaptive and not np.isfinite(drop).all():raise ValueError("Invalid link geometry")
    # The two spine branches share a pivot above the actual hip midpoint.
    root=translate+H-p['pelvis']-turn(pelvis,H-p['pelvis'])
    for side,(h,k,a,H1,ankle) in legs.items():
        H1=H1+Z*translate[:,2:3]
        if adaptive:
            ankle,pole,steering,vertical=flexion[side]
            ankle[:,2]=H1[:,2]-vertical
        else:
            # If a target is unreached, preserve the source foot orientation and soften the miss.
            toe=unit((p['toe'+side]-a)*[1,1,0])
            pole=unit(.47*toe+.53*F)
            flex=length(h-k)+length(k-a)-length(ankle-H1)
            steering=(.014*w['compression']*ease+.1*ramp(flex/s,.00005,.006)*ease)*s
        femur,tibia,K,A=two_link(h,k,a,H1,ankle,pole,steering)
        for name,before,after in [('hip',pelvis,femur),('knee',femur,tibia),('ankle',tibia,I)]:
            delta[name+side]=after
            parent[name+side]=before
    # World correction -> parent space -> existing local Blender basis (quaternion WXYZ).
    channels={}
    for key,after in delta.items():
        R=t.R[key]
        dq=T(R)@T(parent[key])@after@R
        q=Rotation.from_quat(np.roll(t.Q[key],-1,axis=1))*Rotation.from_matrix(dq)
        channels[key]=continuous(np.roll(q.as_quat(),1,axis=1))
    basis=t.R['root']@t.rest['root'][:3,:3].T@t.rest['center'][:3,:3]
    channels['center']=t.rig['locations'][:,list(t.rig['names']).index('center')]+turn(T(basis),root)
    return channels
