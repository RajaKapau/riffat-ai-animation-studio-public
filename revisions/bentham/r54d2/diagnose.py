"""Geometry-only motion maps, normal pass and visibility proxy comparison."""
from review import *
from soft import response
from scipy.signal import find_peaks
from framing import local as eye_space,screen
def chart(Y,i,c,kind,val=None):
    # Painter order only for this isolated audit patch. No camera occlusion claim.
    mask=np.any(ch[T]>0,1)
    t=T[mask]
    pt=eye_space(Y[i:i+1],c[None])[0]
    xy=screen(pt[None],c[None],.5625,np.zeros(1))[0]*[360,640]
    depth=pt[t,2].mean(1)
    a,b,d=pt[t].transpose(1,0,2)
    n=np.cross(b-a,d-a)
    n/=np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True))
    if kind=='normal':color=127.5+126*n[:,::-1]
    else:
        scalar=np.zeros(len(Y[i]));scalar[ids]=val
        color=cv.applyColorMap(np.clip(scalar[t].mean(1)*170,0,255).astype('u1'),cv.COLORMAP_TURBO).reshape(-1,3)
    img=np.full((640,360,3),(42,32,30),'u1')
    for j in np.argsort(-depth):
        cv.fillConvexPoly(img,np.rint(xy[t[j]]*16).astype('i'),color[j].astype(int).tolist(),shift=4)
    return img[186:536]
if mode=='maps':
    rows=[]
    for angle in [0,-42,85]:
        i=196;c=view(i,angle,.60);row=[]
        for tag,Y in zip('ABCD',V):
            x=local(M,Y[:,ids])
            rms=np.sqrt(np.mean(np.sum((x-local(M,X[:,ids]))**2,axis=-1),0))*1000
            row.append(title(chart(Y,i,c,'heat',rms),tag+'   /   '+str(angle)+' deg'))
        rows.append(np.hstack(row))
    key=cv.applyColorMap(np.linspace(0,255,1440).astype('u1')[None].repeat(12,0),cv.COLORMAP_TURBO)
    cv.imwrite(str(out/'Coverage.png'),np.vstack([*rows,title(key,'D2 - A    /    RMS mm     0  (blue)        0.75  (green)        1.50+  (red)')]))
    rows=[]
    for i in [60,196,349]:
        row=[]
        for angle in [-42,85]:
            c=view(i,angle,.60)
            for tag,Y in [('A',X),('D',V[-1])]:
                row.append(title(chart(Y,i,c,'normal'),f'{tag}     F{i+1:03}    /    {angle} deg'))
        rows.append(np.hstack(row))
    cv.imwrite(str(out/'Normals.png'),np.vstack(rows))
if mode=='collision':
    Z=np.load(w/'Release.npy','r')
    areas=[np.loadtxt(w/'qc'/f'h1-area-{k}.csv',delimiter=',') for k in ('A','clearance')]
    vid=Film(out/'06-Contact.mp4',720,624)
    for i in [*range(200,237),*range(298,337),*range(452,487)]:
        row=[]
        for tag,Y,arr in zip(['H1','Clearance'],[X,Z],areas):
            pivot=M[i,229,:3,3]
            B=camera_basis(145,-8)
            lens=1.45
            c=np.r_[pivot+B[2]*lens*.62,B.ravel(),lens,0,0]
            pic=r.draw(Y[i],i,c)[60:582]
            panel=title(pic,f'F{i+1:03}    {tag}    /    cm2')
            panel=cv.copyMakeBorder(panel,0,70,0,0,cv.BORDER_CONSTANT,value=(49,34,33))
            for k,yy,col,name in [(0,578,(172,120,243),'Hit'),(2,607,(166,215,81),'View')]:
                v=arr[i,k];cv.rectangle(panel,(136,yy-9),(136+int(v),yy),col,-1)
                cv.putText(panel,f'{name} {v:.1f}',(10,yy),cv.FONT_HERSHEY_SIMPLEX,.51,col,1,cv.LINE_AA)
            row.append(panel)
        vid.put(np.hstack(row))
    vid.end()
