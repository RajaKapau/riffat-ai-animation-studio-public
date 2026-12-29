"""Resolve Unreal material metadata against local PNG files, never follow JSON paths."""
from pathlib import Path
import json,hashlib

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def index(root):
    files={}
    for p in sorted((root/'Textures').rglob('*.png')):
        if not p.resolve().is_relative_to(root.resolve()) or p.stem in files:
            raise ValueError(p)
        files[p.stem]=p
    mats={}
    for p in sorted((root/'Materials').rglob('*.json')):
        key=p.relative_to(root/'Materials').with_suffix('').as_posix()
        data=load(p)
        mats[key]=(data['Parameters'],{k:v.split('/')[-1].split('.')[0] for k,v in data['Textures'].items()})
    return files,mats

def resolve(files,refs,aliases):
    return {role:next(files[refs[k]] for k in names if refs.get(k) in files)
            for role,names in aliases.items() if any(refs.get(k) in files for k in names)}

def report(root,out):
    from PIL import Image,ImageStat
    files,mats=index(root)
    for other in sorted(root.parent.iterdir()):
        if other!=root and (other/'Materials').is_dir():
            extra,sub=index(other)
            if files.keys() & extra.keys():
                raise ValueError("Ambiguous texture name")
            files.update(extra)
            mats.update({other.name+'/'+k:v for k,v in sub.items()})
    images={}
    for k,p in files.items():
        with Image.open(p) as im:
            st=ImageStat.Stat(im)
            images[k]=dict(size=im.size,mode=im.mode,mean=[round(v,2) for v in st.mean],ranges=im.getextrema(),sha256=sha(p))
    docs={}
    for name,(params,refs) in mats.items():
        docs[name]=dict(bindings={k:v for k,v in refs.items() if not k.startswith('T_')},
          unresolved=sorted(set(refs.values())-files.keys()),scalars=len(params.get('Scalars',{})),
          colors=len(params.get('Colors',{})),switches=len(params.get('Switches',{})),
          blend=params.get('BlendMode'),shading=params.get('ShadingModel'))
    out.write_text(json.dumps(dict(materials=docs,textures=images),indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    import sys
    report(*map(Path,sys.argv[1:]))
