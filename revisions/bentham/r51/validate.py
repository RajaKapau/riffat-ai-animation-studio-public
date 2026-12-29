"""Check controlled renders, metadata and motion signatures. No visual score."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image
from metadata import load,sha
d=Path(__file__).resolve().parent
w=Path(sys.argv[1])
base=load(w/'base.json')
profile=load(d/'bentham-v1.json')
for v in ('B','Csafe'):
    assert load(w/f'{v}.json')==base
    assert load(w/v/'assignments.json')==load(d/'mappings.json')
for v in ('B','C'):
    with Image.open(w/'reproduced'/f'studio_0_{v}.png') as a, Image.open(w/'plates'/f'studio_0_{v}.png') as b:
        assert a.size==b.size and a.tobytes()==b.tobytes()
slots=load(d.parent/'r5/evidence/pmx_slots.json')[1:]
assert {row[0]:row[1] for row in slots}=={k:v[0] for k,v in profile['materials'].items()}
audit=load(d/'metadata.json')
assert len(audit['materials'])==24 and len(audit['textures'])==54
for row in slots:
    mat=[m for k,m in audit['materials'].items() if k.endswith('/'+row[1])]
    assert len(mat)==1
    tex=mat[0]['bindings'].get('BaseMap')
    assert (row[2]==-1 and not tex) or (tex+'.png'==load(d.parent/'r5/evidence/pmx_textures.json')[row[2]])
results={}
for folder,size,lights,ids in [('plates',(608,760),('studio','dusk'),range(6)),('hires',(1080,1350),('studio',),(0,3))]:
    for light in lights:
        for i in ids:
            hashes=[]
            for v in 'ABC':
                file=w/folder/f'{light}_{i}_{v}.png'
                with Image.open(file) as im:
                    assert im.size==size
                    rgb=im.convert('RGB')
                    assert all(a<b for a,b in rgb.getextrema())
                    h=hashlib.sha256(rgb.tobytes()).hexdigest()
                    hashes.append(h)
                    results[str(file.relative_to(w))]=dict(rgb=h,any_channel_255=sum(255 in p for p in rgb.get_flattened_data())/float(size[0]*size[1]))
            assert len(set(hashes))==3
print(json.dumps(dict(frame_hashes={k:v for k,v in base.items() if k.endswith('_575')},
    tested=['base','B','Csafe'],pose_count=575,repeated_portrait_max_channel_error=0,
    pixel_hashes=results),indent=2))
