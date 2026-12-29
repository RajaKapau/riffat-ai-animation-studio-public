"""On-demand immutable snapshots. Private plans and receipts live outside Git."""
import argparse, datetime, hashlib, json, os, re, subprocess, tempfile
from pathlib import Path

ROOT='Riffat_AI_Animation_Studio'
FOLDERS=['%02d_%s'%(i,x) for i,x in enumerate(
    'Original_Assets References Blender_Checkpoints Visual_Reviews Knowledge_Base Recovery_Packages Final_Production AI_Handoff Manifests'.split(),1)]

def digest(f):
    with f.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()

def plan(items):
    seen={}
    for x in items:
        f=Path(x['source']).resolve(strict=True)
        h=digest(f)
        if h in seen:
            seen[h]['duplicates'].append(f.name)
            continue
        if not 1<=x['folder']<=9 or not re.fullmatch('[0-9a-f]{40}',x['commit']):
            raise ValueError('Invalid checkpoint')
        for k in ('character','phase'):
            if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]*',x[k]):raise ValueError(k)
        dest='/'.join([FOLDERS[x['folder']-1],x['character'],x['phase'],h[:16],f.name])
        seen[h]=dict(id=h,filename=f.name,phase=x['phase'],character=x['character'],
                     candidate=x['candidate'],commit=x['commit'],size=f.stat().st_size,sha256=h,
                     location=dest,source=str(f),duplicates=[],upload='pending',verification='pending',
                     recovery='pending',timestamp_basis='source_mtime',
                     created=datetime.datetime.fromtimestamp(f.stat().st_mtime,datetime.timezone.utc).isoformat())
    if not seen:raise ValueError('No inputs')
    return list(seen.values())

def rc(*args):
    p=subprocess.run(['rclone','--retries','3','--low-level-retries','5',*args],capture_output=True)
    if p.returncode:raise RuntimeError(f'rclone {args[0]} failed ({p.returncode})')
    return p.stdout

def check(remote,row,target=None):
    info=json.loads(rc('lsjson','--stat','--hash',remote))
    if info['Size']!=row['size']:raise ValueError('size mismatch')
    if target and target.exists():
        if digest(target)!=row['sha256']:raise ValueError('restore conflict')
    h=hashlib.sha256()
    md=hashlib.md5(usedforsecurity=False)
    with tempfile.TemporaryDirectory(dir=target.parent if target else None) as d:
        with subprocess.Popen(['rclone','cat',remote],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as p:
            with open(Path(d)/'data' if target else os.devnull,'wb') as f:
                while chunk:=p.stdout.read(1024**2):
                    h.update(chunk)
                    md.update(chunk)
                    f.write(chunk)
            if p.wait() or h.hexdigest()!=row['sha256']:raise ValueError('remote SHA-256 mismatch')
        if info.get('Hashes',{}).get('md5',md.hexdigest())!=md.hexdigest():raise ValueError('MD5 mismatch')
        if target and not target.exists():os.link(Path(d)/'data',target)

def write(path,value):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(value,indent=2,ensure_ascii=False))
    temp.replace(path)

def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['plan','upload','verify','list','restore'])
    parser.add_argument('file',type=Path)
    parser.add_argument('--local',type=Path,help='Local test destination only')
    parser.add_argument('--dest',type=Path,required=True)
    args=parser.parse_args()
    folder=args.dest.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    local=args.local is not None
    root=(str(args.local.resolve())+'/' if local else 'riffat:')+ROOT+'/'
    if args.action=='list':
        print(rc('lsf','-R',root).decode())
        return
    data=json.loads(args.file.read_text())
    if args.action=='plan':
        rows=plan(data)
        write(folder/'plan.json',rows)
        print(len(rows),sum(x['size'] for x in rows))
        return
    if not data:raise ValueError('empty manifest')
    if args.action=='upload':
        for group in FOLDERS:rc('mkdir',root+group)
    for row in data:
        loc=row['location']
        if Path(loc).is_absolute() or '..' in Path(loc).parts or Path(loc).name!=row['filename']:
            raise ValueError('unsafe location')
        remote=root+loc
        row.update(backend='test' if local else 'drive',verification='pending',recovery='pending')
        try:
            if args.action=='upload':
                src=Path(row['source'])
                if digest(src)!=row['sha256']:raise ValueError('source changed')
                rc('copyto',str(src),remote,'--immutable','--checksum')
                row['upload']='stored'
            target=None
            if args.action=='restore':
                target=folder/loc
                if not target.resolve().is_relative_to(folder):raise ValueError('unsafe destination')
                target.parent.mkdir(parents=True,exist_ok=True)
            check(remote,row,target)
            row['verification']='verified'
            if target:row['recovery']='verified'
        except Exception:
            row['verification']='FAILED'
            print('Failed',row['id'])
            raise
        finally:write(folder/'receipt.json',data)
    if args.action=='upload':
        public=[{k:v for k,v in x.items() if k not in ('source','duplicates')} for x in data]
        f=folder/'recovery.json'
        write(f,public)
        remote=root+FOLDERS[-1]+'/'+digest(f)+'.json'
        rc('copyto',str(f),remote,'--immutable','--checksum')
        check(remote,dict(size=f.stat().st_size,sha256=digest(f)))
        print('Manifest verified',digest(f))

if __name__=='__main__':main()
