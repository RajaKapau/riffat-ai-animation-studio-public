"""Verify saved evidence. The two collision tests and garment layer contacts are distinct."""
import csv,json,math,sys
from pathlib import Path
folder=Path(sys.argv[1])
def read(name):return json.loads((folder/(name+'.json')).read_text())
def rows(name):
    with (folder/(name+'.csv')).open() as f:
        data=list(csv.DictReader(f))
    assert [(int(r['frame']),int(r['size'])) for r in data]==[(f,k) for f in range(1,576) for k in [5,6,7]]
    assert all(math.isfinite(float(x)) for r in data for x in r.values())
    return data

inv=read('invariants')
assert inv['source']==inv['candidate']
metrics=read('metrics')
assert len(metrics['isolation_tests'])==7 and len(metrics['source']['dependencies'])==29
assert metrics['old_keys']==87
ref,mesh=read('ref'),read('mesh')
assert len(ref)==575 and len(mesh)==1725
for i in range(1,576):
    assert ref[str(i)]['mesh']==mesh[f'{i}.5']
    assert len({mesh[f'{i}.{k}'] for k in [5,6,7]})==3
motion=rows('motion')
fabric=rows('layers')
last=0
for k in '567':
    details=metrics['levels'][k]
    assert details['bottom_max']==0 and (details['peak_shift_z']==0)==(k=='5')
    data=read('dimensions')
    assert data['matched_vertices']==578
    c=data['levels'][k if k=='5' else k+'c']
    if k!='5':
        before=data['levels'][k+'a']
        assert min(c['relative'].values())>1
        assert c['axis_spread_pp']<before['axis_spread_pp']
        assert c['relative']['width']>before['relative']['width']
        profile=json.loads(Path(__file__).with_name('bentham.json').read_text())
        ref_cfg=profile['approved_reference']
        diff=c['anchor_delta']
        assert abs(diff['projection'])<=ref_cfg['projection_tolerance']
        assert diff['depth_max_all']<=ref_cfg['projection_tolerance']
        assert diff['upper_core_max']<=ref_cfg['core_tolerance']
        assert diff['upper_depth_height_max']<=ref_cfg['core_tolerance']
        assert abs(diff['core_volume_pct'])<.001
        assert diff['upper_volume_pct']>=0
        assert all(c['relative'][axis]>data['levels'][k+'b']['relative'][axis]
                   for axis in ('height','width'))
        assert abs(read('legacy_grid')[k]['delta_percent']['upper']-{'6':13.59329,'7':23.34580}[k])<.0001
        assert c['volume_proxy']['total']>before['volume_proxy']['total']
        if k=='7':
            assert all(c['relative'][a]>data['levels']['6c']['relative'][a] for a in c['relative'])
    v=c['volume_proxy']
    assert v['total']>last and abs(c['coarse']['total']/v['total']-1)<.001
    last=v['total']
    sample=[r for r in motion if r['size']==k]
    for field in 'flips outside_max added_skin removed_skin added_arm removed_arm'.split():
        assert all(float(r[field])==0 for r in sample),field
    print('Level',k,'max displacement, p95, single edge, center')
    print([max(float(r[n]) for r in sample) for n in 'max_displacement strain_p95 strain_max center_p95'.split()])
    print('skin, arm',*[sum(int(r[n]) for r in sample) for n in ('panel_skin','panel_arms')])
    layer=[r for r in fabric if r['size']==k]
    for field in 'overlap_pairs components new_components lost_components changed_pairs_added changed_pairs_lost'.split():
        a=[int(r[field]) for r in layer]
        print(field, min(a),max(a),sum(a),sum(x>0 for x in a))

for history in ('','b1_','b2_'):
    table=rows(history+'layers')
    zones=read(history+'layers')
    for tag in '567':
        total=sum(int(r['changed_pairs_added']) for r in table if r['size']==tag)
        assert total==sum(zones[tag]['added_by_zone'].values())

visibility=read('visibility')
assert len(visibility)==13
for f,levels in visibility.items():
    for k,entry in levels.items():
        row=fabric[(int(f)-1)*3+int(k)-5]
        assert entry['added']==sum(entry['counts'].values())==int(row['changed_pairs_added'])
if (folder/'trials.json').is_file():
    from optimize import choose
    tests=read('trials')
    selected=choose(tests['profiles'],ref_cfg)
    assert selected==tests['selected']
    assert tests['profiles'][selected]['profile']==profile['size']
if (folder/'rebuild.json').is_file():
    rebuilt=read('rebuild')
    assert len(rebuilt)==21 and all(mesh[key]==value for key,value in rebuilt.items())
