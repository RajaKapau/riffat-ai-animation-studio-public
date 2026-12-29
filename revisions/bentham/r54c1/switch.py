"""CU letter first, NC second. Example: -- BC clean."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import build,b
w=Path(b.data.filepath).parent
pair,mode=sys.argv[-2:]
assert mode in ['clean','integrated']
build(w,pair,mode=='clean',w/(pair+'-'+mode+'.blend'))
