"""Regression checks for this specific private run. See test_dynamics.py for portable tests."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
def data(name):
    return json.loads((p/(name+'.json')).read_text())
z={k:data(k) for k in 'ABCD'}
a,d=z['A'],z['D']
assert [(x['active'],x['tips'])for x in z.values()]==[(57,8)]+[(83,29)]*3
for key,x in z.items():
    assert x['frames']==575 and x['hair_weighted']==83 and x['paths']==29
    assert x['mesh_finite'] and x['fixed_curves_sampled']==491
    assert data('strain')[key]['size_region']==dict(edges=12168,max_change_mm=0)
    assert x['contacts']['bodice_trim']==a['contacts']['bodice_trim']
    assert x['contacts']['skirt_leg']['pairs']==0
    assert data('verify')['actions'][key]['matches']==575
assert z['C']['contacts']['hair_eye']['pairs']==18 and d['contacts']['hair_eye']['pairs']==0
for key in ('fringe_centre','lateral','rear','ribbon','pleats'):
    get=lambda tag:z[tag]['subsets'][key]['steady_p95_mm']
    assert get('A')<get('B')<get('D')<get('C')
for region in ('fabric','hair'):
    assert data('strain')['D'][region]['peak_abs_mm']<data('strain')['C'][region]['peak_abs_mm']
assert data('lag')['D']['ribbon']['lag']>data('lag')['D']['center']['lag']
assert all(x['exact_repeat'] for x in data('solve').values())
print('Bentham Bars regression evidence consistent. No artistic verdict.')
