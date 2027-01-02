from studio import read,write,prepare,Path,sys,bpy
from plates import load
from head import apply
from integrity import frozen,signature


def opening(root,k):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return load(root/(k+'.blend'),read(root/'mapping.json'))


def build(root,k):
    if k not in ('B','C'):
        raise ValueError(k)
    cfg=read(root/'head.json')
    s,o=opening(root,'A')
    apply(o,cfg,k)
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(k+'.blend')),compress=True)


def verify(root):
    p=read(root/'head.json')
    s,o=opening(root,'A')
    base=frozen(o,s)
    graphs={'A':signature(o)}
    for k in 'BC':
        s,o=opening(root,k)
        data=frozen(o,s)
        assert base==data,[key for key in base if data[key]!=base[key]]
        graphs[k]=signature(o)
        assert {i for i,(a,b) in enumerate(zip(graphs['A'],graphs[k],strict=True)) if a!=b}==set(p['slots'].values())
        apply(o,p,'A')
        assert signature(o)==graphs['A']
        s,o=opening(root,'A')
        apply(o,p,k)
        assert signature(o)==graphs[k]
        print(k,'PASS restore, reload, rebuild and preservation')
    assert graphs['B']!=graphs['C']
    write(root/'integrity.json',dict(base=base,graphs=graphs,blender=bpy.app.version_string))


if __name__=='__main__':
    for k in sys.argv[2:]:
        root=Path(sys.argv[1]).resolve()
        verify(root) if k=='check' else build(root,k)
