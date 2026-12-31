import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixtures import blueprint
from studio import bust, render
from adapter import build
import bpy

folder = Path(sys.argv[-1])
folder.mkdir()
bp = blueprint('medium')
head,mat = bust(bp)
for name in ('basic','layered','hybrid'):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    if name=='basic':
        bp['locks'] = [q for q in bp['locks'] if q['layer']==0]
    else:
        bp = blueprint('medium')
    build(head,None,bp,'C','native','hybrid' if name=='hybrid' else 'mesh',mat,
          collection=coll,tessellation=dict(segments=10,section=6) if name=='basic' else {})
    render(folder,name)
    coll.hide_render = True
