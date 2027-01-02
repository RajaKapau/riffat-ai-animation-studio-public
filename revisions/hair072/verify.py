"""Read back all baked poses using the HAIR-07.1 mesh checks."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair071'))
from contacts import evaluate,inspect
from scene import bake

KEYS=('C4','C5','C6')
if __name__=='__main__':
    root=Path(sys.argv[1])/'play'
    for key in sys.argv[2:]:
        if key=='inspect':
            inspect(root,KEYS,'C4',{'face':[0]})
            rows=json.loads((root/'surface.json').read_text())
            assert len(rows)==151
            for k in KEYS:
                assert max(r[k]['root_mm'] for r in rows.values())<.02
                assert not any(r[k]['eyes']['new_vs_pose'] for r in rows.values())
        elif key in KEYS:
            bake(root,key,markers=[(122,'NewYear67 • separate clip')])
            evaluate(root,key,KEYS)
        else:
            raise ValueError(key)
