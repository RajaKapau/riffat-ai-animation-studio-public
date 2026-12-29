import json
r=json.load(open('qa.json'))
v=r['frames']
print(r['weights'],len(r['images']),r['bones'],r['hair'],sum(r['renders'].values()))
print('margin',[min((f['margins'][i],k) for k,f in v.items()) for i in range(2)])
print('floor,foot,length',max(abs(f['floor']) for f in v.values()),max(min(f['foot'].values()) for f in v.values()),max(f['joint_error'] for f in v.values()))
print('step',sorted([(d,k,i) for k,f in v.items() for i,d in f['step_deg'].items()],reverse=True)[:4])
