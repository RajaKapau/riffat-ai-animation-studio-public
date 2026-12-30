"""R6.1 SHA-bound receipts adapted to native PNGs and zero-based silent video."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from PIL import Image


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def atomic(path,body):
    tmp = path.with_suffix('.part'+path.suffix)
    tmp.write_text(body)
    tmp.replace(path)


def png(path,size):
    try:
        require(not path.is_symlink(),'Symlink')
        with Image.open(path) as im:
            require(im.format=='PNG' and im.mode=='RGB' and im.size==size,'Bad PNG')
            im.verify()
        with Image.open(path) as im:
            im.load()
            require(any(hi-lo>10 for lo,hi in im.getextrema()),'Blank PNG')
        return True
    except (OSError,ValueError,SyntaxError):
        return False


def missing(folder,key,size,n):
    result = []
    for i in range(n):
        p = folder/f'{i:04}.png'
        receipt = p.with_suffix('.sha256')
        try:
            tokens = receipt.read_text().split()
            if len(tokens)==3 and tokens[1]!=key:
                raise RuntimeError('Foreign sequence receipt '+str(receipt))
            if tokens==[sha(p),key,p.name] and png(p,size):
                continue
        except (OSError,UnicodeError):
            pass
        result.append(i)
    return result


def accept(plate,dest,size,key):
    require(png(plate,size),'Image decode, dimensions or range failed')
    plate.replace(dest)
    atomic(dest.with_suffix('.sha256'),f'{sha(dest)}  {key}  {dest.name}\n')


def verify_video(path,size,n,fps):
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                                               '-of','json',path]))
    v, = info['streams']
    require((v['codec_name'],v['pix_fmt'],v['width'],v['height'],int(v['nb_frames']),
             v['avg_frame_rate'],v['color_space'])==('h264','yuv420p',*size,n,f'{fps}/1','bt709'),
            'Unexpected streams, rate, count or geometry')
    require(abs(float(v['start_time']))<.001 and abs(float(v['duration'])-n/fps)<.001,'Timing')
    with path.open('rb') as f:
        h = f.read(1024**2)
        require(b'moov' in h and h.index(b'moov')<h.index(b'mdat'),'Faststart')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',path,'-f','null','-'],check=True)


def encode(folder,key,size,n,fps,settings):
    require(not missing(folder,key,size,n),'Incomplete or corrupt sequence')
    temp = folder.parent/'Final.part.mp4'
    out = folder.parent/'Final.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate',str(fps),
                    '-start_number','0','-i',folder/'%04d.png','-frames:v',str(n),'-an',
                    '-c:v',settings['codec'],'-preset',settings['preset'],'-crf',str(settings['crf']),
                    '-vf','scale=out_color_matrix=bt709,format='+settings['format'],
                    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                    '-movflags','+faststart',temp],check=True)
    verify_video(temp,size,n,fps)
    temp.replace(out)
    atomic(out.with_suffix('.mp4.sha256'),sha(out)+'  '+out.name+'\n')
    return out
