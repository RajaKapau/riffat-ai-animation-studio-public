from pathlib import Path
import sys,hashlib
src=Path(sys.argv[1]);dest=src.parent/'D2-Parts';dest.mkdir(exist_ok=True)
with src.open('rb') as f:
    i=0
    while piece:=f.read(28*1024**2):
        i+=1
        (dest/(src.name+f'.{i:03d}')).write_bytes(piece)
h=hashlib.sha256()
for j in range(i):h.update((dest/(src.name+f'.{j+1:03d}')).read_bytes())
with src.open('rb') as f:assert h.digest()==hashlib.file_digest(f,'sha256').digest()
print(i, h.hexdigest())
