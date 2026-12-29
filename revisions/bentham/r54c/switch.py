"""Save a variant beside the original, only if the destination does not exist."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from edit import b,select
mode=sys.argv[-1]
select(mode)
dest=Path(b.data.filepath).with_name(mode+'.blend')
if dest.exists():raise FileExistsError(dest)
b.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)
