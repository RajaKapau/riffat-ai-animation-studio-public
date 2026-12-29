"""Private single-RTX sequence controller. No provider credentials or remote operations."""
import argparse,sys,subprocess,json,shutil,time,statistics,math,os,fcntl
from pathlib import Path
from media import ROOT,CFG,sha,atomic,require,missing,encode,validate_movie,cv
from performance import thread_budget, milestones

PROFILES=json.loads((ROOT/'presets/profiles.json').read_text())
LOCAL=ROOT/'.tools/blender-4.3.2-linux-x64/blender'
SIZE=(CFG['width'],CFG['height'])
N=CFG['frames']
def package(root=ROOT):
    manifest=root/'SHA256SUMS.txt'
    entries=set()
    for line in manifest.read_text().splitlines():
        h,name=line.split('  ',1)
        p=root/name
        require(name not in entries and p.resolve().is_relative_to(root) and
                p.is_file() and not p.is_symlink() and sha(p)==h,'Checksum failed '+name)
        entries.add(name)
    required={'Scene.blend',CFG['audio'],'PRODUCTION_CONFIG.json','scripts/run.py',
              'scripts/worker.py','scripts/performance.py','scripts/media.py','presets/profiles.json'}
    required.update(f"{CFG['background']}/{i:04}.webp" for i in range(1,N+1))
    require(required<=entries and len([x for x in entries if x.startswith('textures/')])==27,'Incomplete package')
    return sha(manifest)

def smi(cols):
    return subprocess.check_output(['nvidia-smi','--query-gpu='+cols,'--format=csv,noheader,nounits'],
                                   text=True,timeout=8).strip().splitlines()

def environment(cpu,need_gpu,rendering):
    for exe in ('ffmpeg','ffprobe'):
        require(shutil.which(exe),exe+' required')
    codecs=subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],stderr=subprocess.STDOUT,text=True)
    require('libx264' in codecs and ' aac ' in codecs,'FFmpeg x264/AAC required')
    free=shutil.disk_usage(ROOT).free
    print('Free GiB',round(free/2**30,2))
    require(free>=(8 if rendering else 1)*2**30,'Insufficient disk')
    if not need_gpu and not cpu:return None
    exe=str(LOCAL) if LOCAL.exists() else 'blender'
    require(subprocess.check_output([exe,'--version'],text=True).splitlines()[0]=='Blender 4.3.2','Use Blender 4.3.2')
    if need_gpu:
        rows=smi('name,driver_version,memory.total,memory.free')
        require(len(rows)==1,'Expose exactly one NVIDIA RTX via the instance template')
        name,driver,total,avail=map(str.strip,rows[0].split(','))
        require('RTX' in name.upper() and int(driver.split('.')[0])>=535,'Use current RTX driver >=535')
        print('GPU',name,'driver',driver,'MiB total/free',total,avail,flush=True)
        if int(total)<15000:print('WARNING <16 GB nominal. Benchmark VRAM first.')
    return exe

def report(events,measurements,rate,count=N):
    rows=[]
    ready=next(i for i in events if i['event']=='ready')
    for e in events:
        if e['event']=='start':start=e['time']
        if e['event']!='frame':continue
        samples=[v for v in measurements if start<=v[0]<=e['time']]
        util=[v[2] for v in samples if v[2] is not None]
        rows.append(dict(e,peak_MiB=max((v[1] for v in samples),default=None),
                         utilization_pct=statistics.mean(util) if util else None))
    # Charge the cold first frame only once per Blender process.
    warm=statistics.mean(x['total_s'] for x in (rows[1:] or rows))
    secs=ready['init_s']+rows[0]['total_s']+warm*(count-1)
    return dict(ready=ready,frames=rows,warm_mean_s=warm,projection_frames=count,peak_MiB=max((v[1] for v in measurements),default=None),
                estimated_hours=secs/3600,rate_per_hour=rate,
                estimated_cost=None if rate is None else rate*secs/3600)

def worker(exe,folder,job,rate):
    events=folder/'events.jsonl'
    offset=events.stat().st_size if events.exists() else 0
    path=folder/'job.json'
    atomic(path,json.dumps(dict(job,folder=str(folder),python=sys.executable,start=time.time())))
    cmd=[exe,'-b','--factory-startup','--disable-autoexec',ROOT/'Scene.blend','--python-exit-code','1',
         '-P',ROOT/'scripts/worker.py','--',path]
    samples=[]
    with (folder/'blender.log').open('ab') as log:
        log_offset=log.tell()
        env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
        with subprocess.Popen(cmd,stdout=log,stderr=log,env=env) as proc:
            try:
                while proc.poll() is None:
                    if not job['cpu']:
                        try:
                            mem,u=smi('memory.used,utilization.gpu')[0].split(',')
                            samples.append((time.time(),int(mem),int(u) if u.strip().isdigit() else None))
                        except (ValueError,IndexError,subprocess.SubprocessError):pass
                    time.sleep(.5)
            except BaseException:
                proc.terminate()
                raise
            require(proc.returncode==0,'Blender failed. See '+str(folder/'blender.log'))
    run=[json.loads(line) for line in events.read_bytes()[offset:].splitlines()]
    require(run[-1]['event']=='finished' and [e['frame'] for e in run if e['event']=='frame']==job['ids'],'Interrupted worker')
    if job['ids']:
        result=report(run,samples,rate,len(job['ids']) if job['sequence'] else N)
        with (folder/'blender.log').open('rb') as log:
            log.seek(log_offset)
            stages=milestones(line.decode(errors='replace') for line in log)
        for frame in result['frames']:
            frame['blender_log_s']=stages.get(frame['frame'],{})
        if job['cpu']:
            result={k:result[k] for k in ('ready','frames')}
        else:
            require(result['peak_MiB'] is not None,'VRAM telemetry unavailable. Check nvidia-smi.')
        atomic(folder/'report.json',json.dumps(result,indent=2))
        print(json.dumps(result,indent=2))
    else:print(run[0])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('command',choices=['setup','preflight','smoke','benchmark','render','resume','encode','verify'])
    ap.add_argument('--profile',choices=PROFILES,default=CFG['default'])
    ap.add_argument('--compare',action='store_true')
    ap.add_argument('--device',choices=['auto','optix','cuda'],default=CFG['performance']['device'])
    ap.add_argument('--rate',type=float)
    ap.add_argument('--threads',type=int,default=CFG['performance']['threads'],help='0 uses CPU affinity and cgroup quota')
    ap.add_argument('--no-persistent',action='store_true')
    media=ap.add_mutually_exclusive_group()
    media.add_argument('--reuse-media',dest='reuse',action='store_true',help='Experimental CPU compositor reuse')
    media.add_argument('--single-use-media',dest='reuse',action='store_false')
    ap.set_defaults(reuse=CFG['performance']['reuse_media'])
    ap.add_argument('--hq',action='store_true')
    ap.add_argument('--cpu',action='store_true',help='setup or preflight only')
    a=ap.parse_args()
    cmd=a.command
    require(not a.compare or cmd=='benchmark','--compare requires benchmark')
    require(not a.cpu or cmd in ('setup','preflight'),'--cpu only for setup/preflight')
    require(a.rate is None or (math.isfinite(a.rate) and a.rate>=0),'Invalid rate')
    cpu=a.cpu or cmd=='smoke'
    full=cmd in ('render','resume')
    pre=cmd in ('preflight','setup')
    bench=cmd=='benchmark'
    threads=None if a.threads is None else thread_budget(a.threads)
    fingerprint=package()
    print('Package OK',fingerprint,flush=True)
    exe=environment(cpu,not cpu and (full or bench or pre),full)
    for tag in (['standard','high'] if a.compare else [a.profile]):
        size=(216,384) if cpu else SIZE
        kind='smoke' if cpu else 'preflight' if pre else 'benchmark' if bench else 'sequence'
        folder=ROOT/'render'/kind/tag
        folder.mkdir(exist_ok=True,parents=True)
        key=f'{fingerprint}-{tag}-{kind}'
        all_ids=[] if pre else [351] if cpu else CFG['benchmark'] if bench else list(range(1,N+1))
        bad=missing(folder,key,size,all_ids) if full or cmd=='verify' else []
        if full or cmd=='verify':print(tag,kind,'missing or invalid',len(bad),bad[:15],flush=True)
        if cmd=='verify':
            require(not bad,'Run resume')
            for name in ('Final','Final-HQ'):
                mp=folder/(name+'.mp4')
                if mp.exists() or mp.with_suffix('.mp4.sha256').exists():
                    require(mp.with_suffix('.mp4.sha256').read_text().split()==[sha(mp),mp.name],'MP4 checksum')
                    validate_movie(mp,size,N,CFG['fps'])
            print('Sequence verified')
        elif cmd=='encode':
            start=time.monotonic()
            encode(folder,key,size,N,CFG['fps'],ROOT/CFG['audio'],a.hq)
            print('Encode including verification (s)',time.monotonic()-start)
        else:
            ids=bad if full else all_ids
            if full and not ids:print('Sequence complete. Use encode.');continue
            worker(exe,folder,dict(cpu=cpu,sequence=full,threads=threads,
                persistent=CFG['performance']['persistent'] and not a.no_persistent,
                reuse=a.reuse,profile=tag,ids=ids,size=size,key=key,
                devices=CFG['devices'] if a.device=='auto' else [a.device.upper()]),a.rate)
            require(not missing(folder,key,size,all_ids),'Invalid output. Inspect log and resume.')
        print('OK',folder)

if __name__=='__main__':
    (ROOT/'render').mkdir(exist_ok=True)
    with (ROOT/'render/.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
