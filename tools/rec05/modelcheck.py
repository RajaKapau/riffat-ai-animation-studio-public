import ctypes as c,sys,hashlib,json
from pathlib import Path
lib=c.CDLL("libarchive.so.13")
p=c.c_void_p
def fn(name,t,*a):
 f=getattr(lib,'archive_'+name);f.restype=t;f.argtypes=a;return f
arc=fn('read_new',p)()
for key in ['filter_all','format_7zip']:assert fn('read_support_'+key,c.c_int,p)(arc)==0
assert fn('read_open_filename',c.c_int,p,c.c_char_p,c.c_size_t)(arc,sys.argv[1].encode(),65536)==0
entry=p();buf=c.create_string_buffer(131072);observed={}
while True:
 code=fn('read_next_header',c.c_int,p,c.POINTER(p))(arc,c.byref(entry))
 if code==1:break
 assert code==0,code
 name=fn('entry_pathname',c.c_char_p,p)(entry).decode().replace('\\','/')
 h=hashlib.sha256()
 while True:
  size=fn('read_data',c.c_ssize_t,p,p,c.c_size_t)(arc,buf,len(buf));assert size>=0
  if not size:break
  h.update(buf.raw[:size])
 if not name.endswith('/'):observed[name]=h.hexdigest()
assert fn('read_free',c.c_int,p)(arc)==0
expected={l[66:]:l[:64] for l in Path(sys.argv[2]).read_text().splitlines() if l[66:].startswith('Bentham_MMD/')}
missing=[k for k,v in expected.items() if observed.get(k)!=v]
print(len(observed),len(expected),len(missing),missing[:2],list(observed)[:2])
assert not missing
