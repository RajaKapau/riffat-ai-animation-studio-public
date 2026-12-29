"""Read reachable Git objects, report categories and locations without matching content."""
import re,subprocess,json,collections
def git(*a):return subprocess.check_output(['git',*a])
rules={
 'private_session':rb'codex://threads/|chatgpt\.com/(?:c|space)/|sediment://file_|file_[0-9a-f]{30,}',
 'storage':rb'drive\.google\.com/(?:file|drive|open)|[?&](?:X-Amz-Signature|signature|X-Goog-Signature)=',
 'private_key':rb'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----',
 'key':rb'(?:github_pat_|gh[pousr]_|sk-[a-z]|xox[baprs]-|AKIA|ASIA|AIza|ya29\.)[\w-]{15,}',
 'credential':rb"""(?:password|passwd|token|secret|api_key|client_secret)["']?\s*[:=]\s*["']?[\w.+/=~-]{12,}|bearer\s+[\w.-]{20,}|https?://[^/\s]+:[^/\s]+@""",
 'email':rb'[\w.+-]+@[\w.-]+\.[a-z]{2,}',
 'media_path':rb'\.(?:pmx|vmd|blend|zip|wav|mp4|png|jpg|7z|fbx|dll|so|exe|pem|env|conf)$'}
counts=collections.Counter()
hits=collections.defaultdict(set)
proc=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for row in git('rev-list','--objects','--all').splitlines():
    oid,_,path=row.partition(b' ')
    proc.stdin.write(oid+b'\n')
    proc.stdin.flush()
    _,kind,n=proc.stdout.readline().split()
    raw=proc.stdout.read(int(n))
    proc.stdout.read(1)
    counts[kind.decode()]+=1
    if kind==b'tree':continue
    for name,pat in rules.items():
        if re.search(pat,path if name=='media_path' else raw,re.I|re.M):
            hits[name].add(path.decode(errors='replace') or kind.decode())
    if kind==b'blob' and b'\0' in raw:hits['binary'].add(path.decode(errors='replace'))
proc.stdin.close()
assert proc.wait()==0
print(json.dumps(dict(objects=counts,locations={k:sorted(v) for k,v in hits.items()}),indent=2))
