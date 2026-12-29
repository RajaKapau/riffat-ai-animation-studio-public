"""Validate and composite a completed Cycles PNG. Keep the E.2 shadow and grade."""
from pathlib import Path
import time, json, hashlib, sys, subprocess, os
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/'PRODUCTION_CONFIG.json').read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as src:
        for buf in iter(lambda:src.read(1024**2),b''):
            h.update(buf)
    return h.hexdigest()

def require(ok,msg):
    if not ok:raise ValueError(msg)

def atomic(p,data):
    tmp=p.with_suffix('.part'+p.suffix)
    tmp.write_text(data)
    tmp.replace(p)

def good(p,key,size):
    try:
        if p.is_symlink() or not p.is_file():return False
        if p.with_suffix('.sha256').read_text().split()!=[sha(p),key,p.name]:return False
        a=cv.imread(str(p),cv.IMREAD_UNCHANGED)
        return a is not None and a.shape==(size[1],size[0],3) and a.dtype==np.uint8
    except (OSError,cv.error,UnicodeError):
        return False

def missing(folder,key,size,ids):
    return [i for i in ids if not good(folder/f'{i:04}.png',key,size)]

def merge(bg,rgb,a):
    h,w=a.shape[:2]
    if w*16!=h*9:raise ValueError('Use 9:16 images')
    mask=np.clip(np.rint(255*a),0,255).astype('u1')
    alpha=cv.resize(mask,(135,240),interpolation=cv.INTER_AREA)
    sh=cv.warpAffine(cv.GaussianBlur(alpha,(17,17),3.6),np.float32([[4,0,8],[0,4,14]]),(540,960))
    shaded=cv.subtract(bg,cv.merge([sh//22,sh//10,sh//12]))
    back=cv.resize(shaded,(w,h),interpolation=cv.INTER_CUBIC)
    return np.clip(np.rint(255*rgb[:,:,::-1]*a+back*(1-a)),0,255).astype('u1')

def compose(plate,out,bg,size,key):
    start=time.perf_counter()
    rgba=cv.imread(str(plate),cv.IMREAD_UNCHANGED)
    require(rgba is not None and rgba.shape==(size[1],size[0],4) and rgba.dtype==np.uint16,'Invalid RGBA16 plate')
    require(rgba[:,:,3].min()==0 and rgba[:,:,3].max()==65535,'Check film transparency')
    x=rgba.astype('f')/65535.
    temp=out.with_suffix('.part.png')
    require(bg is not None and bg.shape==(960,540,3),'MG-B')
    pixels=merge(bg,x[:,:,2::-1],x[:,:,3:])
    merged=time.perf_counter()
    require(cv.imwrite(str(temp),pixels),'Write failed')
    temp.replace(out)
    atomic(out.with_suffix('.sha256'),f'{sha(out)}  {key}  {out.name}\n')
    require(good(out,key,size),str(out))
    return dict(read_merge_s=merged-start,png_receipt_s=time.perf_counter()-merged)

def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams']

def validate_movie(p,size,n,fps):
    streams=probe(p)
    v,a=streams
    require((v['codec_name'],v['pix_fmt'],v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])==
            ('h264','yuv420p',*size,n,f'{fps}/1'),'Video parameters')
    require(a['codec_name']=='aac' and all(abs(float(t['start_time']))<.001 and
            abs(float(t['duration'])-n/fps)<.025 for t in streams),'A/V duration or start')
    with p.open('rb') as f:
        header=f.read(2**20)
    require(b'moov' in header and (b'mdat' not in header or header.index(b'moov')<header.index(b'mdat')),'faststart')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',p,'-f','null','-'],check=True)

def encode(folder,key,size,n,fps,wav,hq):
    require(not missing(folder,key,size,range(1,n+1)),'Missing or corrupt PNGs. Run resume.')
    out=folder/('Final-HQ.mp4' if hq else 'Final.mp4')
    temp=out.with_suffix('.part.mp4')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate',str(fps),'-start_number','1',
        '-i',str(folder/'%04d.png'),'-i',wav,'-map','0:v:0','-map','1:a:0','-t',f'{n/fps:.9f}',
        '-c:v','libx264','-preset','slow' if hq else 'medium','-crf','14' if hq else '17',
        '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-c:a','aac','-b:a','320k' if hq else '256k','-ar','48000',
        '-movflags','+faststart',temp],check=True)
    validate_movie(temp,size,n,fps)
    temp.replace(out)
    atomic(out.with_suffix('.mp4.sha256'),sha(out)+'  '+out.name+'\n')
    print(out,sha(out))
    return out

def request(args):
    plate,out,idx,w,h,key=args
    bg=cv.imread(str(ROOT/CFG['background']/f'{int(idx):04}.webp'))
    return compose(Path(plate),Path(out),bg,(int(w),int(h)),key)

if __name__=='__main__':
    if sys.argv[1:]==['--stream']:
        for line in sys.stdin:
            print(json.dumps(request(json.loads(line))),flush=True)
    else:
        print(json.dumps(request(sys.argv[1:])))
