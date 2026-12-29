import json,numpy as np
read=lambda key:json.load(open(key+'.json'))
a,b,c=[read(k) for k in ['frozen','reverse','random']]
print('errors',max(x['error'] for x in b.values()),max(x['error'] for x in c.values()))
print('body+face identical',sum(a[f]['geo']==b[f]['geo'] for f in a),'keys',sum(a[f]['keys']==b[f]['keys'] for f in a))
for d in [a,b]:
 print('margin',np.min([x['margin'] for x in d.values()],0),'floor',max(abs(x['floor']) for x in d.values()))
 print('overlaps',sum(x['overlaps'] for x in d.values()),'of',sum(x['pairs'] for x in d.values()),'min',min(x['min_clearance'] for x in d.values()))
 print('tri totals',np.sum([x['tri'] for x in d.values() if 'tri' in x],0))
print([(k,x['tri'],b[k]['tri']) for k,x in a.items() if 'tri' in x])
print('collider pose error',max(x['error'] for x in read('simulation').values()))
print('max travel',max(x['error'] for x in a.values()))
print('F92',read('../metrics')['R']['revised']['steps']['92'])
