import json
from pathlib import Path
a,b=[json.loads(Path(k+'.json').read_text()) for k in 'AB']
assert len(a['rows'])==len(b['rows'])==120
assert all(x<y for x,y in zip(b['fixed'],a['fixed']))
assert all(x<y for x,y in zip(b['native'],a['native']))
assert all(p in b['pairs'] for p in a['pairs'])
print('new side,zero-based time,vertex', [p for p in b['pairs'] if p not in a['pairs']])
assert b['poseDeg']<6
hits=[]
for i,(p,q) in enumerate(zip(a['rows'],b['rows']),1):
 assert p['frame']==q['frame']==i and p['hash']==q['hash']==a['rows'][0]['hash']
 assert p['nearZero']==q['nearZero'] and p['shortEdges']==q['shortEdges']
 assert q['stray30mm']==0 and q['skin1mm']>0 and .75<q['minRatio']<=q['maxRatio']<1.25
 assert min(q['marginX'],q['marginY'])>.04 and 0<=q['minZ']<.001
 assert i==1 or q['motion']>1e-5
 if p['overlap']!=None:hits.append(q['overlap']-p['overlap'])
print('BVH samples, min/max/mean delta, increases',len(hits),min(hits),max(hits),sum(hits)/len(hits),sum(x>0 for x in hits))
print('PASS limited engineering checks')
